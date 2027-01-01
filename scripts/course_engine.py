"""Local, offline integrity checks for a production 1.0.0 run."""
import datetime as dt
import hashlib
import json
import importlib.metadata
import zlib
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
ROLES = EARLY + REVIEWS + FIX + ('build', 'domain')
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
    schema = parse((SPEC / ('review.schema.json' if kind in ('review', 'm2DomainHeader', 'm2PageReview') else 'run.schema.json')).read_bytes())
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
    if run.get("version") == "m2.v1":
        return m2_workspace(run)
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
    if run.get('version') == 'm2.v1':
        require(created == task['agentId'] and all(
            other['agentId'] != created for other in run['tasks'] if other != task), 'reused m2 agent')
        return created
    for other in run['tasks']:
        if other != task and other['receipt']:
            previous = parse(verify(root, other['receipt']))
            require(created != previous['response']['task_name'], 'reused agent: ' + created)
    return aid


def screenshot_width(data):
    """Validate Chromium's 8-bit RGB/RGBA PNG stream, including CRCs and rows."""
    require(data.startswith(b'\x89PNG\r\n\x1a\n'), 'invalid PNG signature')
    pos = 8
    compressed = bytearray()
    while True:
        size = int.from_bytes(data[pos:pos + 4], 'big')
        end = pos + 8 + size
        kind = data[pos + 4:pos + 8]
        payload = data[pos + 8:end]
        require(end + 4 <= len(data) and zlib.crc32(data[pos + 4:end]) ==
                int.from_bytes(data[end:end + 4], 'big'), 'bad PNG chunk')
        if pos == 8:
            require(kind == b'IHDR' and size == 13 and payload[8:] in
                    (b'\x08\x02\0\0\0', b'\x08\x06\0\0\0'), 'unsupported PNG header')
            width = int.from_bytes(payload[:4], 'big')
            height = int.from_bytes(payload[4:8], 'big')
            stride = width * (3 if payload[9] == 2 else 4) + 1
            require(width > 0 and height >= 200 and stride * height <= 256 * 1024**2,
                    'invalid screenshot dimensions')
        elif kind == b'IDAT':
            compressed.extend(payload)
        elif kind == b'IEND':
            require(size == 0 and end + 4 == len(data), 'invalid PNG end')
            break
        pos = end + 4
    stream = zlib.decompressobj()
    try:
        rows = stream.decompress(compressed, stride * height + 1)
    except zlib.error as e:
        raise ValueError('corrupt screenshot') from e
    require(stream.eof and not stream.unused_data and len(rows) == stride * height
            and max(rows[::stride]) <= 4, 'invalid PNG scanlines')
    return width


def browser_log(b, raw, html):
    validate_smoke = getattr(domain, 'validate_smoke', None)
    if b['log']['path'].endswith('.jsonl'):
        rows = [parse(line) for line in raw.splitlines()]
        obs = {row['step']: row['result'] for row in rows}
        before, after = obs['native zoom before'], obs['native zoom after']
        widths = {row['result']['width'] for row in rows if row['step'] == 'initial'}
        require(obs['inputs']['sha256'] == b['htmlSha256'] and obs['inputs']['url'] == b['url']
                and set(b['widths']) <= widths and obs['offline'] == b['browser']
                and abs(before['width'] - 2 * after['width']) <= 2 and after['dpr'] == 2 * before['dpr']
                and rows[-1]['step'] == 'offline requests and page errors'
                and all(row['result'] == [] for row in rows if row['step'] == rows[-1]['step']),
                'incomplete smoke observations')
        if validate_smoke:
            validate_smoke(rows, html)
    else:
        require(not validate_smoke, 'smoke-mar JSONL required')
        observed = parse(raw)
        require(all(observed[k] == b[k] for k in ('htmlSha256', 'widths', 'nativeZoom'))
                and type(observed['exitCode']) is int and observed['exitCode'] == 0,
                'browser log does not match this run')


def browser(root, task, refs):
    base = 'tasks/' + task['taskId']
    path = base + '/evidence/browser.json'
    require(path in refs, 'missing browser.json')
    b = parse(verify(root, refs[path]))
    html = at(root, base + '/page/preview.html')
    preview = read(html)
    require(b['htmlSha256'] == digest(preview) and b['url'] == html.as_uri() and
            re.search(r'chrom(?:e|ium).*\d', b['browser'], re.I)
            and all(b[k] is True for k in ('offline', 'keyboard', 'reducedMotion', 'noJS'))
            and {320, 390} <= set(b['widths']) and max(b['widths']) >= 1024
            and b['nativeZoom'] == 200 and b['screenshots'], 'incomplete real browser coverage')
    widths = set()
    for item in validate('files', b['screenshots']):
        evidence(root, task, item)
        widths.add(screenshot_width(verify(root, item)))
    require({320, 390} <= widths and any(w >= 1024 and w in widths for w in b['widths']),
            'missing mobile or wide screenshot')
    evidence(root, task, validate('file', b['log']))
    browser_log(b, verify(root, b['log']), preview)


def report(root, run, task, ids):
    role = task['role']
    kind = 'review' if role in REVIEWS else 'result'
    path = at(root, f"tasks/{task['taskId']}/{kind}.json")
    raw = verify(root, task['artifacts'][-1]) if task['execution'] == 'completed' else read(path)
    data = validate(kind, parse(raw))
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
    elif role in PAGE:
        # Failed reviews may report incomplete coverage. Seal any observations
        # they do cite, including nested files in a partial browser manifest.
        manifest = f"tasks/{task['taskId']}/evidence/browser.json"
        for finding in findings:
            for item in finding['evidence']:
                refs[item['path']] = item
        if manifest in refs:
            observed = parse(verify(root, refs[manifest]))
            require(isinstance(observed, dict), 'invalid browser manifest')
            for item in observed.get('screenshots', []):
                evidence(root, task, validate('file', item))
            if 'log' in observed:
                evidence(root, task, validate('file', observed['log']))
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
    if getattr(domain, 'REPO', None) == 'mini-agent-runtime':
        for package in ('pillow', 'markdown-it-py', 'mdurl'):
            try:
                versions[package] = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError as e:
                raise ValueError('missing build dependency: ' + package) from e
        versions['LDS'] = parse(read(at(REPO, domain.VENDOR + '/vendor-lock.json')))['version']
    for tool in ('node', 'npm', 'git'):
        try:
            versions[tool] = subprocess.check_output([tool, '--version'], cwd=REPO, env=ENV,
                                                      timeout=10, text=True).strip()
        except (OSError, subprocess.SubprocessError):
            versions[tool] = None
    return versions


def s6_launch(root, run, task, launch, packet):
    agent = task['agentId']
    require(launch['agentId'] == agent == launch['response']['task_name']
            and agent != run['controllerId'] and sum(t['agentId'] == agent for t in run['tasks']) == 1
            and launch['tool'] == 'collaboration.spawn_agent' and launch['fork_turns'] == 'none'
            and launch['taskId'] == task['taskId'] and launch['dispatchSha256'] == packet['sha256']
            and stamp(launch['registeredAt']) >= stamp(parse(verify(root, packet))['at']),
            'S6: missing or wrong launch receipt')


