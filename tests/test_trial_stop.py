"""Final-round P2 decisions from sealed task packets, across fresh CLI processes."""
import unittest

from test_course_cli import CONTENT_PAIR, PAGE_PAIR, Run, now, read, snapshot, write


class TrialStop(unittest.TestCase):
    def attempt(self, cause, trial=True):
        r = self.r
        head = r.register(cause + '-fix')
        task = r.run / 'tasks' / head['taskId']
        packet = read(task / 'packet.json')
        self.assertEqual(packet['trial'], trial)
        self.assertEqual(bool(packet['writeRoots']), not trial)
        rows = [dict(findingId=i['findingId'], before='original', after='original',
                     regression='unchanged', attempt='trial edit', reason='reverted',
                     impact='spacing', risk='cosmetic', recommendation='adjust later')
                for i in packet['issues']]
        r.report(head, artifacts=[r.ref(write(task / 'artifacts/fixes.json', rows))])
        r.collect(head)
        return head['taskId']

    def recheck(self, role, disposition, code=4, new=False):
        r = self.r
        head = r.register(role)
        path = r.report(head, severity='P2' if disposition == 'open' else None)
        data = read(path)
        for f in data['findings']:
            f['disposition'] = disposition
        if new:
            data['findings'].append(dict(data['findings'][0], findingId='F2',
                                         location='content:line-2', disposition='open'))
        write(path, data)
        return r.collect(head, code=code)

    def test_page_trial_cannot_repeat_after_failed_checks(self):
        r = self.r = Run(self)
        r.start('preview', '--page-rounds', '1')
        for role in CONTENT_PAIR:
            r.submit(role)
        r.build()
        r.submit('functional', severity='P2', origin='page')
        r.submit('visual')
        r.repair('page')
        r.build()
        for role in PAGE_PAIR:
            self.recheck(role, 'open')
        page = r.record['pageId']
        trial = self.attempt('page')
        self.recheck('functional', 'open')
        out = self.recheck('visual', 'open', code=3)
        for detail in ('page budget exhausted', '1/1', 'I1', 'trial', 'C07', 'C08',
                       'fixture expected pass, observed fail'):
            self.assertIn(detail, out['reason'])
        self.assertEqual(out['issues'][0]['fixes'][-1], trial)
        self.assertEqual(out['issues'][0]['status'], 'open')
        self.assertEqual(out['pageId'], page)
        for verb, code in [('status', 0), ('report', 0), ('resume', 3)]:
            again = r.cli(verb, code=code)
            self.assertEqual(again['status'], 'Blocked')
            self.assertEqual(again['reason'], out['reason'])
            self.assertEqual(again['tasks'], out['tasks'])
        r.pending()
        r.axes(built='Built')
        r.used(page=1)

    def content_trial(self, target='content'):
        r = self.r = Run(self)
        r.start(target, '--content-rounds', '1')
        r.submit('teaching', severity='P2')
        r.submit('technical')
        # The writable last round also has an attempt, but its packet is not a trial.
        self.attempt('content', trial=False)
        for role in CONTENT_PAIR:
            self.recheck(role, 'open')
        self.attempt('content')
        return r

    def test_page_p0_containment_cannot_repeat_content_trial(self):
        r = self.content_trial('preview')
        for role in CONTENT_PAIR:
            self.recheck(role, 'residual')
        r.build()
        # Reopen the content residual alongside an unrelated page P0.
        head = r.register('functional')
        path = r.report(head, severity='P2')
        data = read(path)
        data['findings'].append(dict(data['findings'][0], findingId='F2',
                                     severity='P0', location='page:line-2'))
        write(path, data)
        r.collect(head)
        paused = self.recheck('visual', 'open', code=3)
        self.assertIn('P0', paused['reason'])
        log = write(r.run / 'containment/log.txt', 'fixture access suspended')
        proof = write(r.root / 'containment.json', dict(
            issues=['I2'], at=now(), action='suspend distribution of fixture',
            target=paused['pageId'], evidence=[r.ref(log)]))
        out = r.cli('resume', '--containment', proof, code=3)
        for detail in ('content budget exhausted', '1/1', 'trial', 'I1', 'functional', 'visual'):
            self.assertIn(detail, out['reason'])
        self.assertEqual(out['status'], 'Blocked')
        self.assertEqual(out['tasks'], paused['tasks'])
        self.assertEqual(out['issues'], paused['issues'])
        self.assertEqual(out['pageId'], paused['pageId'])
        self.assertEqual(out['candidateId'], paused['candidateId'])
        state = read(r.run / out['checkpoint']['evidence'][0]['path'])
        self.assertCountEqual(state['paused'], ['I1', 'I2'])
        item, = state['containments']
        self.assertEqual(read(r.run / item['path']), read(proof))
        before = snapshot(r.run)
        again = r.cli('resume', '--containment', proof, code=3)
        self.assertEqual(again['checkpoint'], out['checkpoint'])
        self.assertEqual(again, out)
        self.assertEqual(r.cli('resume', code=3)['reason'], out['reason'])
        self.assertEqual(snapshot(r.run), before)
        r.pending()
        r.used(content=1)
        r.axes(built='Built')

    def test_content_recheck_disagreement_stops_even_with_passing_checks(self):
        r = self.content_trial()
        self.recheck('teaching', 'fixed')
        out = self.recheck('technical', 'residual', code=3)
        for detail in ('content budget exhausted', 'I1', 'fixed', 'residual'):
            self.assertIn(detail, out['reason'])
        r.pending()
        r.used(content=1)
        r.axes('Draft')

    def test_new_issue_gets_its_own_trial_and_residual_can_reach_delivery(self):
        r = self.content_trial()
        self.recheck('teaching', 'residual', new=True)
        self.recheck('technical', 'residual')
        packet = read(r.run / 'tasks' / r.task('content-fix') / 'packet.json')
        self.assertEqual([i['findingId'] for i in packet['issues']], ['I2'])
        self.assertEqual(set(packet['evidence']), {'I2'})
        second = self.attempt('content')
        for role in (*CONTENT_PAIR, 'delivery'):
            packet = read(r.run / 'tasks' / r.task(role) / 'packet.json')
            self.assertEqual([i['findingId'] for i in packet['issues']], ['I1', 'I2'])
            out = self.recheck(role, 'residual', code=0 if role == 'delivery' else 4)
        first, other = out['issues']
        self.assertNotIn(second, first['fixes'])
        self.assertEqual(other['fixes'], [second])
        self.assertEqual([first['status'], other['status']], ['residual', 'residual'])
        self.assertEqual(out['status'], 'Completed')
        r.used(content=1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
