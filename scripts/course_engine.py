"""Local, offline integrity checks for a production 1.0.0 run."""
import datetime as dt
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator

import course_domain as domain

REPO = Path(__file__).resolve().parents[1]
SPEC = REPO / 'docs/production'
EARLY = ('preflight', 'research', 'design', 'author')
CONTENT = ('teaching', 'technical')
PAGE = ('functional', 'visual')
REVIEWS = CONTENT + PAGE + ('delivery',)
FIX = ('content-fix', 'page-fix')
ROLES = EARLY + REVIEWS + FIX + ('build',)
HEADER = 'version runId lessonId taskId role agentId candidateId pageId round'.split()
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def stamp(s):
    value = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    require(value.tzinfo and value <= dt.datetime.now(dt.timezone.utc), 'invalid time: ' + s)
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(',', ':')).encode()


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), 'duplicate JSON key')
    return dict(pairs)


def number(s):
    require(math.isfinite(float(s)), 'non-finite number')
    return float(s)


def parse(data):
    return json.loads(data.decode('utf-8'), object_pairs_hook=unique,
                      parse_constant=number, parse_float=number)


@lru_cache(None)
def validator(kind):
    schema = parse((SPEC / ('review.schema.json' if kind == 'review' else 'run.schema.json')).read_bytes())
    if kind not in ('run', 'review'):
        schema = {'$defs': schema['$defs'], '$ref': '#/$defs/' + kind}
    return Draft202012Validator(schema)


def validate(kind, obj):
    error = next(validator(kind).iter_errors(obj), None)
    if error:
        raise ValueError(f'{kind} {error.json_path}: {error.message[:300]}')
    return obj


def safe(path):
    p = Path(path).absolute()
    require(p.resolve() == p and '..' not in p.parts, f'unsafe path: {path}')
    return p


def at(base, name):
    validate('path', name)
    return safe(base / name)


def within(name, roots):
    return any(name == r or name.startswith(r + '/') for r in roots)


def read(path):
    p = safe(path)
    require(p.is_file() and p.stat().st_nlink == 1, f'missing or aliased file: {p}')
    return p.read_bytes()


def ref(root, path):
    return dict(path=str(path.relative_to(root)), sha256=digest(read(path)))


def verify(root, item):
    path = at(root, item['path'])
    data = read(path)
    require(digest(data) == item['sha256'], f'digest mismatch: {path}')
    return data


def persist(path, data, replace=False):
    """Only run.json and lock metadata may be replaced. Retry identical writes safely."""
    safe(path)
    if not replace and path.exists():
        require(read(path) == data, f'conflicting record: {path}')
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def git(*args):
    proc = subprocess.run(['git', *args], cwd=REPO, env=ENV, capture_output=True)
    require(not proc.returncode, proc.stderr.decode(errors='replace') or repr(args))
    return proc.stdout


def rev(name):
    return git('rev-parse', '--verify', name + '^{commit}').decode().strip()


def tree(paths, commit):
    require(paths and len(set(paths)) == len(paths), 'empty or duplicate inputs')
    result = []
    for name in sorted(paths):
        p = at(REPO, name)
        data = git('cat-file', 'blob', commit + ':' + name)
        require(data == read(p), f'commit required: {name}')
        result.append(dict(path=name, sha256=digest(data)))
    return result


def workspace(run):
    """Protect official/archived paths, including untracked and ignored outputs."""
    protected = [validate('path', p) for p in domain.protected_paths(REPO)]
    roots = run['authorization']['writeRoots']
    base = run['mainCommit']
    changed = git('diff', '--no-renames', '--name-only', '-z', base, '--')
    changed += git('ls-files', '-o', '-z', '--exclude-standard')
    if protected:
        changed += git('ls-files', '-o', '-i', '-z', '--exclude-standard', '--', *protected)
    for p in set(changed.decode().split('\0')) - {''}:
        at(REPO, p)
        require(within(p, roots) and not within(p, protected), f'protected or unauthorized change: {p}')
    return protected


def fingerprint(value):
    return digest(encode(value))


def evidence(run_dir, task, item, early=False):
    prefix = f"tasks/{task['taskId']}/"
    p = item['path']
    local = p.startswith((prefix + 'evidence/', prefix + 'artifacts/'))
    require(local or (early and p.startswith(('authorization/', prefix, 'tasks/'))),
            f'wrong task scope: {p}')
    data = verify(run_dir, item)
    require(data.strip(), 'empty evidence: ' + p)
    return local


def receipt(root, run, task, data, packet):
    aid = data['agentId']
    created = data['response']['task_name']
    require(isinstance(created, str) and created.strip() and
            (aid is None or aid == created) and created != run['controllerId'] and
            data['tool'] == 'collaboration.spawn_agent' and data['fork_turns'] == 'none'
            and data['taskId'] == task['taskId'] and data['dispatchSha256'] == packet['sha256'],
            'invalid identity, context or dispatch receipt')
    start = parse(verify(root, packet))['at']
    require(stamp(data['registeredAt']) >= stamp(start), 'receipt predates dispatch')
    for other in run['tasks']:
        if other != task and other['receipt']:
            previous = parse(verify(root, other['receipt']))
            require(created != previous['response']['task_name'], 'reused agent: ' + created)
    return aid