def s6_reviews(root, run, cid):
    """Only the two current reviews selected by S4 and S5 may authorize S6."""
    receipts = run['receipts']
    decisions = {}
    for stage, status in (('S4', 'Reviewed'), ('S5', 'Content Ready')):
        approval = run['approvals'][stage]
        decision = parse(verify(root, approval['receipt']))
        require(approval['candidateId'] == decision['candidateId'] == cid
                and decision['inputDigest'] == run['candidate']['inputDigest']
                and decision['runId'] == run['runId'] and decision['status'] == status,
                'S5: wrong approval')
        require(decision['decisions'] == receipts['content.v1']['accepted']
                and all(decision['reviews'][role] == decision['decisions'][role] for role in CONTENT),
                'S5: retired review')
        decisions[stage] = decision
    require(decisions['S4']['reviews'] == decisions['S5']['reviews'], 'S5: different reviews')
    for role in CONTENT:
        pointer = decisions['S5']['reviews'][role]
        report = parse(verify(root, pointer))
        tid = report['taskId']
        task, = [t for t in run['tasks'] if t['taskId'] == tid]
        packet_ref = receipts['send.' + tid]
        packet = parse(verify(root, packet_ref))
        launch = parse(verify(root, receipts['launch.' + tid]))
        s6_launch(root, run, task, launch, packet_ref)
        require(task['receipt'] == pointer and task['role'] == task['duty'] == role
                and task['stage'] == 'S4' and set(run['matrix'][role]) <= set(task['checks'])
                and all(packet[k] == task[k] for k in ('taskId', 'agentId', 'role', 'duty', 'stage', 'checks'))
                and all(report[k] == packet[k] for k in ('taskId', 'agentId', 'duty', 'candidateId', 'runId'))
                and packet['selection'] == run['selection'] and packet['auth'] == run['authorization']
                and packet['candidate'] == run['candidate'] and packet['candidateId'] == cid
                and packet['runId'] == run['runId'] and report['packet'] == packet_ref['sha256']
                and report['blind'] is True and set(report['findings']) == set(task['checks'])
                and report['verdicts'] == dict.fromkeys(task['checks'], 'PASS')
                and not any(d['severity'] in ('P0', 'P1') for d in report['defects']),
                'S4: unbound or incomplete double review')
        if role == 'technical' and run['authorization']['render']:
            files = {f['path']: f['sha256'] for f in run['candidate']['files'] if f['path'] != 'content.md'}
            require(files == packet['enhancements'] and files.keys() == report['enhancements'].keys(),
                    'S4: unreviewed files')
            for name, sha in files.items():
                review = report['enhancements'][name]
                require(review['sha256'] == sha and review['offline'] is True
                        and review['safe'] is True and all(validate('text', review[k])
                            for k in ('purpose', 'binding', 'wholePageAccess')), 'S4: unreviewed enhancement')


def s6_archive(root, temp, uid, *, save):
    """Keep control, diagnostics and seven C06 records after temp is reclaimed."""
    import toolkit_evidence_inputs as io

    r = at(temp, 'runs/' + uid)
    failed = at(temp, 'failures/' + uid)
    vault = at(root, 'build/evidence/' + uid)
    if save:
        vault.mkdir(parents=True, exist_ok=False)
    inventory = []
    for folder in (r / 'control', r / 'evidence', failed):
        if os.path.lexists(folder):
            for entry in io.inventory(folder):
                name = folder.name if folder != failed else 'failure'
                inventory.append(dict(entry, path=name + '/' + entry['path']))
                if save:
                    persist(at(vault, inventory[-1]['path']), io.read(at(folder, entry['path'])))
    if os.path.lexists(r / 'handoff.json'):
        raw = io.read(r / 'handoff.json')
        inventory.append(io.file_info('handoff.json', raw))
        if save:
            persist(vault / 'handoff.json', raw)
    require(io.inventory(vault) == sorted(inventory, key=lambda f: f['path']), 'S6: incomplete evidence copy')
    return io.digest(inventory)


def s6_protection(repo, r, first=None, *, live=False):
    import toolkit_evidence_inputs as io
    import toolkit_evidence_domain as history
    witness = parse(io.read(r / 'control/after.external.json'))
    snapshot = parse(io.read(r / 'control/call.json'))['after']
    if first is not None:
        require(first == (snapshot, witness), 'S6: protection drift between builds')
    if live:
        require(io.local(repo, history.WATCH)[0] == snapshot['local']
                and history.protect(repo, 'after') == witness, 'S6: protection drift after build')
    return snapshot, witness


def s6_request(root, run):
    """Pin the original lesson and S5 evidence before either S6 duty."""
    import toolkit_evidence_inputs as io
    import toolkit_evidence as evidence

    auth, frozen = run['authorization'], run['candidate']
    validate('m2Authorization', auth)
    require(run['stage'] == 'S6' and run['status'] == 'Running' and run['pending'] is None
            and run['contentStatus'] == 'Content Ready' and run['qualifications']['build']['ok'] is True
            and all(k in run['approvals'] for k in ('S4', 'S5')), 'S6: Content Ready and build authority required')
    require(root == at(Path(auth['roots']['log']), run['runId']) and
            parse(read(root / 'run.json')) == run, 'S1: stale S6 request')
    workspace(run)
    selection = run['selection']
    cid = m2_candidate(Path(auth['roots']['git']), selection, frozen)
    require(frozen['origin']['kind'] == 'new' and auth['builder'] == 'toolkit',
            'S6: legacy or historical identity cannot enter native build')
    s6_reviews(root, run, cid)
    temp = Path(auth['roots']['temp'])
    repo = at(temp, 'adapter')
    for key, directory in (('TOOLKIT_RUN_ROOT', 'runs'), ('TOOLKIT_FAILURE_ROOT', 'failures')):
        require(evidence.safe_root(repo, key) == at(temp, directory), 'S1: incorrect build root')
    inputs = domain.build_inputs(repo, selection['lessonId'], s6=run)
    require(inputs['tool'] == evidence.audit.tool_files(REPO), 'S6: adapter or locks changed')
    m2_archive(repo, selection, frozen)
    return dict(lesson=selection['lessonId'], runId=run['runId'], approval=run['approvals']['S5'],
                recipe=run['basis']['recipe'], inputs=io.digest(inputs), checks=run['matrix']['build'],
                calls=run['calls'][-2:])


def s6_effects(root, run, task):
    """Compare an independent stop observation to the complete current write scope."""
    import toolkit_evidence_inputs as io

    outputs = {}
    for name in task['writes']:
        if name.startswith('temp/'):
            path = at(Path(run['authorization']['roots']['temp']), name[5:])
        else:
            path = at(root, name)
        outputs[name] = io.preview(path) if path.parent.exists() else None
    return outputs


def s6_result(root, run, task, *, invoke=False):
    """Reconstruct both native invocations. The verify seat has no build operation."""
    import toolkit_evidence as evidence
    import toolkit_evidence_inputs as io

    require(task == run['tasks'][-1] and task['role'] == 'build' and task['stage'] == 'S6'
            and 'stop.' + task['taskId'] not in run['receipts']
            and (not invoke or task['duty'] == 'execute' and task['taskId'] not in run['receipts']),
            'S6: wrong duty')
    spec = s6_request(root, run)
    packet = parse(verify(root, task['receipt']))
    stamp(packet.pop('at'))
    require(packet == dict(spec, duty=task['duty'], agent=task['agentId'], writes=task['writes'])
            and task['checks'] == spec['checks'], 'S6: wrong task binding')
    auth, frozen = run['authorization'], run['candidate']
    temp = Path(auth['roots']['temp'])
    repo, runs = temp / 'adapter', temp / 'runs'
    plan = domain.build_commands(repo, spec['lesson'], runs, s6=run)
    sealed, protection = [], None
    for uid, options in zip(spec['calls'], plan, strict=True):
        r = at(runs, uid)
        if invoke:
            require(not os.path.lexists(r), 'S6: occupied invocation')
            require(not os.path.lexists(at(temp, 'failures/' + uid)), 'S6: occupied failure root')
            try:
                code = evidence.main(dict(options), repo=repo, invocation=uid)
            finally:
                s6_archive(root, temp, uid, save=True)
            require(code == 0, f'S6: inspect {uid} failure and raw logs ({code})')
        rows = evidence.verify(repo, r)
        facts = evidence.load(r / 'control/call.json')
        expected = dict(options)
        expected.pop('run')
        require(facts['options'] == expected and rows['reproducibility']['runExit'] == 0
                and rows['inputs']['origin'] == frozen['origin'] and rows['inputs']['files'] == frozen['files']
                and rows['inputs']['inputDigest'] == frozen['inputDigest']
                and all(rows[k]['status'] == 'pass' for k in evidence.NAMES if k != 'reproducibility'),
                'S6: wrong evidence or failed build')
        env = rows['environment']
        tool = dict(locks=env['locks'], adapter=env['adapter'], runtime=env['actual']['runtime'])
        require(m2_build(auth, frozen, tool) == rows['outputs']['buildId'], 'S6: recipe mismatch')
        sealed.append(s6_archive(root, temp, uid, save=False))
        protection = s6_protection(repo, r, protection, live=uid == spec['calls'][-1])
    require(rows['reproducibility']['equal'] is True, 'S6: non-reproducible output')
    require(s6_request(root, run) == spec, 'S6: inputs changed')
    entry = rows['outputs']['entry'].removeprefix('product/')
    product = r / 'product'
    page = m2_page(frozen['origin']['candidateId'], rows['outputs']['buildId'], entry, product)
    require(page['files'] == rows['outputs']['files'], 'S6: product changed')
    return dict(task=task, sealed=sealed, page=page, tool=tool, product=str(product))


