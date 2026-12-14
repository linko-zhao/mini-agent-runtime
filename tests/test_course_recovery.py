"""Recovery and review integrity checks using only disposable CLI fixtures."""
import subprocess
import sys
import unittest

from test_course_cli import CONTENT_PAIR, Run, domain, now, read, sha, snapshot, write


class Recovery(unittest.TestCase):
    def setUp(self):
        self.r = Run(self)

    def test_sealed_negative_survives_wrong_peer_and_source_change(self):
        r = self.r
        r.start()
        sealed = r.submit('technical', severity='P0')
        bad = r.submit('teaching', wrong=True, code=3)
        r.cli('resume', '--task', sealed['taskId'], '--retry', 'wrong peer', code=3)
        source = r.repo / domain.SOURCE
        original = source.read_bytes()
        write(source, 'unreviewed change')
        r.commit()
        r.cli(code=3)
        r.pending('teaching')
        write(source, original)
        r.commit()
        r.cli('resume', '--task', bad['taskId'], '--retry', 'corrected packet')
        r.submit('teaching', code=3)
        self.assertEqual(r.cli('status', code=0)['issues'][0]['severity'], 'P0')
        r.pending()
        r.used()

    def test_delivery_findings_cannot_be_retried_away(self):
        r = self.r
        r.start('content')
        for role in CONTENT_PAIR:
            r.submit(role)
        old = r.submit('delivery', severity='P0', code=3)
        r.cli('resume', '--task', old['taskId'], '--retry', 'replacement', code=3)
        issue, = r.cli('status', code=0)['issues']
        self.assertEqual(issue['origins'], [[old['taskId'], 'F1']])
        proof = write(r.root / 'containment.json', dict(
            issues=[issue['id']], at=now(), target=r.record['candidateId'], action='withheld delivery',
            evidence=[r.ref(write(r.run / 'proof/log.txt', 'blocked fixture'))]))
        r.cli('resume', '--containment', proof)
        r.repair()
        for role in CONTENT_PAIR:
            r.submit(role)
        r.submit('delivery', code=0)
        r.used(content=1)
        self.assertEqual(r.cli('status', code=0)['issues'][0]['status'], 'fixed')

    def test_earliest_fault_precedes_stale_screenshot(self):
        r = self.r
        r.complete()
        write(r.repo / domain.SOURCE, 'changed')
        r.commit()
        tid = next(t['taskId'] for t in r.record['tasks'] if t['role'] == 'visual')
        write(r.run / 'tasks' / tid / 'evidence/screen.png', 'tampered')
        out = r.cli('status', code=3)
        self.assertEqual(out['stage'], 'S3')
        self.assertIsNone(out['pageId'])
        r.cli()
        r.pending(*CONTENT_PAIR)
        r.axes('Draft')

    def test_earlier_seat_invalidated_once_after_repair(self):
        r = self.r
        r.start()
        old = r.submit('teaching')
        r.submit('technical', severity='P1')
        r.repair()
        for role in CONTENT_PAIR:
            r.submit(role)
        write(r.run / 'tasks' / old['taskId'] / 'evidence/teaching-input.txt', 'tampered')
        r.cli()
        r.pending(*CONTENT_PAIR)
        state = r.record
        r.cli()
        self.assertEqual(state, r.record)
        r.used(content=1)

    def test_lock_identity_and_documented_handoff(self):
        r = self.r
        r.start()
        path = r.repo / '.git/course-locks' / (r.lesson + '.json')
        owner = read(path)
        original = snapshot(r.run)
        for key in ('controller', 'mainCommit'):
            changed = write(path, dict(owner, **{key: 'changed'}))
            r.cli(code=3)
            self.assertEqual(read(changed)[key], 'changed')
        write(path, owner)
        missing = subprocess.run([sys.executable, '-B', 'scripts/course.py', 'resume', '--root', r.root,
                                  '--run', r.run.name], cwd=r.repo, env=r.env, capture_output=True)
        self.assertEqual(missing.returncode, 3)
        self.assertEqual(snapshot(r.run), original)
        proof = dict(to='/new', stopped=True, noInFlight=True, at=now(), head=r.git('rev-parse', 'HEAD'),
                     runSha256=sha(r.run / 'run.json'),
                     evidence=[r.ref(write(r.run / 'proof/log.txt', 'controller stopped'))])
        proof['from'] = '/fixture'
        file = write(r.root / 'handoff.json', dict(proof, stopped=False))
        r.cli('resume', '--controller', '/new', '--handoff', file, code=3)
        self.assertEqual(read(path), owner)
        write(file, proof)
        r.cli('resume', '--controller', '/new', '--handoff', file)
        self.assertEqual(read(path)['controller'], '/new')
        r.cli(code=3)
        r.cli('resume', '--controller', '/new')
        r.pending(*CONTENT_PAIR)

    def test_recover_preflight_only_after_restoring_original(self):
        r = self.r
        r.start()
        path = r.run / 'tasks/preflight/artifacts/info.txt'
        original = path.read_bytes()
        write(path, 'tampered')
        r.cli(code=3)
        self.assertEqual(r.record['stage'], 'S1')
        write(path, original)
        r.cli()
        self.assertEqual(r.record['stage'], 'S4')
        self.assertEqual(len(r.record['tasks']), 6)

    def test_source_status_history_and_persistent_delivery(self):
        r = self.r
        # A minimal projection adapter keeps the CLI regression independent of the lesson domain.
        adapter = r.repo / 'scripts/course_domain.py'
        write(adapter, adapter.read_text() + """
def candidate_files(repo, lesson):
    return [SOURCE, 'course/lesson-source.json']
def status_bytes(raw, state='Content Ready'):
    return state.encode()
""")
        metadata = write(r.repo / 'course/lesson-source.json', 'Draft')
        r.commit()
        r.main = r.git('rev-parse', 'HEAD')
        r.git('update-ref', 'refs/remotes/origin/main', r.main)
        r.start('content')
        candidate = r.record['candidateId']
        for role in CONTENT_PAIR:
            r.submit(role)
        for state in ('Reviewed', 'Content Ready'):
            write(metadata, state)
            r.commit()
            r.cli()
            self.assertEqual(r.record['candidateId'], candidate)
        r.submit('delivery', code=0)
        write(metadata, 'Draft')
        r.commit()
        r.cli('status', code=3)
        r.cli(code=3)
        self.assertEqual(r.record['status'], 'Blocked')


if __name__ == '__main__':
    unittest.main(verbosity=2)