def browser(root, task, refs):
    base = 'tasks/' + task['taskId']
    path = base + '/evidence/browser.json'
    require(path in refs, 'missing browser.json')
    b = parse(verify(root, refs[path]))
    html = at(root, base + '/page/preview.html')
    require(b['htmlSha256'] == digest(read(html)) and b['url'] == html.as_uri() and
            re.search(r'chrom(?:e|ium).*\d', b['browser'], re.I)
            and all(b[k] is True for k in ('offline', 'keyboard', 'reducedMotion', 'noJS'))
            and {320, 390} <= set(b['widths']) and max(b['widths']) >= 1024
            and b['nativeZoom'] == 200 and b['screenshots'], 'incomplete real browser coverage')
    for item in b['screenshots']:
        evidence(root, task, item)
        png = verify(root, item)
        require(png.startswith(b'\x89PNG\r\n\x1a\n') and b'IDAT' in png and b'IEND' in png,
                'invalid screenshot')
    evidence(root, task, b['log'])


def report(root, run, task, ids):
    role = task['role']
    kind = 'review' if role in REVIEWS else 'result'
    path = at(root, f"tasks/{task['taskId']}/{kind}.json")
    data = validate(kind, parse(read(path)))
    header = {k: task.get(k, run.get(k)) for k in HEADER}
    require({k: data[k] for k in HEADER} == header, f'{role}: wrong report header')
    checks = {c['checkId']: c for c in data['checks']}
    require(len(checks) == len(data['checks']), 'duplicate checkId')
    require(set(ids) <= checks.keys(), f'{role}: missing checks {set(ids) - checks.keys()}')
    refs = {}
    passed = data['result'] == 'pass'
    for key, check in checks.items():
        if key in ids and passed:
            require(check['status'] == 'pass', 'required check did not pass: ' + key)
        if check['status'] in ('pass', 'fail'):
            require(any([evidence(root, task, e, role in EARLY) for e in check['evidence']]),
                    f'{key}: no local evidence')
        for e in check['evidence']:
            verify(root, e)
            refs[e['path']] = e
    findings = data.get('findings', [])
    require(len(set(f['findingId'] for f in findings)) == len(findings), 'duplicate finding')
    for finding in findings:
        for e in finding['evidence']:
            evidence(root, task, e)
    if passed and role in PAGE:
        browser(root, task, refs)
    for e in data.get('artifacts', []):
        evidence(root, task, e, role in EARLY)
        require(e['path'] != str(path.relative_to(root)), 'self reference')
    artifacts = data.get('artifacts', []) + [ref(root, path)]
    if task['execution'] == 'completed':
        require(task['artifacts'] == artifacts and task['result'] == data['result']
                and task['reportPath'] == artifacts[-1]['path'], 'sealed report changed')
    else:
        task.update(execution='completed', result=data['result'], artifacts=artifacts,
                    reportPath=artifacts[-1]['path'])
    return data


def environment():
    versions = dict(system=platform.platform(), python=sys.version, executable=sys.executable)
    for tool in ('node', 'npm', 'git'):
        try:
            versions[tool] = subprocess.check_output([tool, '--version'], cwd=REPO, env=ENV,
                                                      timeout=10, text=True).strip()
        except (OSError, subprocess.SubprocessError):
            versions[tool] = None
    return versions


def build(root, run, task, execute=False):
    lesson = run['lessonId']
    base = at(root, 'tasks/' + task['taskId'])
    out, log = base / 'artifacts', base / 'evidence/build.json'
    inputs = domain.build_inputs(REPO, lesson)
    commands = domain.build_commands(REPO, lesson, out)
    require(commands and all(isinstance(argv, list) and argv and
                             all(isinstance(arg, str) for arg in argv) for argv in commands),
            'invalid build commands')
    if execute:
        require(not log.exists() and not any(out.iterdir()), 'build already attempted, dispatch anew')
        data = dict(taskId=task['taskId'], candidateId=task['candidateId'], inputs=tree(inputs, rev('HEAD')),
                    buildCommit=rev('HEAD'), environment=environment(), startedAt=now(), commands=[])
        try:
            workspace(run)
            for index, argv in enumerate(commands):
                path = at(base, f'evidence/command-{index}.log')
                with path.open('xb') as stream:
                    p = subprocess.run(argv, cwd=REPO, env=ENV, stdout=stream, stderr=subprocess.STDOUT)
                data['commands'].append(dict(argv=argv, code=p.returncode, log=ref(root, path)))
                require(p.returncode == 0, f'build failed ({p.returncode}): {argv}')
            workspace(run)
            require(tree(inputs, rev('HEAD')) == data['inputs'], 'build inputs changed')
            data['outputs'] = [ref(root, out / name) for name in ('preview.html', 'repeat.html')]
            require(data['outputs'][0]['sha256'] == data['outputs'][1]['sha256'], 'different HTML')
        finally:
            data['finishedAt'] = now()
            persist(log, encode(data))
    data = parse(read(log))
    outputs = [ref(root, out / name) for name in ('preview.html', 'repeat.html')]
    require(data['taskId'] == task['taskId'] and data['candidateId'] == task['candidateId']
            and data['outputs'] == outputs and outputs[0]['sha256'] == outputs[1]['sha256']
            and b'<html' in read(out / 'preview.html').lower()
            and [c['argv'] for c in data['commands']] == commands and
            data['inputs'] == tree(inputs, data['buildCommit']) and data['environment'] == environment(),
            'build inputs, environment, logs or HTML mismatch')
    for c in data['commands']:
        require(c['code'] == 0 and c['log']['path'].startswith(f"tasks/{task['taskId']}/evidence/"),
                'command failed or wrong log')
        verify(root, c['log'])
    artifacts = outputs + [ref(root, log)]
    if execute:
        return artifacts
    require(all(item in task['artifacts'] for item in artifacts), 'missing build artifacts')
    page = dict(candidateId=task['candidateId'], buildCommit=data['buildCommit'], inputs=data['inputs'],
                html=outputs[0], environment=encode(dict(data['environment'], argv=commands)).decode())
    return dict(page, pageId=fingerprint(page))