def s6_report(root, task, observed, checks):
    require(parse(read(at(root, task['writes'][1]))) == observed and observed['task'] == task,
            'S6: wrong observation')
    require(isinstance(checks, dict) and set(checks) == set(task['checks']) and all(
        isinstance(item, dict) and item.keys() == {'verdict', 'evidence'}
        and item['verdict'] in ('PASS', 'BLOCKED', 'FAIL')
        and isinstance(item['evidence'], str) and item['evidence'].strip()
        for item in checks.values()), 'S6: incomplete check matrix')
    return dict(observed=observed, checks=checks)


def s6_submit(root, run, task, checks):
    import toolkit_evidence_inputs as io
    require(task == run['tasks'][-1] and parse(read(root / 'run.json')) == run
            and 'stop.' + task['taskId'] not in run['receipts']
            and task['taskId'] not in run['receipts'] and run['stage'] == 'S6'
            and run['activeCall'] and run['activeCall'] == parse(verify(root, task['receipt']))['calls'][-1],
            'S6: stale seat')
    observed = parse(read(at(root, task['writes'][1])))
    report = s6_report(root, task, observed, checks)
    io.write(at(root, task['writes'][0]), io.encode(report))


def build(root, run, task, execute=False):
    if run.get('version') == 'm2.v1':
        import toolkit_evidence_inputs as io
        require(execute is (task['duty'] == 'execute'), 'S6: duty cannot change')
        result = s6_result(root, run, task, invoke=execute)
        io.write(at(root, task['writes'][1]), io.encode(result))
        return result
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


# m2.v1. Import M1 readers only here. The legacy standalone controller also
# runs in sandboxes that contain just the three production modules.
def m2_roots(auth, *, recheck=False):
    import toolkit_evidence_inputs as io

    roots = {}
    for key in ('main', 'git', 'log', 'temp', 'out'):
        value = auth['roots'][key]
        p = safe(value)
        require(str(p) == value and p.is_dir() and p != p.parent, 'S1: invalid root ' + key)
        require(all(not p.is_relative_to(q) and not q.is_relative_to(p)
                    and not p.samefile(q) for q in roots.values()), 'S1: overlapping roots')
        roots[key] = p
    identities = {}
    for key, path in roots.items():
        parts = [path]
        if key in ('main', 'git'):
            meta = path / '.git'
            require(recheck or io.git(path, 'rev-parse', '--show-toplevel') == os.fsencode(path) + b'\n',
                    'S1: wrong repository')
            for name in ('', 'objects', 'refs'):
                part = safe(meta / name)
                require(part.is_dir(), 'S1: independent checkout required')
                parts.append(part)
            require(not any(os.path.lexists(meta / item) for item in
                            ('commondir', 'objects/info/alternates', 'objects/info/http-alternates', 'info/grafts')),
                    'S1: shared object store')
            for name in ('index', 'HEAD'):
                io.read(meta / name)
        identities[key] = [[s.st_dev, s.st_ino, s.st_mode] for s in (p.stat() for p in parts)]
    return identities


def m2_workspace(run):
    """Anchor main to HEAD, then protect both trees outside the isolated draft."""
    import toolkit_evidence_inputs as io
    import toolkit_evidence_domain as history

    auth = run['authorization']
    require(m2_roots(auth, recheck=True) == run['roots'], 'S1: replaced root')
    main, repo = (Path(auth['roots'][key]) for key in ('main', 'git'))
    watch = sorted(set(history.WATCH).union(domain.protected_paths(main)))
    snapshot, _, status = io.local(main, watch)
    require(snapshot['head'] == run['selection']['main'] and not status, 'S1: dirty main or wrong HEAD')
    refs = snapshot['refs']
    for name, oid in getattr(history, 'REFS', {}).items():
        ref = 'refs/remotes/origin/' + name
        if ref in refs or auth['courseId'] != 'C':
            require(refs.get(ref) == oid, 'S1: archive ref ' + name)
    if auth['courseId'] != 'C':
        pins = auth.get('protectedRefs', {})
        require(refs.get('refs/remotes/origin/main') == auth['main'] and pins and
                all(refs.get(ref) == validate('commit', oid) for ref, oid in pins.items()),
                'S1: missing or changed protected references')

    # Ignore only the authorized draft and the immutable, content-addressed
    # refs added by S3. No ordinary branch, tracked path or index may change.
    root = io.relative(run['selection']['resourceRoot'])
    copy, _, status = io.local(repo, [])
    require(copy['head'] == snapshot['head'] and copy['indexSha256'] == snapshot['indexSha256']
            and all(row.startswith('?? ') and within(row[3:], [root])
                    for row in status.decode().split('\0') if row), 'S1: isolated Git drift')
    copy.pop('gitStatus')
    copy['entries'] = [item for item in copy['entries'] if not within(item['path'], [root])]
    copy['refs'] = {ref: oid for ref, oid in copy['refs'].items() if ref != 'refs/m2/' + oid}
    if 'protection' not in run:
        def physical_files(data):
            return [item for item in data['entries'] if item['type'] != 'dir']
        require(physical_files(copy) == physical_files(snapshot), 'S1: isolated baseline drift')
        for key, value in (('main', snapshot), ('git', copy)):
            expected = auth.get('protectedTrees', {}).get(key)
            if auth['courseId'] != 'C' or expected is not None:
                require(expected == io.digest(value), 'S1: unverified baseline ' + key)
    protection = dict(main=snapshot, git=copy)
    if 'protection' in run:
        require(protection == run['protection'], 'S1: protected workspace changed')
    return protection


def m2_destination(auth, destination):
    import toolkit_evidence_inputs as io

    validate('m2Destination', destination)
    path = io.relative(destination['path'])
    require(within(path, auth.get('destinations', [])), 'S1: destination outside scope')
    return at(Path(auth['roots']['out']), path)


