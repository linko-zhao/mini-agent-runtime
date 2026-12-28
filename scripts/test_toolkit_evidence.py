"""Independent synthetic adapter fixture. Never invoke production or use course inputs."""
import contextlib
import io
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import toolkit_evidence as evidence
import toolkit_evidence_inputs as data
import toolkit_evidence_receipt as audit


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.repo = home / 'fixture'
        self.root = home / 'runs'
        self.outside = home / 'failures'
        for path in (self.root, self.outside):
            path.mkdir(mode=0o700)
        for name in ('package-lock.json', 'package.json', 'toolkit.lock.json',
                     'authoring/learning-toolkit-authoring-1.0.md'):
            dest = self.repo / audit.PROJECT / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(evidence.REPO / audit.PROJECT / name, dest)
        adapter = self.repo / audit.ADAPTER
        adapter.parent.mkdir()
        adapter.write_text('# fixture')
        self.enterContext(patch.dict(os.environ, TOOLKIT_RUN_ROOT=str(self.root),
                                     TOOLKIT_FAILURE_ROOT=str(self.outside)))
        self.enterContext(patch.object(evidence, 'REPO', self.repo))
        self.enterContext(patch.object(data, 'freeze', self.freeze))
        self.enterContext(patch.object(data, 'snapshot', self.snapshot))
        self.enterContext(patch.object(data, 'verify_inputs'))
        self.enterContext(patch.object(evidence, 'invoke', self.fixture))
        self.fault = ''
        self.html = b'<html>lesson</html>'

    def freeze(self, repo, r):
        for name in ('content.md', 'render.json'):
            data.write(r / 'source' / name, name.encode())
        files = data.inventory(r / 'source')
        origin = dict(kind='historical', candidateId='c' * 64)
        return origin, files, False

    def snapshot(self, repo, r, phase):
        return dict(local=dict(entries=[]), external={'a/b': phase if self.fault == 'drift' else 'same'})

    def fixture(self, repo, r, req):
        call = dict(argv=audit.adapter_args(repo, req), cwd=str(r), exit=0, signal=None, launchError=None)
        if self.fault == 'killed':
            return dict(call, exit=None, signal='SIGKILL')
        folder = r / 'evidence/commands'
        folder.mkdir()
        runtime = dict(os='Debian 13 x86_64', arch='x86_64', locale='C.UTF-8', timezone='UTC',
                       python='3.12.14', node='22.13.0', npm='10.9.2', mermaidCli='12.2.0',
                       puppeteer='25.19.0', cli='1.0.0', lds='0.3.0', sandbox=None,
                       chromium=None, browserSha256=None, fonts={}, libraries={})
        if self.fault == 'version':
            runtime['node'] = '1'
        actual = dict(runtime=runtime, paths=dict(cli=audit.cli(repo)), cache={}, permissions={})
        if self.fault in ('missing', 'extra', 'changed'):
            path = r / 'source/content.md'
            if self.fault == 'extra':
                data.write(r / 'source/extra', b'extra')
            else:
                path.unlink()
                if self.fault == 'changed':
                    data.write(path, b'changed')
        result = dict(schema='m1.v1', action=req['action'], runId=r.name, commands=[],
                      after=req['before'], sourceAfter=req['files'], exit=0, errorSource=None,
                      environment=actual, files=[], reason='')
        for i, (stage, args) in enumerate(audit.commands(repo, req), 1):
            prefix = f'evidence/commands/{i:03}'
            m = dict(stage=stage, argv=args, cwd=str(r), durationMs=4,
                     startedAt='2026-12-01T12:00:00Z', exit=0, signal=None, launchError=None)
            out = b'1.0.0\n'
            if stage == 'help':
                out = 'Learning Toolkit 1.0.0 · LDS 0.3.0 learning-toolkit check learning-toolkit build'.encode()
            if stage == 'check':
                out = data.encode(dict(success=True, diagnostics=[], bytes=len(self.html)))
                if self.fault == 'syntax':
                    out = data.encode(dict(success=False, diagnostics=[dict(code='BAD')]))
                    m.update(exit=1)
                    result.update(exit=1, errorSource='toolkit', reason='bad')
                if self.fault == 'launch':
                    m.update(exit=None, launchError='missing CLI')
                    result.update(exit=2, errorSource='adapter', reason='missing CLI')
                    out = b''
                if self.fault == 'argument':
                    args[-1] = '--other'
            if stage == 'build':
                if self.fault == 'signal':
                    m.update(exit=None, signal='SIGTERM')
                    result.update(exit=2, errorSource='adapter', reason='SIGTERM')
                    out = b''
                else:
                    target = r / req['target']
                    target.parent.mkdir()
                    if req['mode'] == 'directory':
                        target.mkdir()
                        data.write(target / 'index.html', self.html)
                        hidden = dict(format='learning-toolkit/directory-v1',
                                      files={'index.html': data.sha(self.html)})
                        if self.fault == 'hidden':
                            hidden['files'] = {}
                        data.write(target / '.learning-toolkit.json', data.encode(hidden))
                    else:
                        data.write(target, self.html)
                    result['files'] = data.inventory(r / 'product')
                    size = sum(f['size'] for f in result['files'])
                    output = str(r / audit.stage(req)) if self.fault != 'output' else str(target)
                    out = data.encode(dict(success=True, diagnostics=[], bytes=size, output=output))
            for stream, raw in [('stdout', out), ('stderr', b'')]:
                path = prefix + '.' + stream
                data.write(r / path, raw)
                m[stream] = data.file_info(path, raw)
            if self.fault == 'stream':
                m['stdout']['size'] += 1
            data.write(r / (prefix + '.json'), data.encode(m))
            result['commands'].append(prefix + '.json')
            if result['exit']:
                break
        call['exit'] = result['exit'] if self.fault != 'exit' else 2
        data.write(r / 'control/adapter.stdout', data.encode(result))
        data.write(r / 'control/adapter.stderr', b'')
        data.write(r / 'control/result.json', data.encode(result))
        return call

    def execute(self, expected=0, **kw):
        options = dict(action='build', mode='single', enhanced=False, mermaid=False, peer=None, run=None)
        options.update(kw)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = evidence.main(options)
        r = self.root / output.getvalue().strip()
        self.assertEqual(code, expected, audit.load(r / 'evidence/reproducibility.json'))
        rows = evidence.verify(self.repo, r)
        self.assertEqual(rows['reproducibility']['runExit'], code)
        return r, rows

    def test_success_and_repeat(self):
        for mode in ('single', 'directory'):
            first, a = self.execute(mode=mode, enhanced=True)
            second, b = self.execute(mode=mode, enhanced=True, peer=first.name)
            self.assertNotEqual(first, second)
            self.assertEqual(a['inputs']['buildId'], b['build']['buildId'])
            self.assertEqual(a['reproducibility']['status'], 'skipped')
            self.assertTrue(b['reproducibility']['equal'])
            self.assertEqual(b['build']['output'], 'stage/lesson' + ('.html' if mode == 'single' else ''))
        self.assertIsNone(self.execute(action='doctor', mode=None)[1]['inputs']['candidateId'])
        self.assertIsNone(self.execute(action='check')[1]['build']['command'])

    def test_identities(self):
        files = [data.file_info('content.md', b'# lesson')]
        value = data.digest(dict(schema='candidate.v1', files=files))
        origin = dict(kind='new', candidateId=value)
        self.assertEqual(evidence.identity(origin, files), (value, value))
        with self.assertRaises(ValueError):
            evidence.identity(origin, [data.file_info('content.md', b'# changed')])
        req = dict(mode='single', render=None)
        tool = dict(locks=[], runtime={'node': '1'}, adapter={})
        initial = evidence.build_id(value, value, req, tool)
        self.assertNotEqual(initial, evidence.build_id(value, value, dict(req, render='render.json'), tool))
        tool['runtime']['node'] = '2'
        self.assertNotEqual(initial, evidence.build_id(value, value, req, tool))
        a, rows = self.execute()
        self.html += b'!'
        _, repeated = self.execute(2, peer=a.name)
        self.assertEqual(repeated['reproducibility']['differences'], ['lesson.html'])
        self.assertNotEqual(rows['inputs']['inputDigest'], rows['inputs']['candidateId'])

    def test_negative(self):
        for self.fault in ('argument', 'drift', 'exit', 'version', 'stream', 'output', 'hidden',
                           'killed', 'missing', 'extra', 'changed'):
            with self.subTest(self.fault):
                _, rows = self.execute(2, mode='directory')
                self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')
                if self.fault == 'drift':
                    self.assertEqual(rows['protected-paths']['changes'], ['/external/a~1b'])
                    self.assertEqual(rows['build']['status'], 'pass')

    def test_cli_failure(self):
        self.fault = 'syntax'
        _, rows = self.execute(1)
        self.assertEqual(rows['check']['diagnostics'], [{'code': 'BAD'}])
        self.assertEqual(rows['build']['status'], 'skipped')
        self.fault = 'launch'
        _, rows = self.execute(2)
        self.assertIsNone(rows['check']['exit'])
        self.fault = 'signal'
        _, rows = self.execute(2)
        self.assertEqual(rows['build']['status'], 'interrupted')
        self.assertEqual(rows['reproducibility']['status'], 'interrupted')

    def test_seal(self):
        r, _ = self.execute()
        path = r / 'evidence/check.json'
        path.chmod(0o600)
        path.write_bytes(b'{}')
        with self.assertRaises(ValueError):
            evidence.verify(self.repo, r)
        with patch.object(data, 'freeze', side_effect=ValueError('bad archive')):
            _, rows = self.execute(2)
            self.assertEqual(rows['inputs']['status'], 'fail')

    def test_disk_error(self):
        write = data.write

        def fail(path, raw):
            if path.name == 'inputs.json':
                raise OSError('disk full')
            write(path, raw)

        with patch.object(data, 'write', fail), contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            code = evidence.main(dict(action='doctor', mode=None, enhanced=False, mermaid=False,
                                      peer=None, run=None))
        self.assertEqual(code, 2)
        item, = self.outside.iterdir()
        self.assertIn('evidence/inputs.json', audit.load(item / 'failure.json')['missing'])


if __name__ == '__main__':
    unittest.main()
