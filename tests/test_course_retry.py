"""Exercise failure, recovery and revalidation via disposable CLI fixtures."""
import unittest

from test_course_cli import CONTENT_PAIR, PAGE_PAIR, Run, now, read, write


class Retry(unittest.TestCase):
    def setUp(self):
        self.r = Run(self)

    def commit_fixture(self):
        r = self.r
        r.commit()
        r.main = r.git('rev-parse', 'HEAD')
        r.git('update-ref', 'refs/remotes/origin/main', r.main)

    def fail_and_retry(self):
        r = self.r
        head = r.register('build')
        tid = head['taskId']
        r.cli('build', '--task', tid, '--execute', code=3)
        log = r.run / 'tasks' / tid / 'evidence/command-1.log'
        r.cli('resume', '--task', tid, '--retry', 'environment restored')
        self.assertNotEqual(r.task('build'), tid)
        r.axes()
        r.used()
        return log

    def test_retry_keeps_failed_inputs_and_logs_until_diagnosis(self):
        r = self.r
        builder = write(r.repo / 'tools/builder', 'fail')
        r.commit()
        r.ready()
        first = self.fail_and_retry()
        write(builder, 'fixed')
        r.commit()
        r.register('build', code=3)
        r.cli(code=3)
        r.used()
        write(builder, 'fail')
        r.commit()
        second = self.fail_and_retry()
        head = r.register('build')
        task = r.run / 'tasks' / head['taskId']
        r.cli('build', '--task', head['taskId'], '--execute', code=3)
        diagnosis = write(task / 'artifacts/diagnosis.json', dict(
            root='page', location='page:tools/builder', problem='repeat failed',
            reason='builder failed', recommendation='fix builder'))
        r.report(head, severity='P1', artifacts=[r.ref(diagnosis), r.ref(task / 'evidence/build.json')])
        original = first.read_bytes()
        write(first, 'tampered')
        r.collect(head, code=3)
        write(first, original)
        issue, = r.collect(head)['issues']
        self.assertIn(r.ref(first), issue['evidence'])
        self.assertIn(r.ref(second), issue['evidence'])
        latest = task / 'evidence/command-1.log'
        original = latest.read_bytes()
        write(latest, 'replacement')
        self.assertIn('command-1.log', r.cli('status', code=3)['reason'])
        r.cli(code=3)
        r.pending('page-fix')
        write(latest, original)
        r.repair('page', 'tools/builder')
        r.build()
        for role in PAGE_PAIR:
            r.submit(role)
        r.submit('delivery', code=0)
        r.used(page=1)
        write(latest, 'replacement')
        r.cli('status', code=3)

    def test_environment_only_retry_can_complete(self):
        r = self.r
        adapter = r.repo / 'scripts/course_domain.py'
        write(adapter, 'import os\n' + adapter.read_text().replace(
            "mode == 'fail'", "os.getenv('FIXTURE_OFFLINE')"))
        self.commit_fixture()
        r.ready()
        r.env['FIXTURE_OFFLINE'] = '1'
        log = self.fail_and_retry()
        del r.env['FIXTURE_OFFLINE']
        r.build()
        for role in PAGE_PAIR:
            r.submit(role)
        r.submit('delivery', code=0)
        r.used()
        write(log, 'tampered')
        r.cli('status', code=3)

    def test_browser_changes_invalidate_verification_only(self):
        r = self.r
        for prefix, name in [('MAR', 'mar'), ('MBI', 'markdown')]:
            write(r.repo / f'scripts/smoke-{name}.mjs', 'fixture')
            r.env[prefix + '_PLAYWRIGHT_MODULE'] = str(r.root / 'playwright-core')
            r.env[prefix + '_BROWSER_EXECUTABLE'] = str(r.root / 'chromium')
        package = write(r.root / 'playwright-core/package.json', dict(version='1.56.1'))
        browser = write(r.root / 'chromium', 'fixture version 1')
        browser.chmod(0o700)
        self.commit_fixture()
        r.complete()
        page = r.record['pageId']
        for key in ('MAR_BROWSER_EXECUTABLE', 'MBI_PLAYWRIGHT_MODULE'):
            old = r.env[key]
            del r.env[key]
            self.assertEqual(r.cli('status', code=3)['stage'], 'S7')
            r.env[key] = str(r.root / 'missing')
            self.assertEqual(r.cli('status', code=3)['stage'], 'S7')
            r.env[key] = old
        write(package, dict(version='1.62.0'))
        r.cli()
        r.pending(*PAGE_PAIR)
        r.axes(built='Built')
        first = r.task('functional')
        write(browser, 'fixture version 2')
        r.cli()
        self.assertNotEqual(first, r.task('functional'))
        r.pending(*PAGE_PAIR)
        self.assertEqual(page, r.record['pageId'])
        r.used()

    def test_missing_browser_blocks_dispatch_without_losing_build(self):
        r = self.r
        write(r.repo / 'scripts/smoke-mar.mjs', 'fixture')
        self.commit_fixture()
        r.env.pop('MAR_BROWSER_EXECUTABLE', None)
        r.env.pop('MAR_PLAYWRIGHT_MODULE', None)
        r.ready()
        head = r.register('build')
        built = r.cli('build', '--task', head['taskId'], '--execute', code=0)
        r.report(head, artifacts=built['artifacts'])
        self.assertEqual(r.collect(head, code=3)['stage'], 'S7')
        r.axes(built='Built')
        r.pending()
        page = r.record['pageId']
        browser = write(r.root / 'chromium', 'fixture')
        browser.chmod(0o700)
        r.env['MAR_BROWSER_EXECUTABLE'] = str(browser)
        self.assertIn('MAR_PLAYWRIGHT_MODULE', r.cli(code=3)['reason'])
        package = write(r.root / 'playwright-core/package.json', dict(version='1.62.0'))
        r.env['MAR_PLAYWRIGHT_MODULE'] = str(package.parent)
        r.cli()
        r.pending(*PAGE_PAIR)
        self.assertEqual(page, r.record['pageId'])
        r.used()

    def test_unbound_text_log_rejected(self):
        r = self.r
        r.ready()
        r.build()
        head = r.register('functional')
        path = r.report(head)
        data = read(path)
        check = data['checks'][0]['evidence']
        observed = r.run / check[-1]['path']
        evidence = read(observed)
        log = write(r.run / evidence['log']['path'],
                    'C07 layout, test PASS · Chromium 120.0 fixture\n'
                    'C07 actual Chromium 200% zoom PASS\nexitCode=0\n')
        evidence['log'] = r.ref(log)
        check[-1] = r.ref(write(observed, evidence))
        write(path, data)
        r.collect(head, code=3)
        r.axes(built='Built')

    def test_invalid_closure_requires_both_reviews_again(self):
        r = self.r
        r.start('content')
        r.submit('teaching')
        r.submit('technical', severity='P0', code=3)
        issue, = r.cli('status', code=0)['issues']
        proof = write(r.root / 'containment.json', dict(
            issues=[issue['id']], at=now(), target=r.record['candidateId'], action='withheld',
            evidence=[r.ref(write(r.run / 'proof/log.txt', 'withheld'))]))
        r.cli('resume', '--containment', proof)
        r.repair()
        old = r.submit('teaching')
        r.submit('technical')
        r.submit('delivery', code=0)
        evidence = r.run / issue['evidence'][0]['path']
        original = evidence.read_bytes()
        write(evidence, 'damaged original P0 evidence')
        self.assertEqual(r.cli(code=3)['stage'], 'S4')
        r.pending()
        write(evidence, original)
        r.cli(code=0)
        write(r.run / 'tasks' / old['taskId'] / 'evidence/teaching-input.txt', 'replacement')
        reopened, = r.cli()['issues']
        self.assertEqual(reopened['status'], 'open')
        for role in CONTENT_PAIR:
            packet = read(r.run / 'tasks' / r.task(role) / 'packet.json')
            self.assertEqual([i['findingId'] for i in packet['issues']], [issue['id']])
            r.submit(role)
        r.submit('delivery', code=0)
        r.used(content=1)
        state = read(r.run / r.record['checkpoint']['evidence'][0]['path'])
        closed, = state['issues']
        self.assertEqual(closed['status'], 'fixed')
        self.assertTrue(set(closed['fixes'] + closed['reviews'][-1]) <= set(state['valid']))

    def test_new_review_precedes_older_build_when_both_are_stale(self):
        r = self.r
        r.ready()
        r.build()
        old = next(t for t in r.record['tasks'] if t['role'] == 'build')
        r.submit('functional')
        r.submit('visual', severity='P1', origin='content')
        r.repair()
        review = r.submit('technical')
        r.submit('teaching')
        write(r.run / 'tasks' / old['taskId'] / 'evidence/C01.txt', 'replacement')
        write(r.run / 'tasks' / review['taskId'] / 'evidence/technical-input.txt', 'replacement')
        self.assertEqual(r.cli('status', code=3)['stage'], 'S5')
        r.cli()
        r.pending(*CONTENT_PAIR)
        r.axes('Draft')
        r.used(content=1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
