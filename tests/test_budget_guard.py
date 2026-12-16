"""Cross-field budget checks on sealed, disposable CLI checkpoints."""
import json
import unittest

from test_course_cli import CONTENT_PAIR, PAGE_PAIR, Run, sha, snapshot, write


class BudgetGuard(unittest.TestCase):
    def assert_blocked(self, r, axis, **used):
        # Seal the fixture so that the ordinary checkpoint digest check succeeds.
        record = r.record
        for key, value in used.items():
            record['budgets'][key]['used'] = value
        raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        path = write(r.run / 'run.json', raw)
        write(r.run / 'history' / (sha(path) + '.json'), raw)
        before = snapshot(r.run)
        for verb in ('status', 'report', 'resume'):
            result = r.cli(verb, code=3)
            self.assertEqual(result['status'], 'Blocked')
            self.assertIn(axis + ' budget', result['error'])
        self.assertEqual(snapshot(r.run), before)

    def test_g26_invalid_content_budget_in_page_review(self):
        r = Run(self)
        r.start('preview', '--content-rounds', '2', '--page-rounds', '4')
        for role in CONTENT_PAIR:
            r.submit(role)
        r.build()
        self.assertEqual(r.record['stage'], 'S7')
        self.assert_blocked(r, 'content', content=3, page=1)

    def test_invalid_page_budget_cannot_replay_completed(self):
        r = Run(self)
        r.complete()
        self.assert_blocked(r, 'page', page=4)

    def test_recheck_at_both_limits_can_complete(self):
        r = Run(self)
        r.start('preview', '--content-rounds', '1', '--page-rounds', '1')
        for cause, pair in [('content', CONTENT_PAIR), ('page', PAGE_PAIR)]:
            r.submit(pair[0])
            r.submit(pair[1], severity='P1', origin=cause)
            r.repair(cause)
            if cause == 'page':
                r.build()
            for role in pair:
                self.assertEqual(r.submit(role)['round'], 1)
            if cause == 'content':
                r.build()
        r.submit('delivery', code=0)
        self.assertEqual(r.cli(code=0)['status'], 'Completed')
        r.used(content=1, page=1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