def m2_archive(repo, selection, frozen):
    """Check the original Git objects even when S3 must replace the working draft."""
    import toolkit_evidence_inputs as io

    origin = frozen['origin']
    for name in ('baseCommit', 'archiveCommit', 'recordCommit'):
        oid = origin[name]
        io.full_oid(repo, oid)
        require(io.git(repo, 'cat-file', '-t', oid) == b'commit\n', 'S3: missing commit')
    root = io.relative(origin['resourceRoot'])
    require(root == selection['resourceRoot'] and origin['lessonId'] == selection['lessonId'],
            'S3: wrong selection')
    path = io.relative(origin['manifest']['path'])
    require(not within(path, [root]), 'S3: manifest inside resource tree')
    obj = origin['recordCommit'] + ':' + path
    require(io.git(repo, 'rev-parse', obj).decode().strip() == frozen['manifestBlob']
            and io.file_info(path, io.git(repo, 'cat-file', 'blob', obj)) == origin['manifest'],
            'S3: wrong manifest')
    files = io.extract(repo, origin['archiveCommit'], root)
    require(files and io.encode(files) == io.encode(frozen['files']), 'S3: archive mismatch')
    value = io.digest(dict(schema='candidate.v1', files=files))
    require(value == frozen['inputDigest'], 'S3: input digest')
    if origin['kind'] == 'historical':
        import toolkit_evidence_domain as history
        require(history.archive(repo, None)[:2] == (origin, files), 'S3: historical identity')
    else:
        base, archive, record = (origin[k] for k in ('baseCommit', 'archiveCommit', 'recordCommit'))
        for child, parent in ((archive, base), (record, archive)):
            parents = [line for line in io.git(repo, 'cat-file', 'commit', child).split(b'\n\n')[0].splitlines()
                       if line.startswith(b'parent ')]
            require(parents == [b'parent ' + parent.encode()], 'S3: parent mismatch')
        evidence = frozen['evidence']
        manifest = dict(schema='m2.v1', selection=selection, archiveCommit=archive,
                        candidateId=value, files=files, evidenceDigest=io.digest(evidence))
        require(base == selection['main'] and origin['repository'] == evidence['repository']
                and path == '.m2/manifest.json'
                and io.git(repo, 'cat-file', 'blob', obj) == io.encode(manifest)
                and io.git(repo, 'cat-file', 'blob', record + ':.m2/domain.json') == io.encode(evidence)
                and io.git(repo, 'rev-parse', '--verify', 'refs/m2/' + record).decode().strip() == record
                and io.extract(repo, record, root) == files, 'S3: record or evidence mismatch')
        require(origin['kind'] == 'new' and origin['candidateId'] == value, 'S3: candidate mismatch')
    return origin['candidateId']


def m2_candidate(repo, selection, frozen):
    import toolkit_evidence_inputs as io

    candidate_id = m2_archive(repo, selection, frozen)
    if frozen['origin']['kind'] == 'new':
        require(io.inventory(repo / selection['resourceRoot']) == frozen['files'], 'S3: draft changed')
    return candidate_id


def m2_build(auth, frozen, tool):
    import toolkit_evidence_inputs as io

    require(auth['builder'] == 'toolkit' and auth['target'] != 'content', 'S6: no toolkit authorization')
    require(set(tool) == {'locks', 'adapter', 'runtime'}, 'S6: tool fields')
    locks = tool['locks']
    require([f['path'] for f in locks] == ['package-lock.json', 'package.json', 'toolkit.lock.json']
            and tool['adapter']['path'] == 'scripts/toolkit_adapter.py', 'S6: tool inputs')
    for item in [*locks, tool['adapter']]:
        validate('m2File', item)
        require(type(item['size']) is int, 'S6: file size')
    runtime = tool['runtime']
    strings = 'os arch python node npm cli lds mermaidCli puppeteer locale timezone'.split()
    require(set(runtime) == {*strings, 'chromium', 'browserSha256', 'fonts', 'libraries', 'sandbox'}
            and all(validate('text', runtime[k]) for k in strings) and runtime['cli'] == '1.0.0',
            'S6: runtime')
    for key in ('fonts', 'libraries'):
        require(isinstance(runtime[key], dict) and all(isinstance(v, str) for v in runtime[key].values()),
                'S6: runtime inventory')
    if runtime['chromium'] is None:
        require(runtime['browserSha256'] is runtime['sandbox'] is None
                and not runtime['fonts'] and not runtime['libraries'], 'S6: unexpected browser')
    else:
        validate('sha', runtime['browserSha256'])
        require(validate('text', runtime['chromium']) and type(runtime['sandbox']) is bool,
                'S6: browser')
    return io.digest(dict(schema='build.v1', candidateId=frozen['origin']['candidateId'],
                          inputDigest=frozen['inputDigest'], mode=auth['mode'], render=auth['render'], tool=tool))


def m2_page(candidate_id, build_id, entry, product):
    import toolkit_evidence_inputs as io

    files = io.inventory(product)
    require(io.relative(entry) in {f['path'] for f in files}, 'S6: missing entry')
    page = dict(schema='page.v1', candidateId=validate('sha', candidate_id),
                buildId=validate('sha', build_id), entry=entry, files=files)
    return dict(page, pageId=io.digest(page))


def m2_delivery(run, destination, product):
    """Called independently against staged goods and again against out."""
    import toolkit_evidence_inputs as io

    selection, auth = run['selection'], run['authorization']
    m2_destination(auth, destination)
    files = io.inventory(product)
    parents = {parent for row in files for parent in Path(row['path']).parents}
    require(all(p.relative_to(product) in parents for p in product.rglob('*') if p.is_dir()),
            'S8: unexpected empty directory')
    candidate = run['candidate']
    page_id = None
    if auth['target'] == 'content':
        require(files == candidate['files'], 'S8: content mismatch')
    else:
        page = run['page']
        require(page == m2_page(candidate['origin']['candidateId'], page['buildId'], page['entry'], product)
                and files == page['files'], 'S8: page mismatch')
        page_id = page['pageId']
    data = {k: selection[k] for k in ('courseId', 'lessonId', 'version')}
    data.update(schema='delivery.v1', candidateId=candidate['origin']['candidateId'],
                pageId=page_id, target=auth['target'], destination=destination, files=files)
    return dict(data, deliveryId=io.digest(data))


# M2-05: checked task envelopes; the Codex controller alone creates independent seats.
CONTENT_CHECKS = {
    'preflight': 'authority baseline roots lock mapping prerequisites facts',
    'research': 'version method tests evidence-grade counterexample limitations',
    'design': 'goals prerequisites steps independent-practice criteria migration',
    'write': 'markdown resources source-bindings',
    'freeze': 'inventory archive manifest',
    'repair': 'before after regression',
    'trial': 'before after regression',
    'diagnose': 'cause earliest-stage',
    'teaching': 'hidden-answer input prediction state failure termination transfer gate-b-content',
    'technical': 'accepted-sha methods call-chain write-owner line-ranges negative-cases '
                 'scripted-boundary plan-boundary failure scenario-grade gate-b-content',
    'delivery': 'content-only',
}


def m2_source(packet):
    return at(Path(packet['auth']['roots']['git']), packet['selection']['resourceRoot'])


def m2_freeze_state(packet):
    """A failed writer may be replaced only when no Git publication was left in doubt."""
    import toolkit_evidence_inputs as io
    repo = Path(packet['auth']['roots']['git'])
    return fingerprint(dict(files=io.inventory(m2_source(packet)),
                            refs=io.git(repo, 'for-each-ref', 'refs/m2').decode(),
                            objects=io.tree(repo / '.git' / 'objects')))


def m2_freeze(packet, frozen=None):
    """Only the freeze seat writes objects. Controller passes frozen for read-only replay."""
    require(packet['duty'] == 'freeze', 'not freeze seat')
    selected = packet['selection']
    try:
        return domain.candidate_files(Path(packet['auth']['roots']['git']),
                                      selected['lessonId'], selection=selected, current=packet['current'],
                                      authorization=packet['auth'], research=packet['research'], frozen=frozen)
    except ValueError as exc:
        if frozen is None:
            import toolkit_evidence_inputs as io
            io.write(safe(packet['output']), encode(dict(packet=fingerprint(packet), error=str(exc))))
        raise


def m2_content_domain(packet, report):
    if packet['duty'] == 'research':
        require(packet['research']['sourceSha'] == packet['selection']['sourceSha'],
                'S2: Accepted SHA')
    if packet['duty'] != 'technical':
        return
    # Deterministic backstop for explicit false claims. Meaning and provenance still
    # require independent source review, including differently worded assertions.
    text = read(m2_source(packet) / 'content.md').decode()
    if re.search(r'Scripted\s*(?:行为|结果)?\s*(?:已|能|可|可以|足以)?(?:证明|等同|代表)'
                 r'[^。！？\n]{0,10}Driver|(?:计划|规划)\s*(?:能力|功能)?\s*已实测', text, re.I):
        require(any(d['severity'] in ('P0', 'P1') and d['resume'] == 'S2'
                    for d in report['defects']), 'S2: unsupported engineering claim')


