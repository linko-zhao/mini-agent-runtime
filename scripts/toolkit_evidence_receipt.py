"""Independent C04 receipt and CLI stream checks. Never import the adapter."""
from datetime import datetime
import os
import re
import signal
import sys

import toolkit_evidence_inputs as io

PROJECT = 'tools/learning-toolkit'
ADAPTER = 'scripts/toolkit_adapter.py'
LOCK = 'e56653c6fe445afbef4c7adf7786d7deb6368acfd3808204a3bf148dc6273930'
SCHEMA = 'm1.v1'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(a, b, message):
    require(io.encode(a) == io.encode(b), message)


def load(path):
    data = io.read(path)
    obj = io.decode(data)
    require(io.encode(obj) == data, f'noncanonical {path}')
    return obj


def tool_files(repo):
    project = repo / PROJECT
    locks = [io.file_info(k, io.read(project / k))
             for k in ('package-lock.json', 'package.json', 'toolkit.lock.json')]
    require(locks[-1]['sha256'] == LOCK, 'toolkit lock')
    lock = io.decode(io.read(project / 'toolkit.lock.json'))
    for key, sha in lock['files'].items():
        require(io.file_info(key, io.read(project / key))['sha256'] == sha, key)
    author = lock['authoring']
    require(io.file_info(author['path'], io.read(project / author['path']))['sha256']
            == author['sha256'], 'authoring')
    return dict(locks=locks, adapter=io.file_info(ADAPTER, io.read(repo / ADAPTER)))


def cli(repo):
    return str(repo / PROJECT / 'node_modules/.bin/learning-toolkit')


def runtime(repo, actual, mermaid):
    lock = io.decode(io.read(repo / PROJECT / 'toolkit.lock.json'))
    env = lock['environment']
    expected = {k: env[k] for k in ('os', 'python', 'node', 'npm', 'mermaidCli', 'puppeteer')}
    expected.update(arch='x86_64', cli=lock['cliVersion'], lds=lock['lds']['version'],
                    chromium=None, sandbox=None, browserSha256=None, fonts={}, libraries={})
    require(set(actual) == {'paths', 'cache', 'permissions', 'runtime'}, 'actual')
    for key in ('paths', 'cache', 'permissions'):
        require(isinstance(actual[key], dict) and all(isinstance(v, str) for v in actual[key].values()), key)
    require(actual['paths']['cli'] == cli(repo), 'paths.cli')
    observed = actual['runtime']
    expected.update(timezone='UTC', locale='C.UTF-8')
    if mermaid:
        font = env['font']
        libs = observed['libraries']
        require(isinstance(libs, dict) and libs and all(
            re.fullmatch(r'.+ [a-f0-9]{64}', v) for v in libs.values()), 'libraries')
        expected.update(chromium=env['browser']['version'], sandbox=True, libraries=libs,
                        browserSha256=env['browser']['executableSha256'],
                        fonts={font['name']: font['version'] + ' ' + font['sha256']})
    same(observed, expected, 'runtime')
    return observed


def adapter_args(repo, req):
    args = [sys.executable, '-B', str(repo / ADAPTER), req['action']]
    if req['action'] == 'doctor':
        return args + (['--mermaid'] if req['mermaid'] else [])
    args += ['--input', 'source/content.md']
    if req['render']:
        args += ['--render', 'source/render.json']
    args += ['--mode', req['mode']]
    if req['target']:
        args += ['--output', req['target']]
    return args


def commands(repo, req):
    exe = cli(repo)
    yield 'version', [exe, '--version']
    yield 'help', [exe, '--help']
    if req['action'] != 'doctor':
        args = ['source/content.md', '--resource-root', 'source', '--mode', req['mode']]
        if req['render']:
            args += ['--render', 'source/render.json']
        args += ['--json']
        yield 'check', [exe, 'check', *args]
        if req['action'] == 'build':
            yield 'build', [exe, 'build', *args, '-o', stage(req)]


def stage(req):
    return req['target'].replace('product/', 'stage/', 1)


