"""MAR fixture and optional full-history readback, with no adapter invocation."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import toolkit_evidence_domain as domain
import toolkit_evidence_inputs as io

REPO = Path(__file__).resolve().parents[1]


class MarTest(unittest.TestCase):
    def test_damaged_record(self):
        with patch.object(io, 'git', return_value=b'{"repository":"different"}'):
            with self.assertRaisesRegex(ValueError, 'repository'):
                domain.archive(REPO, None)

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
            env = {key: str(root / key[8:].lower()) for key in domain.EXTERNAL}
            with patch.dict(os.environ, env):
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
