"""Exercise sealed rechecks and limited evidence retries through real CLI processes."""
import unittest

from test_course_cli import CONTENT_PAIR, PAGE_PAIR, Run, read, write


def submit_attempt(r, target, **overrides):
    r.start(target)
    r.submit('teaching', severity='P2')
    r.submit('technical')
    head = r.register('content-fix')
    task = r.run / 'tasks' / head['taskId']
    issue, = read(task / 'packet.json')['issues']
    attempt = dict(findingId=issue['findingId'], before='original', after='original',
                   regression='unchanged', attempt='trial edit', reason='reverted',
                   impact='spacing', risk='cosmetic', recommendation='adjust later')
    fixes = write(task / 'artifacts/fixes.json', [dict(attempt, **overrides)])
    r.report(head, artifacts=[r.ref(fixes)])
    return head, fixes


class Followup(unittest.TestCase):
    def setUp(self):
        self.r = Run(self)

    def attempt(self, target='preview'):
        head, fixes = submit_attempt(self.r, target)
        self.r.collect(head)
        for role in CONTENT_PAIR:
            self.recheck(role)
        return fixes

    def recheck(self, role, disposition='residual', code=4):
        r = self.r
        head = r.register(role)
        path = r.report(head)
        data = read(path)
        finding, = data['findings']
        if disposition:
            finding['disposition'] = disposition
        else:
            data['findings'] = []
        write(path, data)
        return r.collect(head, code=code)

    def test_residual_rechecked_through_delivery(self):
        r = self.r
        fixes = self.attempt()
        r.build()
        for role in PAGE_PAIR:
            self.recheck(role)
        out = self.recheck('delivery', code=0)
        issue, = out['issues']
        self.assertEqual(issue['status'], 'residual')
        self.assertEqual(issue['attempt'], read(fixes)[0])
        roles = {t['taskId']: t['role'] for t in out['tasks']}
        self.assertEqual([[roles[i] for i in pair] for pair in issue['reviews']],
                         [list(CONTENT_PAIR), list(PAGE_PAIR), ['delivery']])
        self.assertEqual(out['status'], 'Completed')
        r.axes(built='Built', verified='Verified')
        r.used(content=1)
        write(fixes, 'tampered')
        r.cli('status', code=3)

    def test_content_only_residual_requires_delivery_recheck(self):
        self.attempt('content')
        out = self.recheck('delivery', None, code=3)
        self.assertIn('missing recheck', out['error'])
        self.r.used(content=1)

    def test_conflicting_rechecks_reopen_residual(self):
        r = self.r
        self.attempt()
        r.build()
        self.recheck('functional')
        out = self.recheck('visual', 'fixed')
        self.assertEqual(out['issues'][0]['status'], 'open')
        r.pending('content-fix')
        r.axes('Draft')
        r.used(content=2)

    def test_residual_needs_evidence_of_attempt(self):
        r = self.r
        r.start('content')
        r.submit('teaching', severity='P2')
        r.submit('technical')
        r.repair()  # A committed change without the required P2 trial details.
        self.recheck('teaching')
        out = self.recheck('technical', code=3)
        self.assertIn('missing P2 attempt', out['error'])
        r.axes('Draft')

    def test_fix_and_trial_require_nonblank_text(self):
        for field, value, message in (
                ('before', ' \t', 'missing fix details'),
                ('regression', True, 'missing fix details'),
                ('attempt', '\u3000', 'invalid trial evidence'),
                ('risk', ['cosmetic'], 'invalid trial evidence')):
            with self.subTest(field=field):
                self.r = Run(self)
                head, _ = submit_attempt(self.r, 'content', **{field: value})
                out = self.r.collect(head, code=3)
                self.assertIn(message, out['error'])
                self.r.axes('Draft')

    def gap(self, role, status='unverified', *, finding=None, result='fail'):
        r = self.r
        head = r.register(role)
        path = r.report(head, status=status, severity=finding)
        data = read(path)
        data['result'] = result
        if status in ('unverified', 'not_run'):
            data['checks'][-1].update(reason='missing fixture tool', command=None,
                                     environment=None, evidence=[])
        write(path, data)
        r.collect(head)
        return head

    def retry(self, head, code=3, resolution='fixture tool restored'):
        return self.r.cli('resume', '--task', head['taskId'], '--retry', resolution, code=code)

    def test_retry_only_gap_keeps_report_and_requires_fresh_identity(self):
        r = self.r
        r.start('content')
        old = self.gap('teaching')
        other = r.submit('technical', code=3)
        before = r.record
        r.cli(code=3)
        self.retry(other)
        self.retry(old, resolution='  ')
        out = self.retry(old, code=4)
        self.assertEqual(before['tasks'], out['tasks'][:-1])
        r.pending('teaching')
        self.assertNotEqual(old['taskId'], r.task('teaching'))
        r.register('teaching', old['agentId'], code=3)
        new = r.submit('teaching')
        for field in ('candidateId', 'pageId', 'round'):
            self.assertEqual(new[field], old[field])
        r.submit('delivery', code=0)
        r.used()
        task = r.run / 'tasks' / old['taskId']
        for name in ('review.json', 'evidence/teaching-input.txt'):
            path = task / name
            raw = path.read_bytes()
            write(path, 'tampered')
            r.cli('status', code=3)
            write(path, raw)
        self.assertEqual(r.cli('status', code=0)['status'], 'Completed')

    def test_page_retry_keeps_build_and_requires_actual_checks(self):
        r = self.r
        r.ready()
        r.build()
        gap = self.gap('visual', 'not_run', result='not_run')
        r.submit('functional', code=3)
        r.axes(built='Built')
        self.retry(gap, code=4)
        r.pending('visual')
        bad = r.submit('visual', zoom=100, code=3)
        r.axes(built='Built')
        self.retry(bad, code=4)
        self.assertEqual(gap['pageId'], r.submit('visual')['pageId'])
        r.submit('delivery', code=0)
        r.used()

    def test_negative_verdict_failed_check_and_findings_stay_sealed(self):
        for status, finding in [('pass', None), ('fail', None), ('unverified', 'P3')]:
            with self.subTest(status=status, finding=finding):
                r = self.r = Run(self)
                r.start('content')
                bad = self.gap('technical', status, finding=finding)
                r.submit('teaching', code=3)
                self.assertIn('sealed review', self.retry(bad)['error'])
                r.pending()
                r.axes('Draft')
                r.used()


if __name__ == '__main__':
    unittest.main(verbosity=2)
