"""MAR fixture and optional full-history readback, with no adapter invocation."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_toolkit_evidence_external import DELETED, EXPECTED, RETIRED
import toolkit_evidence_domain as domain
import toolkit_evidence_inputs as io

REPO = Path(__file__).resolve().parents[1]


class MarTest(unittest.TestCase):
    def test_damaged_record(self):
        with patch.object(io, 'git', return_value=b'{"repository":"different"}'):
            with self.assertRaisesRegex(ValueError, 'repository'):
                domain.archive(REPO, None)

    def test_cloud_protections(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        cloud = root / 'cloud'
        cloud.mkdir()
        target, progress = cloud / 'lesson', root / 'progress'
        io.write(root / 'automation', io.encode(DELETED))
        progress.write_bytes(io.encode(dict(completedLessons=0)))
        env = dict(TOOLKIT_CLOUD_PREVIEW_ROOT=str(cloud), TOOLKIT_PREVIEW=str(target),
                   TOOLKIT_AUTOMATION=str(root / 'automation'), TOOLKIT_PROGRESS=str(progress),
                   TOOLKIT_DELETION_SHA256=io.digest(DELETED))
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.enterContext(patch.object(domain, 'fixed', side_effect=lambda repo: {}))
        refs = {key: dict(source='refs/remotes/origin/' + key, kind='state', value=dict(commit=sha))
                for key, sha in dict(domain.REFS, main=domain.BASE).items()}
        self.enterContext(patch.object(domain, 'refs', return_value=refs))
        first = domain.protect(REPO, 'after')
        with self.assertRaisesRegex(ValueError, 'deleted automation'):
            domain.validate(REPO, first)  # synthetic ID cannot stand for MAR
        self.enterContext(patch.object(domain, 'AUTOMATION_ID_SHA256', EXPECTED))
        with patch.dict(os.environ, {}, clear=True):
            domain.validate(REPO, io.decode(io.encode(first)))
        self.assertEqual(io._external(first)['progress'], io.digest({'completedLessons': 0}))
        self.assertEqual(io._external(first)['preview'], io.digest(None))
        for invalid in ({}, None, [], {'completedLessons': 0, 'other': 1},
                        *({'completedLessons': n} for n in (False, True, -1, '0', None))):
            with self.subTest(progress=invalid), self.assertRaises(ValueError):
                domain.validate(REPO, dict(first, progress=dict(first['progress'], value=invalid)))
        target.write_bytes(b'new')
        progress.write_bytes(io.encode(dict(completedLessons=1, unit='L01')))
        after = domain.protect(REPO, 'after')
        domain.validate(REPO, after)
        self.assertEqual(io.changes(io._external(first), io._external(after)), ['/preview', '/progress'])
        del os.environ['TOOLKIT_DELETION_SHA256']
        with self.assertRaisesRegex(ValueError, 'deletion approval'):
            domain.validate(REPO, domain.protect(REPO, 'after'))
        progress.unlink()
        with self.assertRaises(FileNotFoundError):
            domain.protect(REPO, 'after')
        os.environ['TOOLKIT_PREVIEW'] = str(root / 'unapproved')
        with patch.object(io, 'preview') as read:
            with self.assertRaisesRegex(ValueError, 'Cloud preview parent'):
                domain.protect(REPO, 'after')
            read.assert_not_called()

    @unittest.skipUnless(os.getenv('TOOLKIT_VERIFY_HISTORY') == '1', 'requires pinned Git objects')
    def test_retired_protections(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        cloud, automation, progress = root / 'cloud', root / 'automation', root / 'progress'
        cloud.mkdir()
        io.write(progress, io.encode(dict(completedLessons=0)))
        env = dict(TOOLKIT_CLOUD_PREVIEW_ROOT=str(cloud), TOOLKIT_PREVIEW=str(cloud / 'lesson'),
                   TOOLKIT_AUTOMATION=str(automation), TOOLKIT_PROGRESS=str(progress))
        for case in ('stable', 'drift'):
            run = root / case
            (run / 'control').mkdir(parents=True)
            io.write(automation, io.encode(RETIRED))
            with self.subTest(case=case), patch.dict(os.environ, env, clear=True):
                with patch.object(domain, 'AUTOMATION_ID_SHA256', EXPECTED):
                    before = io.snapshot(REPO, run, 'before')
                    self.assertEqual(before['external']['automation'], io.digest(RETIRED))
                    self.assertEqual(before['external']['progress'], io.digest({'completedLessons': 0}))
                    self.assertEqual(before['external']['preview'], io.digest(None))
                    if case == 'drift':
                        automation.unlink()
                        io.write(automation, io.encode(dict(RETIRED, scope='all')))
                    after = io.snapshot(REPO, run, 'after')
                automation.unlink()
                with self.assertRaises(FileNotFoundError):
                    domain.protect(REPO, 'after')
                with patch.dict(os.environ, {}, clear=True):
                    with self.assertRaisesRegex(ValueError, 'retired automation'):
                        io.verify_inputs(REPO, run, None, before, after)  # synthetic ID is not MAR
                    with patch.object(domain, 'AUTOMATION_ID_SHA256', EXPECTED):
                        if case == 'stable':
                            self.assertEqual(io.changes(before, after), [])
                            io.verify_inputs(REPO, run, None, before, after)
                        else:
                            self.assertEqual(io.changes(before, after), ['/external/automation'])
                            with self.assertRaisesRegex(ValueError, 'retired automation'):
                                io.verify_inputs(REPO, run, None, before, after)

    @unittest.skipUnless(os.getenv('TOOLKIT_VERIFY_HISTORY') == '1', 'requires pinned Git objects')
    def test_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            r = root / 'run'
            r.mkdir()
            for part in ('source', 'control'):
                (r / part).mkdir()
            for name, obj in [('automation', dict(id='fixture', enabled=False)),
                              ('progress', dict(step=1))]:
                io.write(root / name, io.encode(obj))
            env = dict(TOOLKIT_AUTOMATION=str(root / 'automation'), TOOLKIT_PROGRESS=str(root / 'progress'),
                       TOOLKIT_PREVIEW=str(root / 'preview'))
            with patch.dict(os.environ, env, clear=True):
                before = io.snapshot(REPO, r, 'before')
                origin, files, mermaid = io.freeze(REPO, r)
                self.assertEqual(len(files), 11)
                self.assertEqual(origin['candidateId'], domain.CANDIDATE)
                self.assertEqual(origin['manifest']['sha256'], domain.SUM)
                self.assertTrue(mermaid)
                request = dict(action='check', files=files, mermaid=mermaid,
                               origin=origin, before=before['local'])
                after = io.snapshot(REPO, r, 'after')
                self.assertEqual(io.changes(before, after), [])
                io.verify_inputs(REPO, r, request, before, after)
                print('MAR L02 11/11', io.digest(dict(schema='candidate.v1', files=files)),
                      'external fixture only')
                for path in (r / 'source', *(r / 'source').rglob('*')):
                    if path.is_dir():
                        path.chmod(0o700)


if __name__ == '__main__':
    unittest.main()
