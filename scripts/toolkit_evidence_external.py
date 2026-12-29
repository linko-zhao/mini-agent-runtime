"""C06 external witnesses. Authorization and scheduler access stay outside the collector."""
from datetime import UTC, datetime
import os
from pathlib import Path
import re

import toolkit_evidence_inputs as io
from toolkit_evidence_inputs import require


def capture_schedule(path):
    witness = io.state(path)
    pin = os.environ.get('TOOLKIT_DELETION_SHA256')
    if pin is not None:
        # Keep an invalid override distinguishable from absence without logging its contents.
        witness['approvedSha256'] = pin if re.fullmatch('[0-9a-f]{64}', pin) else None
    return witness


def validate_schedule(witness, expected_id_sha256):
    value = witness['value']
    require(witness['kind'] == 'state' and isinstance(value, dict), 'automation state')
    task = value.get('id')
    fields = {'source', 'kind', 'value'}
    if 'enabled' in value:
        require(set(witness) == fields and set(value) == {'id', 'enabled'}
                and isinstance(task, str) and task.strip() and value['enabled'] is False,
                'paused automation')
        return

    historical = (isinstance(task, str) and re.fullmatch('[0-9a-f]{32}', task)
                  and io.sha(task.encode('ascii')) == expected_id_sha256)
    if value.get('status') == 'retired':
        require(historical and set(witness) == fields and value == dict(
            id=task, status='retired', scope='legacy-personal',
            decision='owner-approved-m1-04-c', deletionEvidence='unverified'),
            'retired automation')
        return

    require(historical and set(value) == {'id', 'status', 'receipt'}
            and value['status'] == 'deleted', 'deleted automation')
    receipt = value['receipt']
    require(isinstance(receipt, dict)
            and set(receipt) == {'source', 'event', 'taskId', 'deletedAt', 'recordSha256'}
            and receipt['source'] == 'scheduler' and receipt['event'] == 'deleted'
            and receipt['taskId'] == task, 'scheduler deletion receipt')
    stamp = receipt['deletedAt']
    require(isinstance(stamp, str)
            and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', stamp)
            and datetime.fromisoformat(stamp) <= datetime.now(UTC), 'deletion time')
    record = receipt['recordSha256']
    require(isinstance(record, str) and re.fullmatch('[0-9a-f]{64}', record)
            and len(set(record)) > 1 and record != io.sha(b''), 'deletion record digest')
    require(set(witness) == fields | {'approvedSha256'}
            and witness['approvedSha256'] == io.digest(value), 'deletion approval')


def check_preview(path, repo):
    configured = os.environ.get('TOOLKIT_CLOUD_PREVIEW_ROOT')
    if configured is None:
        return
    root = Path(configured)
    require(root.is_absolute() and root == path.parent and root != path
            and '..' not in root.parts, 'Cloud preview parent')
    io.relative(path.name)
    require(root.resolve(strict=True) == root and root.is_dir() and not path.is_symlink(),
            'unsafe Cloud preview')
    others = list(io.repository_paths(repo))
    for key in ('TOOLKIT_RUN_ROOT', 'TOOLKIT_FAILURE_ROOT', 'PUPPETEER_CACHE_DIR',
                'npm_config_cache', 'PUPPETEER_EXECUTABLE_PATH'):
        if os.environ.get(key):
            others.append(Path(os.environ[key]).resolve())
    require(all(not root.is_relative_to(p) and not p.is_relative_to(root) for p in others),
            'overlapping Cloud preview root')