def m2_submit(packet, findings, *, verdicts=None, defects=None, frozen=None, blind=True, enhancements=None):
    """Called by the assigned seat, once, in its own output directory."""
    import toolkit_evidence_inputs as io
    result = dict(packet=fingerprint(packet), findings=findings, frozen=frozen, blind=blind,
                  defects=[] if defects is None else defects, enhancements=enhancements)
    if packet['duty'] in CONTENT:
        result['verdicts'] = verdicts
    for field in ('taskId', 'agentId', 'runId', 'duty', 'candidateId'):
        result[field] = packet[field]
    if packet['duty'] == 'delivery':
        result['delivery'] = m2_delivery(packet['goods'], packet['destination'], m2_source(packet))
    if packet['duty'] == 'trial':
        result['trial'] = io.inventory(Path(packet['output']).parent / 'trial')
    if packet['duty'] in ('repair', 'write'):
        result['files'] = io.inventory(m2_source(packet))
    io.write(safe(packet['output']), encode(result))


def m2_disposition(text):
    value = validate('text', text).strip()
    require(not re.search(r'(?:尚?未|没有|无需|不曾|待)(?:进行|完成)?(?:试修|复验|尝试|检查|验证)'
                          r'|^(?:无|待定|暂无|略|待补|占位|TBD|TODO|NONE|N/A|PASS|[-.]+)$'
                          r'|^(?:not |no )(?:tested|attempt|retest|verified|tried)', value, re.I),
            'incomplete disposition')


def m2_content_report(packet, report):
    """Reject stale, cross-seat, incomplete and unbound approvals before adjudication."""
    import toolkit_evidence_inputs as io
    duty = packet['duty']
    identity = ('taskId', 'agentId', 'runId', 'duty', 'candidateId')
    fields = set(identity) | {'packet', 'findings', 'frozen', 'blind', 'defects', 'enhancements'}
    if duty in CONTENT:
        fields.add('verdicts')
    if duty == 'trial':
        fields.add('trial')
        trial = io.inventory(Path(packet['output']).parent / 'trial')
        original = io.inventory(m2_source(packet))
        require(report['trial'] == trial and trial != original
                and [f['path'] for f in trial] == [f['path'] for f in original],
                'missing or unchanged isolated trial')
    if duty in ('repair', 'write'):
        fields.add('files')
        require(report['files'] == io.inventory(m2_source(packet)), 'S3: changed author inputs')
    if duty == 'delivery':
        fields.add('delivery')
        require(report['delivery'] == m2_delivery(packet['goods'], packet['destination'], m2_source(packet)),
                'S8: wrong content receipt')
    require(set(report) == fields and report['packet'] == fingerprint(packet)
            and all(report[k] == packet[k] for k in identity), 'wrong seat or version')
    require(report['blind'] is True, 'contaminated review')
    findings = report['findings']
    require(isinstance(findings, dict) and set(findings) == set(packet['checks'])
            and all(isinstance(v, str) and v.strip() for v in findings.values()), 'missing hard checks')
    for key, evidence in findings.items():
        if key.startswith(('attempt-', 'retest-')):
            m2_disposition(evidence)
    defects = report['defects']
    require(isinstance(defects, list) and (not defects or duty in CONTENT or duty == 'diagnose'),
            'invalid defect report')
    for issue in defects:
        require(issue['resume'] in ('S2', 'S3', 'unknown') and issue['severity'] in ('P0', 'P1', 'P2', 'P3'),
                'invalid content defect')
        validate('text', issue['reason'])
        require(set(issue) <= {'severity', 'reason', 'resume', 'impact', 'decision', 'attempt', 'risk',
                               'recommendation', 'retest'}, 'unexpected identifying review field')
        if issue['severity'] == 'P3':
            m2_disposition(issue['impact'])
            require(issue.get('decision') in ('采纳', '暂缓'), 'invalid P3 decision')
        if issue['severity'] == 'P2' and set(issue) - {'severity', 'reason', 'resume'}:
            check = issue.get('retest')
            evidence = packet.get('attempts', {}).get(check)
            require(evidence and evidence['digest'] == issue.get('attempt')
                    and evidence['reason'] == issue['reason'] and evidence['resume'] == issue['resume']
                    and report['verdicts'].get(check) == 'PASS', 'unbound P2 disposition')
            for key in ('reason', 'decision', 'risk', 'impact', 'recommendation'):
                m2_disposition(issue.get(key))
    negative = re.compile(r'^(?:FAIL|BLOCKED|SKIPPED|NOT\s+APPLICABLE|N/A)\b|^(?:未执行|未验证|未通过|不通过|失败|不适用)', re.I)
    if duty in CONTENT:
        verdicts = report['verdicts']
        require(isinstance(verdicts, dict) and set(verdicts) == set(findings)
                and all(v in ('PASS', 'FAIL', 'BLOCKED') for v in verdicts.values()), 'missing check verdict')
        require(all(v != 'PASS' or not negative.match(findings[k].strip()) for k, v in verdicts.items()),
                'conflicting evidence')
        hard = any(d['severity'] in ('P0', 'P1') for d in defects)
        require(('FAIL' in verdicts.values()) == hard, 'failed check requires hard defect')
    else:
        require(not any(negative.match(v.strip()) for v in findings.values()), 'hard check not passed')
    if duty == 'diagnose':
        require(not defects, 'diagnosis unresolved')
        require(findings['earliest-stage'] in ('S2', 'S3'), 'unresolved cause')
    if duty == 'freeze':
        require(report['frozen'] is not None, 'missing archive')
        m2_freeze(packet, report['frozen'])
    else:
        require(report['frozen'] is None, 'unexpected archive')
    enhancements = packet.get('enhancements')
    if enhancements:
        rows = report['enhancements']
        require(isinstance(rows, dict) and set(rows) == set(enhancements), 'incomplete enhancement review')
        for name, sha in enhancements.items():
            row = rows[name]
            require(row['sha256'] == sha and row['offline'] is True and row['safe'] is True,
                    'changed or unsafe enhancement')
            for field in ('purpose', 'binding', 'wholePageAccess'):
                validate('text', row[field])
    else:
        require(report['enhancements'] is None, 'unrequested enhancement')
    m2_content_domain(packet, report)
# End M2-05


def legacy_alias(repo, oid, paths):
    import toolkit_evidence_inputs as io
    alias = 'docs/course-archive/main-2026-12-14/course-v2/pipeline.md'
    require(io.git(repo, 'ls-tree', oid, '--', alias).startswith(b'120000 blob ')
            and io.git(repo, 'cat-file', 'blob', oid + ':' + alias) == b'../../../course-v2/pipeline.md'
            and 'docs/course-v2/pipeline.md' in paths, 'legacy archive alias')


def _legacy_blobs(repo, oid, items):
    """Read all original bytes in one local Git process, with no fallback to HEAD."""
    import io
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
    batch = ''.join(oid + ':' + item['path'] + '\n' for item in items)
    stream = io.BytesIO(subprocess.check_output(['git', 'cat-file', '--batch'], cwd=repo,
                                               env=env, input=batch.encode()))
    for item in items:
        header = stream.readline().split()
        require(len(header) == 3 and header[1] == b'blob', 'missing legacy blob: ' + item['path'])
        data = stream.read(int(header[2]))
        require(stream.read(1) == b'\n' and digest(data) == item['sha256'], 'legacy blob: ' + item['path'])
    require(not stream.read(), 'unexpected Git output')


