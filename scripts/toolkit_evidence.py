"""M1-04 independent invocation, evidence and readback. See evidence.md."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import uuid

import toolkit_evidence_domain as domain
import toolkit_evidence_inputs as io
import toolkit_evidence_receipt as audit
from toolkit_evidence_receipt import SCHEMA, load, require, same, status

REPO = Path(__file__).resolve().parents[1]
NAMES = ('environment', 'inputs', 'check', 'build', 'outputs', 'protected-paths', 'reproducibility')


def run_id(value):
    u = uuid.UUID(value)
    require(str(u) == value and u.version == 4, 'runId')
    return value


def identity(origin, files):
    value = io.digest(dict(schema='candidate.v1', files=files))
    candidate = origin['candidateId']
    require(origin['kind'] == 'historical' or (origin['kind'] == 'new' and candidate == value),
            'candidateId')
    return candidate, value


def build_id(candidate, value, req, tool):
    return io.digest(dict(schema='build.v1', candidateId=candidate, inputDigest=value,
                          mode=req['mode'], render=req['render'], tool=tool))


def request(r, options, before, source):
    action, mode = options['action'], options['mode']
    require(action in ('doctor', 'check', 'build'), 'action')
    doctor = action == 'doctor'
    require(mode is None if doctor else mode in ('single', 'directory'), 'mode')
    if options['peer'] is not None:
        require(action == 'build' and run_id(options['peer']) != r.name, 'invalid build peer')
    origin, files, mermaid = source
    if doctor:
        require(not options['enhanced'] and origin is None and files == []
                and mermaid is options['mermaid'], 'doctor')
    else:
        require(not options['mermaid'] and type(mermaid) is bool, 'frozen mermaid flag')
        identity(origin, files)
    render = 'render.json' if options['enhanced'] else None
    if render:
        require(any(f['path'] == render for f in files), 'render.json missing')
    target = None
    if action == 'build':
        target = 'product/lesson.html' if mode == 'single' else 'product/lesson'
    return dict(schema=SCHEMA, runId=run_id(r.name), action=action, mode=mode,
                target=target, render=render, before=before['local'], origin=origin,
                files=files, mermaid=mermaid)


def invoke(repo, r, req):
    args = audit.adapter_args(repo, req)
    call = dict(argv=args, cwd=str(r), exit=None, signal=None, launchError=None)
    out = err = b''
    try:
        process = subprocess.run(args, cwd=r, capture_output=True, stdin=subprocess.DEVNULL)
        out, err = process.stdout, process.stderr
        if process.returncode < 0:
            call['signal'] = audit.signal_name(-process.returncode)
        else:
            call['exit'] = process.returncode
    except OSError as exc:
        call['launchError'] = str(exc)
    unsealed = {}
    for key, raw in [('adapter.stdout', out), ('adapter.stderr', err)]:
        try:
            io.write(r / 'control' / key, raw)
        except (Exception, KeyboardInterrupt) as exc:
            unsealed[key] = raw
            call.setdefault('streamErrors', {})[key] = repr(exc)
    if unsealed:
        raise StreamFailure(call, unsealed)
    return call


class StreamFailure(Exception):
    def __init__(self, call, unsealed):
        super().__init__(call['streamErrors'])
        self.call = call
        self.unsealed = unsealed


def collect(repo, r, options, unsealed):
    facts = dict(options=options, before=None, after=None, call=None, request=None, errors=[])
    try:
        facts['before'] = io.snapshot(repo, r, 'before')
        audit.tool_files(repo)
        if options['action'] == 'doctor':
            (r / 'source').chmod(0o555)
            source = None, [], options['mermaid']
        else:
            source = io.freeze(repo, r, native=options['native']) if 'native' in options else io.freeze(repo, r)
        req = request(r, options, facts['before'], source)
        io.write(r / 'control/request.json', io.encode(req))
        facts['request'] = req
        facts['call'] = invoke(repo, r, req)
    except StreamFailure as exc:
        facts['call'] = exc.call
        unsealed.update(exc.unsealed)
        facts['errors'].append(repr(exc))
    except (Exception, KeyboardInterrupt) as exc:
        facts['errors'].append(repr(exc))
    try:
        facts['after'] = io.snapshot(repo, r, 'after')
    except (Exception, KeyboardInterrupt) as exc:
        facts['errors'].append(repr(exc))
    return facts


def records(r, facts):
    req = facts['request'] or {}
    rows = {
        'environment': dict(locks=None, adapter=None, actual=None),
        'inputs': dict(origin=req.get('origin'), files=req.get('files'), sourceAfter=None,
                       inputDigest=None, mermaid=req.get('mermaid')),
        'outputs': dict(target=None, entry=None, files=None, totalBytes=None, inventoryDigest=None),
        'protected-paths': dict(before=facts['before'], after=facts['after'], changes=[], entryDiff=[]),
        'reproducibility': dict(peerRunId=facts['options']['peer'], peerInventoryDigest=None,
                                equal=None, differences=[], steps=[
                                    'Verify C01 and reinstall offline per tools/learning-toolkit/README.md',
                                    'Freeze pinned Git objects into a fresh UUID using toolkit_evidence.py',
                                    io.encode(facts['options']).decode(),
                                    'Replay control/call.json argv with a new cwd and verify --run UUID'],
                                runExit=2, limitations=['No delivery, visual or domain approval']),
    }
    for key in ('check', 'build'):
        rows[key] = dict(mode=req.get('mode'), render=req.get('render'), command=None,
                         target=req.get('target') if key == 'build' else None, exit=None,
                         diagnostics=None, success=None, output=None, bytes=None)
    for row in rows.values():
        status(row, 'skipped', 'not executed')
        row.update(schema=SCHEMA, runId=r.name, action=facts['options']['action'],
                   candidateId=None, buildId=None)
    return rows


def compare(repo, r, rows, peer):
    require(run_id(peer) != r.name, 'same peer')
    previous = verify(repo, r.parent / peer, first=True)
    require(previous['reproducibility']['runExit'] == 0 and
            previous['outputs']['status'] == 'pass', 'peer did not pass')
    item = rows['reproducibility']
    item['peerInventoryDigest'] = previous['outputs']['inventoryDigest']
    item['differences'] = io.diff(previous['outputs']['files'], rows['outputs']['files'])
    item['equal'] = not item['differences'] and previous['outputs']['buildId'] == rows['outputs']['buildId']
    require(item['equal'], 'peer identity or inventory differs')
    for key in ('check', 'build'):
        same(previous[key]['diagnostics'], rows[key]['diagnostics'], 'peer diagnostics')
    status(item, 'pass')


def evaluate(repo, r, facts):
    rows = records(r, facts)
    errors = list(facts['errors'])
    before, after, req = facts['before'], facts['after'], facts['request']
    protected, inputs, env = (rows[k] for k in ('protected-paths', 'inputs', 'environment'))
    repro = rows['reproducibility']
    try:
        require(before and after, 'incomplete snapshot')
        protected['changes'] = io.changes(before, after)
        protected['entryDiff'] = io.diff(before['local']['entries'], after['local']['entries'])
        io.verify_inputs(repo, r, req, before, after)
        require(not protected['changes'], 'protected paths changed')
        status(protected, 'pass')
    except Exception as exc:
        errors.append(repr(exc))
        status(protected, 'fail', repr(exc), 'evidence')
    try:
        inputs['sourceAfter'] = io.inventory(r / 'source')
        require(req, 'no request')
        same(load(r / 'control/request.json'), req, 'request')
        source = req['origin'], req['files'], req['mermaid']
        same(request(r, facts['options'], before, source), req, 'request shape')
        same(inputs['sourceAfter'], req['files'], 'source changed')
        if req['origin']:
            candidate, value = identity(req['origin'], req['files'])
            inputs['inputDigest'] = value
            for row in rows.values():
                row['candidateId'] = candidate
            status(inputs, 'pass')
    except Exception as exc:
        errors.append(repr(exc))
        status(inputs, 'fail', repr(exc), 'evidence')
    result = None
    try:
        require(req, 'no request')
        result = audit.receipt(repo, r, req, after, rows, facts.get('call'))
    except Exception as exc:
        errors.append(repr(exc))
        if env['status'] != 'pass':
            status(env, 'fail', repr(exc), 'evidence')
        if req and req['target'] and rows['outputs']['status'] != 'pass':
            status(rows['outputs'], 'fail', repr(exc), 'evidence')
    # A missing lock or adapter must not hide commands already observed on disk.
    try:
        tool = audit.tool_files(repo)
        env.update(tool)
        if result and inputs['inputDigest'] and env['status'] == 'pass':
            tool['runtime'] = env['actual']['runtime']
            for row in rows.values():
                row['buildId'] = build_id(candidate, value, req, tool)
    except Exception as exc:
        errors.append(repr(exc))
        status(env, 'fail', repr(exc), 'evidence')
        if rows['outputs']['status'] == 'pass':
            status(rows['outputs'], 'fail', repr(exc), 'evidence')
    fragments = [key for key in ('stage', 'product') if os.path.lexists(r / key)]
    if fragments and rows['outputs']['status'] != 'pass':
        rows['outputs']['fragments'] = fragments
    if not errors:
        repro['runExit'] = result['exit']
        if result['exit']:
            if req['target'] and rows['build']['command']:
                status(rows['outputs'], 'fail', result['reason'], result['errorSource'])
            if any(row['status'] == 'interrupted' for row in rows.values()):
                status(repro, 'interrupted', result['reason'], result['errorSource'])
            else:
                status(repro, 'skipped', result['reason'])
        elif repro['peerRunId'] is not None:
            try:
                compare(repo, r, rows, repro['peerRunId'])
            except Exception as exc:
                errors.append(repr(exc))
        else:
            status(repro, 'skipped', 'awaiting repeat' if req['target'] else 'no product')
    if errors:
        status(repro, 'fail', ' / '.join(errors), 'evidence')
        repro['runExit'] = 2
    return rows


def handoff(r):
    files = []
    for directory in ('control', 'evidence'):
        for f in io.inventory(r / directory):
            files.append(dict(f, path=directory + '/' + f['path']))
    return dict(schema=SCHEMA, runId=r.name, files=files, digest=io.digest(files))


def verify(repo, r, first=False):
    run_id(r.name)
    failures = safe_root(repo, 'TOOLKIT_FAILURE_ROOT')
    require(not os.path.lexists(failures / r.name), 'external failure')
    same(load(r / 'handoff.json'), handoff(r), 'sealed inventory')
    facts = load(r / 'control/call.json')
    if first:
        require(facts['options']['peer'] is None, 'not a first run')
    rows = evaluate(repo, r, facts)
    for name, row in rows.items():
        same(load(r / 'evidence' / (name + '.json')), row, name)
    return rows


def failure(root, uid, exc, step, missing, call, unsealed):
    info = dict(schema=SCHEMA, runId=uid, status='fail', errorSource='evidence',
                runExit=2, reason=repr(exc), lastStep=step, missing=missing, call=call)
    try:
        require(root, 'no safe failure root')
        folder = root / uid
        folder.mkdir(mode=0o700)
        io.write(folder / 'failure.json', io.encode(info))
        r = Path(os.environ.get('TOOLKIT_RUN_ROOT', '')) / uid
        for key in ('adapter.stderr', 'adapter.stdout') if step != 'start' else ():
            try:
                raw = unsealed[key] if key in unsealed else io.read(r / 'control' / key)
                io.write(folder / key, raw)
            except (ValueError, OSError):
                pass
    except Exception as error:
        print('failure evidence unavailable', repr(error), file=sys.stderr)
    print(io.encode(info).decode(), file=sys.stderr)
    return 2


def safe_root(repo, name):
    root = Path(os.environ[name])
    require(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir()
            and all(not (p.is_relative_to(root) or root.is_relative_to(p))
                    for p in io.repository_paths(repo))
            and root.stat().st_uid == os.getuid() and root.stat().st_mode & 0o077 == 0,
            'unsafe ' + name)
    for key in (*domain.EXTERNAL, 'PUPPETEER_CACHE_DIR', 'npm_config_cache', 'PUPPETEER_EXECUTABLE_PATH'):
        if os.environ.get(key):
            path = Path(os.environ[key]).resolve()
            require(not root.is_relative_to(path) and not path.is_relative_to(root), key)
    return root


def main(options, *, repo=None, invocation=None):
    repo = REPO if repo is None else repo
    uid = run_id(invocation) if invocation is not None else str(uuid.uuid4())
    outside = None
    last = 'start'
    unsealed, call = {}, None
    missing = ['control/call.json', *['evidence/' + n + '.json' for n in NAMES], 'handoff.json']
    try:
        outside = safe_root(repo, 'TOOLKIT_FAILURE_ROOT')
        root = safe_root(repo, 'TOOLKIT_RUN_ROOT')
        other, outside = outside, None
        require(not (root.is_relative_to(other) or other.is_relative_to(root)), 'roots overlap')
        if options['action'] == 'verify':
            require(options['peer'] is None and not any(options[k] for k in
                    ('mode', 'enhanced', 'mermaid')), 'verify flags')
            uid = run_id(options['run'])
            return verify(repo, root / uid)['reproducibility']['runExit']
        outside = other
        require(options.pop('run') is None, '--run only for verify')
        while True:
            if invocation is not None:
                require(not os.path.lexists(other / uid) and not os.path.lexists(root / uid), 'S6: occupied invocation')
            if os.path.lexists(other / uid):
                uid = str(uuid.uuid4())
                continue
            r = root / uid
            try:
                r.mkdir(mode=0o700)
                break
            except FileExistsError:
                if invocation is not None:
                    raise
                uid = str(uuid.uuid4())
        print(uid, flush=True)
        for name in ('control', 'source', 'evidence'):
            (r / name).mkdir(mode=0o700)
        last = 'directories'
        facts = collect(repo, r, options, unsealed)
        call = facts['call']
        if facts['request'] is None:
            (r / 'evidence/commands').mkdir(mode=0o700)
        io.write(r / missing[0], io.encode(facts))
        last = missing.pop(0)
        rows = evaluate(repo, r, facts)
        for key in NAMES:
            io.write(r / missing[0], io.encode(rows[key]))
            last = missing.pop(0)
        if unsealed:
            raise OSError(call['streamErrors'])
        io.write(r / missing[0], io.encode(handoff(r)))
        last = missing.pop(0)
        return verify(repo, r)['reproducibility']['runExit']
    except (Exception, KeyboardInterrupt) as exc:
        missing.extend('control/' + key for key in unsealed)
        return failure(outside, uid, exc, last, missing, call, unsealed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('action', choices=['doctor', 'check', 'build', 'verify'])
    parser.add_argument('--mode', choices=['single', 'directory'])
    parser.add_argument('--enhanced', action='store_true')
    parser.add_argument('--mermaid', action='store_true')
    parser.add_argument('--peer')
    parser.add_argument('--run')
    sys.exit(main(vars(parser.parse_args())))
