"""Drive production 1.0.0 cases against the actual local controller.

Run python3 -B tests/test_production_contract.py in each checkout and diff
stdout. External dispatch, arbitration and publication have no local API.
"""
import copy
import importlib
import sys
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from test_course_cli import ROOT, CONTENT_PAIR, PAGE_PAIR, Run, domain, now, read, receipt, write


class Fixture(Run):
    """Use the disposable CLI repository and synthetic evidence from the CLI suite."""

    def __init__(self, case):
        super().__init__(case)
        adapter = self.repo / 'scripts/course_domain.py'
        write(adapter, adapter.read_text() + """
def candidate_files(repo, lesson):
    return [SOURCE, 'course/attachment', 'course/binding']
""")
        for name in ('attachment', 'binding'):
            write(self.repo / 'course' / name, name)
        self.commit()
        self.main = self.git('rev-parse', 'HEAD')
        self.git('update-ref', 'refs/remotes/origin/main', self.main)
        with patch.object(sys, 'path', [str(adapter.parent), *sys.path]), patch.dict(sys.modules):
            for name in ('course', 'course_domain', 'course_engine'):
                sys.modules.pop(name, None)
            self.engine = importlib.import_module('course')

    def cli(self, verb='resume', *args, code=4):
        # Exercise the argument parser, lock and Session without repeated interpreter startup.
        argv = ['course.py', verb, '--root', str(self.root), '--run', self.run.name, *map(str, args)]
        if verb not in ('status', 'report') and '--controller' not in args:
            argv.extend(['--controller', '/fixture'])
        if '--authorization' in args and hasattr(self, 'allow_publish'):
            path = args[args.index('--authorization') + 1]
            write(path, dict(read(path), allowPublish=self.allow_publish))
        with patch.object(sys, 'argv', argv):
            answer, rc = self.engine.main(self.engine.arguments())
        self.case.assertEqual(self.protected(), self.original)
        if code is not None:
            self.case.assertEqual(rc, code, answer.get('error'))
        return answer

    def checkpoint(self):
        record = self.record
        return record, read(self.run / record['checkpoint']['evidence'][0]['path'])


