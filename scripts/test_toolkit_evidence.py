"""Independent synthetic adapter fixture. Never invoke production or use course inputs."""
import contextlib
import io
import os
from pathlib import Path
import shutil
import signal
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import toolkit_evidence as evidence
import toolkit_evidence_inputs as data
import toolkit_evidence_receipt as audit


INVOKE = evidence.invoke
ERROR = dict(code='BAD', file='source/content.md', message='bad', severity='error', target='content')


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
        self.pin = data.decode((evidence.REPO / audit.PROJECT / 'toolkit.lock.json').read_bytes())
        for name in ('package-lock.json', 'package.json', 'toolkit.lock.json',
                     self.pin['authoring']['path']):
            dest = self.repo / audit.PROJECT / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(evidence.REPO / audit.PROJECT / name, dest)
        adapter = self.repo / audit.ADAPTER
        adapter.parent.mkdir()
        adapter.write_text('# fixture')
        data.git(self.repo, 'init', '-q')
        data.git(self.repo, 'add', '.')
        data.git(self.repo, '-c', 'user.name=fixture', '-c', 'user.email=test@example.org', 'commit', '-qm', 'pins')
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
                       puppeteer='25.19.0', cli=self.pin['cliVersion'], lds=self.pin['lds']['version'], sandbox=None,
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
            out = self.pin['cliVersion'].encode()
            if stage == 'help':
                out = b'usage'
            if stage == 'check':
                out = data.encode(dict(success=True, diagnostics=[], bytes=len(self.html)))
                if self.fault == 'syntax':
                    out = data.encode(dict(success=False, diagnostics=[ERROR]))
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
                    m.update(exit=None, signal=self.stop_signal)
                    result.update(exit=2, errorSource='adapter', reason=self.stop_signal)
                    out = b'partial'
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
        self.assertEqual(rows['check']['diagnostics'], [ERROR])
        self.assertEqual(rows['build']['status'], 'skipped')
        self.fault = 'launch'
        _, rows = self.execute(2)
        self.assertIsNone(rows['check']['exit'])

    def test_command_signal(self):
        self.fault = 'signal'
        for self.stop_signal in ('SIGTERM', 'SIGRTMIN', 'SIGRTMIN+1', 'SIGRTMAX', 'SIG32'):
            r, rows = self.execute(2)
            self.assertEqual(rows['build']['status'], 'interrupted')
            self.assertEqual(rows['build']['reason'], self.stop_signal)
            self.assertIsNone(rows['build']['exit'])
            self.assertEqual(data.read(r / 'evidence/commands/004.stdout'), b'partial')
            self.assertEqual(rows['reproducibility']['status'], 'interrupted')
        for self.stop_signal in ('SIGRTMIN+0', 'SIGRTMIN+01', 'SIGRTMIN+999'):
            _, rows = self.execute(2)
            self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')

    def test_tool_read_failure_after_commands(self):
        def invoke(repo, r, req):
            call = self.fixture(repo, r, req)
            self.enterContext(patch.object(audit, 'tool_files', side_effect=OSError('lock')))
            return call

        with patch.object(evidence, 'invoke', invoke):
            r, rows = self.execute(2)
        for name, stem in [('check', '003'), ('build', '004')]:
            self.assertEqual(rows[name]['command'], f'evidence/commands/{stem}.json')
            self.assertEqual(rows[name]['exit'], 0)
            self.assertEqual(rows[name]['diagnostics'], [])
            self.assertEqual(audit.load(r / f'evidence/{name}.json'), rows[name])
        self.assertEqual(rows['environment']['status'], 'fail')
        self.assertIsNone(rows['environment']['buildId'])
        self.assertEqual(rows['outputs']['status'], 'fail')
        self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')

    def test_outer_realtime_signal(self):
        process = SimpleNamespace(returncode=-(signal.SIGRTMIN + 1), stdout=b'out', stderr=b'err')

        def invoke(repo, r, req):
            with patch.object(evidence.subprocess, 'run', return_value=process):
                return INVOKE(repo, r, req)

        with patch.object(evidence, 'invoke', invoke):
            r, rows = self.execute(2)
        control = r / 'control'
        call = audit.load(control / 'call.json')['call']
        self.assertEqual(call['signal'], 'SIGRTMIN+1')
        self.assertIsNone(call['exit'])
        self.assertIsNone(call['launchError'])
        self.assertEqual(data.read(control / 'adapter.stdout'), b'out')
        self.assertEqual(data.read(control / 'adapter.stderr'), b'err')
        self.assertFalse((control / 'result.json').exists())
        self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')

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

    def test_peer_validation(self):
        with patch.object(evidence, 'invoke') as invoke:
            for action, peer in [('build', ''), ('build', 'bad'), ('check', str(evidence.uuid.uuid4()))]:
                _, rows = self.execute(2, action=action, peer=peer)
                self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')
            uid = evidence.uuid.uuid4()
            with patch.object(evidence.uuid, 'uuid4', return_value=uid):
                self.execute(2, peer=str(uid))
            invoke.assert_not_called()

    def test_recover_prefix(self):
        def damaged(repo, r, req):
            call = self.fixture(repo, r, req)
            if fault == 'missing':
                (r / 'control/result.json').unlink()
                call.update(exit=None, signal='SIGKILL')
            elif fault == 'stdout':
                (r / 'control/adapter.stdout').unlink()
                data.write(r / 'control/adapter.stdout', b'{}')
            else:
                (r / 'evidence/commands/004.stderr').unlink()
            return call

        with patch.object(evidence, 'invoke', damaged):
            for fault in ('missing', 'stdout', 'partial'):
                r, rows = self.execute(2)
                self.assertEqual(rows['check']['status'], 'pass')
                self.assertEqual(rows['check']['diagnostics'], [])
                self.assertEqual(rows['build']['status'], 'fail' if fault == 'partial' else 'pass')
                self.assertEqual(rows['build']['exit'], 0)
                self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')
                if fault == 'missing':
                    self.assertFalse((r / 'control/result.json').exists())
                    self.assertEqual(audit.load(r / 'control/call.json')['call']['signal'], 'SIGKILL')

    def test_independent_command_evidence(self):
        def damaged(repo, r, req):
            call = self.fixture(repo, r, req)
            for ext in (('json', 'stdout', 'stderr') if part == 'all' else (part,)):
                path = r / f'evidence/commands/{stem}.{ext}'
                path.unlink()
                if corrupt:
                    data.write(path, b'broken')
            return call

        with patch.object(evidence, 'invoke', damaged):
            for stem in ('001', '002', '003', '004'):
                for part in ('json', 'stdout', 'stderr', 'all'):
                    for corrupt in ((False,) if part == 'all' else (False, True)):
                        with self.subTest(stem=stem, part=part, corrupt=corrupt):
                            _, rows = self.execute(2)
                            self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')
                            for name, number in (('check', '003'), ('build', '004')):
                                row = rows[name]
                                damaged_stage = stem == number
                                meta = not damaged_stage or part in ('stdout', 'stderr')
                                report = not damaged_stage or part == 'stderr'
                                self.assertEqual(row['status'], 'fail' if damaged_stage else 'pass')
                                self.assertEqual(row['errorSource'], 'evidence' if damaged_stage else None)
                                self.assertEqual(row['command'], f'evidence/commands/{number}.json' if meta else None)
                                self.assertEqual(row['exit'], 0 if meta else None)
                                self.assertEqual(row['diagnostics'], [] if report else None)
                                self.assertIs(row['success'], True if report else None)

    def test_declared_attempts_without_logs(self):
        def damaged(repo, r, req):
            call = self.fixture(repo, r, req)
            folder = r / 'evidence/commands'
            if missing == '004':
                for path in folder.glob('004.*'):
                    path.unlink()
            else:
                shutil.rmtree(folder)
                if missing == 'empty':
                    folder.mkdir()
            if lost:
                (r / 'control' / lost).unlink()
            return call

        with patch.object(evidence, 'invoke', damaged):
            for missing in ('directory', 'empty', '004'):
                for lost in (None, 'result.json', 'adapter.stdout'):
                    with self.subTest(missing=missing, lost=lost):
                        _, rows = self.execute(2)
                        self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')
                        for name in ('check', 'build'):
                            row = rows[name]
                            if missing == '004' and name == 'check':
                                self.assertEqual(row['status'], 'pass')
                                self.assertEqual(row['exit'], 0)
                                continue
                            self.assertEqual(row['status'], 'fail')
                            self.assertEqual(row['errorSource'], 'evidence')
                            for field in ('command', 'exit', 'success', 'diagnostics', 'bytes', 'output'):
                                self.assertIsNone(row[field])
            self.fault, missing, lost = 'syntax', 'directory', 'result.json'
            _, rows = self.execute(2)
            self.assertEqual(rows['check']['status'], 'fail')
            self.assertEqual(rows['build']['status'], 'skipped')

    def test_foreign_receipt_cannot_declare_build(self):
        first, _ = self.execute()
        self.fault = 'syntax'

        def mixed(repo, r, req):
            call = self.fixture(repo, r, req)
            obj = audit.load(first / 'control' / filename)
            obj['runId'] = req['runId']
            obj[field] = value
            path = r / 'control' / filename
            path.unlink()
            data.write(path, data.encode(obj))
            return call

        with patch.object(evidence, 'invoke', mixed):
            for filename in ('adapter.stdout', 'result.json'):
                for field, value in (('runId', first.name), ('schema', 'm1.v2'), ('action', 'check')):
                    with self.subTest(filename=filename, field=field):
                        _, rows = self.execute(2)
                        self.assertEqual(rows['check']['exit'], 1)
                        self.assertEqual(rows['build']['status'], 'skipped')
                        result = rows['reproducibility']
                        self.assertEqual(result['errorSource'], 'evidence')
                        self.assertIn(filename, result['reason'])
                        self.assertIn(field, result['reason'])
                        self.assertNotIn('004', result['reason'])

    def test_command_after_failure(self):
        def inconsistent(repo, r, req):
            call = self.fixture(repo, r, req)
            path = r / 'evidence/commands/003.json'
            meta = audit.load(path)
            path.unlink()
            data.write(path, data.encode(dict(meta, exit=None, signal='SIGINT')))
            return call

        with patch.object(evidence, 'invoke', inconsistent):
            r, rows = self.execute(2)
        self.assertIn('after failure', rows['reproducibility']['reason'])
        self.assertEqual(rows['check']['status'], 'interrupted')
        self.assertEqual(rows['build']['status'], 'pass')
        # A matching inventory cannot legitimize the old false "skipped" row.
        build = rows['build']
        build.update(command=None, exit=None, success=None, diagnostics=None, output=None, bytes=None)
        audit.status(build, 'skipped', 'not executed')
        path = r / 'evidence/build.json'
        path.unlink()
        data.write(path, data.encode(build))
        (r / 'handoff.json').unlink()
        data.write(r / 'handoff.json', data.encode(evidence.handoff(r)))
        with self.assertRaisesRegex(ValueError, 'build'):
            evidence.verify(self.repo, r)

    def test_recover_abnormal_commands(self):
        def damaged(repo, r, req):
            call = self.fixture(repo, r, req)
            (r / 'evidence/commands/001.stderr').unlink()
            if self.fault in ('syntax', 'launch'):
                (r / 'evidence/commands/003.stderr').unlink()
            if self.fault == 'signal':
                (r / 'control/result.json').unlink()
                for ext in ('json', 'stdout', 'stderr'):
                    (r / f'evidence/commands/003.{ext}').unlink()
            return call

        with patch.object(evidence, 'invoke', damaged):
            self.fault = 'syntax'
            _, rows = self.execute(2)
            self.assertEqual(rows['check']['diagnostics'], [ERROR])
            self.assertEqual(rows['check']['exit'], 1)
            self.assertEqual(rows['check']['errorSource'], 'evidence')
            self.assertEqual(rows['build']['status'], 'skipped')
            self.fault = 'launch'
            _, rows = self.execute(2)
            self.assertIn('missing CLI', rows['check']['reason'])
            self.assertEqual(rows['build']['status'], 'skipped')
            self.fault = 'signal'
            self.stop_signal = 'SIGKILL'
            _, rows = self.execute(2)
            self.assertEqual(rows['check']['status'], 'fail')
            self.assertEqual(rows['build']['status'], 'interrupted')
            self.assertEqual(rows['build']['reason'], 'SIGKILL')

    def test_interrupted_wait(self):
        def interrupted(repo, r, req):
            self.fixture(repo, r, req)
            for name in ('adapter.stdout', 'adapter.stderr', 'result.json'):
                (r / 'control' / name).unlink()
            with patch.object(evidence.subprocess, 'run', side_effect=KeyboardInterrupt):
                return INVOKE(repo, r, req)

        with patch.object(evidence, 'invoke', interrupted):
            for self.fault in ('', 'syntax'):
                with self.subTest(fault=self.fault):
                    r, rows = self.execute(2)
                    facts = audit.load(r / 'control/call.json')
                    self.assertIsNone(facts['call'])
                    self.assertEqual(facts['errors'], ['KeyboardInterrupt()'])
                    self.assertFalse((r / 'control/result.json').exists())
                    self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')
                    self.assertEqual(rows['outputs']['status'], 'fail')
                    self.assertEqual(rows['check']['command'], 'evidence/commands/003.json')
                    if self.fault == 'syntax':
                        self.assertEqual(rows['check']['exit'], 1)
                        self.assertEqual(rows['check']['diagnostics'], [ERROR])
                        self.assertEqual(rows['build']['status'], 'skipped')
                    else:
                        self.assertEqual(rows['build']['command'], 'evidence/commands/004.json')
                        for key in ('check', 'build'):
                            self.assertEqual(rows[key]['status'], 'pass')
                            self.assertEqual(rows[key]['exit'], 0)
                            self.assertEqual(rows[key]['diagnostics'], [])

    def test_unpromoted_stage(self):
        def leftover(repo, r, req):
            call = self.fixture(repo, r, req)
            if target is None:
                (r / 'stage').mkdir()
            else:
                (r / 'stage').symlink_to(target)
            return call

        with patch.object(evidence, 'invoke', leftover):
            for target in (None, self.repo, self.root / 'absent'):
                _, rows = self.execute(2)
                self.assertEqual(rows['outputs']['status'], 'fail')
                self.assertEqual(rows['outputs']['fragments'], ['stage', 'product'])

    def test_diagnostics(self):
        warning = dict(ERROR, severity='warning', line=1, column=2, extension={'n': 3})
        for item in (ERROR, dict(warning, code=3), dict(warning, line=False),
                     dict(warning, target=1), dict(warning, severity='other'),
                     dict(warning, code=''), dict(warning, column=0), dict(warning, file='')):
            with self.subTest(item=item), self.assertRaises(ValueError):
                audit.report(None, {}, 'check', dict(exit=0),
                             data.encode(dict(success=True, diagnostics=[item], bytes=4)))
        row = dict(exit=0)
        audit.report(None, {}, 'check', row,
                     data.encode(dict(success=True, diagnostics=[warning], bytes=4)))
        self.assertEqual(row['diagnostics'], [warning])
        usage = dict(ERROR, code='USAGE', file='')
        row = dict(exit=2)
        audit.report(None, {}, 'check', row,
                     data.encode(dict(success=False, diagnostics=[usage])))
        self.assertEqual(row['diagnostics'], [usage])
        with self.assertRaises(ValueError):
            audit.report(None, {}, 'check', dict(exit=1),
                         data.encode(dict(success=False, diagnostics=[warning])))

    def test_exit_attribution(self):
        self.fault = 'syntax'

        def mismatch(repo, r, req):
            call = self.fixture(repo, r, req)
            result = audit.load(r / 'control/result.json')
            result.update(exit=2, errorSource='adapter')
            for name in ('adapter.stdout', 'result.json'):
                path = r / 'control' / name
                path.unlink()
                data.write(path, data.encode(result))
            return dict(call, exit=2)

        with patch.object(evidence, 'invoke', mismatch):
            _, rows = self.execute(2)
        self.assertEqual(rows['check']['exit'], 1)
        self.assertEqual(rows['check']['diagnostics'], [ERROR])
        self.assertEqual(rows['reproducibility']['errorSource'], 'evidence')

    def test_stream_failure(self):
        write = data.write
        process = SimpleNamespace(returncode=-15, stdout=b'out', stderr=b'err')

        def invoke(repo, r, req):
            with patch.object(evidence.subprocess, 'run', return_value=process):
                return INVOKE(repo, r, req)

        def fail(path, raw):
            if (path.parent.name == 'control' and path.name == key) or (
                    unavailable and path.name == 'failure.json'):
                raise OSError('disk full')
            write(path, raw)

        for key, unavailable in [('adapter.stdout', False), ('adapter.stderr', False),
                                 ('adapter.stdout', True)]:
            out, err = io.StringIO(), io.StringIO()
            with patch.object(evidence, 'invoke', invoke), patch.object(data, 'write', fail), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = evidence.main(dict(action='doctor', mode=None, enhanced=False, mermaid=False,
                                          peer=None, run=None))
            self.assertEqual(code, 2)
            uid = out.getvalue().strip()
            folder = self.outside / uid
            facts = audit.load(self.root / uid / 'control/call.json')
            self.assertEqual(facts['call']['signal'], 'SIGTERM')
            info = data.decode(err.getvalue().splitlines()[-1].encode())
            self.assertEqual(info['call'], facts['call'])
            self.assertIn('control/' + key, info['missing'])
            self.assertIn('handoff.json', info['missing'])
            if unavailable:
                self.assertIn('failure evidence unavailable', err.getvalue())
            else:
                self.assertEqual(audit.load(folder / 'failure.json'), info)
                self.assertEqual(data.read(folder / 'adapter.stdout'), b'out')
                self.assertEqual(data.read(folder / 'adapter.stderr'), b'err')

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
