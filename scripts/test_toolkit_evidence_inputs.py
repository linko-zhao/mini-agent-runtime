"""No course/build dependencies. Exercise the C03/C06 witnesses in a disposable Git repo."""
import base64
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import toolkit_evidence as evidence
import toolkit_evidence_inputs as io


class Inputs(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.run_dir = self.root / 'run'
        for name in ('source', 'control'):
            (self.run_dir / name).mkdir(parents=True)
        self.git('init', '-q', '--object-format=sha1')
        self.source = self.repo / 'native'
        self.source.mkdir()
        self.body = self.source / 'content.md'
        self.body.write_bytes('# 测试\r\n'.encode())
        (self.repo / '.gitignore').write_text('cache/\n')
        self.git('add', '.')
        self.git('-c', 'user.name=fixture', '-c', 'user.email=fixture@example.invalid',
                 'commit', '-qm', 'fixture')
        self.commit = self.git('rev-parse', 'HEAD').decode().strip()

    def git(self, *args):
        return io.git(self.repo, *args)

    def test_json(self):
        self.assertEqual(io.encode({'中': [True, None], 'a': 1}),
                         '{"a":1,"中":[true,null]}'.encode())
        for data in (b'0.0', b'NaN', b'{"a":1,"a":2}', b'"\\ud800"', b'\xef\xbb\xbf{}', b'"\xff"'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                io.decode(data)
        with self.assertRaises(ValueError):
            io.encode({'nested': [1.0]})

    def test_paths(self):
        for name in ('', '/', '/x', '../x', 'x//y', 'x/', 'a/.', 'a/../b', 'a\\b', 'e\u0301',
                     'C:/x', '\0', 'x\n', '\x7f'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                io.file_info(name, b'')
        for alias in ('hardlink', 'symlink'):
            link = self.source / alias
            if alias == 'hardlink':
                link.hardlink_to(self.body)
            else:
                link.symlink_to(self.body)
            with self.assertRaises(ValueError):
                io.inventory(self.source)
            link.unlink()
        link.symlink_to(self.source)
        with self.assertRaises(ValueError):
            io.read(link / self.body.name)

    def test_immutable_git(self):
        out = self.run_dir / 'source'
        expected = io.inventory(self.source)
        self.body.write_bytes(b'uncommitted')
        self.assertEqual(io.extract(self.repo, self.commit, 'native', out), expected)
        self.assertEqual(io.tree(out), io.git_tree(self.repo, self.commit, 'native'))
        with self.assertRaises(ValueError):
            io.extract(self.repo, self.commit, 'native', out)
        for root in ('../native', 'native/../native', 'missing'):
            with self.assertRaises(ValueError):
                io.extract(self.repo, self.commit, root)
        (self.source / 'unsafe').symlink_to('../../escape')
        self.git('add', '.')
        self.git('-c', 'user.name=fixture', '-c', 'user.email=fixture@example.invalid',
                 'commit', '-qm', 'alias')
        with self.assertRaises(ValueError):
            io.extract(self.repo, self.git('rev-parse', 'HEAD').decode().strip(), 'native')

    def test_full_scan(self):
        def sample():
            data, index, status = io.local(self.repo, ['native', 'cache', 'absent'])
            self.assertEqual(data['indexSha256'], io.sha(index))
            self.assertEqual(base64.b64decode(data['gitStatus']), status)
            return data

        old = sample()
        cache = self.repo / 'cache'
        cache.mkdir()
        (cache / 'empty').mkdir()
        (cache / '.ignored').write_bytes(b'cache')
        link = cache / 'link'
        link.symlink_to('missing')
        current = sample()
        self.assertEqual(current['absent'], ['absent'])
        self.assertEqual(io.diff(old['entries'], current['entries']),
                         ['cache', 'cache/.ignored', 'cache/empty', 'cache/link'])
        link.unlink()
        link.symlink_to('changed')
        self.assertEqual(io.changes(current, sample()), ['/entries'])
        old = sample()
        (cache / '.ignored').chmod(0o400)
        self.assertEqual(io.changes(old, sample()), ['/entries'])
        self.body.write_bytes(b'one')
        self.git('add', '.')
        self.body.write_bytes(b'working tree')
        old = sample()
        self.body.write_bytes(b'two')
        self.git('add', '.')
        self.body.write_bytes(b'working tree')
        self.assertEqual(io.changes(old, sample()), ['/indexSha256'])
        self.git('checkout', '--detach', '-q')
        self.assertIsNone(sample()['headRef'])
        os.mkfifo(cache / 'pipe')
        with self.assertRaises(ValueError):
            sample()

    def test_external(self):
        import toolkit_evidence_domain as domain

        path = self.root / 'state'
        preview = self.root / 'preview'
        self.assertEqual(io.preview(preview)['kind'], 'absent')
        with self.assertRaises(FileNotFoundError):
            io.preview(preview / 'bad')
        preview.write_bytes(b'old')
        path.write_bytes(b'{"enabled":false}')

        def protect(repo, phase):
            return {'a/b~': io.state(path), 'preview': io.preview(preview)}

        with patch.object(domain, 'protect', protect), patch.object(domain, 'validate'):
            before = io.snapshot(self.repo, self.run_dir, 'before')
            path.write_bytes(b'{"enabled":true}')
            after = io.snapshot(self.repo, self.run_dir, 'after')
            self.assertEqual(io.changes(before, after), ['/external/a~1b~0'])
            io.verify_inputs(self.repo, self.run_dir, None, before, after)
            after['local']['indexSha256'] = '0' * 64
            with self.assertRaises(ValueError):
                io.verify_inputs(self.repo, self.run_dir, None, before, after)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                protect(self.repo, 'after')

    def test_sha256_requires_full_oid(self):
        repo = self.root / 'sha256'
        repo.mkdir()
        io.git(repo, 'init', '-q', '--object-format=sha256')
        (repo / 'native').mkdir()
        (repo / 'native/content.md').write_bytes(b'fixture')
        io.git(repo, 'add', '.')
        io.git(repo, '-c', 'user.name=fixture', '-c', 'user.email=fixture@example.invalid',
               'commit', '-qm', 'fixture')
        data, _, _ = io.local(repo, [])
        io._validate_local(repo, data)
        io.git_tree(repo, data['head'], 'native')
        data['head'] = data['head'][:40]
        data['refs'][data['headRef']] = data['head']
        with self.assertRaises(ValueError):
            io._validate_local(repo, data)
        with self.assertRaises(ValueError):
            io.git_tree(repo, data['head'], 'native')

    def test_worktree_roots(self):
        linked = self.root / 'linked'
        sibling = self.root / 'sibling'
        for dest in (linked, sibling):
            self.git('worktree', 'add', '-q', '--detach', str(dest))
        common = self.repo / '.git'
        for path in (self.root, self.repo, common, common / 'worktrees',
                     common / 'worktrees/linked', sibling, linked):
            path.chmod(0o700)
            for key in ('TOOLKIT_RUN_ROOT', 'TOOLKIT_FAILURE_ROOT'):
                before = io.tree(path)
                with self.subTest(path=path, key=key), patch.dict(os.environ, {key: str(path)}):
                    with self.assertRaises(ValueError):
                        evidence.safe_root(linked, key)
                    self.assertEqual(before, io.tree(path))

    def test_no_replace(self):
        dest = self.root / 'first'
        io.write(dest, b'original')
        with self.assertRaises(FileExistsError):
            io.write(dest, b'new')
        self.assertEqual(io.read(dest), b'original')


if __name__ == '__main__':
    unittest.main()
