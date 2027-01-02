"""S1–S5 protocol fixtures. No synthesized result is evidence of a real Agent run."""
import tempfile
from pathlib import Path
import unittest

import course as P
import course_engine as E
import m2_test_freeze
import m2_test_selection
from m2_test_recovery import basis


class Content(unittest.TestCase):
    def prepare(self, target='plain', request='next', limit=3):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        a = m2_test_freeze.fixture(root, enhanced=target == 'domain')
        self.src = root / 'git' / 'src'
        research = a['research']
        auth, context = m2_test_selection.fixture(
            a['authorization']['roots'], research['main'], target=target)
        if target == 'domain':
            auth['render'] = 'render.json'
        context['engineering']['G']['sourceSha'] = research['sourceSha']
        context['graph']['units'][1]['scenarioIds'] = [i['id'] for i in research['scenarios']]
        auth.update(baseline=research['sourceSha'], mappingDigest=E.fingerprint(context['graph']))
        auth['destinations'] = ['one', 'two']
        self.params = dict(auth=auth, context=context, controller='ctl', basis=basis(), research=research)
        self.flow = P.M2Content.start(requested=request, limit=limit, **self.params)
        self.addCleanup(lambda: self.flow.session.close())
        self.params.update(context=self.flow.context, run_id=self.flow.session.root.name)
        self.counter = 0

    @property
    def journal(self):
        return self.flow.session.run

    def reload(self):
        self.flow.session.close()
        self.flow = P.M2Content.recover(**self.params)

    def dispatch(self, duty):
        self.counter += 1
        return self.flow.dispatch(duty, f'test-{self.counter}')

    def submit(self, packet, **kw):
        if packet['duty'] == 'freeze':
            kw['frozen'] = E.m2_freeze(packet)
        findings = {key: key + ' synthetic evidence' for key in packet['checks']}
        if packet['duty'] in E.CONTENT:
            outcomes = dict.fromkeys(packet['checks'], 'PASS')
            if any(i['severity'] in ('P0', 'P1') for i in kw.get('defects') or []):
                outcomes[packet['checks'][0]] = 'FAIL'
            kw.setdefault('verdicts', outcomes)
        E.m2_submit(packet, kw.pop('findings', findings), **kw)

    def receive(self, packet, *, stopped=False, **override):
        agent = packet['agentId']
        launch = dict(agentId=agent, response=dict(task_name=agent), tool='collaboration.spawn_agent',
                      taskId=packet['taskId'], dispatchSha256=E.fingerprint(packet),
                      registeredAt=E.now(), fork_turns='none')
        self.flow.receive(packet['duty'], agent, {**launch, **override}, stopped=stopped)

    def step(self, duty):
        p = self.dispatch(duty)
        self.submit(p)
        self.receive(p)

    def draft(self):
        for d in ('preflight', 'research', 'design', 'write', 'freeze'):
            self.step(d)
        self.assertEqual(self.journal['contentStatus'], 'Draft')
        self.assertEqual(self.flow.next_roles(), list(E.CONTENT))

    def review(self, defects=None):
        left, right = [self.dispatch(d) for d in E.CONTENT]
        self.submit(left, defects=defects)
        self.submit(right)
        self.receive(left)
        self.assertEqual(self.journal['stage'], 'S4')
        self.receive(right)

    def test_real_interfaces_with_synthetic_reports(self):
        self.prepare()
        selected = self.journal['selection']
        self.draft()
        self.review([dict(severity='P1', reason='missing transfer', resume='S3')])
        self.assertEqual(self.flow.next_roles(), ['repair'])
        before = self.journal['candidate']['inputDigest']
        repair = self.dispatch('repair')
        self.reload()
        self.assertEqual(self.flow.state['budgets']['content']['used'], 1)
        with (self.src / 'content.md').open('a') as out:
            out.write('\n## 转移题\n输入改变时重算。\n')
        self.submit(repair)
        self.receive(repair)
        self.step('freeze')
        self.assertNotEqual(before, self.journal['candidate']['inputDigest'])
        self.review()
        self.reload()
        self.assertEqual(self.journal['stage'], 'S6')
        self.assertTrue(self.journal['qualifications']['build']['ok'])
        self.assertEqual(self.journal['selection'], selected)
        self.assertEqual(self.journal['contentStatus'], 'Content Ready')
        self.assertEqual(len(set(t['agentId'] for t in self.journal['tasks'])), 11)
        self.assertEqual(self.flow.state['budgets']['page']['used'], 0)
        self.assertFalse(self.journal['calls'])
        self.params['basis']['research'] = 'changed-source'
        self.reload()
        self.assertFalse(self.journal['approvals'])
        self.assertEqual(self.flow.next_roles(), ['research'])
        before = self.journal['candidate']
        for duty in ('research', 'design', 'freeze'):
            self.step(duty)
        self.assertEqual(self.journal['candidate'], before)
        self.assertEqual(self.flow.next_roles(), list(E.CONTENT))
        self.assertEqual(self.flow.state['budgets']['content']['used'], 1)
        self.review()
        self.assertEqual(self.journal['contentStatus'], 'Content Ready')
        self.assertTrue(self.journal['qualifications']['build']['ok'])

    def test_content_only(self):
        self.prepare('content', 'B')
        self.draft()
        self.review()
        self.assertEqual(self.flow.next_roles(), ['delivery'])
        self.step('delivery')
        self.assertEqual(self.journal['contentStatus'], 'Content Ready')
        self.assertFalse(self.journal['calls'])
        self.assertIsNone(self.journal['deliveryStatus'])
        self.assertEqual(self.flow.next_roles(), [])

    def test_content_defers_minor_findings_but_requires_correction_for_errors(self):
        self.prepare('content', 'B', limit=2)
        self.draft()
        minor = dict(severity='P2', reason='consider a shorter heading', resume='S3')
        self.review([minor, dict(severity='P1', reason='wrong expected result', resume='S3')])
        self.assertEqual(self.flow.next_roles(), ['repair'])
        fix = self.dispatch('repair')
        self.assertNotIn(minor, fix['defects'])
        with (self.src / 'content.md').open('a') as out:
            out.write('\n## 修正\n第二次请求带结果。\n')
        self.submit(fix)
        self.receive(fix)
        self.step('freeze')
        self.review([minor])
        self.assertEqual(self.flow.next_roles(), ['delivery'])
        self.assertEqual(self.flow.state['budgets']['content']['used'], 1)
        self.assertIn(minor, self.flow._report(E.CONTENT[0])['defects'])

    def test_preflight_binding_and_receipt_failures(self):
        self.prepare()
        p = self.dispatch('preflight')
        self.assertRaises(ValueError, self.receive, p)
        self.assertRaises(ValueError, self.flow.dispatch, 'write', 'early')
        self.submit(p)
        self.assertRaises(ValueError, self.receive, p, fork_turns='all')
        self.assertRaises(ValueError, self.receive, p, response={'task_name': 'other'})
        self.assertRaises(ValueError, self.receive, p, dispatchSha256='1' * 64)
        self.receive(p)
        self.assertRaises(ValueError, self.flow.dispatch, 'research', p['agentId'])
        self.assertRaises(ValueError, self.flow.dispatch, 'research', 'ctl')
        self.params['context']['facts']['handoff'].clear()
        self.assertRaises(ValueError, self.dispatch, 'research')
        self.assertEqual(self.journal['stage'], 'S1')

    def test_enhancement_replacement_and_blind_review(self):
        self.prepare(target='domain')
        self.draft()
        for changes, reason in ((dict(blind=False), 'contaminated review'),
                                (dict(findings={}), 'missing hard checks'), ({}, 'enhancement review')):
            if not self.flow.state['active']:
                teaching = self.dispatch('teaching')
            packet = self.dispatch('technical')
            self.assertNotIn('teaching', packet['inputs'])
            self.assertNotIn('write', packet['inputs'])
            self.submit(packet, **changes)
            with self.assertRaisesRegex(ValueError, reason):
                self.receive(packet)
            self.flow.reject('technical', packet['agentId'], reason)
        wrong = self.dispatch('technical')
        self.submit(dict(wrong, candidateId='0' * 64))
        self.assertRaisesRegex(ValueError, 'wrong seat or version', self.receive, wrong)
        self.flow.reject('technical', wrong['agentId'], 'wrong version')
        accepted = self.dispatch('technical')
        self.submit(teaching)
        self.receive(teaching)
        self.assertEqual(set(accepted['enhancements']), {'work.js', 'render.json', 'data.txt'})
        evidence = {name: dict(sha256=sha, offline=True, safe=True, wholePageAccess='limited',
                               binding='synthetic', purpose='synthetic')
                    for name, sha in accepted['enhancements'].items()}
        self.submit(accepted, enhancements=evidence)
        self.receive(accepted)
        self.assertEqual(self.journal['stage'], 'S6')

    def test_budget_stop(self):
        self.prepare(limit=1)
        self.draft()
        failure = [dict(severity='P1', reason='missing failure path', resume='S3')]
        self.review(failure)
        fix = self.dispatch('repair')
        with (self.src / 'content.md').open('a') as out:
            out.write('\n## 局部修改\n尚缺失败情况。\n')
        self.submit(fix)
        self.receive(fix)
        self.step('freeze')
        self.review(failure)
        self.assertEqual(self.journal['status'], 'Blocked')
        self.assertFalse(self.flow.next_roles())
        self.assertFalse(self.journal['approvals'])
        self.assertRaisesRegex(ValueError, 'exhausted', self.reload)

    def test_unsupported_claims_and_unknown_cause(self):
        self.prepare()
        self.draft()
        self.review([dict(severity='P0', reason='evidence conflict', resume='unknown')])
        self.assertEqual(self.flow.next_roles(), ['diagnose'])
        p = self.dispatch('diagnose')
        self.assertEqual(len(p['writes']), 1)
        self.submit(p, findings={k: 'S2' if k == 'earliest-stage' else 'trace' for k in p['checks']})
        self.receive(p)
        self.assertEqual(self.flow.next_roles(), ['research'])
        self.assertEqual(self.flow.state['budgets']['content']['used'], 0)
        packet = dict(auth=self.params['auth'], selection=self.journal['selection'], duty='technical')
        (self.src / 'content.md').write_text('Scripted 不能证明 Driver。计划不等于已实测。')
        E.m2_content_domain(packet, dict(defects=[]))
        for text in ('Scripted 已证明 Driver', '规划已实测'):
            (self.src / 'content.md').write_text(text)
            self.assertRaisesRegex(ValueError, 'S2', E.m2_content_domain, packet, dict(defects=[]))

    def test_freeze_failure_reconciled_before_repair(self):
        self.prepare()
        for duty in ('preflight', 'research', 'design'):
            self.step(duty)
        source = self.src / 'data.txt'
        original = source.read_bytes()
        source.unlink()
        self.step('write')
        packet = self.dispatch('freeze')
        self.assertRaisesRegex(ValueError, 'S3:', self.submit, packet)
        self.assertRaisesRegex(ValueError, 'unresolved freeze', self.receive, packet)
        self.assertFalse(self.flow.next_roles())
        source.write_bytes(original)
        self.assertRaisesRegex(ValueError, 'unresolved freeze', self.receive, packet, stopped=True)
        source.unlink()
        self.receive(packet, stopped=True)
        self.reload()
        self.assertEqual(self.flow.next_roles(), ['repair'])
        error = self.journal['tasks'][-1]['receipt']
        self.assertIn('S3:', E.parse(E.verify(self.flow.session.root, error))['error'])
        fix = self.dispatch('repair')
        source.write_bytes(original)
        self.submit(fix)
        self.receive(fix)
        self.step('freeze')
        self.assertEqual(self.journal['contentStatus'], 'Draft')
        self.assertEqual(self.flow.state['budgets']['content']['used'], 1)
        self.assertEqual(self.flow.next_roles(), list(E.CONTENT))

    def test_explicit_hard_verdicts(self):
        self.prepare()
        self.draft()
        packet = self.dispatch('teaching')
        self.submit(packet)
        report = P.load(packet['output'])
        for bad in ('FAIL\nfailed', 'BLOCKED.', 'NOT APPLICABLE', 'FAIL', 'skip'):
            verdicts = {**report['verdicts'], 'transfer': bad}
            self.assertRaises(ValueError, E.m2_content_report, packet, dict(report, verdicts=verdicts))
        for bad in ('FAIL\nfailed', 'BLOCKED.', 'NOT APPLICABLE', '未通过：迁移依据缺失'):
            findings = {**report['findings'], 'transfer': bad}
            self.assertRaises(ValueError, E.m2_content_report, packet, dict(report, findings=findings))
        self.assertRaises(ValueError, E.m2_content_report, packet, dict(report, verdicts={}))
        hard = [dict(severity='P1', reason='missing transfer', resume='S3')]
        self.assertRaisesRegex(ValueError, 'failed check requires hard defect', E.m2_content_report,
                               packet, dict(report, defects=hard))
        failed = dict(report['verdicts'], transfer='FAIL')
        E.m2_content_report(packet, dict(report, defects=hard, verdicts=failed))
        right = self.dispatch('technical')
        statuses = dict.fromkeys(right['checks'], 'PASS')
        statuses[right['checks'][0]] = 'BLOCKED'
        self.submit(right, verdicts=statuses)
        self.receive(packet)
        self.receive(right)
        self.assertEqual(self.journal['status'], 'Blocked')
        self.assertFalse(self.journal['approvals'])

    def test_p2_needs_actual_attempt_and_p3_needs_disposition(self):
        self.prepare(limit=1)
        self.draft()
        issue = dict(severity='P2', reason='legend overlaps note', resume='S3')
        self.review([issue])
        self.assertEqual(self.flow.next_roles(), ['repair'])
        self.assertFalse(self.journal['approvals'])
        fix = self.dispatch('repair')
        self.assertIn('attempt-1', fix['checks'])
        with (self.src / 'content.md').open('a') as out:
            out.write('\n## 补充说明\n题注移至下方。\n')
        self.submit(fix)
        self.receive(fix)
        self.step('freeze')
        left, right = [self.dispatch(d) for d in E.CONTENT]
        trial = left['attempts']['retest-1']
        residual = dict(issue, attempt=trial['digest'], retest='retest-1',
                        decision='long title remains', risk='line wraps', impact='narrow screens',
                        recommendation='shorten in next revision')
        minor = dict(severity='P3', resume='S3', reason='optional phrasing',
                     decision='暂缓', impact='no change to meaning')
        self.submit(left, defects=[residual, minor])
        raw = P.load(left['output'])
        for bad in (dict(residual, attempt='未试修'), dict(residual, reason='other'),
                    dict(residual, retest='未复验'), dict(residual, risk='未复验'),
                    dict(minor, decision='随意'), dict(minor, impact='待定')):
            self.assertRaises(ValueError, E.m2_content_report, left, dict(raw, defects=[bad]))
        self.submit(right)
        self.receive(left)
        self.receive(right)
        self.assertEqual(self.journal['contentStatus'], 'Content Ready')

    def test_exhausted_p2_only_isolated_trial_once(self):
        import shutil
        self.prepare(limit=1)
        self.draft()
        self.review([dict(severity='P1', reason='missing explanation', resume='S3')])
        fix = self.dispatch('repair')
        with (self.src / 'content.md').open('a') as out:
            out.write('\n## 补充说明\n输入改变时重算。\n')
        self.submit(fix)
        self.receive(fix)
        self.step('freeze')
        candidate = self.journal['candidate']
        issue = dict(severity='P2', reason='heading could be shorter', resume='S3')
        self.review([issue])
        self.assertEqual(self.flow.next_roles(), ['trial'])
        self.assertRaises(ValueError, self.dispatch, 'repair')
        packet = self.dispatch('trial')
        self.assertTrue(all(path.startswith('tasks/' + packet['taskId'] + '/') for path in packet['writes']))
        copy = Path(packet['output']).parent / 'trial'
        shutil.copytree(self.src, copy)
        with (copy / 'content.md').open('a') as out:
            out.write('\n## 试修\n')
        self.submit(packet)
        self.receive(packet)
        self.reload()
        self.assertEqual(self.flow.next_roles(), list(E.CONTENT))
        self.assertEqual(self.flow.state['budgets']['content']['used'], 1)
        self.assertEqual(self.journal['candidate'], candidate)
        self.review([issue])
        self.assertEqual(self.journal['status'], 'Blocked')
        self.assertFalse(self.journal['approvals'])
