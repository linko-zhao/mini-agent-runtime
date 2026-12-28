"""Explicit C04 entry point. Run once per isolated, externally frozen request."""
import base64
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import time
import unicodedata
import uuid

REPO = Path(__file__).resolve().parents[1]
PROJECT = REPO / 'tools/learning-toolkit'
CLI = PROJECT / 'node_modules/.bin/learning-toolkit'
LOCK_SHA = 'e56653c6fe445afbef4c7adf7786d7deb6368acfd3808204a3bf148dc6273930'
REQUEST = Path('control/request.json')
RESULT = Path('control/result.json')
LOCK = Path('adapter.lock')
LOGS = Path('evidence/commands')
SOURCE = Path('source')
STAGE = Path('stage')
TEMP = Path('tmp')
PRODUCT = Path('product')
BASE_ENV = dict(PATH='/usr/bin:/bin', LC_ALL='C.UTF-8', TZ='UTC')


def require(value, message):
    if not value:
        raise ValueError(str(message))


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(',', ':')).encode()


def decode(data):
    def invalid(value):
        raise ValueError(f'invalid number {value}')

    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), 'duplicate key')
        return dict(pairs)

    obj = json.loads(data.decode(), parse_float=invalid, parse_constant=invalid,
                     object_pairs_hook=unique)
    encode(obj)  # reject unpaired surrogates
    return obj


def relative(path):
    require(path == unicodedata.normalize('NFC', path) and '\\' not in path and
            all(p not in ('', '.', '..') for p in path.split('/')) and
            not any(unicodedata.category(c) == 'Cc' for c in path), path)
    path.encode()
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record(path, data):
    return dict(path=str(path), size=len(data), sha256=digest(data))


def mode(path):
    return f'{stat.S_IMODE(path.lstat().st_mode):04o}'


def ordinary(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, path)
    return path


def directory(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode), path)
    return info.st_dev, info.st_ino


def stable(path):
    s = path.lstat()
    return s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def scan(root, *, repository=False, frozen=False):
    entries = []

    def visit(path):
        before = stable(path)
        name = relative(path.relative_to(root).as_posix()) if path != root else None
        bits = before[2]
        if frozen:
            require(not bits & 0o222, f'writable source: {path}')
        if stat.S_ISDIR(bits):
            kind = 'dir'
            item = dict(path=name, size=None, sha256=None)
            for child in path.iterdir():
                if not (repository and path == root and child.name == '.git'):
                    visit(child)
        elif repository and stat.S_ISLNK(bits):
            kind = 'symlink'
            item = record(name, os.readlink(bytes(path)))
        else:
            kind = 'file'
            require(stat.S_ISREG(bits), path)
            if not repository:
                ordinary(path)
            with path.open('rb') as stream:
                item = dict(path=name, size=before[3],
                            sha256=hashlib.file_digest(stream, 'sha256').hexdigest())
        require(before == stable(path), f'unstable: {path}')
        if repository and name:
            entries.append(dict(item, type=kind, mode=f'{stat.S_IMODE(bits):04o}'))
        elif kind == 'file':
            entries.append(item)

    directory(root)
    visit(root)
    return sorted(entries, key=lambda entry: entry['path'])


def git(*args, detached=False):
    env = dict(BASE_ENV, LC_ALL='C', GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1',
               GIT_NO_LAZY_FETCH='1')
    proc = subprocess.run(['git', *args], cwd=REPO, env=env, capture_output=True)
    if detached and proc.returncode == 1:
        return None
    proc.check_returncode()
    return proc.stdout


def snapshot(watch, prefix=None):
    require(type(watch) is list and watch == sorted(set(map(relative, watch))), 'watch')
    entries = scan(REPO, repository=True)
    index = git('ls-files', '--stage', '-z')
    status = git('status', '--porcelain=v1', '-z', '-uall', '--ignored=matching')
    if prefix:
        write(Path(f'evidence/{prefix}.index'), index)
        write(Path(f'evidence/{prefix}.status'), status)
    ref = git('symbolic-ref', '-q', 'HEAD', detached=True)
    refs = git('for-each-ref', '--format=%(refname) %(objectname)').decode()
    return dict(rootMode=mode(REPO), entries=entries, watch=watch,
                absent=sorted(set(watch).difference(f['path'] for f in entries)),
                head=git('rev-parse', 'HEAD').decode().rstrip('\n'),
                headRef=ref.decode().rstrip('\n') if ref else None,
                refs=dict(line.split(' ') for line in refs.split('\n') if line),
                indexSha256=digest(index), gitStatus=base64.b64encode(status).decode())


