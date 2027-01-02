"""Local Toolkit adapter for personal builds and isolated C04 requests."""
import base64
import contextlib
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
import zipfile

REPO = Path(__file__).resolve().parents[1]
PROJECT = REPO / 'tools/learning-toolkit'
CLI = PROJECT / 'node_modules/.bin/learning-toolkit'
LOCK_PATH = PROJECT / 'toolkit.lock.json'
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


def snapshot(watch, prefix=None, outputs=None):
    require(type(watch) is list and watch == sorted(set(map(relative, watch))), 'watch')
    entries = scan(REPO, repository=True)
    index = git('ls-files', '--stage', '-z')
    status = git('status', '--porcelain=v1', '-z', '-uall', '--ignored=matching')
    if prefix:
        outputs.write(Path(f'evidence/{prefix}.index'), index)
        outputs.write(Path(f'evidence/{prefix}.status'), status)
    ref = git('symbolic-ref', '-q', 'HEAD', detached=True)
    refs = git('for-each-ref', '--format=%(refname) %(objectname)').decode()
    return dict(rootMode=mode(REPO), entries=entries, watch=watch,
                absent=sorted(set(watch).difference(f['path'] for f in entries)),
                head=git('rev-parse', 'HEAD').decode().rstrip('\n'),
                headRef=ref.decode().rstrip('\n') if ref else None,
                refs=dict(line.split(' ') for line in refs.split('\n') if line),
                indexSha256=digest(index), gitStatus=base64.b64encode(status).decode())


def repository_paths():
    paths = {REPO}
    for option in ('--git-dir', '--git-common-dir'):
        raw = git('rev-parse', '--path-format=absolute', option)
        require(raw.endswith(b'\n'), option)
        paths.add(Path(os.fsdecode(raw[:-1])).resolve())
    entries = git('worktree', 'list', '--porcelain', '-z').split(b'\0')
    trees = [entry.removeprefix(b'worktree ') for entry in entries if entry.startswith(b'worktree ')]
    require(trees, 'missing worktrees')
    for tree in trees:
        path = Path(os.fsdecode(tree))
        require(path.is_absolute(), 'worktree path')
        paths.add(path.resolve())
    return paths