# Several checkpoints share a runId. Each page points to its own original.
_L01_RUNS = {
    'a6daf30a7f29a4c51cfa8f19a281b9ca1417bd45417a307e4d3532b91f05b55c': (
        'docs/course-archive/L01/iterations/header/run.json',
        '457795930e8a13b37981062dd5fd38977c20a870b36f4662f1b95a220b4e901c'),
    '16ed92b8a05573a824f3307fecf01b63f4a3b327e53735489f3f4c1f8e0cd5f2': (
        'docs/course-archive/L01/lds-0.1.0/run.json',
        '13f133ad7690ec2334f5eadff9e8d54514a27b530bd9df3056a86ddfb123e909'),
    'aa16ee6434dc60591cff42a82fec8176b546e02e22c16ac7cc9ee8a254208700': (
        'docs/course-archive/L01/lds-0.2.0/v020/run.json',
        'adaaec3c62d15d3a938264638822f1e8cbddc1328cb2752d9688192c367303d0'),
    '2c46d70fec0a79fea055d521126950579f92f217b530c7624564c7760f8ef06b': (
        'docs/acceptance/L01/v030/run.json',
        'e6c160a904df7319e20f613b8ae96eba288cce30f6a7eb1408b0ef884f848c56'),
}


def legacy_snapshot(repo, run):
    """Offline replay. No current build_inputs, worktree substitution or status promotion."""
    import toolkit_evidence_inputs as io

    validate('run', run)
    require(run['version'] == '1.0.0', 'legacy only')

    def commit(oid):
        io.full_oid(repo, oid)
        require(io.git(repo, 'cat-file', '-t', oid) == b'commit\n', 'missing original commit')

    candidates = {c['candidateId'] for c in run['candidates']}
    require(all(c['lessonId'] == run['lessonId'] for c in run['candidates'])
            and all(p['candidateId'] in candidates and
                    (p['pageId'] != run['pageId'] or p['candidateId'] == run['candidateId'])
                    for p in run['pages']), 'legacy page candidate mismatch')
    commit(run['mainCommit'])
    commit(run['authorization']['baseline'])
    require(run['pageId'] in _L01_RUNS, 'unknown L01 checkpoint')
    name, expected = _L01_RUNS[run['pageId']]
    raw = io.read(REPO / name)
    require(digest(raw) == expected, 'missing original L01 run')
    original = io.decode(raw)
    keys = ('runId', 'lessonId', 'authorization', 'mainCommit', 'candidateId', 'pageId', 'candidates', 'pages')
    require(all(run[k] == original[k] for k in keys), 'legacy snapshot not anchored')
    for group, key, revision, items in [('candidates', 'candidateId', 'sourceCommit', 'files'),
                                        ('pages', 'pageId', 'buildCommit', 'inputs')]:
        for obj in run[group]:
            oid = obj[revision]
            commit(oid)
            require(obj[key] == fingerprint({k: v for k, v in obj.items() if k != key}),
                    'legacy identity mismatch')
            paths = [x['path'] for x in obj[items]]
            require(paths == sorted(set(paths)), 'legacy file list')
            _legacy_blobs(repo, oid, obj[items])
            if group == 'pages':
                legacy_alias(repo, oid, paths)
        require(run[key] is None or any(obj[key] == run[key] for obj in run[group]), 'legacy pointer')
    return dict(runId=run['runId'], status=run['status'], candidateId=run['candidateId'],
                pageId=run['pageId'], deliveryStatus=None, publicationStatus=None,
                gateB=None, learning=None)


# M2-07. The production 1.0.0 browser and JSONL readers above remain independent.
PAGE_SEATS = (*PAGE, 'domain')


def _page_actions(root, run):
    import toolkit_evidence_inputs as io
    slots = run['receipts']
    for task in run['tasks']:
        if task['role'] != 'page-fix':
            continue
        tid = task['taskId']
        if 'stop.' + tid in slots:
            continue
        launch = slots[tid]
        receipt(root, run, task, launch, task['receipt'])
        action = parse(verify(root, launch['result']))
        require(action['packet'] == task['receipt']['sha256']
                and action['evidence'] == io.inventory(at(root, task['writes'][1])),
                'changed diagnosis or correction evidence')


def page_content(root, run):
    """Re-read the sealed S1–5 chain, including preflight, author and freeze."""
    _page_actions(root, run)
    receipts = run['receipts']
    state = receipts['content.v1']
    done = state['accepted']
    candidate = run['candidate']
    research = candidate['evidence']['research']
    require(run['contentStatus'] == 'Content Ready' and candidate['origin']['kind'] == 'new'
            and state['research'] == fingerprint(research) and not state.get('blocked')
            and {'preflight', 'research', 'design', 'freeze', *CONTENT} <= done.keys()
            and ('write' in done or 'repair' in done), 'S5: incomplete content chain')
    s6_reviews(root, run, candidate['origin']['candidateId'])
    for duty, pointer in done.items():
        report = parse(verify(root, pointer))
        tid = report['taskId']
        task, = [t for t in run['tasks'] if t['taskId'] == tid]
        packet_ref = receipts['send.' + tid]
        packet = parse(verify(root, packet_ref))
        launch = parse(verify(root, receipts['launch.' + tid]))
        receipt(root, run, task, launch, packet_ref)
        require(task['receipt'] == pointer and task['duty'] == duty
                and all(task[k] == packet[k] for k in ('taskId', 'role', 'duty', 'agentId', 'checks', 'stage', 'writes'))
                and packet['runId'] == run['runId'] and packet['selection'] == run['selection']
                and packet['auth'] == run['authorization'], 'S5: wrong accepted task')
        if duty in (*CONTENT, 'freeze', 'design', 'research'):
            require(packet['research'] == research, 'S2: wrong research')
        if duty == 'freeze':
            require(report['frozen'] == candidate, 'S3: wrong freeze')
        # A superseded writer's bytes need not match a later repair.
        if duty == 'write' and 'repair' in done:
            require(report['packet'] == packet_ref['sha256'], 'S3: wrong writer')
        else:
            m2_content_report(packet, report)


def page_build(root, run):
    """Recompute only from immutable S6 records. No CLI or dependency on temp."""
    import toolkit_evidence_inputs as io
    page, auth = run['page'], run['authorization']
    approval = run['approvals']['S6']
    calls = run['calls'][-2:]
    require(run['buildStatus'] == 'Built' and run['qualifications']['build']['ok'] is True
            and len(set(calls)) == 2 and calls[-1] == approval['adapterId']
            and approval['product'] == 'runs/' + calls[-1] + '/product'
            and page['entry'] == ('lesson.html' if auth['mode'] == 'single' else 'lesson/index.html'),
            'S6: invalid Built receipt')
    sealed = []
    for uid in calls:
        vault = at(root, 'build/evidence/' + uid)
        sealed.append(io.digest(io.inventory(vault)))
        outputs = parse(read(vault / 'evidence/outputs.json'))
        require(outputs['status'] == 'pass' and outputs['runId'] == uid
                and outputs['entry'] == 'product/' + page['entry']
                and all(outputs[k] == page[k] for k in ('files', 'buildId', 'candidateId')),
                'S6: archived output mismatch')
    for duty in ('execute', 'verify'):
        t = next((t for t in reversed(run['tasks']) if t['role'] == 'build' and t['duty'] == duty), None)
        require(t and t['stage'] == 'S6', 'S6: missing build seat')
        launch = run['receipts'][t['taskId']]
        receipt(root, run, t, launch, t['receipt'])
        pkt = parse(verify(root, t['receipt']))
        require(pkt['agent'] == t['agentId'] and pkt['calls'] == calls and pkt['duty'] == duty
                and pkt['runId'] == run['runId'] and pkt['approval'] == run['approvals']['S5']
                and pkt['recipe'] == run['basis']['recipe'] and pkt['checks'] == t['checks']
                and launch['result']['path'] == t['writes'][0]
                and (duty != 'verify' or launch['result'] == approval['receipt']), 'S6: stale seat')
        result = parse(verify(root, launch['result']))
        obs = result['observed']
        require(result == s6_report(root, t, obs, result['checks'])
                and all(item['verdict'] == 'PASS' for item in result['checks'].values())
                and obs['sealed'] == sealed and obs['page'] == page
                and obs['product'] == str(Path(auth['roots']['temp']) / approval['product'])
                and m2_build(auth, run['candidate'], obs['tool']) == page['buildId'],
                'S6: incomplete, changed or failed build evidence')