def promote(source, target):
    # Linux renameat2 with RENAME_NOREPLACE, including for empty directories.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.renameat2(-100, bytes(source), -100, bytes(target), 1):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(target))
    fd = os.open(target.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def prepare(path, data):
    directory(path.parent)
    pending = path.with_name('.' + path.name + '.' + uuid.uuid4().hex)
    with pending.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fchmod(stream.fileno(), 0o400)
        os.fsync(stream.fileno())
    return pending


def write(path, data):
    promote(prepare(path, data), path)


def acquire(root):
    parent = os.environ['TOOLKIT_RUN_ROOT']
    require(str(root.parent) == parent and root != Path('/') and
            str(uuid.UUID(root.name, version=4)) == root.name, 'unauthorized run root')
    require(REPO not in root.parents and root not in REPO.parents and root != REPO,
            'repository collision')
    for key in ('PUPPETEER_CACHE_DIR', 'npm_config_cache', 'PUPPETEER_EXECUTABLE_PATH'):
        if os.environ.get(key):
            cache = Path(os.environ[key]).resolve()
            require(not root.is_relative_to(cache) and not cache.is_relative_to(root), key)
    require(set(root.iterdir()) == {root / p for p in ('control', 'source', 'evidence')},
            'run root must be fresh')
    dirs = {p: directory(p) for p in (root, REQUEST.parent, SOURCE, LOGS.parent)}
    ordinary(REQUEST)
    require(not os.path.lexists(RESULT) and not os.path.lexists(LOGS), 'run already used')
    token = encode(dict(pid=os.getpid(), nonce=uuid.uuid4().hex))
    write(LOCK, token)
    owner = stable(LOCK)

    def guard():
        require(Path.cwd() == root and all(directory(p) == i for p, i in dirs.items())
                and stable(LOCK) == owner and ordinary(LOCK).read_bytes() == token,
                'run ownership changed')

    return dirs, guard


def request(argv):
    raw = ordinary(REQUEST).read_bytes()
    req = decode(raw)
    require(raw == encode(req) and set(req) == set(
        'schema runId action mermaid mode render target origin files before'.split()), 'request')
    require(req['schema'] == 'm1.v1' and req['runId'] == Path.cwd().name and
            type(req['mermaid']) is bool and type(req['files']) is list, 'identity')
    action = req['action']
    require(argv and argv[0] == action, 'action mismatch')
    if action == 'doctor':
        require(argv[1:] == (['--mermaid'] if req['mermaid'] else []) and
                all(req[k] is None for k in ('mode', 'render', 'target', 'origin'))
                and req['files'] == [], 'doctor arguments')
    else:
        require(action in ('check', 'build') and req['mode'] in ('single', 'directory')
                and req['render'] in (None, 'render.json'), 'mode or render')
        expected = {'--input': 'source/content.md', '--mode': req['mode']}
        if req['render']:
            expected['--render'] = 'source/render.json'
        target = None
        if action == 'build':
            target = 'product/lesson' + ('.html' if req['mode'] == 'single' else '')
            expected['--output'] = target
        require(req['target'] == target and len(argv) == 1 + 2 * len(expected)
                and dict(zip(argv[1::2], argv[2::2])) == expected, 'argument mismatch')
    return req


def origin(req):
    if req['action'] == 'doctor':
        return
    obj = req['origin']
    keys = 'repository baseCommit archiveCommit recordCommit resourceRoot lessonId candidateId kind'.split()
    require(set(obj) == set(keys + ['manifest']) and all(
        type(obj[k]) is str and obj[k].strip() for k in keys), 'origin')
    require(obj['kind'] in ('historical', 'new'), 'origin kind')
    relative(obj['resourceRoot'])
    for key in ('baseCommit', 'archiveCommit', 'recordCommit'):
        require(re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', obj[key]) and
                git('cat-file', '-t', obj[key]) == b'commit\n', key)
    manifest = obj['manifest']
    path = relative(manifest['path'])
    data = git('show', obj['recordCommit'] + ':' + path)
    require(encode(record(path, data)) == encode(manifest), 'origin manifest')
    if obj['kind'] == 'new':
        require(obj['candidateId'] == digest(encode(dict(files=req['files'], schema='candidate.v1'))),
                'candidate identity')


def installation():
    base = PROJECT / 'node_modules/learning-toolkit'
    require(PROJECT.resolve() == PROJECT and base.resolve() == base and
            CLI.parent.resolve() == CLI.parent and CLI.resolve() == base / 'dist/cli.js'
            and os.access(CLI, os.X_OK), 'local CLI')
    raw = ordinary(PROJECT / 'toolkit.lock.json').read_bytes()
    require(digest(raw) == LOCK_SHA, 'toolkit.lock.json')
    lock = decode(raw)
    spec = lock['authoring']
    for name, sha in {**lock['files'], spec['path']: spec['sha256']}.items():
        path = PROJECT / name
        require(path.resolve() == path and digest(ordinary(path).read_bytes()) == sha, path)
    pkg = next(a for a in lock['release']['assets'] if a['name'].endswith('.tgz'))
    archive = ordinary(PROJECT / pkg['name'])
    require(digest(archive.read_bytes()) == pkg['sha256'], archive)
    with tarfile.open(archive) as tar:
        names = set()
        for member in tar:
            name = member.name.removeprefix('package/')
            names.add(name)
            path = base / name
            require(path.resolve() == path and
                    ordinary(path).read_bytes() == tar.extractfile(member).read(), path)
        require(names == {item['path'] for item in scan(base)}, 'installed package')
    versions = {}
    for name, item in decode((PROJECT / 'package-lock.json').read_bytes())['packages'].items():
        if not name:
            continue
        path = PROJECT / name / 'package.json'
        if item.get('optional') and not os.path.lexists(path.parent):
            continue
        require(path.resolve() == path, path)
        version = decode(ordinary(path).read_bytes())['version']
        require(version == item['version'], path)
        versions[name] = version
    return lock['environment'], versions


def probe(env, label, *args):
    proc = subprocess.run(args, env=env, capture_output=True)
    write(TEMP / (label + '.stdout'), proc.stdout)
    write(TEMP / (label + '.stderr'), proc.stderr)
    proc.check_returncode()
    return proc.stdout.decode().strip()


def browser(env, actual, pins):
    browser_pin = pins['browser']
    if 'PUPPETEER_EXECUTABLE_PATH' in os.environ:
        path = Path(os.environ['PUPPETEER_EXECUTABLE_PATH'])
    else:
        cache = Path(os.environ['PUPPETEER_CACHE_DIR'])
        require(cache.is_absolute(), 'browser cache')
        path, = cache.glob('chrome-headless-shell/linux-' + browser_pin['version'] +
                           '/chrome-headless-shell-linux64/chrome-headless-shell')
        actual['cache']['browser'] = str(cache)
    require(path.is_absolute() and path.resolve() == path and os.access(path, os.X_OK)
            and digest(ordinary(path).read_bytes()) == browser_pin['executableSha256'], path)
    env['PUPPETEER_EXECUTABLE_PATH'] = str(path)
    version = probe(env, 'chrome', path, '--version').split()[-1]
    require(version == browser_pin['version'], 'browser version')
    libs = probe(env, 'libraries', 'ldd', path)
    require('not found' not in libs, 'missing browser library')
    paths = re.findall(r'^\s*(?:\S+ => )?(/\S+) \(', libs, re.M)
    require(paths, 'browser libraries')
    packages = probe(env, 'packages', 'dpkg-query', '-W', '-f=${Package} ${Version}\\n')
    versions = dict(line.split() for line in packages.splitlines())
    owners = probe(env, 'owners', 'dpkg-query', '-S', *[str(Path(p).resolve()) for p in paths])
    libraries = {}
    for line in owners.splitlines():
        package, file = line.split(': ', 1)
        lib = Path(file)
        libraries[lib.name] = versions[package.split(':')[0]] + ' ' + digest(lib.read_bytes())
    pin = pins['font']
    font = Path(probe(env, 'font', 'fc-match', '-f', '%{file}', 'Noto Sans CJK SC:lang=zh'))
    require(versions[pin['name']] == pin['version'] and digest(font.read_bytes()) == pin['sha256'],
            'font mismatch')
    sample = (TEMP / 'probe.html').absolute()
    write(sample, b'<p>probe-ok</p>')
    html = probe(env, 'sandbox', path, '--user-data-dir=' + str(TEMP.absolute() / 'profile'),
                 '--dump-dom', sample.as_uri())
    require('probe-ok' in html, 'sandbox local file probe')
    actual['runtime'].update(chromium=version, browserSha256=browser_pin['executableSha256'],
                             sandbox=True, libraries=libraries,
                             fonts={pin['name']: pin['version'] + ' ' + pin['sha256']})
    actual['paths'].update(browser=str(path), font=str(font))
    actual['permissions'].update(browser=mode(path), font=mode(font))


def command(result, env, stage, args):
    argv = [str(CLI), *args]
    prefix = LOGS / f"{len(result['commands']) + 1:03d}"
    started = datetime.datetime.now(datetime.UTC).isoformat()
    start = time.monotonic_ns()
    stdout = stderr = b''
    code = killed = error = None
    try:
        proc = subprocess.run(argv, env=env, capture_output=True)
        stdout, stderr = proc.stdout, proc.stderr
        if proc.returncode < 0:
            killed = signal.Signals(-proc.returncode).name
        else:
            code = proc.returncode
    except OSError as exc:
        error = str(exc)
    metadata = dict(stage=stage, cwd=str(Path.cwd()), startedAt=started, argv=argv,
                    durationMs=(time.monotonic_ns() - start) // 1000000,
                    exit=code, signal=killed, launchError=error)
    for key, data in [('stdout', stdout), ('stderr', stderr)]:
        path = prefix.with_suffix('.' + key)
        write(path, data)
        metadata[key] = record(path, data)
    log = prefix.with_suffix('.json')
    write(log, encode(metadata))
    result['commands'].append(str(log))
    require(code in (0, 1, 2), error or killed or f'unexpected exit {code}')
    if stage in ('version', 'help'):
        require(code == 0, f'{stage} failed')
        return stdout.decode().strip()
    obj = decode(stdout)
    require(type(obj) is dict and obj['success'] is (code == 0)
            and type(obj['diagnostics']) is list
            and all(type(d) is dict for d in obj['diagnostics']), 'CLI JSON')
    if code:
        require(obj.get('output') is None and obj.get('bytes') is None, 'invalid failure JSON')
        result.update(exit=code, errorSource='toolkit', reason=f'{stage} failed')
        return None
    require(type(obj.get('bytes')) is int and obj['bytes'] >= 0, 'CLI bytes')
    if stage == 'check':
        require('output' not in obj, 'unexpected check output')
    return obj


def environment(result, mermaid):
    pins, versions = installation()
    node = Path(shutil.which('node')).resolve()
    npm = node.with_name('npm')
    home = str(TEMP.absolute())
    env = dict(BASE_ENV, HOME=home, TMPDIR=home, PATH=f"{node.parent}:/usr/bin:/bin",
               npm_config_offline='true', PUPPETEER_EXECUTABLE_PATH=home + '/disabled')
    os_info = platform.freedesktop_os_release()
    arch = platform.machine()
    runtime = dict(os=f"{os_info['NAME'].split()[0]} {os_info['VERSION_ID']} {arch}",
                   arch=arch, python=platform.python_version(),
                   node=probe(env, 'node', node, '--version').removeprefix('v'),
                   npm=probe(env, 'npm', npm, '--version'),
                   mermaidCli=versions['node_modules/@mermaid-js/mermaid-cli'],
                   puppeteer=versions['node_modules/puppeteer'],
                   chromium=None, browserSha256=None, sandbox=None,
                   fonts={}, libraries={}, locale=env['LC_ALL'], timezone=env['TZ'])
    for key in ('os', 'python', 'node', 'npm', 'mermaidCli', 'puppeteer'):
        require(runtime[key] == pins[key], f'{key} mismatch')
    actual = dict(runtime=runtime, paths=dict(cli=str(CLI), node=str(node), npm=str(npm)),
                  cache=dict(npm=home + '/.npm'), permissions=dict(cli=mode(CLI.resolve()),
                  node=mode(node), npm=mode(npm.resolve())))
    if mermaid:
        browser(env, actual, pins)
    version = command(result, env, 'version', ['--version'])
    require(version == '1.0.0', 'CLI version')
    help_text = command(result, env, 'help', ['--help'])
    require(all(s in help_text for s in ('Learning Toolkit 1.0.0 · LDS 0.3.0',
            'learning-toolkit build', 'learning-toolkit check')), 'CLI help')
    runtime.update(cli=version, lds='0.3.0')
    result['environment'] = actual
    return env


def inventory(mode_name, response, target):
    require(response['output'] == str(target.absolute()), 'CLI output')
    files = scan(STAGE)
    hashes = {f['path']: f['sha256'] for f in files}
    require(response['bytes'] == sum(f['size'] for f in files), 'CLI bytes mismatch')
    if mode_name == 'single':
        require(set(hashes) == {'lesson.html'}, 'unexpected single inventory')
    else:
        manifest = '.learning-toolkit.json'
        require('lesson/index.html' in hashes and all(p.startswith('lesson/') for p in hashes),
                'directory inventory')
        actual = {p.removeprefix('lesson/'): sha for p, sha in hashes.items()}
        del actual[manifest]
        require(decode((target / manifest).read_bytes()) ==
                dict(format='learning-toolkit/directory-v1', files=actual), 'hidden manifest')
    return files


def execute(req, result, dirs, guard):
    for path in (LOGS, TEMP):
        path.mkdir()
        dirs[path] = directory(path)
    env = environment(result, req['mermaid'])
    guard()
    before = req['before']
    require(encode(snapshot(before['watch'], 'adapter-before')) == encode(before), 'before')
    origin(req)
    require(encode(scan(SOURCE, frozen=True)) == encode(req['files']), 'frozen source')
    if req['action'] != 'doctor':
        ordinary(SOURCE / 'content.md').read_text(encoding='utf-8')
        args = ['source/content.md', '--resource-root', 'source', '--mode', req['mode']]
        if req['render']:
            ordinary(SOURCE / 'render.json')
            args.extend(['--render', 'source/render.json'])
        args.append('--json')
        checked = command(result, env, 'check', ['check', *args])
        if not checked:
            return None
        if req['action'] == 'build':
            guard()
            require(not os.path.lexists(PRODUCT), 'product appeared')
            require(encode(scan(SOURCE, frozen=True)) == encode(req['files']), 'source changed')
            STAGE.mkdir()
            dirs[STAGE] = directory(STAGE)
            target = STAGE / Path(req['target']).name
            built = command(result, env, 'build', ['build', *args, '-o', str(target)])
            if not built:
                return None
            guard()
            result['files'] = inventory(req['mode'], built, target)
            result.update(exit=0, errorSource=None, reason='')
            return built, target
    result.update(exit=0, errorSource=None, reason='')


def fail(result, exc):
    reason = f'{type(exc).__name__}: {exc}'.encode(errors='backslashreplace').decode()
    result.update(exit=2, errorSource='adapter', reason=reason, files=[])


def run(argv):
    root = Path.cwd()
    result = dict(schema='m1.v1', runId=root.name, action=argv[0] if argv else None,
                  exit=2, errorSource='adapter', reason='', environment=None,
                  commands=[], files=[], sourceAfter=None, after=None)
    try:
        dirs, guard = acquire(root)
    except Exception as exc:
        fail(result, exc)
        return result

    req = build = None
    try:
        req = request(argv)
        build = execute(req, result, dirs, guard)
    except Exception as exc:
        fail(result, exc)
    try:
        guard()
        result['sourceAfter'] = scan(SOURCE, frozen=True)
        if req:
            require(encode(result['sourceAfter']) == encode(req['files']), 'source changed')
    except Exception as exc:
        fail(result, exc)
    try:
        guard()
        before = (req or decode(ordinary(REQUEST).read_bytes()))['before']
        result['after'] = snapshot(before['watch'], 'adapter-after')
        if req:
            require(encode(result['after']) == encode(req['before']), 'repository changed')
            require(ordinary(REQUEST).read_bytes() == encode(req), 'request changed')
    except Exception as exc:
        fail(result, exc)
    try:
        guard()
        pending = prepare(RESULT, encode(result))
        if build and result['exit'] == 0:
            try:
                require(result['files'] == inventory(req['mode'], *build), 'stage changed')
                require(scan(SOURCE, frozen=True) == result['sourceAfter'], 'source changed')
                guard()
                require(not os.path.lexists(RESULT), 'receipt collision')
                promote(STAGE, PRODUCT)
            except Exception as exc:
                fail(result, exc)
                guard()
                pending = prepare(RESULT, encode(result))
        promote(pending, RESULT)
    except Exception as exc:
        fail(result, exc)
    return result


if __name__ == '__main__':
    os.umask(0o077)
    receipt = run(sys.argv[1:])
    if receipt['errorSource'] == 'adapter':
        print(receipt['reason'], file=sys.stderr)
    sys.stdout.buffer.write(encode(receipt))
    sys.exit(receipt['exit'])
