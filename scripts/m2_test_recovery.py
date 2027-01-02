"""M2-04. Temporary independent repositories and a read-only historical replay."""
from copy import deepcopy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import uuid
from unittest.mock import patch

import course as P
import course_engine as E
import toolkit_evidence_inputs as io


def basis():
    return dict(engineering='source1', research='v1', contentReview='blind1', approval='controller1',
                recipe='tool1', browser='browser1', destination=dict(root='out', path='one'), delivery='d1')


def commit(repo):
    io.git(repo, 'add', '.')
    io.git(repo, '-c', 'user.name=Fixture', '-c', 'user.email=x@invalid',
           '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'fixture [skip ci]')
    return io.git(repo, 'rev-parse', 'HEAD').decode().strip()


def tool():
    runtime = dict.fromkeys('os arch python node npm lds mermaidCli puppeteer locale timezone'.split(), 'fixture')
    lock = io.decode((Path(__file__).resolve().parents[1] / 'tools/learning-toolkit/toolkit.lock.json').read_bytes())
    runtime.update(cli=lock['cliVersion'], lds=lock['lds']['version'], chromium=None, sandbox=None, browserSha256=None, fonts={}, libraries={})
    return dict(locks=[io.file_info(p, b'lock') for p in ('package-lock.json', 'package.json', 'toolkit.lock.json')],
                adapter=io.file_info('scripts/toolkit_adapter.py', b'code'), runtime=runtime)


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        roots = {k: str(root / k) for k in ('main', 'git', 'log', 'temp', 'out')}
        for p in roots.values():
            Path(p).mkdir()
        main, self.repo = root / 'main', root / 'git'
        io.git(main, 'init', '-q')
        (main / 'docs/course-v2').mkdir(parents=True)
        (main / 'docs/course-v2/index.html').write_text('fixture')
        base = commit(main)
        io.git(main, 'clone', '--no-local', '-q', str(main), str(self.repo))
        self.product = root / 'temp' / 'product'
        self.product.mkdir()
        (self.product / 'index.html').write_bytes(b'<html>')
        (self.product / '.hidden').write_bytes(b'asset')
        self.auth = dict(contract='m2.v1', courseId='C', target='plain', builder='toolkit', render=None,
                         mode='single', resources={'B': 'src'}, roots=roots, lessons=['B'], main=base,
                         baseline=base, mappingDigest=io.digest('g1'), destinations=['one', 'two'])
        self.fixed = dict(contract='m2.v1', courseId='C', version='1', lessonId='B', target='plain',
                          resourceRoot='src', main=base, baseline=base, prerequisites='prev', gate='Gate A')
        self.context = dict(prerequisites='prev', gate='Gate A', states={'B': {'content': 'Draft'}})

        # Isolate 04 from 02's new course guard until the two implementations are integrated.
        def required_checks(role, lesson, target, *, selection=None):
            if (role not in E.ROLES or lesson != selection['lessonId'] or target != selection['target']
                    or selection['contract'] != 'm2.v1'):
                raise ValueError('invalid selection')
            return [role]

        guard = patch.object(P.domain, 'required_checks', required_checks)
        guard.start()
        self.addCleanup(guard.stop)

    def test_matrix_only_adds_checks(self):
        s = self.start()
        self.assertEqual(s.run['matrix']['teaching'], ['teaching', 'transfer'])
        matrix = {role: ['extra'] for role in E.ROLES}
        self.assertEqual(P.checks('B', 'plain', matrix, selection=self.fixed),
                         {role: [role, 'extra'] for role in E.ROLES})
        with self.assertRaises(ValueError):
            P.checks('other', 'plain', matrix, selection=self.fixed)

    def select(self, repo, lesson, auth, *, context, selection=None):
        self.assertEqual(lesson, 'B')
        self.assertEqual(repo, self.root / 'main')
        fixed = dict(self.fixed, runId=context['runId'], authorizationDigest=io.digest(auth), target=auth['target'],
                     gate=context['gate'], prerequisites=context['prerequisites'])
        q = {k: dict(ok=False) for k in ('content', 'build', 'handoff', 'publish')}
        q['content']['ok'] = bool(context['prerequisites'] and auth['lessons'] == [lesson])
        q['build']['ok'] = auth['target'] != 'content' and context['states'][lesson]['content'] == 'Content Ready'
        self.observed = state = context['states'][lesson]
        q['handoff']['ok'] = (state['content'] == 'Content Ready' and
                              (auth['target'] == 'content' or state.get('page') == 'Verified') and
                              all(state.get(k) for k in ('materials', 'professional', 'practice', 'transfer')))
        return dict(selection=fixed, qualifications=q)

    def start(self):
        self.id = P.M2Run.reserve(self.auth)
        self.context.update(runId=self.id, lock=None)
        current = self.select(self.root / 'main', 'B', self.auth, context=self.context)
        self.context.update(runId=self.id, lock=self.id)
        s = P.M2Run.start(self.auth, current, controller='ctl', basis=basis(),
                          matrix={'teaching': ['transfer']}, run_id=self.id)
        self.addCleanup(s.close)
        return s

    def audit(self, s, **changes):
        return s.audit(self.auth, dict(basis(), **changes), select=self.select, context=self.context)

    def recover(self):
        s = P.M2Run.recover(self.root / 'log', self.id, controller='ctl')
        self.addCleanup(s.close)
        return s

    def freeze(self, s):
        repo = self.repo
        src = repo / 'src'
        src.mkdir()
        (src / 'content.md').write_text('[附件](data.txt)')
        (src / 'data.txt').write_bytes(b'1\n')
        return self.seal(s)

    def seal(self, s):
        repo = self.repo
        files = io.inventory(repo / 'src')
        cid = io.digest(dict(schema='candidate.v1', files=files))
        evidence = dict(repository='fixture')
        def snapshot(parent):
            # S3 creates new objects, never changes the primary index or HEAD.
            env = dict(os.environ, GIT_INDEX_FILE=str(self.root / 'fixture-index'))
            def git(*args):
                return subprocess.check_output(['git', '-c', 'user.name=Fixture',
                    '-c', 'user.email=x@invalid', *args], cwd=repo, env=env).decode().strip()
            git('read-tree', parent)
            git('add', '.')
            return git('commit-tree', git('write-tree'), '-p', parent, '-m', 'fixture [skip ci]')
        archive = snapshot(self.auth['main'])
        manifest = dict(schema='m2.v1', selection=s.run['selection'], archiveCommit=archive,
                        files=files, candidateId=cid, evidenceDigest=io.digest(evidence))
        (repo / '.m2').mkdir()
        name = '.m2/manifest.json'
        (repo / name).write_bytes(io.encode(manifest))
        (repo / '.m2/domain.json').write_bytes(io.encode(evidence))
        record = snapshot(archive)
        shutil.rmtree(repo / '.m2')
        io.git(repo, 'update-ref', 'refs/m2/' + record, record)
        origin = dict(repository='fixture', lessonId='B', resourceRoot='src', baseCommit=self.auth['main'],
                      archiveCommit=archive, recordCommit=record, kind='new', candidateId=cid,
                      manifest=io.file_info(name, io.encode(manifest)))
        stamps = {}
        for key, path in self.auth['roots'].items():
            info = Path(path).stat()
            stamps[key] = [info.st_dev, info.st_ino, info.st_mode]
        frozen = dict(origin=origin, files=files, evidence=evidence, inputDigest=cid, roots=stamps,
                      manifestBlob=io.git(repo, 'rev-parse', record + ':' + name).decode().strip())
        s.freeze(frozen)
        return frozen

    def proof(self, s, name):
        path = s.root / name
        path.write_text(name)
        return E.ref(s.root, path)

    def ready(self):
        s = self.start()
        self.freeze(s)
        self.assertFalse(s.run['qualifications']['build']['ok'])
        for stage in ('S4', 'S5'):
            s.record(stage, self.proof(s, stage))
        self.context['states']['B'].update(content='Content Ready',
            approval=s.run['approvals']['S5']['receipt']['sha256'], candidateId=s.run['candidate']['inputDigest'])
        if self.auth['target'] != 'content':
            self.assertEqual(self.audit(s), 'S6')
            self.assertTrue(s.run['qualifications']['build']['ok'])
            self.assertNotEqual(s.adapter_id(), s.adapter_id())
            s.record('S6', self.proof(s, 'S6'), product=self.product, entry='index.html', tool=tool())
            s.record('S7', self.proof(s, 'S7'))
        return s

    def handoff_evidence(self, s):
        r = s.run
        state = dict(courseId='C', version='1', target=self.auth['target'],
                     candidateId=r['candidate']['origin']['candidateId'],
                     approval=r['approvals']['S5']['receipt']['sha256'])
        if r['page']:
            state['pageId'] = r['page']['pageId']
        for field in ('materials', 'professional', 'practice', 'transfer'):
            state[field] = io.digest(field)
        return state

    def test_content_handoff_requires_current_approval(self):
        self.auth.update(target='content', mode=None, builder=None)
        s = self.ready()
        evidence = self.handoff_evidence(s)
        for key, old in [('approval', io.digest('old approval')), ('candidateId', io.digest('old draft')),
                         ('courseId', 'another'), ('version', 'old'), ('target', 'plain')]:
            with self.subTest(key=key):
                self.context['states']['B'] = dict(evidence, **{key: old})
                self.assertEqual(self.audit(s), 'S8')
                self.assertEqual(s.run['status'], 'Running')
                self.assertTrue(s.run['qualifications']['content']['ok'])
                self.assertFalse(s.run['qualifications']['handoff']['ok'])
        self.context['states']['B'] = dict(evidence, content='Draft', delivery='Delivered',
                                           page='Verified', publication='Published', untrusted=True)
        self.assertEqual(self.audit(s), 'S8')
        self.assertTrue(s.run['qualifications']['handoff']['ok'])
        self.assertEqual(self.observed, dict(evidence, content='Content Ready'))
        self.assertEqual(self.context['states']['B']['content'], 'Draft')

    def test_page_handoff_requires_current_verified_page(self):
        s = self.ready()
        evidence = self.handoff_evidence(s)
        for stale in (None, io.digest('old page')):
            self.context['states']['B'] = dict(evidence, pageId=stale)
            self.assertEqual(self.audit(s), 'S8')
            self.assertFalse(s.run['qualifications']['handoff']['ok'])
        self.context['states']['B'] = evidence
        self.assertEqual(self.audit(s), 'S8')
        self.assertTrue(s.run['qualifications']['handoff']['ok'])
        self.assertEqual(self.observed, dict(evidence, content='Content Ready', page='Verified'))

    def test_identity_and_interrupted_delivery(self):
        s = self.ready()
        r = s.run
        page = r['page']
        self.assertEqual(E.m2_page(page['candidateId'], E.m2_build(self.auth, r['candidate'], tool()),
                                   'index.html', self.product), page)
        self.assertEqual(len(page['files']), 2)
        first = E.m2_delivery(r, basis()['destination'], self.product)
        other = E.m2_delivery(r, dict(root='out', path='two'), self.product)
        self.assertNotEqual(first['deliveryId'], other['deliveryId'])
        self.assertEqual(first['pageId'], other['pageId'])
        self.assertTrue(s.begin('send', first))
        s.close()
        s = self.recover()
        self.assertEqual(s.run['runId'], self.id)
        self.assertTrue(all(uuid.UUID(i).version == 4 for i in [self.id, *s.run['calls']]))
        self.assertEqual(self.audit(s, research='changed'), 'reconcile')
        out = self.root / 'out/one'
        out.mkdir()
        shutil.copy(self.product / 'index.html', out)
        with self.assertRaises(ValueError):
            s.reconcile()
        shutil.copy(self.product / '.hidden', out)
        shutil.rmtree(self.product)
        s.reconcile()
        self.assertEqual(self.audit(s), 'S8')
        before = s.path.stat()
        self.assertFalse(s.begin('send', first))
        self.assertEqual(before, s.path.stat())
        with self.assertRaises(ValueError):
            s.begin('send', other)
        self.assertEqual(s.run['deliveryStatus']['status'], 'Delivered')
        for status in ('Failed', 'Skipped', 'Blocked'):
            s.save('new result', status=status)
            self.assertEqual(s.run['deliveryStatus']['status'], 'Delivered')
            self.assertIsNone(s.run['publicationStatus'])
            self.assertIsNone(s.run['learning'])
        (out / '.hidden').unlink()
        self.assertEqual(self.audit(s), 'S8')
        self.assertIsNone(s.run['deliveryStatus'])

    def delivered_page(self):
        s = self.ready()
        out = self.root / 'out/one'
        receipt = E.m2_delivery(s.run, basis()['destination'], self.product)
        self.assertTrue(s.begin('z-original', receipt))
        shutil.copytree(self.product, out)
        s.reconcile()
        shutil.rmtree(self.product)
        s.close()
        return out, receipt

    def test_recover_out_without_temp(self):
        out, receipt = self.delivered_page()
        hidden = out / '.hidden'
        original = hidden.read_bytes()
        hidden.unlink()
        for _ in range(2):
            s = self.recover()
            self.assertEqual(self.audit(s), 'S8')
            self.assertEqual(s.run['status'], 'Blocked')
            self.assertIsNone(s.run['deliveryStatus'])
            self.assertEqual(s.run['verificationStatus'], 'Verified')
            s.close()
        hidden.write_bytes(original)
        s = self.recover()
        self.assertEqual(self.audit(s), 'S8')
        self.assertEqual(s.run['status'], 'Running')
        self.assertEqual(s.run['deliveryStatus']['key'], 'z-original')
        self.assertFalse(s.begin('z-original', receipt))
        self.assertFalse(self.product.exists())

    def test_move_delivered_page_without_temp(self):
        out, first = self.delivered_page()
        moved = dict(root='out', path='two')
        s = self.recover()
        self.assertEqual(self.audit(s, destination=moved), 'S8')
        self.assertIsNone(s.run['deliveryStatus'])
        s.close()
        s = self.recover()
        self.assertEqual(self.audit(s, destination=moved), 'S8')
        self.assertEqual(s.run['status'], 'Running')
        second = E.m2_delivery(s.run, moved, out)
        self.assertEqual(first['pageId'], second['pageId'])
        self.assertNotEqual(first['deliveryId'], second['deliveryId'])
        self.assertTrue(s.begin('a-new', second))
        target = self.root / 'out/two'
        shutil.copytree(out, target)
        s.reconcile()
        s.close()
        s = self.recover()
        self.assertEqual(self.audit(s, destination=moved), 'S8')
        self.assertFalse(s.begin('a-new', second))
        self.assertEqual(s.run['deliveryStatus']['key'], 'a-new')
        self.assertEqual(io.inventory(out), first['files'])
        self.assertFalse(self.product.exists())
        (target / '.hidden').unlink()
        for _ in range(2):
            self.assertEqual(self.audit(s, destination=moved), 'S8')
            self.assertEqual(s.run['status'], 'Blocked')

    def test_stage_ceiling_and_requalification(self):
        s = self.start()
        candidate = self.freeze(s)
        self.assertEqual(self.audit(s, browser='new'), 'S4')
        self.assertEqual(self.audit(s, research='r2'), 'S2')
        self.assertEqual(self.audit(s, research='r2', delivery='d2'), 'S2')
        s.close()
        s = self.recover()
        with self.assertRaises(ValueError):
            s.freeze(candidate)
        self.context['prerequisites'] = None
        self.assertEqual(self.audit(s), 'S1')
        with self.assertRaises(ValueError):
            s.freeze(candidate)
        self.context['prerequisites'] = 'prev'
        self.assertEqual(self.audit(s), 'S1')
        s.freeze(candidate)
        self.assertEqual(s.run['stage'], 'S4')

    def test_new_recipe_and_destination_survive_restart(self):
        s = self.ready()
        self.assertEqual(self.audit(s, recipe='tool2'), 'S6')
        s.close()
        s = self.recover()
        self.assertEqual(self.audit(s, recipe='tool2'), 'S6')
        old_calls = s.run['calls'][:]
        proof = self.proof(s, 'attempt')
        with self.assertRaises(ValueError):
            s.record('S6', proof, product=self.product, entry='index.html', tool=tool())
        call = s.adapter_id()
        self.assertEqual(s.run['calls'], old_calls + [call])
        with self.assertRaises(ValueError):
            s.record('S6', E.ref(s.root, s.root / 'S6'), product=self.product, entry='index.html', tool=tool())
        changed = tool()
        changed['runtime']['python'] = 'new'
        s.record('S6', self.proof(s, 'build2'), product=self.product, entry='index.html', tool=changed)
        self.assertEqual(s.run['approvals']['S6']['adapterId'], call)
        self.assertIsNone(s.run['activeCall'])
        s.record('S7', self.proof(s, 'verify2'))
        self.assertEqual(self.audit(s, recipe='tool2'), 'S8')
        new = dict(root='out', path='two')
        self.assertEqual(self.audit(s, recipe='tool2', destination=new), 'S8')
        receipt = E.m2_delivery(s.run, new, self.product)
        self.assertTrue(s.begin('new', receipt))
        shutil.copytree(self.product, self.root / 'out/two')
        s.reconcile()
        s.close()
        s = self.recover()
        self.assertEqual(self.audit(s, recipe='tool2', destination=new), 'S8')
        self.assertFalse(s.begin('new', receipt))
        self.assertEqual(s.run['deliveryStatus']['status'], 'Delivered')

    def test_refreeze_requires_prior_archive(self):
        s = self.start()
        previous = self.freeze(s)
        (self.repo / 'src/data.txt').write_text('changed')
        self.assertEqual(self.audit(s), 'S3')
        self.assertEqual(s.run['status'], 'Blocked')
        s.close()
        s = self.recover()
        record = previous['origin']['recordCommit']
        ref = 'refs/m2/' + record
        io.git(self.repo, 'update-ref', '-d', ref, record)
        self.assertEqual(self.audit(s), 'S3')
        self.assertEqual(s.run['status'], 'Blocked')
        with self.assertRaises(ValueError):
            s.freeze(previous)
        io.git(self.repo, 'update-ref', ref, record)
        self.assertEqual(self.audit(s), 'S3')
        self.assertEqual(s.run['status'], 'Running')
        with self.assertRaises(ValueError):
            s.freeze(previous)
        current = self.seal(s)
        self.assertNotEqual(current['inputDigest'], previous['inputDigest'])
        self.assertEqual(self.audit(s), 'S4')
        self.assertEqual(s.run['contentStatus'], 'Draft')
        self.assertFalse(s.run['approvals'])
        self.assertEqual(io.git(self.repo, 'rev-parse', ref).decode().strip(), record)

    def test_missing_product_on_recovery(self):
        s = self.ready()
        s.close()
        (self.product / '.hidden').unlink()
        s = self.recover()
        self.assertEqual(self.audit(s), 'S6')
        self.assertEqual(s.run['status'], 'Blocked')
        self.assertEqual(s.run['contentStatus'], 'Content Ready')
        self.assertIsNone(s.run['buildStatus'])
        self.assertIsNone(s.run['verificationStatus'])
        self.assertIsNone(s.run['page'])

    def test_destination_scope_precedes_page_checks(self):
        s = self.ready()
        (self.product / '.hidden').unlink()
        self.assertEqual(self.audit(s, destination=dict(root='out', path='three')), 'S1')
        self.assertEqual(s.run['status'], 'Blocked')

    def test_content_destination_scope(self):
        self.auth.update(target='content', mode=None, builder=None)
        s = self.ready()
        s.close()
        s = self.recover()
        self.assertEqual(self.audit(s, destination=dict(root='out', path='two')), 'S8')
        self.assertEqual(s.run['status'], 'Running')
        self.assertEqual(s.run['contentStatus'], 'Content Ready')
        self.assertEqual(self.audit(s, destination=dict(root='out', path='three')), 'S1')
        self.assertEqual(s.run['status'], 'Blocked')

    def test_delivery_preconditions(self):
        s = self.ready()
        receipt = E.m2_delivery(s.run, basis()['destination'], self.product)
        for bad in (dict(receipt, destination=dict(root='out', path='other')),
                    dict(receipt, deliveryId='0'*64), dict(receipt, files=receipt['files'][1:])):
            with self.assertRaises(ValueError):
                s.begin('send', bad)
        data = self.repo / 'src/data.txt'
        saved = data.read_bytes()
        data.write_text('changed')
        with self.assertRaises(ValueError):
            s.begin('send', receipt)
        data.write_bytes(saved)
        occupied = self.root / 'out/one'
        occupied.mkdir()
        with self.assertRaises(ValueError):
            s.begin('send', receipt)
        occupied.rmdir()
        (self.product / '.hidden').unlink()
        with self.assertRaises(ValueError):
            s.begin('send', receipt)
        self.assertIsNone(s.run['pending'])

    def test_task_matrix_and_receipts(self):
        s = self.start()
        proof = self.proof(s, 'task')
        with self.assertRaises(ValueError):
            s.task('preflight', 'select', 'seat', ['map'], [], proof)
        s.task('preflight', 'select', 'seat', ['preflight', 'map'], [], proof)
        self.freeze(s)
        (s.root / 'task').write_text('tampered')
        self.assertEqual(self.audit(s), 'S1')
        self.assertEqual(s.run['status'], 'Blocked')

    def test_chain_rewind_and_branch(self):
        s = self.start()
        raw = s.path.read_bytes()
        s.begin('dispatch', {'task': 'one'})
        latest = s.path.read_bytes()
        s.close()
        s.path.write_bytes(raw)
        with self.assertRaises(ValueError):
            self.recover()
        s.path.write_bytes(latest)
        branch = E.encode(dict(E.parse(latest), reason='other action'))
        orphan = s.root / 'history' / (E.digest(branch) + '.json')
        orphan.write_bytes(branch)
        with self.assertRaises(ValueError):
            self.recover()
        orphan.unlink()
        s = self.recover()
        self.assertEqual(self.audit(s), 'reconcile')
        s.reconcile(observe=lambda key: {'task': 'one'} if key == 'dispatch' else None)
        self.assertEqual(self.audit(s), 'S1')

    def test_dirty_baseline_and_protected_copy(self):
        dirty = self.root / 'main/.foreign'
        dirty.write_bytes(b'dirty')
        with self.assertRaises(ValueError):
            self.start()
        dirty.unlink()
        s = self.start()
        (self.repo / '.unexpected').mkdir()
        self.assertEqual(self.audit(s), 'S1')
        (self.repo / '.unexpected').rmdir()
        io.git(self.repo, 'update-ref', 'refs/heads/other', self.auth['main'])
        self.assertEqual(self.audit(s), 'S1')
        self.assertEqual(s.run['status'], 'Blocked')

    def test_wrong_reserved_id(self):
        self.context['runId'] = str(uuid.uuid4())
        current = self.select(self.root / 'main', 'B', self.auth, context=self.context)
        with self.assertRaises(ValueError):
            P.M2Run.start(self.auth, current, controller='ctl', basis=basis(),
                          run_id=P.M2Run.reserve(self.auth))

    def test_content(self):
        self.auth.update(target='content', mode=None, builder=None)
        s = self.ready()
        self.assertEqual(s.run['stage'], 'S8')
        receipt = E.m2_delivery(s.run, basis()['destination'], self.repo / 'src')
        self.assertIsNone(receipt['pageId'])
        self.assertFalse(s.run['calls'])
        self.assertEqual(self.audit(s, recipe='unused', browser='unused'), 'S8')
        self.assertEqual(s.run['contentStatus'], 'Content Ready')
        with self.assertRaises(ValueError):
            s.adapter_id()

    def test_first_invalid_and_retirement(self):
        s = self.ready()
        for field, expected in [('destination','S8'), ('browser','S7'), ('recipe','S6'),
                                ('approval','S5'), ('contentReview','S4')]:
            value = dict(root='out', path='two') if field == 'destination' else 'changed'
            self.assertEqual(self.audit(s, **{field: value}), expected)
            self.assertTrue(all(k < expected for k in s.run['approvals']))
        (self.repo / 'src/data.txt').write_bytes(b'x')
        self.assertEqual(self.audit(s), 'S3')
        self.assertEqual(self.audit(s, research='new'), 'S2')
        self.assertEqual(self.audit(s, engineering='new'), 'S2')
        self.auth['lessons'] = ['C']
        self.assertEqual(self.audit(s, research='new'), 'S1')

    def test_lock_roots_and_task_identities(self):
        s = self.start()
        with self.assertRaises(BlockingIOError):
            self.recover()
        receipt = self.proof(s, 'task')
        s.task('preflight', 'select', 'seat', ['preflight', 'map'], [], receipt)
        with self.assertRaises(ValueError):
            s.task('research', 'study', 'seat', ['research', 'source'], [], receipt)
        for field in ('gate', 'prerequisites', 'lock'):
            saved = self.context[field]
            self.context[field] = 'other'
            self.assertEqual(self.audit(s), 'S1')
            self.context[field] = saved
        for path in ('main', 'git', 'log', 'temp', 'out'):
            p = self.root / path
            p.rename(self.root / 'old')
            p.mkdir()
            with self.assertRaises((ValueError, OSError, subprocess.CalledProcessError)):
                s.save('unsafe')
            p.rmdir()
            (self.root / 'old').rename(p)
        (self.root / 'main/empty').mkdir()
        self.assertEqual(self.audit(s), 'S1')

    def test_freeze_requires_all_root_stamps(self):
        s = self.start()
        frozen = self.freeze(s)
        stamps = frozen['roots']
        before = s.head
        missing = dict(frozen)
        del missing['roots']
        with self.assertRaisesRegex(ValueError, 'S1: freeze roots'):
            s.freeze(missing)
        partial = dict(stamps)
        del partial['out']
        for wrong in (partial, dict(stamps, git=stamps['git'][:2]),
                      dict(stamps, temp=[*stamps['temp'][:2], stamps['temp'][2] ^ 1])):
            with self.assertRaisesRegex(ValueError, 'S1: freeze roots'):
                s.freeze(dict(frozen, roots=wrong))
        self.assertEqual(s.head, before)

    def test_authorization_and_record(self):
        auth = deepcopy(self.auth)
        del auth['builder']
        self.assertEqual(P.m2_auth(auth)['builder'], 'toolkit')
        self.assertEqual(P.m2_auth(dict(auth, builder='legacy'))['builder'], 'legacy')
        for change in [dict(builder='unknown'), dict(target='content'), dict(render='render.json')]:
            with self.assertRaises(ValueError):
                P.m2_auth(dict(self.auth, **change))
        s = self.start()
        frozen = self.freeze(s)
        for bad in [dict(inputDigest='0'*64), dict(manifestBlob='a'*40), dict(evidence={})]:
            with self.assertRaises((ValueError, KeyError)):
                s.freeze(dict(frozen, **bad))
        s.close()
        s.path.write_bytes(E.encode(dict(s.run, status='Completed')))
        with self.assertRaises(ValueError):
            self.recover()


class Original(unittest.TestCase):
    def test_legacy(self):
        run = P.load(E.REPO / 'docs/acceptance/L01/v030/run.json')
        old = E.legacy_snapshot(E.REPO, run)
        self.assertEqual(old['status'], 'Completed')
        self.assertTrue(all(old[key] is None for key in ('deliveryStatus','publicationStatus','gateB','learning')))
        with self.assertRaises(subprocess.CalledProcessError):
            E.legacy_snapshot(E.REPO, dict(run, mainCommit='f'*40))

    def test_archived_iterations(self):
        originals = E.REPO / 'docs/course-archive/L01'
        for name in ('lds-0.1.0', 'lds-0.2.0/v020', 'iterations/header'):
            with self.subTest(name=name):
                run = P.load(originals / name / 'run.json')
                snapshot = E.legacy_snapshot(E.REPO, run)
                self.assertEqual(snapshot['pageId'], run['pageId'])
                self.assertEqual(snapshot['candidateId'], run['candidateId'])
                self.assertIsNone(snapshot['deliveryStatus'])
                self.assertIsNone(snapshot['publicationStatus'])
                with self.assertRaises(ValueError):
                    E.legacy_snapshot(E.REPO, dict(run, mainCommit=run['authorization']['baseline']))

    def test_legacy_anchor_and_no_progress(self):
        run = P.load(E.REPO / 'docs/acceptance/L01/v030/run.json')
        for change in ('main', 'inputs', 'candidate'):
            altered = deepcopy(run)
            if change == 'main':
                altered['mainCommit'] = run['authorization']['baseline']
            else:
                page = altered['pages'][-1]
                if change == 'inputs':
                    page['inputs'].pop()
                else:
                    page['candidateId'] = '0'*64
                del page['pageId']
                page['pageId'] = altered['pageId'] = E.fingerprint(page)
            with self.assertRaises(ValueError):
                E.legacy_snapshot(E.REPO, altered)
        for outcome in ('failed', 'cancelled'):
            interrupted = deepcopy(run)
            interrupted.update(status='Blocked', checkpoint=dict(run['checkpoint'], next='review'))
            interrupted['tasks'][-1].update(execution=outcome, result='fail' if outcome == 'failed' else 'not_run')
            snapshot = E.legacy_snapshot(E.REPO, interrupted)
            self.assertTrue(all(snapshot[k] is None for k in
                                ('deliveryStatus', 'publicationStatus', 'gateB', 'learning')))

    def test_legacy_alias_original_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            io.git(repo, 'init', '-q')
            name = 'docs/course-v2/pipeline.md'
            (repo / name).parent.mkdir(parents=True)
            (repo / name).write_text('fixture')
            alias = repo / 'docs/course-archive/main-2026-12-14/course-v2/pipeline.md'
            alias.parent.mkdir(parents=True)
            alias.symlink_to('../../../course-v2/pipeline.md')
            original = commit(repo)
            alias.unlink()
            alias.symlink_to('../../../course-v2/other.md')
            changed = commit(repo)
            with self.assertRaises(ValueError):
                E.legacy_alias(repo, changed, [name])
            E.legacy_alias(repo, original, [name])
