"""C04 fixtures. Only the environment/CLI boundary is simulated."""
import contextlib
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import uuid

import toolkit_adapter as a

PIN = a.decode(a.LOCK_PATH.read_bytes())


class Contract(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(tmp).resolve()
        self.repo = root / 'repo'
        self.repo.mkdir()
        self.enterContext(patch.object(a, 'REPO', self.repo))
        self.enterContext(patch.dict(os.environ, TOOLKIT_RUN_ROOT=str(root)))
        self.legacy = root / 'old.html'
        self.legacy.write_bytes(b'legacy')
        self.git('init', '-q')
        (self.repo / 'manifest').write_bytes(b'approved fixture')
        (self.repo / '.gitignore').write_text('ignored\n')
        (self.repo / 'link').symlink_to('manifest')
        self.git('add', '.')
        self.git('-c', 'user.name=fixture', '-c', 'user.email=test@example.org',
                 'commit', '-qm', 'fixture')
        self.problem = ''
        self.environment = a.environment
        self.enterContext(patch.object(a, 'environment', self.env))

    def tearDown(self):
        self.assertEqual(self.legacy.read_bytes(), b'legacy')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo)

    def env(self, outputs, result, mermaid):
        result['environment'] = {'mermaid': mermaid}
        return {}

    @contextlib.contextmanager
    def fixture(self, action='build', mode='single', enhanced=False):
        root = self.repo.parent / str(uuid.uuid4())
        root.mkdir()
        with contextlib.chdir(root):
            for path in (a.REQUEST.parent, a.SOURCE, a.LOGS.parent):
                path.mkdir()
            before = a.snapshot(['ignored', 'link'])
            head = before['head']
            self.args = [action]
            target = render = origin = None
            if action == 'doctor':
                mode = None
            else:
                (a.SOURCE / 'content.md').write_text('# Title')
                (a.SOURCE / 'render.json').write_text('{}' if enhanced else 'bad')
                self.args += ['--input', 'source/content.md', '--mode', mode]
                if enhanced:
                    render = 'render.json'
                    self.args += ['--render', 'source/render.json']
                if action == 'build':
                    target = 'product/lesson' + ('.html' if mode == 'single' else '')
                    self.args += ['--output', target]
                origin = dict(repository='fixture', baseCommit=head, archiveCommit=head,
                              recordCommit=head, resourceRoot='example', lessonId='0',
                              kind='historical', candidateId='original',
                              manifest=a.record('manifest', b'approved fixture'))
            for path in a.SOURCE.iterdir():
                path.chmod(0o444)
            a.SOURCE.chmod(0o555)
            req = dict(schema='m1.v1', runId=root.name, action=action, mermaid=False,
                       mode=mode, render=render, target=target, origin=origin,
                       files=a.scan(a.SOURCE), before=before)
            a.REQUEST.write_bytes(a.encode(req))
            try:
                yield req
            finally:
                a.SOURCE.chmod(0o755)

    def cli(self, args, **kwargs):
        if args[0] != str(a.CLI):
            return self.real_run(args, **kwargs)
        stage = args[1]
        if stage in ('--version', '--help'):
            output = (PIN['cliVersion'].encode() if stage == '--version' else
                      b'usage')
            return subprocess.CompletedProcess(args, 0, output, b'')
        warning = dict(file='source/content.md', line=1, column=1,
                       severity='warning', code='EXTRA_H1', message='重复标题')
        obj = dict(success=True, diagnostics=[warning], bytes=3)
        if isinstance(self.problem, dict):
            code = self.problem['exit']
            return subprocess.CompletedProcess(args, code, self.problem['raw'], b'')
        if self.problem in (1, 2):
            return subprocess.CompletedProcess(args, self.problem, a.encode(
                dict(success=False, diagnostics=[dict(file='source/content.md', target='input',
                     severity='error', code='INPUT_ERROR', message='错误')])), b'error')
        if self.problem == 'launch':
            raise FileNotFoundError('missing CLI')
        if self.problem == 'json':
            return subprocess.CompletedProcess(args, 0, b'{"success":true}', b'')
        if stage == 'build':
            if self.problem == 'realtime':
                return subprocess.CompletedProcess(args, -(signal.SIGRTMIN + 1), b'partial', b'log')
            if self.problem == 'signal':
                return subprocess.CompletedProcess(args, -15, b'partial', b'')
            target = Path(args[-1])
            obj['output'] = str(target.absolute())
            if target.suffix:
                target.write_bytes(b'abc')
            else:
                target.mkdir()
                (target / 'index.html').write_bytes(b'abc')
                manifest = a.encode(dict(format='learning-toolkit/directory-v1',
                                         files={'index.html': a.digest(b'abc')}))
                (target / '.learning-toolkit.json').write_bytes(manifest)
                if self.problem == 'hidden':
                    (target / 'index.html').write_bytes(b'xxx')
                obj['bytes'] += len(manifest)
            if self.problem == 'output':
                obj['output'] = str(self.legacy)
            if self.problem == 'collision':
                a.PRODUCT.mkdir()
            if self.problem == 'link':
                target.unlink()
                target.symlink_to(self.legacy)
            if self.problem == 'source':
                src = a.SOURCE / 'content.md'
                src.chmod(0o644)
                src.write_text('edited')
                src.chmod(0o444)
            if callable(self.problem):
                self.problem()
        return subprocess.CompletedProcess(args, 0, a.encode(obj) + b'\n', b'diagnostic')

    def invoke(self, expected=2, source='adapter'):
        self.real_run = subprocess.run
        with patch.object(subprocess, 'run', self.cli):
            result = a.run(self.args)
        self.assertEqual((result['exit'], result['errorSource']), (expected, source), result)
        self.assertEqual(a.RESULT.read_bytes(), a.encode(result))
        if expected:
            self.assertFalse((a.PRODUCT / 'lesson.html').exists())
            self.assertEqual(result['files'], [])
        for index, name in enumerate(result['commands'], 1):
            self.assertEqual(name, f'evidence/commands/{index:03d}.json')
            meta = json.loads(Path(name).read_bytes())
            for stream in ('stdout', 'stderr'):
                path = Path(meta[stream]['path'])
                self.assertEqual(meta[stream], a.record(path, path.read_bytes()))
        return result

    def test_build_matrix(self):
        for mode in ('single', 'directory'):
            for enhanced in (False, True):
                with self.subTest(mode=mode, enhanced=enhanced), self.fixture('build', mode, enhanced):
                    result = self.invoke(0, None)
                    self.assertEqual(a.scan(a.PRODUCT), result['files'])
                    args = [str(a.CLI), 'check', 'source/content.md', '--resource-root',
                            'source', '--mode', mode]
                    if enhanced:
                        args += ['--render', 'source/render.json']
                    args += ['--json']
                    check, build = [json.loads(Path(c).read_bytes()) for c in result['commands']]
                    self.assertEqual(check['argv'], args)
                    args[1] = 'build'
                    self.assertEqual(build['argv'], args + ['-o', 'stage/lesson' +
                                     ('.html' if mode == 'single' else '')])
                    self.assertEqual(a.run(self.args)['exit'], 2)
                    self.assertEqual(a.RESULT.read_bytes(), a.encode(result))

    def test_doctor_check(self):
        for action in ('doctor', 'check'):
            with self.fixture(action):
                self.assertEqual(len(self.invoke(0, None)['commands']), int(action == 'check'))
                self.assertFalse(a.PRODUCT.exists())

    def test_personal_content(self):
        source = self.repo / 'reviewed'
        source.mkdir()
        (source / 'content.md').write_bytes(b'# test')
        output = self.repo.parent / 'new'
        a.personal(source, output, a.PROJECT, True)
        with a.zipfile.ZipFile(output / 'source.zip') as archive:
            self.assertEqual(archive.read('content.md'), b'# test')
        self.assertFalse((output / 'lesson.html').exists())
        with self.assertRaises(FileExistsError):
            a.personal(source, output, a.PROJECT, True)
        with self.assertRaises(FileNotFoundError):
            a.personal(source, output, a.PROJECT, False)
        (source / 'render.json').write_text('{}')
        with (patch.object(a, 'installation', return_value=(PIN, {})),
              patch.object(a.subprocess, 'check_output', return_value='wrong'),
              self.assertRaisesRegex(ValueError, 'CLI version mismatch')):
            a.personal(source, self.repo.parent / 'other', a.PROJECT, False)

    def test_doctor_environment(self):
        info = a.platform.freedesktop_os_release()
        pins = dict(os=f"{info['NAME'].split()[0]} {info['VERSION_ID']} {a.platform.machine()}",
                    python=a.platform.python_version(), node='22.13.0', npm='10.9.2',
                    mermaidCli='12.2.0', puppeteer='25.19.0')
        versions = {'node_modules/@mermaid-js/mermaid-cli': pins['mermaidCli'],
                    'node_modules/puppeteer': pins['puppeteer']}
        for mermaid in (False, True):
            with (self.fixture('doctor') as req,
                  patch.object(a, 'environment', self.environment),
                  patch.object(a, 'installation', return_value=(dict(PIN, environment=pins), versions)),
                  patch.object(a.shutil, 'which', return_value='/usr/bin/node'),
                  patch.object(a, 'mode', return_value=a.mode(self.repo)),
                  patch.object(a, 'probe', side_effect=['v22.13.0', '10.9.2']),
                  patch.object(a, 'browser') as browser):
                if mermaid:
                    self.args.append('--mermaid')
                    req['mermaid'] = True
                    a.REQUEST.write_bytes(a.encode(req))
                result = self.invoke(0, None)
                self.assertEqual(browser.call_count, int(mermaid))
                logs = [a.decode(Path(c).read_bytes()) for c in result['commands']]
                self.assertEqual([m['stage'] for m in logs], ['version', 'help'])
                self.assertEqual([m['argv'] for m in logs],
                                 [[str(a.CLI), flag] for flag in ('--version', '--help')])
                self.assertEqual(result['environment']['runtime']['cli'], PIN['cliVersion'])

    def test_realtime_signal(self):
        self.problem = 'realtime'
        with self.fixture():
            result = self.invoke()
            logs = [a.decode(Path(c).read_bytes()) for c in result['commands']]
            self.assertEqual([m['stage'] for m in logs], ['check', 'build'])
            last = logs[-1]
            self.assertEqual(last['signal'], 'SIGRTMIN+1')
            self.assertIsNone(last['exit'])
            self.assertIsNone(last['launchError'])
            self.assertEqual(Path(last['stdout']['path']).read_bytes(), b'partial')
            self.assertEqual(Path(last['stderr']['path']).read_bytes(), b'log')
            self.assertFalse(a.PRODUCT.exists())

    def test_bad_arguments(self):
        for args in ([], ['anything'], ['--input', 'source/content.md'], ['--unknown'],
                     ['--render', 'source/render.json']):
            with self.fixture():
                if args:
                    self.args += args
                else:
                    self.args.pop()
                self.assertFalse(self.invoke()['commands'])

    def test_toolkit_exits(self):
        for self.problem in (1, 2):
            with self.fixture():
                result = self.invoke(self.problem, 'toolkit')
                self.assertEqual(len(result['commands']), 1)
                self.assertFalse(a.STAGE.exists())

    def test_invalid_diagnostics(self):
        warning = dict(file='content.md', severity='warning', code='RAW_HTML',
                       line=1, column=1, message='HTML')
        for code, item in [(0, {}), (0, dict(warning, column=True)),
                           (0, dict(warning, severity='error')), (1, warning), (2, {})]:
            with self.subTest(code=code, item=item), self.fixture():
                report = dict(success=not code, diagnostics=[item])
                if not code:
                    report['bytes'] = 3
                raw = a.encode(report)
                self.problem = dict(exit=code, raw=raw)
                result = self.invoke()
                self.assertEqual(len(result['commands']), 1)
                self.assertEqual((a.LOGS / '001.stdout').read_bytes(), raw)
                self.assertFalse(a.STAGE.exists())
                self.assertFalse(a.PRODUCT.exists())

    def test_guard_before_log(self):
        with self.fixture('doctor'), a.Outputs(Path.cwd()) as outputs:
            outputs.acquire()
            outputs.bind(a.LOGS, create=True)
            process = subprocess.CompletedProcess([], 0, b'1.0.0', b'')
            with (patch.object(subprocess, 'run', return_value=process) as launched,
                  patch.object(outputs, 'guard', side_effect=[None, ValueError('changed')]),
                  patch.object(outputs, 'write') as write):
                with self.assertRaisesRegex(ValueError, 'changed'):
                    a.command(outputs, dict(commands=[]), {}, 'version', ['--version'])
                launched.assert_called_once()
                write.assert_not_called()

    def test_repository_paths(self):
        peer = self.repo.parent / 'peer checkout'
        self.git('worktree', 'add', '-q', '--detach', str(peer))
        with patch.object(a, 'REPO', peer):
            paths = a.repository_paths()
            self.assertTrue({self.repo, peer, self.repo / '.git'} <= paths)
            self.assertIn(Path(a.git('rev-parse', '--absolute-git-dir').decode().strip()), paths)
            with self.fixture('doctor'):
                self.invoke(0, None)

    def test_manifest_must_be_blob(self):
        with self.fixture() as req:
            path = 'tree'
            (self.repo / path).mkdir()
            (self.repo / path / 'file').touch()
            self.git('add', path)
            self.git('-c', 'user.name=fixture', '-c', 'user.email=test@example.org',
                     'commit', '-qm', 'tree')
            req['before'] = a.snapshot([])
            req['origin']['recordCommit'] = req['before']['head']
            req['origin']['manifest'] = a.record(path, self.git('show', 'HEAD:tree'))
            a.REQUEST.write_bytes(a.encode(req))
            self.assertIn('manifest type', self.invoke()['reason'])

    def test_adapter_exits(self):
        for self.problem in ('launch', 'signal', 'json', 'output', 'link', 'hidden',
                             'source', 'collision'):
            with self.subTest(fault=self.problem), self.fixture(
                    mode='directory' if self.problem == 'hidden' else 'single'):
                result = self.invoke()
                meta = json.loads(Path(result['commands'][-1]).read_bytes())
                if self.problem == 'signal':
                    self.assertEqual(meta['signal'], 'SIGTERM')
                    self.assertIsNone(meta['exit'])
                if self.problem == 'launch':
                    self.assertIn('missing CLI', meta['launchError'])
                    self.assertIsNone(meta['exit'])

    def test_root_and_aliases(self):
        with self.fixture():
            a.PRODUCT.symlink_to(self.legacy)
            self.assertEqual(a.run(self.args)['exit'], 2)
            self.assertFalse(a.LOCK.exists())
        with self.fixture():
            with patch.dict(os.environ, TOOLKIT_RUN_ROOT='/'):
                self.assertEqual(a.run(self.args)['exit'], 2)
                self.assertFalse(a.LOCK.exists())
        with self.fixture():
            a.SOURCE.chmod(0o755)
            self.assertIn('writable source', self.invoke()['reason'])
        with self.fixture() as req:
            file = a.SOURCE / 'content.md'
            alias = self.repo.parent / 'copy'
            alias.hardlink_to(file)
            self.assertEqual(a.record(file.name, alias.read_bytes()), req['files'][0])
            result = self.invoke()
            self.assertFalse(result['commands'])
            self.assertEqual(result['reason'], f'ValueError: {file}')
            self.assertTrue(alias.samefile(file))
            self.assertEqual(alias.read_bytes(), b'# Title')

    def test_abbreviated_origin(self):
        for key in ('baseCommit', 'archiveCommit', 'recordCommit'):
            with self.subTest(key=key), self.fixture() as req:
                head = req['before']['head']
                prefix = head[:40] if len(head) == 64 else head[:12]
                self.assertEqual(self.git('cat-file', '-t', prefix), b'commit\n')
                req['origin'][key] = prefix
                a.REQUEST.write_bytes(a.encode(req))
                result = self.invoke()
                self.assertIn(key, result['reason'])
                self.assertFalse(result['commands'])

    def test_invalid_freeze(self):
        with self.fixture() as req:
            req['origin']['manifest']['size'] += 1
            a.REQUEST.write_bytes(a.encode(req))
            self.assertFalse(self.invoke()['commands'])
        with self.fixture() as req:
            req['files'].pop()
            a.REQUEST.write_bytes(a.encode(req))
            self.assertFalse(self.invoke()['commands'])
        with self.fixture():
            a.REQUEST.write_bytes(b'{"schema":"a","schema":"b"}')
            self.assertFalse(self.invoke()['commands'])

    def test_drift(self):
        link = self.repo / 'link'

        def relink():
            link.unlink()
            link.symlink_to('new')

        for self.problem in (lambda: (self.repo / 'empty').mkdir(),
                             lambda: (self.repo / 'ignored').touch(),
                             lambda: (self.repo / 'manifest').chmod(0o444), relink):
            with self.fixture() as req:
                self.assertNotEqual(req['before'], self.invoke()['after'])

    def test_index_drift_same_status(self):
        path = self.repo / 'new'
        path.write_bytes(b'1')
        self.git('add', 'new')

        def restage():
            path.write_bytes(b'2')
            self.git('add', 'new')
            path.write_bytes(b'0')

        path.write_bytes(b'0')
        self.problem = restage
        with self.fixture() as req:
            after = self.invoke()['after']
            self.assertEqual(req['before']['gitStatus'], after['gitStatus'])
            self.assertNotEqual(req['before']['indexSha256'], after['indexSha256'])

    def test_unreadable_snapshot(self):
        with self.fixture(), patch.object(a, 'snapshot', side_effect=PermissionError('denied')):
            result = self.invoke()
            self.assertIsNone(result['after'])
            self.assertIn('denied', result['reason'])

    def test_log_and_product_write_failure(self):
        promote = a.Outputs.promote
        for failed in (a.LOGS / '001.stdout', a.PRODUCT):
            def block(outputs, source, target):
                if target == failed:
                    raise OSError('full')
                promote(outputs, source, target)

            with self.fixture(), patch.object(a.Outputs, 'promote', block):
                self.assertIn('full', self.invoke()['reason'])
                self.assertFalse(a.PRODUCT.exists())

    def test_exclusive_lock(self):
        with self.fixture():
            outputs = self.enterContext(a.Outputs(Path.cwd()))
            outputs.acquire()
            self.assertEqual(a.run(self.args)['exit'], 2)
            outputs.guard()
            a.LOCK.unlink()
            a.LOCK.write_bytes(b'substitute')
            with self.assertRaises(ValueError):
                outputs.guard()

    def test_version_help_and_bad_lock(self):
        result = dict(commands=[])
        with self.fixture():
            outputs = self.enterContext(a.Outputs(Path.cwd()))
            outputs.acquire()
            outputs.bind(a.LOGS, create=True)
            for stage, output in [('version', '1.0.0'), ('help', 'text')]:
                process = subprocess.CompletedProcess([], 0, output.encode(), b'')
                with patch.object(subprocess, 'run', return_value=process):
                    self.assertEqual(a.command(outputs, result, {}, stage, ['--' + stage]), output)
            project = self.repo / 'tools/learning-toolkit'
            cli = project / 'node_modules/.bin/learning-toolkit'
            cli.parent.mkdir(parents=True)
            executable = project / 'node_modules/learning-toolkit/dist/cli.js'
            executable.parent.mkdir(parents=True)
            executable.touch(mode=0o755)
            cli.symlink_to(executable)
            (project / 'toolkit.lock.json').write_bytes(b'{}')
            with patch.object(a, 'CLI', cli), patch.object(a, 'PROJECT', project):
                with self.assertRaisesRegex(ValueError, 'toolkit.lock.json'):
                    a.installation()

    def test_invalid_paths_and_json(self):
        for name in ('', 'a/..', './x', '/etc/passwd', 'a//b', 'a\\b', 'x\n', 'e\u0301'):
            with self.assertRaises(ValueError):
                a.relative(name)
        for data in (b'1.0', b'NaN', b'{"a":1,"a":1}', br'"\ud800"'):
            with self.assertRaises(ValueError):
                a.decode(data)


if __name__ == '__main__':
    unittest.main()