class Outputs(contextlib.ExitStack):
    """Pin each directory for the run, including across child processes."""
    def __init__(self, root):
        super().__init__()
        self.root = root
        self.fds = {}
        self.owner = None

    def bind(self, path, create=False):
        if path == Path('.'):
            parent = None
        else:
            self.guard()
            parent = self.fds[path.parent]
        name = path.name or '.'
        if create:
            os.mkdir(name, 0o700, dir_fd=parent)
        fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        self.callback(os.close, fd)
        self.fds[path] = fd
        self.guard()

    def guard(self):
        require(Path.cwd() == self.root, 'run root changed')
        for path, fd in self.fds.items():
            info = os.fstat(fd)
            require(directory(path) == (info.st_dev, info.st_ino), f'directory changed: {path}')
        if self.owner:
            require(stable(LOCK) == self.owner and ordinary(LOCK).read_bytes() == self.token,
                    'run ownership changed')

    def prepare(self, path, data):
        self.guard()
        pending = path.with_name('.' + path.name + '.' + uuid.uuid4().hex)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        fd = os.open(pending.name, flags, 0o600, dir_fd=self.fds[path.parent])
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(fd, 0o400)
            os.fsync(fd)
        return pending

    def promote(self, source, target):
        self.guard()
        require(source.parent == target.parent, 'cross-directory promotion')
        fd = self.fds[target.parent]
        libc = ctypes.CDLL(None, use_errno=True)
        # Linux RENAME_NOREPLACE, including for empty directories.
        if libc.renameat2(fd, os.fsencode(source.name), fd, os.fsencode(target.name), 1):
            err = ctypes.get_errno()
            raise OSError(err, os.strerror(err), str(target))
        if source == STAGE:
            self.fds[PRODUCT] = self.fds.pop(STAGE)
        os.fsync(fd)
        self.guard()

    def write(self, path, data):
        self.promote(self.prepare(path, data), path)

    def acquire(self):
        root = self.root
        parent = os.environ['TOOLKIT_RUN_ROOT']
        require(str(root.parent) == parent and root != Path('/') and
                str(uuid.UUID(root.name, version=4)) == root.name, 'unauthorized run root')
        for path in repository_paths():
            require(not root.is_relative_to(path) and not path.is_relative_to(root),
                    'repository collision')
        for key in ('PUPPETEER_CACHE_DIR', 'npm_config_cache', 'PUPPETEER_EXECUTABLE_PATH'):
            if os.environ.get(key):
                cache = Path(os.environ[key]).resolve()
                require(not root.is_relative_to(cache) and not cache.is_relative_to(root), key)
        require(set(root.iterdir()) == {root / p for p in ('control', 'source', 'evidence')},
                'run root must be fresh')
        for path in (Path('.'), REQUEST.parent, SOURCE, LOGS.parent):
            self.bind(path)
        ordinary(REQUEST)
        require(not os.path.lexists(RESULT) and not os.path.lexists(LOGS), 'run already used')
        self.token = encode(dict(pid=os.getpid(), nonce=uuid.uuid4().hex))
        self.write(LOCK, self.token)
        self.owner = stable(LOCK)
        self.guard()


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
        require(len(obj[key]) == len(req['before']['head']) and
                re.fullmatch('[0-9a-f]+', obj[key]) and
                git('cat-file', '-t', obj[key]) == b'commit\n', key)
    manifest = obj['manifest']
    path = relative(manifest['path'])
    blob = obj['recordCommit'] + ':' + path
    require(git('cat-file', '-t', blob) == b'blob\n', 'manifest type')
    data = git('show', blob)
    require(encode(record(path, data)) == encode(manifest), 'origin manifest')
    if obj['kind'] == 'new':
        require(obj['candidateId'] == digest(encode(dict(files=req['files'], schema='candidate.v1'))),
                'candidate identity')


def installation(project=None):
    project = project or PROJECT
    cli = project / 'node_modules/.bin/learning-toolkit'
    base = project / 'node_modules/learning-toolkit'
    require(project.resolve() == project and base.resolve() == base and
            cli.parent.resolve() == cli.parent and cli.resolve() == base / 'dist/cli.js'
            and os.access(cli, os.X_OK), 'local CLI')
    raw = ordinary(project / 'toolkit.lock.json').read_bytes()
    require(raw == ordinary(LOCK_PATH).read_bytes() == git('show', 'HEAD:tools/learning-toolkit/toolkit.lock.json'),
            'toolkit.lock.json differs from the committed pin')
    lock = decode(raw)
    spec = lock['authoring']
    for name, sha in {**lock['files'], spec['path']: spec['sha256']}.items():
        path = project / name
        require(path.resolve() == path and digest(ordinary(path).read_bytes()) == sha, path)
    pkg = next(a for a in lock['release']['assets'] if a['name'].endswith('.tgz'))
    archive = ordinary(project / pkg['name'])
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
    for name, item in decode((project / 'package-lock.json').read_bytes())['packages'].items():
        if not name:
            continue
        path = project / name / 'package.json'
        if item.get('optional') and not os.path.lexists(path.parent):
            continue
        require(path.resolve() == path, path)
        version = decode(ordinary(path).read_bytes())['version']
        require(version == item['version'], path)
        versions[name] = version
    require(versions['node_modules/learning-toolkit'] == lock['cliVersion']
            and lock['release']['tag'] == 'v' + lock['cliVersion'], 'Toolkit version mismatch')
    vendor = ordinary(base / 'vendor/lds/vendor-lock.json').read_bytes()
    require(dict(decode(vendor), vendorLockSha256=digest(vendor)) == lock['lds'], 'LDS version or asset mismatch')
    return lock, versions


