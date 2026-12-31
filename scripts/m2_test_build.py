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