def page_submit(packet, findings, verdicts, observed, *, defects=None, blind=True):
    """One immutable report, written only by the assigned reviewer."""
    import toolkit_evidence_inputs as io
    result = {k: packet[k] for k in HEADER}
    result.update(packet=fingerprint(packet), findings=findings, verdicts=verdicts,
                  observed=observed, blind=blind, defects=[] if defects is None else defects,
                  evidence=io.inventory(safe(packet['evidence'])))
    io.write(safe(packet['output']), io.encode(validate('m2PageReview', result)))


@lru_cache(maxsize=128)
def _page_png(data):
    from io import BytesIO
    from PIL import Image
    width = screenshot_width(data)
    with Image.open(BytesIO(data)) as image:
        require(image.size[0] == width and not image.is_animated
                and min(image.convert('RGBA').getextrema()[3]) == 255
                and any(lo != hi for lo, hi in image.convert('RGB').getextrema()), 'S7: blank screenshot')
        return image.size


def _request_cells(log, moved, entry):
    from urllib.parse import unquote, urlsplit
    loaded = set()
    for row in log:
        require(isinstance(row, list) and len(row) >= 3, 'S7: malformed request log')
        cell, event, value = row[:3]
        if event == 'console':
            require(value != 'error', 'S7: console error')
            continue
        require(event == 'request', 'S7: blocked request, browser error or failure')
        url = urlsplit(value)
        if url.scheme in ('data', 'blob', 'about'):
            require(not value.startswith(('blob:http:', 'blob:https:')), 'S7: remote object')
            continue
        path = Path(unquote(url.path))
        require(url.scheme == 'file' and not url.netloc and safe(path).is_relative_to(moved)
                and path.is_file(), 'S7: external or missing resource')
        if path == entry:
            loaded.add(cell)
    return loaded


def _page_track(evidence, track, size=None):
    rows = parse(read(at(evidence, track['file'])))
    require(rows and len(rows) == track['count'] and track['overflow'] <= 0
            and track['end'] == 0 and abs(track['reach'] - track['max']) <= 1,
            'S7: missing scroll coverage')
    sweeps = {}
    for row in rows:
        require(row['scrollWidth'] <= row['width'] and row['reading']['width'] > 0
                and row['toc']['width'] > 0 and (not size or (row['width'], row['height']) == size),
                'S7: broken layout or wrong scroll viewport')
        sweeps.setdefault((row.get('pass', row.get('speed')), row['dir']), []).append(row['y'])
    steps = {'slow': .13, 'fast': .78}
    require(set(sweeps) == {(speed, sign) for speed in steps for sign in (-1, 1)},
            'S7: missing two-way scroll traces')
    height = rows[0]['height']
    for (speed, sign), positions in sweeps.items():
        ys = positions if sign == 1 else positions[::-1]
        require(ys[0] == 0 and abs(ys[-1] - track['max']) <= 1
                and all(0 <= b - a <= height * steps[speed] + 1 for a, b in zip(ys, ys[1:])),
                'S7: incomplete or reversed sweep')


def _page_probe(packet, b, evidence, html, shots):
    """Bind raw browser cells, frame logs and click results to this moved tree."""
    from collections import defaultdict
    from urllib.parse import unquote, urlsplit
    moved = evidence / '中文 空格'
    raw = parse(read(at(evidence, b.get('raw', 'observations.json'))))
    require(all(raw[k] == b[k] for k in ('taskId', 'pageId', 'htmlSha256', 'url', 'browser',
            'widths', 'nativeZoom', 'zoom', 'offline', 'noJS', 'keyboard', 'reducedMotion',
            'requests', 'coordinates', 'downloads', 'screenshots'))
            and parse(read(at(evidence, b.get('errors', 'errors.json')))) == [], 'S7: inconsistent probe')
    loaded = _request_cells(parse(read(at(evidence, b['requests']))), moved, html)
    cells = defaultdict(lambda: defaultdict(list))
    indexed = set()
    for key, action, data in parse(read(at(evidence, b['coordinates']))):
        cells[key][action].append(data)
        if isinstance(data, dict) and data.get('png'):
            name = data['png']
            # Chromium may capture CSS pixels or physical pixels at native 200%.
            zoom = cells[key]['browser'][0]['getZoom']
            sizes = {(data['width'] * z, data['height'] * z) for z in (1, zoom)}
            require(name in shots and name not in indexed and shots[name] in sizes,
                    'S7: screenshot missing or mismatched')
            indexed.add(name)
    require(indexed == shots.keys(), 'S7: unbound screenshots')
    required = {(320, 640), (390, 844), (768, 900), (1440, 900)}
    compact = packet['role'] == 'domain'
    source = {name: read(at(m2_source(packet), name)) for name in domain.page_downloads(packet)}
    coverage, clicks = set(), set()
    zoom = False
    for key, actions in cells.items():
        match = re.fullmatch(r'(\d+)x(\d+)-js([01])-z([12])-f(\d+)', key)
        require(match and key in loaded, 'S7: missing navigation')
        width, height, js, scale, font = map(int, match.groups())
        proof, = actions['browser']
        state, = actions['initial']
        after = proof['after']
        url = urlsplit(state['url'])
        require(url.scheme == 'file' and not url.netloc and unquote(url.path) == str(html)
                and state['width'] == width == after['width'] and state['height'] == height == after['height']
                and after['dpr'] == proof['getZoom'] == scale and after['scale'] == 1
                and after['online'] is False and after['reduced'] is True and after['font'] == f'{font}px'
                and (js or all(v is None for v in after['scripts']))
                and state['reading']['width'] > 0 and state['focus']['tag'], 'S7: wrong browser cell')
        zoom |= proof == b['zoom'] and scale == 2
        viewport = width, height
        if font == 16:
            coverage.add((viewport, js, scale))
        if not compact:
            track, = actions['track']
            _page_track(evidence, track, (width, height))
        if scale != 1 or font != 16 or viewport not in required:
            continue
        inventory, = actions['inventory']
        if compact and hasattr(domain, 'validate_visible_scenarios'):
            domain.validate_visible_scenarios(packet, inventory['text'])
        require(inventory['text'].strip() and inventory['headings'] and actions['first-tab']
                and actions['toc-tab'][0]['focus']['box']['width'] > 0 and actions['enter']
                and actions['end-backtab'], 'S7: missing text or focus coordinates')
        if not compact and width in (320, 1440):
            require(actions['sequence'] and actions['back'] and actions['reload']
                    and actions['forward'] and actions['again-back']
                    and any(k.startswith('fresh-') for k in actions), 'S7: missing deep link history')
        names = set()
        for name, path, size, sha, same, asset, local in actions['download']:
            dest = at(evidence, path)
            require(name in source and dest.name == Path(name).name and not dest.is_relative_to(moved)
                    and read(dest) == source[name] and size == len(source[name]) and sha == digest(source[name])
                    and same is not False and (not asset or local is True), 'S7: wrong click or download')
            names.add(name)
            clicks.add((name, path))
        require(names == source.keys() and len(actions['download-hit']) == len(actions['download']),
                'S7: incomplete download coverage')
    required_zoom = {(320, 640)} if compact else required
    require(zoom and all((w, js, scale) in coverage for js in (0, 1) for scale in (1, 2)
                         for w in (required if scale == 1 else required_zoom))
            and set(b['downloads'].items()) <= clicks, 'S7: missing browser cells or clicks')