def status(record, state, reason='', source=None):
    record.update(status=state, reason=reason, errorSource=source)


def signal_name(number):
    try:
        return signal.Signals(number).name
    except ValueError:
        if signal.SIGRTMIN < number < signal.SIGRTMAX:
            return f'SIGRTMIN+{number - signal.SIGRTMIN}'
        return f'SIG{number}'


SIGNAL_NAMES = {signal_name(n) for n in range(1, signal.NSIG)}


def command_meta(r, path, name, args):
    meta = load(r / path)
    require(meta['stage'] == name and meta['argv'] == args and meta['cwd'] == str(r), path)
    started = meta['startedAt']
    require(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)', started), path)
    datetime.fromisoformat(started)
    require(type(meta['durationMs']) is int and meta['durationMs'] >= 0, path)
    code, sig, error = meta['exit'], meta['signal'], meta['launchError']
    require(sum(x is not None for x in (code, sig, error)) == 1, path)
    if sig is not None:
        require(sig in SIGNAL_NAMES, path)
    elif error is not None:
        require(isinstance(error, str) and error, path)
    else:
        require(type(code) is int and code >= 0, path)
    return meta


def command_streams(r, path, meta):
    for stream in ('stderr', 'stdout'):
        rel = path[:-4] + stream
        data = io.read(r / rel)
        same(meta[stream], io.file_info(rel, data), rel)
    return data


def report(r, req, name, row, data):
    parsed = io.decode(data)
    ok = row['exit'] == 0
    require(parsed['success'] is ok and isinstance(parsed['diagnostics'], list)
            and all(isinstance(x, dict) for x in parsed['diagnostics']), name)
    fields = {'success', 'diagnostics'}
    if ok:
        fields.add('bytes')
        if name == 'build':
            fields.add('output')
    require(set(parsed) == fields, 'CLI report fields')
    diagnostics = parsed['diagnostics']
    for item in diagnostics:
        require(item['severity'] in ('error', 'warning')
                and isinstance(item['file'], str) and (item['file'] or item.get('code') == 'USAGE')
                and all(isinstance(item[k], str) and item[k] for k in ('code', 'message'))
                and ('line' in item) == ('column' in item)
                and ('line' in item or 'target' in item)
                and all(isinstance(item[k], str) for k in ('target', 'hint') if k in item)
                and all(type(item[k]) is int and item[k] > 0
                        for k in ('line', 'column') if k in item), 'diagnostic fields')
    require(any(d['severity'] == 'error' for d in diagnostics) == (not ok), 'diagnostic severity')
    size = parsed.get('bytes')
    require((type(size) is int and size >= 0) if ok else size is None, 'bytes')
    output = stage(req) if ok and name == 'build' else None
    require(parsed.get('output') == (str(r / output) if output else None), 'output')
    row.update(success=ok, diagnostics=parsed['diagnostics'], bytes=size, output=output)


def logs(repo, r, req, rows):
    # Derive the attempted prefix from disk, independently of result.json.
    plan = list(commands(repo, req))
    directory = r / 'evidence/commands'
    io._directory(directory)
    paths, files = [], set()
    failure = None
    for index, (name, args) in enumerate(plan, 1):
        stem = f'{index:03}'
        if not any(os.path.lexists(directory / (stem + ext))
                   for ext in ('.json', '.stdout', '.stderr')):
            break
        require(not failure, 'command after failure')
        path = f'evidence/commands/{stem}.json'
        paths.append(path)
        files.update(stem + ext for ext in ('.json', '.stdout', '.stderr'))
        row = rows.get(name)
        if row is not None:
            status(row, 'fail', 'incomplete command evidence', 'evidence')
        m = command_meta(r, path, name, args)
        code = m['exit']
        if row is not None:
            row.update(command=path, exit=code)
        data = command_streams(r, path, m)
        reason = m['signal'] or m['launchError'] or f'{name} exit {code}'
        if name in ('version', 'help'):
            good = (data.strip() == b'1.0.0' if name == 'version' else
                    all(t in data.decode() for t in ('Learning Toolkit 1.0.0 · LDS 0.3.0',
                                                     'learning-toolkit check', 'learning-toolkit build')))
            if code != 0 or not good:
                failure = ('adapter', 2)
            continue
        status(row, 'interrupted' if m['signal'] else 'fail', reason, 'adapter')
        if code not in (0, 1, 2):
            failure = ('adapter', 2)
            continue
        try:
            report(r, req, name, row, data)
        except (KeyError, TypeError, ValueError, AttributeError):
            failure = ('adapter', 2)
            status(row, 'fail', 'invalid CLI JSON or output', 'adapter')
            continue
        if code:
            failure = ('toolkit', code)
            status(row, 'fail', reason, 'toolkit')
        else:
            status(row, 'pass')
    require(files == {f['path'] for f in io.inventory(directory)}, 'command inventory')
    if len(paths) < len(plan) and not failure:
        failure = ('adapter', 2)
    return paths, failure or (None, 0)


