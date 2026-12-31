"""MAR M1-04. Only the reviewed, immutable L02 archive is eligible."""
import os
from pathlib import Path

import toolkit_evidence_external as external
import toolkit_evidence_inputs as io

EXTERNAL = ('TOOLKIT_AUTOMATION', 'TOOLKIT_PREVIEW', 'TOOLKIT_PROGRESS', 'TOOLKIT_CLOUD_PREVIEW_ROOT')
# SHA-256 of the historical task ID in 63ae49f:docs/refactoring/04-Refactoring-Roadmap.md.
AUTOMATION_ID_SHA256 = '2ed9d9de1a494745598f57d0c9f1332018c5118ee9648b39e7b3ae6e0c51b30f'
BASE = '81a4db2a7f3da5769bd2496970cb479ee1283998'
ROOT = 'docs/course-v2/l02-candidate'
RECORD = 'e7541a8424e99f5226642a5784c938617d3b64fc'
ARCHIVE = '2be7ae3bcd87a1a87241938233193d371c57e796'
SOURCE = '78be98ad43752c007767bf1e66d4d8bd3e09ab59'
MANIFEST = 'docs/acceptance/L02/SHA256SUMS'
CANDIDATE = 'e6a0d7346bb9aa3c54434eeec73a47e9117c8d247c414ac79f9fcd4da1674ad8'
SUM = 'ec527d85be8a1a77198e0633f0a8e4e48633b60ec9d87fa550423499e5d12000'
REPOSITORY = 'https://github.com/linko-zhao/mini-agent-runtime'
GO = ('internal/model/model.go', 'internal/model/scripted.go',
      'internal/document/document.go', 'internal/runtime/driver.go',
      'internal/runtime/protocol.go', 'internal/runtime/protocol_test.go',
      'integration/runtime_test.go')
WATCH = sorted([
    '.github', 'AGENTS.md', 'STATUS.md', 'DESIGN.md', 'TEACHING-GUIDE.md',
    'go.mod', 'cmd', 'internal', 'integration', 'docs/architecture',
    'docs/acceptance', 'docs/course-archive', 'docs/refactoring', 'docs/course-v2',
    'docs/course-v2/manifest.json', 'docs/course-v2/knowledge-map.json',
    'docs/course-v2/index.html', 'docs/course-v2/pipeline.md', 'docs/course-v2/l01',
    'docs/course-v2/l01-candidate', 'docs/course-v2/l02', ROOT, 'docs/production',
    'docs/markdown-render-contract.md', 'scripts', 'scripts/toolkit_adapter.py',
    'tests', 'tools', 'tools/learning-toolkit',
])
REFS = {
    'archive/legacy-course-day34-2026-12-04': 'e3feaadaa0d013dc5e2785ab384a87a526ff6c8e',
    'archive/pre-greenfield-reset-2026-12-04': '63ae49f8d2ad2ea8ad74bfae35f6630ad496d972',
}


def require(ok, name):
    if not ok:
        raise ValueError(name)


def archive(repo, source):
    info = io.decode(io.git(repo, 'show', RECORD + ':docs/acceptance/L02/input.json'))
    for key, expected in dict(repository=REPOSITORY, commit=ARCHIVE, candidateId=CANDIDATE,
                              resourceRoot=ROOT, markdown=ROOT + '/content.md',
                              optionalRender=ROOT + '/render.json', sha256='SHA256SUMS').items():
        require(info[key] == expected, key)
    raw = io.git(repo, 'show', RECORD + ':' + MANIFEST)
    manifest = io.file_info(MANIFEST, raw)
    require(manifest['sha256'] == SUM, MANIFEST)
    require(io.git_tree(repo, RECORD, ROOT) == io.git_tree(repo, ARCHIVE, ROOT), ROOT)
    files = io.extract(repo, ARCHIVE, ROOT, None)
    lines = [f"{f['sha256']}  {ROOT}/{f['path']}" for f in files]
    require(len(files) == 11 and raw.decode().splitlines() == lines, 'L02 inventory')
    for path in GO:
        sample = ARCHIVE + ':' + ROOT + '/snippets/testdata/' + Path(path).name
        require(io.git(repo, 'show', sample) == io.git(repo, 'show', SOURCE + ':' + path), path)
    if source is not None:
        require(io.extract(repo, ARCHIVE, ROOT, source) == files, 'L02 extraction')
    origin = dict(repository=REPOSITORY, baseCommit=BASE,
                  archiveCommit=ARCHIVE, recordCommit=RECORD, resourceRoot=ROOT,
                  lessonId='L02', candidateId=CANDIDATE, kind='historical', manifest=manifest)
    body = io.git(repo, 'show', ARCHIVE + ':' + ROOT + '/content.md').decode()
    return origin, files, '```mermaid' in body.splitlines()