def page_browser(packet, b):
    from urllib.parse import unquote, urlsplit
    evidence = safe(packet['evidence'])
    page = packet['page']
    moved = at(evidence, '中文 空格')
    html = at(moved, page['entry'])
    url = urlsplit(b['url'])
    require(url.scheme == 'file' and not url.netloc and not url.query and not url.fragment
            and unquote(url.path) == str(html) and b['htmlSha256'] == digest(read(html))
            and b['taskId'] == packet['taskId'] and b['pageId'] == page['pageId']
            and m2_page(page['candidateId'], page['buildId'], page['entry'], moved) == page,
            'S7: wrong page, task or moved tree')
    version = re.search(r'\d+\.\d+\.\d+\.\d+', str(packet['basis']['browser']))
    require(re.search(r'chrom(?:e|ium).*\d', b['browser'], re.I)
            and (not version or version[0] in b['browser']) and b['offline'] is True and b['noJS'] is True,
            'S7: wrong browser or online')
    widths = {320, 390, 768, 1440}
    require(widths <= set(b['widths']) and b['screenshots'] and b['nativeZoom'] == 200,
            'S7: incomplete viewports')
    shots = {name: _page_png(read(at(evidence, name))) for name in b['screenshots']}
    before, after = b['zoom']['before'], b['zoom']['after']
    require(before['width'] > after['width'] > 0 and abs(before['width'] - 2 * after['width']) <= 2
            and after['dpr'] == 2 * before['dpr'] > 0, 'S7: native zoom not established')
    require(widths <= {size[0] for size in shots.values()} and len(shots) == len(b['screenshots'])
            and b['keyboard'] is True and b['reducedMotion'] is True,
            'S7: missing screenshot or accessibility check')
    _page_probe(packet, b, evidence, html, shots)
    if packet['role'] != 'visual':
        downloads = b['downloads']
        require(set(downloads) == set(domain.page_downloads(packet)), 'S7: missing or extra downloads')
        for source, saved in downloads.items():
            path = at(evidence, saved)
            require(not path.is_relative_to(moved) and path.name == Path(source).name
                    and read(path) == read(at(m2_source(packet), source)), 'S7: wrong download name or bytes')
    domain.validate_page(packet, b, evidence)


def page_action_submit(packet, findings, *, outcome=None):
    """Only the assigned diagnosis/trial seat writes its report and trial evidence."""
    import toolkit_evidence_inputs as io
    require(packet['role'] == 'page-fix', 'wrong duty')
    result = dict(taskId=packet['taskId'], agentId=packet['agentId'], packet=fingerprint(packet),
                  findings=findings, evidence=io.inventory(safe(packet['evidence'])))
    if packet['duty'] == 'repair':
        result.update(before=packet['failure']['recipe'], after=packet['basis']['recipe'], outcome=outcome)
    io.write(safe(packet['output']), io.encode(result))


def _page_residual(packet, observed, issue, used):
    """A trial and its retest must be separate from routine browser output."""
    require(issue['resume'] != 'unknown' and issue.get('decision') in ('接受残留', '已修复'),
            'S7: unresolved P2')
    for key in ('attempt', 'risk', 'impact', 'recommendation', 'retest'):
        m2_disposition(issue.get(key))
    base = safe(packet['evidence'])
    regular = [observed.get(name) for name in ('requests', 'coordinates')]
    regular += observed.get('screenshots', []) + list(observed.get('downloads', {}).values())
    regular += [observed.get('raw', 'observations.json'), observed.get('errors', 'errors.json')]
    excluded = {digest(read(at(base, f))) for f in regular if f and at(base, f).exists()}
    for key in ('attempt', 'retest'):
        path = at(base, issue[key])
        data = read(path)
        require(data.strip() and not path.is_relative_to(base / '中文 空格')
                and digest(data) not in excluded | used, 'S7: reused or missing P2 evidence')
        used.add(digest(data))


def page_report(packet, report, product):
    import toolkit_evidence_inputs as io
    validate('m2PageReview', report)
    require(report['packet'] == fingerprint(packet) and all(report[k] == packet[k] for k in HEADER)
            and set(report['verdicts']) == set(report['findings']) == set(packet['checks'])
            and report['evidence'] == io.inventory(safe(packet['evidence']))
            and any(f['size'] for f in report['evidence']), 'wrong seat, checks or evidence')
    for key, text in report['findings'].items():
        if report['verdicts'][key] == 'PASS':
            m2_disposition(text)
            require(not re.match(r'^(?:FAIL|BLOCKED|SKIPPED|NOT RUN)\b|^(?:未执行|未验证|未通过|不通过|失败)',
                                 text.strip(), re.I), 'conflicting evidence')
    passed = all(v == 'PASS' for v in report['verdicts'].values()) and not any(
        d['severity'] in ('P0', 'P1') for d in report['defects'])
    used = set()
    for issue in report['defects']:
        require(issue['severity'] in ('P0', 'P1', 'P2', 'P3') and
                issue['resume'] in ('S2', 'S3', 'S6', 'S7', 'S8', 'unknown'), 'invalid page defect')
        m2_disposition(issue['reason'])
        if issue['severity'] == 'P3':
            m2_disposition(issue['impact'])
            require(issue['decision'] in ('采纳', '暂缓'), 'invalid P3 decision')
        if issue['severity'] == 'P2' and passed:
            _page_residual(packet, report['observed'], issue, used)
    if not passed:
        return False
    if packet['role'] == 'delivery':
        require(report['observed'] == m2_delivery(packet, packet['destination'], product),
                'S8: wrong delivery, location or goods')
    else:
        page_browser(packet, report['observed'])
    return True


def verify_delivery(root, delivery_id):
    """Offline receipt audit using only the sealed log and authorized out tree."""
    import toolkit_evidence_inputs as io
    root = safe(root)
    raw = io.read(root / 'run.json')
    run = validate('m2Run', io.decode(raw))
    auth, selected = run['authorization'], run['selection']
    name = fingerprint([selected['courseId'], selected['lessonId']])
    require(root == at(Path(auth['roots']['log']), run['runId'])
            and read(root.parent / '.locks' / (name + '.head')) == digest(raw).encode()
            and read(root / 'history' / (digest(raw) + '.json')) == raw
            and run['deliveryStatus'] and not run['pending'], 'S8: unsealed receipt')
    slots = run['receipts']
    approved = run['approvals']
    for saved in approved.values():
        verify(root, saved['receipt'])
    expected = slots[run['deliveryStatus']['key']]
    dest = run['basis']['destination']
    product = m2_destination(auth, dest)
    require(expected['deliveryId'] == validate('sha', delivery_id)
            and expected == m2_delivery(run, dest, product), 'S8: incomplete or conflicting destination')
    s6_reviews(root, run, run['candidate']['origin']['candidateId'])
    _page_actions(root, run)
    for t in run['tasks']:
        verify(root, t['receipt'])
    for key, item in slots.items():
        if key.startswith(('send.', 'launch.')):
            verify(root, item)
    roles = ('delivery',)
    if auth['target'] != 'content':
        page_build(root, run)
        roles += PAGE_SEATS
        decision = parse(verify(root, approved['S7']['receipt']))
        require(decision['page'] == run['page'] and run['verificationStatus'] == 'Verified',
                'S7: wrong verification')
    for role in roles:
        tid = slots['page.v1'][role]
        task, = [t for t in run['tasks'] if t['taskId'] == tid]
        launch = slots[tid]
        receipt(root, run, task, launch, task['receipt'])
        result = validate('m2PageReview', parse(verify(root, launch['result'])))
        require(task['role'] == result['role'] == role and result['packet'] == task['receipt']['sha256']
                and result['pageId'] == expected['pageId'] and result['candidateId'] == expected['candidateId']
                and result['verdicts'] == dict.fromkeys(task['checks'], 'PASS')
                and result['evidence'] == io.inventory(at(root, task['writes'][1]))
                and (result['observed'] == expected if role == 'delivery'
                     else decision['reviews'][role] == launch['result']), 'S8: unbound evidence')
    require(read(root / 'run.json') == raw, 'S8: journal changed')
    return expected
# End M2-07
