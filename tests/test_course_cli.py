"""Run with python3 -B tests/test_course_cli.py.

Each command starts the actual CLI in a fresh process. Only the domain, agents,
receipts and browser observations are synthetic. All writes stay in disposable
repositories and sibling record directories. Set COURSE_TEST_TRACE=1 in both
checkouts and diff stdout to compare every transition, excluding paths and IDs.
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import course_fixture as domain

CONTENT_PAIR = ('teaching', 'technical')
PAGE_PAIR = ('functional', 'visual')
AXES = ('contentStatus', 'buildStatus', 'verificationStatus', 'publicationStatus')
EARLY = ('preflight', 'research', 'design', 'author')


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, (dict, list)):
        data = json.dumps(data, ensure_ascii=False)
    path.write_bytes(data if isinstance(data, bytes) else data.encode())
    return path


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def snapshot(root):
    return {p.relative_to(root): sha(p) for p in root.rglob('*') if p.is_file()}


def synthetic_png(width):
    """Small RGB stripes exercise PNG integrity and viewport validation."""
    def chunk(kind, payload):
        body = kind + payload
        return struct.pack('>I', len(payload)) + body + struct.pack('>I', zlib.crc32(body))

    header = struct.pack('>IIBBBBB', width, 240, 8, 2, 0, 0, 0)
    rows = b''.join(b'\0' + bytes((y, 128, 255 - y)) * width for y in range(240))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def receipt(task_id, agent, packet):
    return dict(taskId=task_id, agentId=agent, fork_turns='none',
                tool='collaboration.spawn_agent', response={'task_name': agent},
                registeredAt=now(), dispatchSha256=sha(packet))


class Run:
    def __init__(self, case, *, other_format=False):
        self.case = case
        tmp = tempfile.TemporaryDirectory()
        case.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base / 'records'
        self.run = self.root / 'fixture'
        self.repo = base / ROOT.name
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1',
                        PYTHONDONTWRITEBYTECODE='1')
        fmt = subprocess.check_output(['git', 'rev-parse', '--show-object-format'],
                                      cwd=ROOT, text=True, env=self.env).strip()
        if other_format:
            fmt = 'sha256' if fmt == 'sha1' else 'sha1'
        self.lesson = '01A' if fmt == 'sha256' else 'L01'
        (self.repo / 'scripts').mkdir(parents=True)
        shutil.copyfile(ROOT / 'scripts/course.py', self.repo / 'scripts/course.py')
        shutil.copyfile(ROOT / 'scripts/course_engine.py', self.repo / 'scripts/course_engine.py')
        shutil.copyfile(HERE / 'course_fixture.py', self.repo / 'scripts/course_domain.py')
        shutil.copytree(ROOT / 'docs/production', self.repo / 'docs/production')
        for item in [domain.SOURCE, *domain.ASSETS]:
            write(self.repo / item, 'fixture ' + item)
        for name in domain.PROTECTED:
            path = self.repo / name
            write(path if path.suffix else path / 'sentinel', 'protected ' + name)
        self.original = self.protected()
        self.git('init', '-q', '-b', 'main', '--object-format=' + fmt)
        self.git('config', 'user.name', 'fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.commit()
        self.main = self.git('rev-parse', 'HEAD')
        self.git('update-ref', 'refs/remotes/origin/main', self.main)
        self.git('switch', '-q', '-c', 'test-production')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo,
                                       text=True, env=self.env).strip()

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-qm', 'fixture')

    def protected(self):
        return {name: sha(path) if path.is_file() else snapshot(path)
                for name in domain.PROTECTED for path in [self.repo / name]}

    def ref(self, path):
        return dict(path=path.relative_to(self.run).as_posix(), sha256=sha(path))

    def cli(self, verb='resume', *args, code=4):
        cmd = [sys.executable, '-B', 'scripts/course.py', verb,
               '--root', str(self.root), '--run', self.run.name, *map(str, args)]
        if verb not in ('status', 'report') and '--controller' not in args:
            cmd.extend(['--controller', '/fixture'])
        proc = subprocess.run(cmd, cwd=self.repo, env=self.env, capture_output=True,
                              text=True, timeout=30)
        self.case.assertEqual(self.protected(), self.original)
        self.case.assertEqual(proc.returncode, code, (cmd, proc.stderr, proc.stdout[-1400:]))
        answer = json.loads(proc.stdout)
        if os.environ.get('COURSE_TEST_TRACE') == '1':
            trace = [self.case._testMethodName, verb, proc.returncode,
                     *[answer.get(k) for k in ('stage', 'status', *AXES, 'budgets')],
                     sorted(task['role'] for task in answer.get('pending', []))]
            print(json.dumps(trace, sort_keys=True), flush=True)
        return answer

    @property
    def record(self):
        return read(self.run / 'run.json')

    def start(self, target='preview', *options, code=4):
        auth = self.run / 'authorization'
        write(auth / 'main.txt', self.main + '\trefs/heads/main\n')
        scope = f'{self.repo.name} {self.lesson} {target} isolated fixture only'
        original = write(auth / 'request.txt', scope)
        config = write(auth / 'input.json', dict(
            target=target, lessons=[self.lesson], writeRoots=['course', 'tools'],
            scope=scope, baseline=self.main, policy='temporary fixture only',
            allowPublish=target == 'publish', allowSchedule=False,
            evidence=dict(path=original.name, sha256=sha(original))))
        for role in EARLY:
            task = self.run / 'tasks' / role
            agent = '/fixture/' + role
            head = dict(version='1.0.0', runId=self.run.name, lessonId=self.lesson,
                        role=role, taskId=role, agentId=agent, candidateId=None,
                        pageId=None, round=0)
            dispatch = write(task / 'dispatch.json', dict(
                at=now(), baseline=self.main, mainCommit=self.main, scope='course',
                header=self.ref(write(task / 'header.json', head)), fork_turns='none',
                prompt='docs/production/prompts.md#' + role,
                write=[f'tasks/{role}/{p}' for p in ('evidence', 'artifacts', 'result.json')]))
            write(task / 'receipt.json', receipt(role, agent, dispatch))
            self.report(head, artifacts=[self.ref(write(task / 'artifacts/info.txt', role))])
        return self.cli('resume', '--lesson', self.lesson, '--controller', '/fixture',
                        '--authorization', config, '--target', target, *options, code=code)

    def active(self):
        return [t for t in self.record['tasks'] if t['execution'] in ('assigned', 'running')]

    def pending(self, *roles):
        self.case.assertCountEqual([t['role'] for t in self.active()], roles)

    def axes(self, content='Content Ready', built=None, verified=None):
        r = self.record
        self.case.assertEqual(tuple(r[k] for k in AXES), (content, built, verified, None))
        self.case.assertEqual(bool(r['pageId']), bool(built))

    def used(self, content=0, page=0):
        b = self.record['budgets']
        self.case.assertEqual([b[k]['used'] for k in ('content', 'page')], [content, page])

    def task(self, role):
        current = [t for t in self.active() if t['role'] == role]
        self.case.assertEqual(len(current), 1, (role, self.active()))
        return current[0]['taskId']

    def register(self, role, agent=None, code=4):
        tid = self.task(role)
        path = self.run / 'tasks' / tid / 'packet.json'
        actor = agent or '/fixture/' + tid
        proof = write(self.root / (tid + '.json'), receipt(tid, actor, path))
        self.cli('resume', '--task', tid, '--receipt', proof, code=code)
        return dict(read(path)['header'], agentId=actor)

    def browser(self, task, zoom, fault):
        page = task / 'page/preview.html'
        widths = [320, 390, 1280]
        info = dict(htmlSha256=sha(page), nativeZoom=zoom, widths=widths)
        shots = []
        for width, name in zip(widths, ['screen.png', 'mobile.png', 'wide.png']):
            png = synthetic_png(width)
            if fault == 'png' and width == 390:
                png = png[:42] + png[-12:]
            shots.append(self.ref(write(task / 'evidence' / name, png)))
        log = 'invalid log' if fault == 'log' else dict(info, exitCode=0)
        return self.ref(write(task / 'evidence/browser.json', dict(
            info, browser='Chromium 120.0 fixture', url=page.as_uri(), screenshots=shots,
            offline=True, keyboard=True, reducedMotion=True, noJS=True,
            log=self.ref(write(task / 'evidence/log.json', log)))))

    def report(self, header, *, artifacts=(), severity=None, origin='content',
               status='pass', zoom=200, wrong=False, fault=None):
        role = header['role']
        task = self.run / 'tasks' / header['taskId']
        result = 'fail' if severity in ('P0', 'P1', 'P2') else 'pass'
        checks = []
        for cid in domain.required_checks(role, self.lesson):
            log = write(task / 'evidence' / (cid + '.txt'), f'{role} {cid} fixture {result}')
            checks.append(dict(checkId=cid, status=result, command='fixture ' + cid,
                               environment='synthetic 1.0', evidence=[self.ref(log)],
                               reason='fixture expected pass, observed ' + result))
        if status == 'omit':
            checks.pop()
        elif status != 'pass':
            checks[-1]['status'] = status
        data = dict(header, result=result, checks=checks)
        if wrong:
            data['candidateId'] = '0' * 64
        if role in PAGE_PAIR and zoom is not None:
            checks[0]['evidence'].append(self.browser(task, zoom, fault))
        if role not in domain.REVIEWERS:
            return write(task / 'result.json', dict(data, artifacts=list(artifacts),
                                                   summary='synthetic report'))
        issues = read(task / 'packet.json').get('issues', [])
        findings = []
        if severity and not issues:
            issues = [dict(findingId='F1', severity=severity, location=origin + ':line-1')]
        disposition = 'suggestion' if severity == 'P3' else 'open' if severity else 'fixed'
        for issue in issues:
            findings.append(dict(findingId=issue['findingId'], severity=issue['severity'],
                                 location=issue['location'], problem='fixture problem',
                                 recommendation='fix fixture', evidence=checks[0]['evidence'],
                                 disposition=disposition, reason='fixture'))
        return write(task / 'review.json', dict(data, findings=findings))

    def collect(self, head, code=4):
        return self.cli('resume', '--task', head['taskId'], '--collect', code=code)

    def submit(self, role, *, code=4, **kwargs):
        head = self.register(role)
        self.report(head, **kwargs)
        self.collect(head, code)
        return head

    def ready(self):
        self.start()
        for role in CONTENT_PAIR:
            self.submit(role)
        self.axes()
        self.pending('build')

    def build(self):
        head = self.register('build')
        task = self.run / 'tasks' / head['taskId']
        self.cli('build', '--task', head['taskId'], '--execute', code=0)
        paths = ['artifacts/preview.html', 'artifacts/repeat.html', 'evidence/build.json']
        refs = [self.ref(task / p) for p in paths]
        self.case.assertEqual(refs[0]['sha256'], refs[1]['sha256'])
        self.report(head, artifacts=refs)
        self.collect(head)
        self.axes(built='Built')
        self.pending(*PAGE_PAIR)

    def complete(self):
        self.ready()
        self.build()
        for role in PAGE_PAIR:
            self.submit(role)
        self.axes(built='Built', verified='Verified')
        self.pending('delivery')
        self.submit('delivery', code=0)
        self.case.assertEqual(self.record['status'], 'Completed')
        for task in self.record['tasks']:
            for item in [task['receipt'], *task['artifacts']]:
                self.case.assertEqual(self.ref(self.run / item['path']), item)
        for name, key in [('candidates', 'candidateId'), ('pages', 'pageId')]:
            for obj in self.record[name]:
                identity = obj.pop(key)
                raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
                self.case.assertEqual(hashlib.sha256(raw.encode()).hexdigest(), identity)

    def repair(self, cause='content', source=None):
        head = self.register(cause + '-fix')
        task = self.run / 'tasks' / head['taskId']
        issues = read(task / 'packet.json')['issues']
        self.case.assertTrue(issues)
        fixes = [dict(findingId=i['findingId'], before='original', after='revised',
                      regression='fixture passed') for i in issues]
        source = source or (domain.SOURCE if cause == 'content' else 'tools/template')
        write(self.repo / source, 'revised fixture')
        self.commit()
        self.report(head, artifacts=[self.ref(write(task / 'artifacts/fixes.json', fixes))])
        self.collect(head)
        if cause == 'content':
            self.pending(*CONTENT_PAIR)
        else:
            self.pending('build')


class CourseCLI(unittest.TestCase):
    def setUp(self):
        self.r = Run(self)

    def test_01_dual_reviews_advance_only_to_authorized_target(self):
        r = self.r
        r.complete()
        self.assertIn('Reviewed', json.dumps(r.record['decisions']))
        r.used()
        content = Run(self)
        content.start('content')
        for role in CONTENT_PAIR:
            content.submit(role)
        content.pending('delivery')
        content.submit('delivery', code=0)
        content.axes()
        self.assertEqual(content.record['pages'], [])

    def test_02_open_issue_beats_other_seat_pass(self):
        for first, severity in [(None, 'P0'), (None, 'P1'), ('P3', 'P0')]:
            with self.subTest(first=first, severity=severity):
                r = Run(self)
                r.start()
                r.submit('teaching', severity=first)
                r.submit('technical', severity=severity, code=3 if severity == 'P0' else 4)
                r.axes('Draft')
                if severity == 'P0':
                    self.assertEqual(r.record['status'], 'Blocked')
                    r.pending()
                    r.used()
                    issue, = r.cli('status', code=0)['issues']
                    self.assertEqual((issue['severity'], issue['status']), ('P0', 'open'))
                    self.assertEqual(len(issue['origins']), 2 if first else 1)
                    bad = write(r.root / 'weak.txt', 'fixture contained ' + issue['id'])
                    r.cli('resume', '--containment', bad, code=3)
                    r.pending()
                    r.used()
                    log = write(r.run / 'containment/log.txt', 'fixture access suspended')
                    proof = write(r.root / 'containment.json', dict(
                        issues=[issue['id']], at=now(), action='suspend distribution of fixture',
                        target=r.record['candidateId'], evidence=[r.ref(log)]))
                    r.cli('resume', '--containment', proof)
                r.pending('content-fix')
                r.used(content=1)
                if first == 'P3':
                    write(log, 'replaced containment evidence')
                    r.cli('resume', code=3)
                    self.assertEqual(r.record['status'], 'Blocked')

    def test_03_repair_requires_two_new_reviewers(self):
        r = self.r
        r.start()
        old = r.record['candidateId']
        first = r.submit('teaching')
        r.submit('technical', severity='P1')
        r.repair()
        r.used(content=1)
        self.assertNotEqual(old, r.record['candidateId'])
        for task in r.active():
            self.assertEqual(task['round'], 1)
            self.assertEqual(task['candidateId'], r.record['candidateId'])
        r.register('teaching', first['agentId'], code=3)
        second = r.task('teaching')
        replay = r.run / 'tasks' / first['taskId'] / 'receipt.json'
        r.cli('resume', '--task', second, '--receipt', replay, code=3)
        r.axes('Draft')
        self.assertFalse(any(t['execution'] == 'completed' and t['round'] == 1
                             and t['role'] in CONTENT_PAIR for t in r.record['tasks']))

    def test_04_budget_allows_recheck_but_no_new_fix(self):
        for cause, pair in [('content', CONTENT_PAIR), ('page', PAGE_PAIR)]:
            with self.subTest(cause=cause):
                r = Run(self)
                r.start('preview', '--' + cause + '-rounds', '1')
                if cause == 'page':
                    for role in CONTENT_PAIR:
                        r.submit(role)
                    r.build()
                r.submit(pair[0])
                r.submit(pair[1], severity='P1', origin=cause)
                r.repair(cause)
                if cause == 'page':
                    r.build()
                r.submit(pair[0])
                r.submit(pair[1], severity='P1', origin=cause, code=3)
                r.used(**{cause: 1})
                self.assertEqual(r.record['status'], 'Blocked')
                self.assertIsNone(r.record['verificationStatus'])
                if cause == 'content':
                    r.axes('Draft')
                roles = [t['role'] for t in r.record['tasks']]
                self.assertEqual(roles.count(cause + '-fix'), 1)
                self.assertNotIn('delivery', roles)

    def test_05_source_change_invalidates_delivery_keeps_history(self):
        r = self.r
        r.complete()
        old = r.record
        write(r.repo / domain.SOURCE, 'changed source')
        r.commit()
        r.cli()
        r.axes('Draft')
        r.pending(*CONTENT_PAIR)
        self.assertIn(old['pages'][0], r.record['pages'])
        self.assertIn(old['candidates'][0], r.record['candidates'])
        self.assertNotEqual(old['candidateId'], r.record['candidateId'])
        self.assertIn('invalidate', [d['outcome'] for d in r.record['decisions']])

    def test_06_build_input_changes_preserve_content(self):
        r = self.r
        r.complete()
        old = r.record['candidateId']
        for name in domain.ASSETS:
            with self.subTest(name=name):
                write(r.repo / name, 'changed ' + name)
                r.commit()
                r.cli()
                r.axes()
                r.pending('build')
                self.assertEqual(r.record['candidateId'], old)
                r.used()
                r.build()
        for role in PAGE_PAIR:
            r.submit(role)
        r.submit('delivery', code=0)

    def test_07_failed_or_nonrepeatable_build_preserves_preview(self):
        for mode in ('fail', 'drift'):
            with self.subTest(mode=mode):
                r = Run(self)
                r.ready()
                r.build()
                pages = r.record['pages']
                previous = pages[0]['html']
                write(r.repo / 'tools/builder', mode)
                r.commit()
                r.cli()
                head = r.register('build')
                r.cli('build', '--task', head['taskId'], '--execute', code=3)
                task = r.run / 'tasks' / head['taskId']
                log = read(task / 'evidence/build.json')
                self.assertEqual(len(log['commands']), 2)
                self.assertEqual(log['commands'][0]['code'], 0)
                if mode == 'fail':
                    self.assertNotEqual(log['commands'][1]['code'], 0)
                else:
                    self.assertNotEqual(log['outputs'][0]['sha256'], log['outputs'][1]['sha256'])
                self.assertEqual(r.record['pages'], pages)
                self.assertEqual(r.ref(r.run / previous['path']), previous)
                r.axes()
                if mode == 'fail':
                    write(r.repo / 'tools/builder', 'unapproved change')
                    r.commit()
                    r.cli('resume', '--task', head['taskId'], '--retry', 'changed inputs', code=3)
                    self.assertEqual(r.task('build'), head['taskId'])
                    r.used()
                    write(r.repo / 'tools/builder', mode)
                    r.commit()
                    diagnosis = write(task / 'artifacts/diagnosis.json', dict(
                        root='page', location='page:tools/builder', problem='repeat failed',
                        reason='fixture builder failed', recommendation='repair builder'))
                    r.report(head, severity='P1', artifacts=[
                        r.ref(diagnosis), r.ref(task / 'evidence/build.json')])
                    r.collect(head)
                    r.pending('page-fix')
                    r.repair('page', 'tools/builder')
                    r.build()
                    for role in PAGE_PAIR:
                        r.submit(role)
                    r.axes(built='Built', verified='Verified')
                    r.used(page=1)
                    self.assertEqual(r.ref(r.run / previous['path']), previous)

    def test_08_browser_evidence_and_native_zoom_required(self):
        for fault in ('missing', 'zoom', 'png', 'log', 'finding'):
            with self.subTest(fault=fault):
                r = Run(self)
                r.ready()
                r.build()
                r.submit('functional')
                if fault == 'finding':
                    r.submit('visual', severity='P1', origin='page')
                    r.pending('page-fix')
                    r.used(page=1)
                else:
                    zoom = {'missing': None, 'zoom': 100}.get(fault, 200)
                    r.submit('visual', zoom=zoom, fault=fault, code=3)
                    r.used()
                r.axes(built='Built')
                self.assertNotIn('delivery', [t['role'] for t in r.record['tasks']])

    def test_09_resume_after_single_review_and_fix_assignment(self):
        r = self.r
        r.start()
        first = r.submit('technical')
        r.cli()
        r.pending('teaching')
        r.axes('Draft')
        r.submit('teaching', severity='P1')
        fix = r.task('content-fix')
        r.cli()
        self.assertEqual(fix, r.task('content-fix'))
        r.used(content=1)
        r.repair()
        for role in CONTENT_PAIR:
            r.submit(role)
        r.axes()
        r.used(content=1)
        tasks = r.record['tasks']
        self.assertEqual(sum(t['taskId'] == first['taskId'] for t in tasks), 1)
        self.assertEqual(len({t['agentId'] for t in tasks if t['receipt']}), len(tasks) - 1)
        self.assertEqual(sum(d['outcome'] == 'fix' for d in r.record['decisions']), 1)

    def test_10_completed_commands_are_idempotent(self):
        r = self.r
        r.complete()
        before = snapshot(r.run)
        delivery = r.record['tasks'][-1]['taskId']
        for verb in ('report', 'status', 'resume'):
            self.assertEqual(r.cli(verb, code=0)['status'], 'Completed')
        r.cli('resume', '--task', delivery, '--collect', code=0)
        r.cli('build', code=3)
        self.assertEqual(r.record['status'], 'Completed')
        self.assertEqual(before, snapshot(r.run))

    def test_11_reject_invalid_reports(self):
        for status in ('not_run', 'unverified', 'not_applicable', 'omit', 'tamper', 'wrong'):
            with self.subTest(status=status):
                r = Run(self)
                r.start()
                r.submit('technical')
                head = r.register('teaching')
                if status in ('wrong', 'tamper'):
                    report = read(r.report(head, wrong=status == 'wrong'))
                    if status == 'tamper':
                        write(r.run / report['checks'][0]['evidence'][0]['path'], 'replaced')
                else:
                    r.report(head, status=status)
                r.collect(head, code=3)
                r.axes('Draft')
                r.used()
                self.assertNotIn('build', [t['role'] for t in r.record['tasks']])

    def test_12_common_transition_contract(self):
        r = self.r
        r.start()
        for stage, roles, axes in (
            ('S4', CONTENT_PAIR, ('Draft', None, None, None)),
            ('S6', ('build',), ('Content Ready', None, None, None)),
            ('S7', PAGE_PAIR, ('Content Ready', 'Built', None, None)),
            ('S8', ('delivery',), ('Content Ready', 'Built', 'Verified', None)),
        ):
            if stage in ('S4', 'S7'):
                r.cli('review' if stage == 'S4' else 'verify')
            answer = r.cli('status', code=0)
            self.assertEqual(answer['stage'], stage)
            self.assertEqual(tuple(answer[k] for k in AXES), axes)
            self.assertCountEqual([t['role'] for t in answer['pending']], roles)
            self.assertEqual(answer['budgets'], {k: dict(limit=3, used=0) for k in ('content', 'page')})
            if stage == 'S6':
                r.build()
            else:
                for role in roles:
                    r.submit(role, code=0 if role == 'delivery' else 4)

    def test_13_resource_failure_is_local(self):
        broken, healthy = self.r, Run(self, other_format=True)
        broken.ready()
        healthy.ready()
        other = snapshot(healthy.run)
        head = broken.register('build')
        (broken.repo / 'tools/lds.zip').unlink()
        broken.cli('build', '--task', head['taskId'], '--execute', code=3)
        self.assertEqual(other, snapshot(healthy.run))
        failed = snapshot(broken.run)
        healthy.build()
        self.assertEqual(failed, snapshot(broken.run))
        broken.axes()

    def test_14_publish_unsupported_even_when_allowed(self):
        r = self.r
        self.assertIsNone(r.cli('status', code=0)['status'])
        self.assertFalse(r.root.exists())
        response = r.start('publish', code=3)
        self.assertTrue(read(r.run / 'authorization/input.json')['allowPublish'])
        self.assertEqual(response['status'], 'Blocked')
        self.assertIn('publication', response['error'])
        self.assertFalse(response['pending'])
        self.assertIsNone(response.get('publicationStatus'))
        self.assertEqual(r.git('status', '--porcelain'), '')


if __name__ == '__main__':
    unittest.main(verbosity=2)