def fixed(repo):
    result = {}
    for name, commit, root in [('archive', ARCHIVE, ROOT), ('record', RECORD, ROOT),
                              ('acceptance', RECORD, 'docs/acceptance/L02'),
                              ('L01', BASE, 'docs/acceptance/L01')]:
        sha = io.git(repo, 'rev-parse', commit).decode().strip()
        result[name] = dict(source=sha + ':' + root, kind='tree', value=io.git_tree(repo, sha, root))
    for path in GO:
        ref = SOURCE + ':' + path
        result[path] = dict(source=ref, kind='file', value=io.file_info(path, io.git(repo, 'show', ref)))
    return result


def refs(repo):
    result = {}
    for branch in ['main', *REFS]:
        ref = 'refs/remotes/origin/' + branch
        sha = io.git(repo, 'rev-parse', '--verify', ref).decode().strip()
        result[branch] = dict(source=ref, kind='state', value={'commit': sha})
    return result


def protect(repo, phase):
    if phase == 'before':
        for path in ('STATUS.md', 'docs/course-v2/manifest.json', 'docs/course-v2/knowledge-map.json',
                     'docs/architecture/stages/R0-Acceptance.md', *GO):
            require(io.read(repo / path) == io.git(repo, 'show', BASE + ':' + path), path)
        require(io.inventory(repo / 'docs/acceptance/L01') ==
                io.extract(repo, BASE, 'docs/acceptance/L01'), 'frozen L01')
    proof = fixed(repo)
    proof.update(refs(repo))
    for key, reader in [('preview', io.preview), ('automation', external.capture_schedule),
                        ('progress', io.state)]:
        path = Path(os.environ['TOOLKIT_' + key.upper()])
        if key == 'preview':
            external.check_preview(path, repo)
        require(path.is_absolute() and path.resolve() == path and not path.is_relative_to(repo)
                and not repo.is_relative_to(path), key)
        proof[key] = reader(path)
    return proof


def validate(repo, proof):
    expected = fixed(repo)
    require(set(proof) == set(expected) | set(REFS) | {'main', 'preview', 'automation', 'progress'}, 'MAR protections')
    for key, value in expected.items():
        require(value == proof[key], key)
    for branch in ['main', *REFS]:
        ref = proof[branch]
        sha = ref['value']['commit']
        require(ref['source'] == 'refs/remotes/origin/' + branch and ref['kind'] == 'state'
                and len(sha) == 40 and all(c in '0123456789abcdef' for c in sha)
                and REFS.get(branch, sha) == sha, branch)
    external.validate_schedule(proof['automation'], AUTOMATION_ID_SHA256)
    progress = proof['progress']['value']
    require(proof['progress']['kind'] == 'state' and isinstance(progress, dict) and progress,
            'progress')
    if 'completedLessons' in progress:
        count = progress['completedLessons']
        require(type(count) is int and count >= 0 and (count or len(progress) == 1),
                'completedLessons')
    preview = proof['preview']
    path = Path(preview['source'])
    if preview['kind'] == 'absent':
        require(preview['value'] is None and preview['proof'] ==
                dict(directory=str(path.parent), missing=path.name), 'absence proof')
    else:
        require(preview['kind'] in ('file', 'tree') and preview['value'], 'preview')


def native_archive(repo, source, native):
    """Reopen the S3 objects in the adapter's Git, never copy the working draft."""
    import course_engine as engine

    selection, frozen = native["selection"], native["candidate"]
    origin = frozen["origin"]
    io.require(origin["kind"] == "new" and selection["contract"] == "m2.v1"
               and origin["archiveCommit"] != ARCHIVE and origin["recordCommit"] != RECORD
               and origin["candidateId"] != CANDIDATE, "S3: historical substitution")
    engine.m2_archive(repo, selection, frozen)
    files = io.extract(repo, origin["archiveCommit"], origin["resourceRoot"], source)
    io.require(files == frozen["files"], "S3: changed archive")
    return origin, files, frozen["evidence"]["mermaid"]