def probe(outputs, env, label, *args):
    outputs.guard()
    proc = subprocess.run(args, env=env, capture_output=True)
    outputs.guard()
    outputs.write(TEMP / (label + '.stdout'), proc.stdout)
    outputs.write(TEMP / (label + '.stderr'), proc.stderr)
    proc.check_returncode()
    return proc.stdout.decode().strip()


def browser(outputs, env, actual, pins):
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
    version = probe(outputs, env, 'chrome', path, '--version').split()[-1]
    require(version == browser_pin['version'], 'browser version')
    libs = probe(outputs, env, 'libraries', 'ldd', path)
    require('not found' not in libs, 'missing browser library')
    paths = re.findall(r'^\s*(?:\S+ => )?(/\S+) \(', libs, re.M)
    require(paths, 'browser libraries')
    packages = probe(outputs, env, 'packages', 'dpkg-query', '-W', '-f=${Package} ${Version}\\n')
    versions = dict(line.split() for line in packages.splitlines())
    owners = probe(outputs, env, 'owners', 'dpkg-query', '-S', *[str(Path(p).resolve()) for p in paths])
    libraries = {}
    for line in owners.splitlines():
        package, file = line.split(': ', 1)
        lib = Path(file)
        libraries[lib.name] = versions[package.split(':')[0]] + ' ' + digest(lib.read_bytes())
    pin = pins['font']
    font = Path(probe(outputs, env, 'font', 'fc-match', '-f', '%{file}', 'Noto Sans CJK SC:lang=zh'))
    require(versions[pin['name']] == pin['version'] and digest(font.read_bytes()) == pin['sha256'],
            'font mismatch')
    sample = TEMP / 'probe.html'
    outputs.write(sample, b'<p>probe-ok</p>')
    html = probe(outputs, env, 'sandbox', path, '--user-data-dir=' + str(TEMP.absolute() / 'profile'),
                 '--dump-dom', sample.absolute().as_uri())
    require('probe-ok' in html, 'sandbox local file probe')
    actual['runtime'].update(chromium=version, browserSha256=browser_pin['executableSha256'],
                             sandbox=True, libraries=libraries,
                             fonts={pin['name']: pin['version'] + ' ' + pin['sha256']})
    actual['paths'].update(browser=str(path), font=str(font))
    actual['permissions'].update(browser=mode(path), font=mode(font))


def validate_report(obj, stage, code):
    keys = {'success', 'diagnostics'}
    if code == 0:
        keys.add('bytes')
        if stage == 'build':
            keys.add('output')
    require(type(obj) is dict and set(obj) == keys and obj['success'] is (code == 0)
            and type(obj['diagnostics']) is list, 'CLI JSON')
    errors = False
    for item in obj['diagnostics']:
        require(type(item) is dict and item.get('severity') in ('error', 'warning')
                and type(item.get('file')) is str and (item['file'] or item.get('code') == 'USAGE')
                and all(type(item.get(k)) is str and item[k] for k in ('code', 'message'))
                and all(k not in item or type(item[k]) is str for k in ('target', 'hint')),
                'CLI diagnostic')
        if 'line' in item or 'column' in item:
            require(all(type(item.get(k)) is int and item[k] > 0 for k in ('line', 'column')),
                    'CLI diagnostic position')
        else:
            require('target' in item, 'CLI diagnostic target')
        errors |= item['severity'] == 'error'
    require(errors == (code != 0), 'CLI diagnostic severity')
    if code == 0:
        require(type(obj['bytes']) is int and obj['bytes'] >= 0, 'CLI bytes')
        if stage == 'build':
            require(type(obj['output']) is str, 'CLI output')


