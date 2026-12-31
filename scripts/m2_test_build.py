"""S6 unit regressions. C03 real synthetic Git, no course or CLI execution."""
import copy
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid

import course as P
import course_domain as D
import course_engine as E
import m2_test_freeze
import m2_test_integration
import toolkit_evidence_domain as history
import toolkit_evidence_inputs as io


class Native(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.args = m2_test_freeze.fixture(self.root)
        self.frozen = D.candidate_files(**self.args)
        self.repo = self.args['repo']
        self.native = dict(selection=self.args['selection'], candidate=self.frozen)
        self.source = self.root / 'temp/source'
        self.source.mkdir()
        (self.root / 'temp/control').mkdir()

    def test_extract_and_recheck(self):
        actual = io.freeze(self.repo, self.source.parent, native=self.native)
        self.assertEqual(actual, history.native_archive(self.repo, None, self.native))
        self.assertEqual(actual[0]['kind'], 'new')
        self.assertEqual([f['path'] for f in io.inventory(self.source)], ['content.md', 'data.txt'])
        self.assertEqual(actual[0]['candidateId'], self.frozen['inputDigest'])
        self.assertEqual(io.digest(dict(schema='candidate.v1', files=actual[1])), self.frozen['inputDigest'])
        self.assertNotIn('.m2', [f['path'] for f in actual[1]])
        io.git(self.repo, 'update-ref', '-d', 'refs/m2/' + actual[0]['recordCommit'])
        self.assertRaises(subprocess.CalledProcessError, history.native_archive, self.repo, None, self.native)

    def test_reject_wrong_origin_on_both_paths(self):
        for field, bad in (('kind', 'historical'), ('archiveCommit', history.ARCHIVE),
                           ('candidateId', history.CANDIDATE), ('recordCommit', history.RECORD),
                           ('baseCommit', '123'), ('archiveCommit', '123'), ('recordCommit', '123'),
                           ('resourceRoot', '../outside'), ('manifest', dict(path='src/missing'))):
            with self.subTest(field=field):
                native = copy.deepcopy(self.native)
                native['candidate']['origin'][field] = bad
                for source in (None, self.source):
                    with self.assertRaises((ValueError, KeyError)):
                        history.native_archive(self.repo, source, native)
                self.assertEqual(io.inventory(self.source), [])

    def test_evidence_mismatch(self):
        for field, value in (('manifestBlob', '0' * 40), ('inputDigest', '0' * 64), ('files', [])):
            native = copy.deepcopy(self.native)
            native['candidate'][field] = value
            self.assertRaises(ValueError, history.native_archive, self.repo, None, native)


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.h = m2_test_integration.Handoffs()
        self.addCleanup(self.h.doCleanups)
        self.session = self.enterContext(self.h.prepare())
        self.session.freeze(self.h.candidate())

    def test_draft_not_buildable(self):
        self.assertRaisesRegex(ValueError, 'Content Ready', P.dispatch_build,
                               self.session, 'execute', 'builder')
        self.assertEqual(self.session.run['calls'], [])
        self.assertRaises(ValueError, E.build, self.session.root, self.session.run,
                          dict(duty='verify'), execute=True)
        self.assertRaises(ValueError, E.build, self.session.root, self.session.run, dict(duty='execute'))

    def test_authority_and_modes(self):
        run = copy.deepcopy(self.session.run)
        auth = run['authorization']
        lesson = run['selection']['lessonId']

        def inputs():
            return D.build_inputs(E.REPO, lesson, s6=run)

        self.assertEqual(inputs()['candidate'], run['candidate'])
        for change in (dict(builder='legacy'), dict(builder='other'), dict(render='render.json'),
                       dict(target='content'), dict(mode='unknown'), dict(build=False)):
            original = dict(auth)
            auth.update(change)
            run['selection']['authorizationDigest'] = io.digest(auth)
            self.assertRaises(ValueError, inputs)
            auth.update(original)
        run['selection']['authorizationDigest'] = io.digest(auth)
        del auth['builder']
        self.assertRaises(ValueError, inputs)
        self.assertEqual(P.m2_auth(auth)['builder'], 'legacy')
        auth['builder'] = 'toolkit'
        out = Path(auth['roots']['temp']) / 'runs'
        self.assertRaises(ValueError, D.build_commands, E.REPO, lesson, out, s6=run)
        run['calls'] = [str(uuid.uuid4()), str(uuid.uuid4())]
        run['activeCall'] = run['calls'][-1]
        plan = D.build_commands(E.REPO, lesson, out, s6=run)
        self.assertEqual([c['peer'] for c in plan], [None, run['calls'][0]])
        self.assertTrue(all(c['mode'] == 'single' and not c['enhanced'] for c in plan))
        self.assertRaises(ValueError, D.build_commands, E.REPO, lesson, out.parent, s6=run)
        auth['mode'] = 'directory'
        self.assertRaises(ValueError, inputs)

    def test_approval_replay_stops_before_execution(self):
        s = self.session
        for stage in ('S4', 'S5'):
            path = s.root / stage
            io.write(path, io.encode(dict(stage=stage, status='Content Ready', candidateId='0' * 64,
                                          inputDigest='0' * 64, runId=s.run['runId'])))
            s.record(stage, E.ref(s.root, path))
        self.assertEqual(self.h.audit(s), 'S6')
        self.assertRaisesRegex(ValueError, 'wrong approval', P.dispatch_build, s, 'execute', 'builder')
        self.assertEqual(s.run['calls'], [])


class S6Controls(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.uid = str(uuid.uuid4())

    def test_archive_failure_and_control_but_not_pages(self):
        temp = self.root / 'temp'
        r = temp / 'runs' / self.uid
        for path in (r/'control/call.json', r/'evidence/commands/002.stderr', r/'product/lesson.html',
                     temp/'failures'/self.uid/'failure.json', r/'handoff.json'):
            E.persist(path, b'marker')
        sealed = E.s6_archive(self.root, temp, self.uid, save=True)
        vault = self.root / 'build/evidence' / self.uid
        self.assertFalse((vault / 'product').exists())
        self.assertEqual((vault / 'failure/failure.json').read_bytes(), b'marker')
        self.assertEqual(E.s6_archive(self.root, temp, self.uid, save=False), sealed)
        (vault / 'evidence/commands/002.stderr').write_bytes(b'')
        self.assertRaises(ValueError, E.s6_archive, self.root, temp, self.uid, save=False)

    def test_current_protection_recheck(self):
        p = self.root / 'adapter'
        p.mkdir()
        io.git(p, 'init', '-q')
        io.git(p, '-c', 'user.name=test', '-c', 'user.email=t@example.invalid',
               'commit', '-qm', 'synthetic', '--allow-empty')
        E.persist(self.root/'control/after.external.json', b'{}')
        E.persist(self.root/'control/call.json', io.encode(dict(after=dict(local=io.local(p, history.WATCH)[0]))))
        self.assertRaisesRegex(ValueError, 'between builds', E.s6_protection, p, self.root, ({}, {}))
        (p / 'other').write_text('unapproved')
        self.assertRaisesRegex(ValueError, 'after build', E.s6_protection, p, self.root, live=True)

    def test_seat_specific_evidence(self):
        task = dict(taskId=self.uid, checks=['C06'], writes=['result.json', 'observed.json'])
        observed = dict(task=task, product='p')
        E.persist(self.root / 'observed.json', io.encode(observed))
        for checks in ({}, {'C06': dict(verdict='PASS', evidence='')}, {'C06': 'PASS'}):
            self.assertRaises(ValueError, E.s6_report, self.root, task, observed, checks)
        checks = {'C06': dict(verdict='FAIL', evidence='truncated stdout')}
        self.assertEqual(E.s6_report(self.root, task, observed, checks)['checks'], checks)
        self.assertRaises(ValueError, E.s6_report, self.root, task, dict(observed, product='q'), checks)

    def test_active_executor_must_be_stopped_and_reconciled(self):
        h = m2_test_integration.Handoffs()
        self.addCleanup(h.doCleanups)
        session = self.enterContext(h.prepare())
        session.freeze(h.candidate())
        h.review(session)
        h.audit(session)
        p = session.root / 'test.json'
        io.write(p, b'{}')
        session.task('build', 'execute', 'runner', session.run['matrix']['build'], ['result.json'],
                     E.ref(session.root, p))
        task = session.run['tasks'][-1]
        for duty in ('verify', 'execute'):
            self.assertRaisesRegex(ValueError, 'previous seat', P.dispatch_build, session, duty, 'next')
        self.assertRaises(ValueError, P.stop_build, session, task, stopped=True, observed={}, reason='unknown')
        seen = E.s6_effects(session.root, session.run, task)
        self.assertRaises(ValueError, P.stop_build, session, task, stopped=False, observed=seen, reason='pending')
        P.stop_build(session, task, stopped=True, observed=seen, reason='interrupted before write')
        self.assertIn('stop.' + task['taskId'], session.run['receipts'])
        self.assertRaises(ValueError, E.s6_result, session.root, session.run, task, invoke=True)

    def _content_ready(self):
        h = m2_test_integration.Handoffs()
        self.addCleanup(h.doCleanups)
        session = self.enterContext(h.prepare())
        session.freeze(h.candidate())
        h.review(session)
        self.assertEqual(h.audit(session), 'S6')
        return h, session

    def _reserved_fixture(self, session, duty, calls, writes):
        packet = session.root / 'build' / calls[-1] / duty / 'packet.json'
        E.persist(packet, io.encode(dict(calls=calls, duty=duty)))
        session.task('build', duty, duty + calls[-1], session.run['matrix']['build'],
                     writes, E.ref(session.root, packet))
        return session.run['tasks'][-1]

    def test_bad_product_after_execute_requires_quarantine(self):
        h, s = self._content_ready()
        calls = [s.adapter_id(), s.adapter_id()]
        before = copy.deepcopy(s.run['approvals'])
        recipe = s.run['basis']['recipe']
        output = 'build/' + calls[-1] + '/execute/result.json'
        execute = self._reserved_fixture(s, 'execute', calls, [output, 'temp/runs/' + calls[-1]])
        # Stand-in at the execute/verify boundary only. No invocation or real agent claimed.
        E.persist(s.root / output, b'synthetic result')
        s.run['receipts'][execute['taskId']] = dict(agentId=execute['agentId'],
                                                    result=E.ref(s.root, s.root / output))
        s._save('synthetic executor fixture')
        check = self._reserved_fixture(s, 'verify', calls, ['build/' + calls[-1] + '/verify/result.json'])
        self.assertRaisesRegex(ValueError, 'outstanding work', P.build_attempt, s)
        P.stop_build(s, check, stopped=True, observed=E.s6_effects(s.root, s.run, check),
                     reason='verify interrupted')
        self.assertEqual(P._build_executor(s), execute)
        self.assertRaisesRegex(ValueError, 'quarantine', P.dispatch_build, s, 'execute', 'new')
        product = h.root / 'temp/runs' / calls[-1] / 'product/lesson.html'
        E.persist(product, b'truncated')
        first = P.build_attempt(s)
        product.write_bytes(b'')
        self.assertRaisesRegex(ValueError, 'unresolved', P.quarantine_build, s, stopped=True,
                               observed=first, reason='changed product')
        seen = P.build_attempt(s)
        self.assertRaises(ValueError, P.quarantine_build, s, stopped=False, observed=seen, reason='running')
        P.quarantine_build(s, stopped=True, observed=seen, reason='damaged product')
        self.assertIsNone(s.run['activeCall'])
        self.assertEqual(s.run['calls'], calls)
        self.assertEqual((s.run['stage'], s.run['approvals'], s.run['basis']['recipe']), ('S6', before, recipe))
        self.assertEqual(product.read_bytes(), b'')
        self.assertNotIn(s.adapter_id(), calls)

    def test_interrupted_reservation_after_prior_task(self):
        h, s = self._content_ready()
        previous = [s.adapter_id(), s.adapter_id()]
        task = self._reserved_fixture(s, 'execute', previous, ['build/' + previous[-1] + '/execute/result.json'])
        P.stop_build(s, task, stopped=True, observed=E.s6_effects(s.root, s.run, task),
                     reason='never started')
        P.quarantine_build(s, stopped=True, observed=P.build_attempt(s), reason='cancelled')
        orphan = s.adapter_id()
        s.close()
        with h.recover() as resumed:
            self.assertEqual(h.audit(resumed), 'S6')
            seen = P.build_attempt(resumed)
            self.assertEqual(seen['calls'], [orphan])
            self.assertEqual(seen['tasks'], [])
            P.quarantine_build(resumed, stopped=True, observed=seen, reason='reserved before interruption')
            self.assertIn('quarantine.' + orphan, resumed.run['receipts'])
            self.assertNotIn(resumed.adapter_id(), previous + [orphan])
