"""Synthetic C06 inputs only. No scheduler, personal paths or Toolkit invocation."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import toolkit_evidence_external as external
import toolkit_evidence_inputs as io

TASK = '0123456789abcdef' * 2
EXPECTED = io.sha(TASK.encode('ascii'))
RETIRED = dict(id=TASK, status='retired', scope='legacy-personal',
               decision='owner-approved-m1-04-c', deletionEvidence='unverified')
DELETED = dict(id=TASK, status='deleted', receipt=dict(
    source='scheduler', event='deleted', taskId=TASK, deletedAt='2024-02-29T12:34:56Z',
    recordSha256=io.sha(b'synthetic scheduler receipt')))
PIN = 'TOOLKIT_DELETION_SHA256'
CLOUD = 'TOOLKIT_CLOUD_PREVIEW_ROOT'


class ExternalTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.state = self.root / 'automation'
        self.enterContext(patch.dict(os.environ, {}, clear=True))

    def capture(self, value, pin=None):
        self.state.write_bytes(io.encode(value))
        with patch.dict(os.environ, {} if pin is None else {PIN: pin}):
            return external.capture_schedule(self.state)

    def test_capture_and_offline_readback(self):
        with self.assertRaises(FileNotFoundError):
            external.capture_schedule(self.state)
        paused = self.capture(dict(id='old', enabled=False))
        self.assertEqual(paused, io.state(self.state))
        external.validate_schedule(paused, EXPECTED)
        witness = self.capture(DELETED, io.digest(DELETED))
        self.state.unlink()
        self.assertNotIn(PIN, os.environ)
        external.validate_schedule(io.decode(io.encode(witness)), EXPECTED)
        self.assertEqual(io._external({'automation': witness}), {'automation': io.digest(DELETED)})
        self.assertNotEqual(io.digest(DELETED), io.digest(None))
        with self.assertRaises(ValueError):
            external.validate_schedule(witness, io.sha(b'other historical task'))

    def test_retired_identity_and_readback(self):
        witness = self.capture(RETIRED)
        self.assertEqual(witness, io.state(self.state))
        self.state.unlink()
        external.validate_schedule(io.decode(io.encode(witness)), EXPECTED)
        with self.assertRaisesRegex(ValueError, 'retired automation'):
            external.validate_schedule(witness, io.sha(b'b' * 32))
        for task in (TASK.upper(), TASK[:-1], TASK + '0', 'z' * 32, 'Automation_' + TASK):
            with self.subTest(task=task), self.assertRaises(ValueError):
                external.validate_schedule(self.capture(dict(RETIRED, id=task)), io.sha(task.encode()))

    def test_retired_requires_exact_decision(self):
        bad = [dict(RETIRED, **change) for change in (
            dict(id='b' * 32), dict(status='deleted'), dict(scope='all'),
            dict(decision='self-approved'), dict(deletionEvidence='verified'),
            dict(receipt=DELETED['receipt']), dict(enabled=False), dict(enabled=True),
            dict(approvedSha256=io.digest(RETIRED)), dict(extra=None))]
        for key in RETIRED:
            bad.append({k: v for k, v in RETIRED.items() if k != key})
            bad.extend(dict(RETIRED, **{key: v}) for v in (None, False, 1, [], {}, ''))
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                external.validate_schedule(self.capture(value), EXPECTED)
        for pin in ('', 'malformed', io.digest(DELETED), io.digest(RETIRED)):
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                external.validate_schedule(self.capture(RETIRED, pin), EXPECTED)
        for extra in (dict(approvedSha256=None), dict(extra=True), dict(kind='file')):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                external.validate_schedule(dict(self.capture(RETIRED), **extra), EXPECTED)

    def test_approval_or_downgrade(self):
        for pin in (None, '', 'malformed', '0' * 64, io.digest(DELETED['receipt'])):
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                external.validate_schedule(self.capture(DELETED, pin), EXPECTED)
        paused = dict(id=TASK, enabled=False)
        for pin in ('', io.digest(DELETED)):
            with self.assertRaises(ValueError):
                external.validate_schedule(self.capture(paused, pin), EXPECTED)
        changed = dict(DELETED, receipt=dict(DELETED['receipt'], recordSha256=io.sha(b'changed')))
        before = self.capture(DELETED, io.digest(DELETED))
        after = self.capture(changed, io.digest(DELETED))
        with self.assertRaises(ValueError):
            external.validate_schedule(after, EXPECTED)
        self.assertEqual(io.changes(io._external({'automation': before}),
                                    io._external({'automation': after})), ['/automation'])

    def test_invalid_state_even_with_matching_pin(self):
        other = 'b' * 32
        bad = [None, [], {}, dict(id=TASK, enabled=0), dict(id=' ', enabled=False),
               dict(id=TASK, enabled=True), dict(DELETED, enabled=False),
               dict(DELETED, receipt=None), dict(DELETED, status='absent'),
               dict(DELETED, id=other, receipt=dict(DELETED['receipt'], taskId=other))]
        for key in DELETED:
            bad.append({k: v for k, v in DELETED.items() if k != key})
        receipt = DELETED['receipt']
        for key in receipt:
            bad.append(dict(DELETED, receipt={k: v for k, v in receipt.items() if k != key}))
        for change in (dict(source='local'), dict(event='paused'), dict(taskId=other),
                       dict(taskId=123), dict(extra=True), dict(recordSha256=0),
                       dict(recordSha256='0' * 64), dict(recordSha256=io.sha(b'')),
                       dict(recordSha256='AB' * 32), dict(recordSha256='short')):
            bad.append(dict(DELETED, receipt=dict(receipt, **change)))
        for stamp in (None, '2023-02-29T00:00:00Z', '2024-01-01T00:00:00+00:00',
                      '2024-01-01T00:00:00.5Z', '9999-01-01T00:00:00Z'):
            bad.append(dict(DELETED, receipt=dict(receipt, deletedAt=stamp)))
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                external.validate_schedule(self.capture(value, io.digest(value)), EXPECTED)

    def test_preview_kind_with_equal_digests(self):
        import toolkit_evidence_domain as domain

        repo, target = self.root / 'repo', self.root / 'preview'
        repo.mkdir()
        io.git(repo, 'init', '-q', '--object-format=sha1')
        self.enterContext(patch.object(io, '_git_state', return_value=('a' * 40, None, {}, b'', b'')))
        self.enterContext(patch.object(domain, 'validate'))
        protect = self.enterContext(patch.object(domain, 'protect'))
        absent = io.preview(target)
        target.mkdir()
        tree = io.preview(target)
        target.rmdir()
        for original in (absent, tree):
            target.write_bytes(io.encode(original['value']))
            file = io.preview(target)
            target.unlink()
            for first in (original, file):
                for last in (original, file):
                    start, end = first['kind'], last['kind']
                    with self.subTest(start=start, end=end):
                        run = self.root / f"{original['kind']}-{start}-{end}"
                        (run / 'control').mkdir(parents=True)
                        protect.side_effect = [{'preview': first}, {'preview': last}]
                        before = io.snapshot(repo, run, 'before')
                        after = io.snapshot(repo, run, 'after')
                        self.assertEqual(before, after)
                        if start == end:
                            io.verify_inputs(repo, run, None, before, after)
                        else:
                            with self.assertRaisesRegex(ValueError, f'preview.*{start}.*{end}'):
                                io.verify_inputs(repo, run, None, before, after)

    def test_preview_scope(self):
        repo = self.root / 'repo'
        repo.mkdir()
        io.git(repo, 'init', '-q')
        cloud = self.root / 'cloud'
        cloud.mkdir()
        target = cloud / 'lesson'
        external.check_preview(target, repo)  # legacy
        os.environ[CLOUD] = str(cloud)
        external.check_preview(target, repo)
        self.assertEqual(io.preview(target)['proof'], dict(directory=str(cloud), missing='lesson'))
        target.write_bytes(b'old')
        external.check_preview(target, repo)
        self.assertEqual(io.preview(target)['kind'], 'file')
        target.unlink()
        target.mkdir()
        external.check_preview(target, repo)
        self.assertEqual(io.preview(target)['kind'], 'tree')
        link = self.root / 'link'
        link.symlink_to(cloud)
        (cloud / 'alias').symlink_to('missing')
        for parent, path in [('', target), ('cloud', target), (cloud, cloud / 'alias'),
                             (cloud, target / 'nested'), (cloud, cloud / '..' / 'escape'),
                             (cloud, self.root / 'elsewhere'), (link, link / 'lesson'),
                             (repo, repo / 'lesson'), (self.root, self.root / 'lesson'),
                             (target / 'missing', target / 'missing' / 'lesson')]:
            with self.subTest(parent=parent, path=path), patch.dict(os.environ, {CLOUD: str(parent)}):
                with self.assertRaises((ValueError, FileNotFoundError)):
                    external.check_preview(path, repo)
        for key in ('TOOLKIT_RUN_ROOT', 'TOOLKIT_FAILURE_ROOT', 'PUPPETEER_CACHE_DIR',
                    'npm_config_cache', 'PUPPETEER_EXECUTABLE_PATH'):
            with patch.dict(os.environ, {key: str(cloud / 'other')}), self.assertRaises(ValueError):
                external.check_preview(target, repo)


if __name__ == '__main__':
    unittest.main()