def command(outputs, result, env, stage, args):
    outputs.guard()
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
            number = -proc.returncode
            try:
                killed = signal.Signals(number).name
            except ValueError:
                if signal.SIGRTMIN < number < signal.SIGRTMAX:
                    killed = f'SIGRTMIN+{number - signal.SIGRTMIN}'
                else:
                    killed = f'SIG{number}'
        else:
            code = proc.returncode
    except OSError as exc:
        error = str(exc)
    outputs.guard()
    metadata = dict(stage=stage, cwd=str(Path.cwd()), startedAt=started, argv=argv,
                    durationMs=(time.monotonic_ns() - start) // 1000000,
                    exit=code, signal=killed, launchError=error)
    for key, data in [('stdout', stdout), ('stderr', stderr)]:
        path = prefix.with_suffix('.' + key)
        outputs.write(path, data)
        metadata[key] = record(path, data)
    log = prefix.with_suffix('.json')
    outputs.write(log, encode(metadata))
    result['commands'].append(str(log))
    require(code in (0, 1, 2), error or killed or f'unexpected exit {code}')
    if stage in ('version', 'help'):
        require(code == 0, f'{stage} failed')
        return stdout.decode().strip()
    obj = decode(stdout)
    validate_report(obj, stage, code)
    if code:
        result.update(exit=code, errorSource='toolkit', reason=f'{stage} failed')
        return None
    return obj