def product(r, req, rows, files):
    actual = io.inventory(r / 'product')
    same(actual, files, 'product files')
    by_path = {f['path']: f['sha256'] for f in actual}
    target = req['target']
    entry = target
    if req['mode'] == 'single':
        require(list(by_path) == ['lesson.html'], 'single')
    else:
        entry += '/index.html'
        hidden = 'lesson/.learning-toolkit.json'
        require(hidden in by_path and 'lesson/index.html' in by_path and
                all(p.startswith('lesson/') for p in by_path), 'directory')
        manifest = io.decode(io.read(r / 'product' / hidden))
        require(set(manifest) == {'format', 'files'} and manifest['format'] == 'learning-toolkit/directory-v1', 'format')
        same(manifest['files'], {p[7:]: v for p, v in by_path.items() if p != hidden}, 'hidden files')
    total = sum(f['size'] for f in actual)
    require(rows['build']['bytes'] == total, 'product bytes')
    rows['outputs'].update(target=target, entry=entry, files=actual, totalBytes=total,
                           inventoryDigest=io.digest(actual))
    status(rows['outputs'], 'pass')


def receipt(repo, r, req, after, rows, call):
    # Waiting for the adapter can be interrupted after it has written command logs.
    paths, expected = logs(repo, r, req, rows)
    require(call, 'missing adapter invocation record')
    require(call['argv'] == adapter_args(repo, req) and call['cwd'] == str(r), 'adapter invocation')
    result = load(r / 'control/result.json')
    same(io.decode(io.read(r / 'control/adapter.stdout')), result, 'adapter stdout')
    stderr = io.read(r / 'control/adapter.stderr')
    for k in ('schema', 'runId', 'action'):
        same(req[k], result[k], k)
    code, source = result['exit'], result['errorSource']
    same(paths, result['commands'], 'command order')
    require(call['signal'] is None and call['launchError'] is None and type(code) is int
            and type(call['exit']) is int and call['exit'] == code, 'process exit')
    reason = result['reason']
    require(isinstance(reason, str) and bool(reason) == bool(code), 'reason')
    if (source, code) != expected:
        # A later adapter error must also be present in its independent stderr.
        require((source, code) == ('adapter', 2) and stderr == (reason + '\n').encode(),
                'result exit')
    same(result['sourceAfter'], rows['inputs']['sourceAfter'], 'sourceAfter')
    require(code == 0 and req['action'] == 'build' or result['files'] == [], 'unexpected files')
    env = rows['environment']
    env['actual'] = result['environment']
    if env['actual'] is None:
        require(source == 'adapter' and not rows['check']['command'], 'missing environment')
        status(env, 'fail', reason, source)
    else:
        runtime(repo, env['actual'], req['mermaid'])
        status(env, 'pass')
    if code == 0:
        require(not os.path.lexists(r / 'stage'), 'unexpected stage')
    if code == 0 and req['action'] == 'build':
        product(r, req, rows, result['files'])
    else:
        require(not os.path.lexists(r / 'product'), 'unexpected product')
    same(result['after'], after['local'], 'after')
    return result