class Contract(unittest.TestCase):
    def test_cases(self):
        cases = read(ROOT / 'docs/production/cases.json')
        self.assertEqual(len(cases), 102)
        self.assertEqual(len({c['id'] for c in cases}), len(cases))
        self.fx = f = Fixture(self)
        f.ready()
        self.content = f.checkpoint()
        f.build()
        self.page = f.checkpoint()
        for role in PAGE_PAIR:
            f.submit(role)
        f.submit('delivery', code=0)
        for case in cases:
            with self.subTest(case=case['id']):
                facts = case['input']
                why = self.unsupported(facts)
                if why:
                    print(case['id'], 'SKIP', why)
                    self.skipTest(why)
                method = {'review': self.review, 'resume': self.resume, 'deliver': self.deliver}[case['rule']]
                try:
                    actual = method(**facts)
                except unittest.SkipTest as exc:
                    print(case['id'], 'SKIP', exc)
                    raise
                print(case['id'], '=', actual, flush=True)
                self.assertEqual(actual, case['expect'])

    @staticmethod
    def unsupported(facts):
        if facts.get('target') == 'publish':
            return 'publication protocol'
        if facts.get('conflict'):
            return 'unresolved arbitration'
        if facts.get('slots') == 0:
            return 'scheduler capacity'
        if any('context' in p for p in facts.get('reports', [])):
            return 'independent context identifier'

    def status_of(self, record):
        f = self.fx
        path = f.run / 'run.json'
        backup = path.read_bytes()
        try:
            write(path, record)
            write(f.run / 'history' / (f.engine.fingerprint(record) + '.json'), record)
            return f.cli('status', code=None)
        finally:
            write(path, backup)

    def resume(self, changed=(), pending=False):
        f = self.fx
        record = f.record
        tasks = {t['role']: f.run / 'tasks' / t['taskId'] for t in record['tasks']}
        paths = dict(source=f.repo / domain.SOURCE, attachment=f.repo / 'course/attachment',
                     binding=f.repo / 'course/binding', lock=f.repo / 'tools/lock',
                     html=f.run / record['pages'][0]['html']['path'],
                     browser=tasks['visual'] / 'evidence/screen.png',
                     delivery=tasks['delivery'] / 'review.json')
        with ExitStack() as stack:
            for key in changed:
                if key == 'mainCommit':
                    stack.callback(f.git, 'update-ref', 'refs/remotes/origin/main', f.main)
                    f.git('update-ref', 'refs/remotes/origin/main', f.git('rev-parse', 'HEAD^'))
                else:
                    path = paths[key]
                    stack.callback(write, path, path.read_bytes())
                    write(path, 'changed')
            if pending:
                # Imported checkpoint with a recorded external write attempt.
                record['decisions'][-1]['outcome'] = 'publish'
                out = self.status_of(record)
                self.assertEqual(out['status'], 'Blocked')
                self.assertIn('reconciliation', out['error'])
                return 'reconcile'
            out = f.cli('status', code=None)
            if not out['error']:
                self.assertEqual(out['status'], 'Completed')
                return 'checkpoint'
            self.assertEqual(out['status'], 'Blocked')
            return out['contentStatus'] if out['stage'] == 'S3' else out['stage']

    def deliver(self, target='preview', verified=True, delivery='pass', allowPublish=False):
        f = Fixture(self)
        f.allow_publish = allowPublish
        f.start(target)
        for role in CONTENT_PAIR:
            f.submit(role)
        if target != 'content':
            f.build()
            if not verified:
                f.pending(*PAGE_PAIR)
                f.axes(built='Built')
                self.assertNotEqual(f.record['status'], 'Completed')
                return 'hold'
            for role in PAGE_PAIR:
                f.submit(role)
        if delivery != 'pass':
            f.pending('delivery')
            self.assertNotEqual(f.record['status'], 'Completed')
            return 'hold'
        f.submit('delivery', code=0)
        r = f.record
        self.assertEqual(r['status'], 'Completed')
        self.assertIsNone(r['publicationStatus'])
        if r['pageId']:
            f.axes(built='Built', verified='Verified')
            return 'preview-only'
        f.axes()
        return 'content-only'

    def review(self, stage, reports=({}, {}), content=0, page=0, limit=3, mandatory='pass',
               findings=(), attempted=False, riskCleared=True, slots=2, prior=(), root=None,
               contentLimit=None, pageLimit=None):
        f = self.fx
        session = f.engine.Session(f.run, SimpleNamespace(verb='resume'))
        on_page = stage == 'S7'
        r, s = copy.deepcopy(self.page if on_page else self.content)
        session.run, session.state = r, s
        r['budgets'] = dict(content=dict(used=content, limit=contentLimit or limit),
                            page=dict(used=page, limit=pageLimit or limit))
        if any(b['used'] > b['limit'] for b in r['budgets'].values()):
            return self.status_of(r)['status']
        roles = PAGE_PAIR if on_page else CONTENT_PAIR
        cause = root or ('page' if on_page else 'content')
        # Keep real early receipts, replace the fixture's initial review pair with
        # the compact prior history needed by the receipt reuse checks.
        r['tasks'] = r['tasks'][:4]
        if not on_page:
            r['contentStatus'] = 'Draft'
        history = set(prior)
        for pair, rounds in ((CONTENT_PAIR, content + int(on_page)), (PAGE_PAIR, page)):
            history.update(f'{role}-{i}' for role in pair for i in range(rounds))
        for role, rounds in [('content-fix', content), ('page-fix', page)]:
            history.update(f'{role}-{i+1}' for i in range(rounds))
        if on_page:
            history.add('builder')
            history.update(f'build-{i}' for i in range(page + 1))
        old = {t['taskId']: f.run / t['receipt']['path'] for t in r['tasks']}
        for label in sorted(history):
            path = write(f.run / 'synthetic' / label, receipt(label, '/fixture/' + label, f.run / 'run.json'))
            old[label] = path
            r['tasks'].append(dict(taskId=label, receipt=f.ref(path)))
        if attempted:
            trial = dict(findingId='I1', before='original', after='original', regression='unchanged',
                         attempt='trial edit', reason='reverted', impact='spacing', risk='low',
                         recommendation='adjust later')
            s['issues'] = [dict(id='I1', severity='P2', location=cause + ':line-1', root=cause,
                                status='open', problem='fixture', recommendation='fix', attempt=trial)]
        session.dispatch(roles, stage)
        batch = session.current()
        self.assertEqual([t['round'] for t in batch], [page if on_page else content] * 2)
        previous = copy.deepcopy(r['budgets'])
        decisions = len(r['decisions'])
        for index, task in enumerate(batch):
            tid = task['taskId']
            p = dict(reports[index]) if index < len(reports) else {}
            packet = f.run / 'tasks' / tid / 'packet.json'
            agent = p.pop('agentId', tid)
            actor = '/fixture' if agent == 'controller' else '/fixture/' + (agent or tid)
            proof = receipt(tid, actor, packet)
            if agent is None:
                proof['agentId'] = None
            if not p.pop('blind', True):
                proof['fork_turns'] = 'all'
            key = p.pop('receipt', tid)
            path = old.setdefault(key, write(f.root / (tid + '.json'), proof)) if key else None
            session.args = SimpleNamespace(task=tid, receipt=path, collect=False, execute=False, retry=None)
            try:
                session.act()
                session.args.receipt = None
                session.args.collect = True
                if index < len(reports) and p.pop('execution', 'completed') == 'completed':
                    head = dict(read(packet)['header'], agentId=proof['agentId'])
                    severity = findings[index] if index < len(findings) and not attempted else None
                    path = f.report(head, severity=severity, origin=cause,
                                    status=mandatory if index == 0 else 'pass')
                    data = read(path)
                    if not index and mandatory not in ('pass', 'not_applicable'):
                        data['result'] = 'fail'
                    if not p.pop('evidence', True):
                        write(f.run / data['checks'][0]['evidence'][0]['path'], 'tampered')
                    if attempted:
                        for finding in data['findings']:
                            finding['disposition'] = 'residual'
                    for field in ('candidateId', 'pageId'):
                        if field in p:
                            p[field] = '0' * 64
                    for seat in batch:
                        if p.get('taskId') == f"{seat['role']}-{seat['round']}":
                            p['taskId'] = seat['taskId']
                    write(path, dict(data, **p))
                session.act()
            except ValueError as exc:
                error = str(exc)
                if s.get('paused'):
                    self.assertIn('P0:', error)
                    if not riskCleared:
                        return 'Blocked'
                    evidence = write(f.run / 'containment' / tid, 'contained')
                    session.args.containment = write(f.root / 'proof.json', dict(
                        issues=s['paused'], at=now(), target=r['candidateId'],
                        action='withheld', evidence=[f.ref(evidence)]))
                    try:
                        session.contained()
                    except ValueError as failure:
                        self.assertIn('budget exhausted', str(failure))
                        return 'Blocked'
                    break
                if 'budget exhausted' in error:
                    return 'Blocked'
                if 'failed or incomplete review' in error or 'required check did not pass' in error:
                    self.assertEqual(previous, r['budgets'])
                    if previous[cause]['used'] == previous[cause]['limit']:
                        why = 'review rejected, no distinct budget outcome'
                        self.skipTest(why)
                    return 'hold'
                self.assertRegex(error, 'receipt|reused agent|report header|digest mismatch|missing or aliased file')
                r['status'] = 'Blocked'  # Session.process records a failed act before --retry.
                session.args.retry = 'independent replacement'
                session.args.collect = False
                session.act()
                self.assertNotIn(tid, s['batch'])
                self.assertCountEqual([t['role'] for t in session.current()], roles)
                self.assertEqual(r['budgets'], previous)
                return 'reassign'
        next_task, = session.current()
        if next_task['role'].endswith('-fix'):
            if s['trial']:
                self.assertEqual(previous, r['budgets'])
                self.assertFalse(read(f.run / s['packets'][next_task['taskId']]['path'])['writeRoots'])
                return 'isolated-trial'
            previous[cause]['used'] += 1
            self.assertEqual(previous, r['budgets'])
            return next_task['role']
        if stage == 'S4':
            merged = next(d for d in r['decisions'][decisions:] if d['outcome'] == 'advance')
            return merged['stage']
        return r['verificationStatus'] if on_page else r['contentStatus']


if __name__ == '__main__':
    unittest.main(verbosity=2)