def environment(outputs, result, mermaid):
    lock, versions = installation()
    pins = lock['environment']
    node = Path(shutil.which('node')).resolve()
    npm = node.with_name('npm')
    home = str(TEMP.absolute())
    env = dict(BASE_ENV, HOME=home, TMPDIR=home, PATH=f"{node.parent}:/usr/bin:/bin",
               npm_config_offline='true', PUPPETEER_EXECUTABLE_PATH=home + '/disabled')
    os_info = platform.freedesktop_os_release()
    arch = platform.machine()
    runtime = dict(os=f"{os_info['NAME'].split()[0]} {os_info['VERSION_ID']} {arch}",
                   arch=arch, python=platform.python_version(),
                   node=probe(outputs, env, 'node', node, '--version').removeprefix('v'),
                   npm=probe(outputs, env, 'npm', npm, '--version'),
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
        browser(outputs, env, actual, pins)
    version = command(outputs, result, env, 'version', ['--version'])
    require(version == lock['cliVersion'], 'CLI version mismatch')
    command(outputs, result, env, 'help', ['--help'])
    runtime.update(cli=version, lds=lock['lds']['version'])
    result['environment'] = actual
    return env


def personal(source, output, project, content_only):
    """Package one reviewed resource tree. Never certify or publish the preview."""
    require(not output.is_relative_to(REPO) and not output.is_relative_to(source)
            and not output.is_relative_to(project), 'output must be outside repo, source and installation')
    files = scan(source)
    for item in files:
        parts = Path(item['path']).parts
        require(not any(p.startswith('.') or p in ('node_modules', '__pycache__') for p in parts)
                and parts[0] not in ('lesson.html', 'source.zip'), 'not a clean lesson source: ' + item['path'])
    ordinary(source / 'content.md').read_text(encoding='utf-8')
    info = {}
    if not content_only:
        ordinary(source / 'render.json')
        lock, _ = installation(project)
        cli = project / 'node_modules/.bin/learning-toolkit'
        version = subprocess.check_output([cli, '--version'], cwd=source, text=True).strip()
        require(version == lock['cliVersion'], 'CLI version mismatch')
        info.update(cli=version, lds=lock['lds']['version'])
    output.mkdir(mode=0o700)
    if not content_only:
        target = output / 'lesson.html'
        for stage in ('check', 'build'):
            args = [cli, stage, 'content.md', '--resource-root', '.', '--render', 'render.json',
                    '--mode', 'single', '--json']
            if stage == 'build':
                args.extend(['-o', target])
            result = subprocess.run(args, cwd=source, stdout=subprocess.PIPE)
            report = decode(result.stdout)
            validate_report(report, stage, result.returncode)
            require(result.returncode == 0, report['diagnostics'])
        require(report['output'] == str(target) and ordinary(target).stat().st_size == report['bytes'] > 0,
                'single-file output mismatch')
    with zipfile.ZipFile(output / 'source.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for item in files:
            data = ordinary(source / item['path']).read_bytes()
            require(digest(data) == item['sha256'], 'source changed: ' + item['path'])
            archive.writestr(item['path'], data)
    require(scan(source) == files, 'source changed during build')
    return dict(status='Content package' if content_only else 'Built', output=str(output), **info)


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


def execute(req, result, outputs):
    for path in (LOGS, TEMP):
        outputs.bind(path, create=True)
    env = environment(outputs, result, req['mermaid'])
    outputs.guard()
    before = req['before']
    require(encode(snapshot(before['watch'], 'adapter-before', outputs)) == encode(before), 'before')
    origin(req)
    require(encode(scan(SOURCE, frozen=True)) == encode(req['files']), 'frozen source')
    if req['action'] != 'doctor':
        ordinary(SOURCE / 'content.md').read_text(encoding='utf-8')
        args = ['source/content.md', '--resource-root', 'source', '--mode', req['mode']]
        if req['render']:
            ordinary(SOURCE / 'render.json')
            args.extend(['--render', 'source/render.json'])
        args.append('--json')
        checked = command(outputs, result, env, 'check', ['check', *args])
        if not checked:
            return None
        if req['action'] == 'build':
            outputs.guard()
            require(not os.path.lexists(PRODUCT), 'product appeared')
            require(encode(scan(SOURCE, frozen=True)) == encode(req['files']), 'source changed')
            outputs.bind(STAGE, create=True)
            target = STAGE / Path(req['target']).name
            built = command(outputs, result, env, 'build', ['build', *args, '-o', str(target)])
            if not built:
                return None
            outputs.guard()
            result['files'] = inventory(req['mode'], built, target)
            result.update(exit=0, errorSource=None, reason='')
            return built, target
    result.update(exit=0, errorSource=None, reason='')


def fail(result, exc):
    reason = f'{type(exc).__name__}: {exc}'.encode(errors='backslashreplace').decode()
    result.update(exit=2, errorSource='adapter', reason=reason, files=[])


def run(argv):
    with Outputs(Path.cwd()) as outputs:
        return process(argv, outputs)


def process(argv, outputs):
    root = outputs.root
    result = dict(schema='m1.v1', runId=root.name, action=argv[0] if argv else None,
                  exit=2, errorSource='adapter', reason='', environment=None,
                  commands=[], files=[], sourceAfter=None, after=None)
    try:
        outputs.acquire()
    except Exception as exc:
        fail(result, exc)
        return result

    req = build = None
    try:
        req = request(argv)
        build = execute(req, result, outputs)
    except Exception as exc:
        fail(result, exc)
    try:
        outputs.guard()
        result['sourceAfter'] = scan(SOURCE, frozen=True)
        if req:
            require(encode(result['sourceAfter']) == encode(req['files']), 'source changed')
    except Exception as exc:
        fail(result, exc)
    try:
        outputs.guard()
        before = (req or decode(ordinary(REQUEST).read_bytes()))['before']
        result['after'] = snapshot(before['watch'], 'adapter-after', outputs)
        if req:
            require(encode(result['after']) == encode(req['before']), 'repository changed')
            require(ordinary(REQUEST).read_bytes() == encode(req), 'request changed')
    except Exception as exc:
        fail(result, exc)
    try:
        outputs.guard()
        pending = outputs.prepare(RESULT, encode(result))
        if build and result['exit'] == 0:
            try:
                require(result['files'] == inventory(req['mode'], *build), 'stage changed')
                require(scan(SOURCE, frozen=True) == result['sourceAfter'], 'source changed')
                outputs.guard()
                require(not os.path.lexists(RESULT), 'receipt collision')
                outputs.promote(STAGE, PRODUCT)
            except Exception as exc:
                fail(result, exc)
                outputs.guard()
                pending = outputs.prepare(RESULT, encode(result))
        outputs.promote(pending, RESULT)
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
