"""Disposable S7–S8 protocol fixtures. No browser run or professional attestation."""
import copy
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import course as P
import course_domain as D
import course_engine as E
import m2_test_content
from m2_test_recovery import tool
import toolkit_evidence_inputs as io


def launch(task):
    agent = task['agentId']
    return dict(agentId=agent, tool='collaboration.spawn_agent', taskId=task['taskId'],
                registeredAt=E.now(), response=dict(task_name=agent), fork_turns='none',
                dispatchSha256=task['receipt']['sha256'])


class Page(unittest.TestCase):
    def prepare(self, target='plain'):
        # Protocol only. Keep PNG validation and real browser evidence outside this fixture.
        self.enterContext(patch.object(E, "_page_png", side_effect=lambda datum: (int(datum), 640)))
        self.enterContext(patch.object(E, "_page_probe"))
        self.enterContext(patch.object(D, "_workbench_controls"))
        c = self.c = m2_test_content.Content()
        self.addCleanup(c.doCleanups)
        c.prepare(target=target)
        c.draft()
        if target == 'domain':
            a, b = [c.dispatch(role) for role in E.CONTENT]
            c.submit(a)
            c.submit(b, enhancements={name: dict(sha256=sha, offline=True, safe=True, wholePageAccess='fixture',
                                                  binding='fixture', purpose='fixture')
                                      for name, sha in b['enhancements'].items()})
            c.receive(a)
            c.receive(b)
        else:
            c.review()
        s = self.s = c.flow.session
        self.auth = s.run['authorization']
        self.out = Path(self.auth['roots']['out'])
        if target == 'content':
            return
        calls = [s.adapter_id(), s.adapter_id()]
        r = s.run
        recipe = tool()
        bid = E.m2_build(self.auth, r['candidate'], recipe)
        product = Path(self.auth['roots']['temp']) / 'runs' / calls[-1] / 'product'
        E.persist(product / 'lesson.html', b'<p>' + E.read(c.src / 'content.md') + b'</p>')
        page = E.m2_page(r['candidate']['inputDigest'], bid, 'lesson.html', product)
        sealed = []
        for uid in calls:
            vault = s.root / 'build/evidence' / uid
            E.persist(vault / 'evidence/outputs.json', E.encode(dict(page, runId=uid, status='pass',
                                                                      entry='product/lesson.html')))
            sealed.append(io.digest(io.inventory(vault)))
        for duty in ('execute', 'verify'):
            path = s.root / duty
            E.persist(path, E.encode(dict(agent=duty, calls=calls, duty=duty, at=E.now(), runId=r['runId'],
                                          approval=r['approvals']['S5'], recipe=r['basis']['recipe'],
                                          checks=r['matrix']['build'])))
            tid = s.task('build', duty, duty, r['matrix']['build'], [duty+'.result', duty+'.obs'], E.ref(s.root, path))
            task = s.run['tasks'][-1]
            obs = dict(task=task, product=str(product), tool=recipe, page=page, sealed=sealed)
            E.persist(s.root / task['writes'][1], E.encode(obs))
            result = E.s6_report(s.root, task, obs, {k: dict(verdict='PASS', evidence='fixture')
                                                    for k in task['checks']})
            output = s.root / task['writes'][0]
            E.persist(output, E.encode(result))
            s.run['receipts'][tid] = dict(launch(task), result=E.ref(s.root, output))
            s._save('synthetic S6')
        s.record('S6', E.ref(s.root, output), tool=recipe, entry=page['entry'], product=product)

    def audit(self, **changes):
        args = self.c.params
        args['basis'].update(changes)
        return self.s.audit(self.auth, args['basis'], select=D.select, context=args['context'])

    def packet(self, role):
        return P.dispatch_page(self.s, role, 'seat-' + str(len(self.s.run['tasks'])))

    def submit(self, packet, **changes):
        d = Path(packet['evidence'])
        d.mkdir()
        src = Path(packet['product'])
        page = packet['page']
        if packet['role'] == 'delivery':
            obs = E.m2_delivery(packet, packet['destination'], src)
            io.write(d / 'inventory', io.encode(obs))
        else:
            root = d / '中文 空格'
            shutil.copytree(src, root)
            entry = root / page['entry']
            widths = [320, 390, 768, 1440]
            shots = []
            for w in widths:
                shots.append(f'{w}.viewport')
                io.write(d / shots[-1], str(w).encode())
            io.write(d / 'requests', b'["file"]')
            io.write(d / 'coordinates', b'[1,2]')
            shutil.copyfile(self.c.src / 'data.txt', d / 'data.txt')
            obs = dict(taskId=packet['taskId'], pageId=packet['pageId'], url=entry.as_uri(),
                       htmlSha256=io.sha(io.read(entry)), widths=widths, nativeZoom=200,
                       offline=True, noJS=True, keyboard=True, reducedMotion=True, browser='Chromium 1',
                       zoom=dict(before=dict(width=640, dpr=1), after=dict(width=320, dpr=2)),
                       screenshots=shots, requests='requests', coordinates='coordinates',
                       downloads={'data.txt': 'data.txt'}, scenarios=packet['research']['scenarios'])
        checks = packet['checks']
        data = dict(findings={k: 'synthetic ' + k for k in checks}, verdicts=dict.fromkeys(checks, 'PASS'),
                    observed=obs)
        data.update(changes)
        E.page_submit(packet, **data)
        return obs

    def receive(self, packet, **changes):
        task, = [t for t in self.s.run['tasks'] if t['taskId'] == packet['taskId']]
        return P.receive_page(self.s, task, dict(launch(task), **changes))

    def verify(self):
        packets = [self.packet(role) for role in E.PAGE_SEATS]
        self.assertRaises(ValueError, self.packet, 'functional')
        for p in packets:
            self.submit(p)
            self.assertTrue(self.receive(p))
        self.assertEqual(self.s.run['verificationStatus'], 'Verified')
        return packets

    def delivery(self):
        p = self.packet('delivery')
        self.submit(p)
        self.assertTrue(self.receive(p))
        return p

    def test_html_and_after_cleanup(self):
        self.prepare('domain')
        reviews = self.verify()
        self.assertRaises((KeyError, ValueError), P.deliver_page, self.s)
        packet = self.delivery()
        with patch.object(self.s, 'reconcile', side_effect=OSError('interrupted after rename')):
            self.assertRaises(OSError, P.deliver_page, self.s)
        item = self.s.run['pending']['expected']
        shutil.rmtree(Path(self.auth['roots']['temp']) / 'runs')
        self.assertEqual(self.audit(), 'reconcile')
        self.s.reconcile()
        self.assertEqual(self.s.run['deliveryStatus']['status'], 'Delivered')
        self.assertIsNone(self.s.run['publicationStatus'])
        self.assertEqual(E.verify_delivery(self.s.root, item['deliveryId']), item)
        status = self.s.run['deliveryStatus']
        for path in (self.out / 'one/lesson.html', Path(packet['evidence']) / 'inventory'):
            saved = io.read(path)
            path.unlink()
            for _ in range(2):
                self.assertEqual(self.audit(), 'S8')
                self.assertEqual(self.s.run['status'], 'Blocked')
                self.assertEqual(self.s.run['verificationStatus'], 'Verified')
                self.assertIsNone(self.s.run['deliveryStatus'])
            io.write(path, saved)
            for _ in range(2):
                self.assertEqual(self.audit(), 'S8')
                self.assertEqual(self.s.run['deliveryStatus'], status)
                self.assertEqual(self.s.run['receipts']['page.v1']['delivery'], packet['taskId'])
        self.assertEqual(P.deliver_page(self.s), item)
        self.assertEqual(self.audit(destination=dict(root='out', path='two')), 'S8')
        self.assertRaises((KeyError, ValueError), self.receive, packet)
        self.delivery()
        self.assertNotEqual(P.deliver_page(self.s)['deliveryId'], item['deliveryId'])
        self.assertEqual(io.inventory(self.out / 'one'), io.inventory(self.out / 'two'))
        self.assertEqual(self.audit(browser='browser2'), 'S7')
        self.assertIsNone(self.s.run['verificationStatus'])
        self.assertRaises((KeyError, ValueError), self.receive, reviews[0])

    def test_content_only(self):
        self.prepare('content')
        self.assertRaises(ValueError, self.packet, 'visual')
        packet = self.delivery()
        self.assertEqual(packet['notExecuted'], ['S6', 'S7'])
        self.assertIsNone(P.deliver_page(self.s)['pageId'])
        self.assertEqual(self.s.run['deliveryStatus']['status'], 'Content Receipt')
        self.assertEqual(self.s.run['contentStatus'], 'Content Ready')
        self.assertIsNone(self.s.run['verificationStatus'])

    def test_missing_seat_wrong_agent_log_and_replay(self):
        self.prepare()
        p = self.packet('functional')
        obs = self.submit(p)
        self.assertRaises(ValueError, self.receive, p)
        self.assertRaises(ValueError, P.dispatch_page, self.s, 'visual', p['agentId'])
        self.packet('visual')
        self.packet('domain')
        self.assertRaises(ValueError, self.receive, p, fork_turns='all')
        for change in [dict(pageId='a' * 64), dict(taskId='x'), dict(offline=False), dict(downloads={}),
                       dict(nativeZoom=100), dict(url='file:///wrong'), dict(screenshots=obs['screenshots'][:2])]:
            with self.subTest(change=change):
                self.assertRaises(ValueError, E.page_browser, p, dict(obs, **change))
        coords = Path(p['evidence']) / 'coordinates'
        coords.unlink()
        io.write(coords, b'[]')
        self.assertRaises(ValueError, self.receive, p)
        self.assertIsNone(self.s.run['verificationStatus'])

    def test_domain_and_sealed_evidence(self):
        self.prepare()
        p = self.packet('domain')
        obs = self.submit(p)
        wrong = copy.deepcopy(obs)
        wrong['scenarios'][0]['mode'] = '实测'
        self.assertRaises(ValueError, E.page_browser, p, wrong)
        (Path(p['evidence']) / 'data.txt').write_bytes(b'[1]')
        self.assertRaises(ValueError, E.page_browser, p, obs)
        vault = self.s.root / 'build/evidence' / self.s.run['calls'][0]
        E.persist(vault / '.extra', b'changed')
        self.assertRaises(ValueError, self.packet, 'functional')

    def test_pending_readback_before_draft_requalification(self):
        self.prepare('content')
        self.delivery()
        with patch.object(self.s, 'reconcile', side_effect=OSError('interrupted after rename')):
            self.assertRaises(OSError, P.deliver_page, self.s)
        intent = self.s.run['pending']
        (self.c.src / 'content.md').write_text('changed')
        self.assertEqual(self.audit(), 'reconcile')
        self.s.reconcile()
        self.assertIsNone(self.s.run['pending'])
        self.assertEqual(self.s.run['receipts'][intent['key']], intent['expected'])
        self.assertEqual(self.audit(), 'S3')
        self.assertIsNone(self.s.run['deliveryStatus'])
        self.assertEqual(io.inventory(self.out / 'one'), intent['expected']['files'])

    def test_unresolved_effect_no_retry(self):
        self.prepare('content')
        self.delivery()
        with patch.object(P, '_promote_goods', side_effect=OSError('stopped')):
            self.assertRaises(OSError, P.deliver_page, self.s)
        self.assertEqual(self.audit(), 'reconcile')
        self.assertRaises(OSError, self.s.reconcile)
        self.assertTrue(self.s.run['pending'])
        self.assertIsNone(self.s.run['deliveryStatus'])
        self.assertFalse((self.out / 'one').exists())

    def test_conflict(self):
        self.prepare('content')
        self.delivery()
        E.persist(self.out / 'one/.hidden', b'previous')
        self.assertRaises(ValueError, P.deliver_page, self.s)
        self.assertEqual(io.read(self.out / 'one/.hidden'), b'previous')

    def test_hard_failure_routes_to_source(self):
        self.prepare()
        packets = [self.packet(role) for role in E.PAGE_SEATS]
        for p in packets:
            self.submit(p, defects=[dict(severity='P1', reason='missing static answer', resume='S3')])
            self.assertFalse(self.receive(p))
        self.assertEqual(self.s.run['stage'], 'S3')
        self.assertIsNone(self.s.run['buildStatus'])
        self.assertEqual(self.s.run['contentStatus'], 'Draft')
        self.assertEqual(self.c.flow.state['due'], ['repair'])
        self.assertEqual(self.c.flow.state['budgets']['page']['used'], 0)

    def action(self, packet, point=None):
        path = Path(packet['evidence'])
        path.mkdir()
        io.write(path / 'trace', b'isolated test')
        findings = {key: 'fixture ' + key for key in packet['checks']}
        if point:
            findings['earliest-stage'] = point
        E.page_action_submit(packet, findings, outcome='PASS')
        task = self.s.run['tasks'][-1]
        P.receive_page_action(self.s, task, launch(task))

    def test_diagnosis_then_approved_recipe_and_charging(self):
        self.prepare()
        packets = [self.packet(role) for role in E.PAGE_SEATS]
        for p in packets:
            self.submit(p, defects=[dict(severity='P0', reason='wrong presentation', resume='unknown')])
            self.assertFalse(self.receive(p))
        self.audit()
        self.assertRaises(ValueError, self.packet, 'functional')
        self.assertRaises(ValueError, P.dispatch_page_action, self.s, packets[0]['agentId'])
        self.action(P.dispatch_page_action(self.s, 'new-diagnosis'), 'S6')
        self.assertEqual(self.audit(), 'S6')
        self.assertEqual(self.c.flow.state['budgets']['page']['used'], 0)
        self.assertRaises(ValueError, P.dispatch_page_action, self.s, 'trial')
        self.assertEqual(self.audit(recipe='tool2'), 'S6')
        trial = P.dispatch_page_action(self.s, 'trial')
        self.assertEqual(self.c.flow.state['budgets']['page']['used'], 1)
        self.assertRaises(ValueError, P.dispatch_page_action, self.s, 'other')
        self.action(trial)
        self.assertEqual(self.s.run['stage'], 'S6')
        self.assertIsNone(self.s.run['verificationStatus'])
        self.assertNotIn('page.stop', self.s.run['receipts'])


class Integrity(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    @staticmethod
    def plain_packet(cases):
        return dict(role='domain', page=dict(entry='lesson.html'), selection=dict(target='plain'),
                    auth=dict(target='plain', mode='single', render=None), research={},
                    candidate=dict(files=[], evidence=dict(research={}, proof=dict(scenarios=cases))))

    def test_hidden_answer_and_false_alt_claim(self):
        case = dict(id='R0-A', mode='推演', input='输入', prediction='预测', steps='步骤',
                    snapshot='状态', counts='计数', feedback='反馈', answer='答案')
        packet = self.plain_packet([case])
        path = self.root / '中文 空格/lesson.html'
        path.parent.mkdir()
        prose = '<p>R0-A 推演 输入预测步骤状态计数反馈答案</p>'
        path.write_text(prose)
        D.validate_page(packet, dict(scenarios=[case]), self.root)
        for html in ('<div hidden>' + prose + '</div>', prose.replace('答案', '<span hidden>答案</span>'),
                     prose.replace('答案', '<div style="display:none"><em>答案</em></div>'),
                     prose + '<img alt="R0-A 实测">', prose + '<img aria-label="实测 R0-A">'):
            path.write_text(html)
            self.assertRaises(ValueError, D.validate_page, packet, dict(scenarios=[case]), self.root)

    def test_plain_matrix_and_target(self):
        fixed = dict(contract='m2.v1', lessonId='B', target='plain', resources={'B': 'src'}, resourceRoot='src')
        fixed['lessonDigest'] = D._lesson_digest(fixed)
        roles = (*E.PAGE_SEATS, 'delivery')
        checks = {role: D.required_checks(role, 'B', 'plain', selection=fixed) for role in roles}
        all_ids = set().union(*checks.values())
        self.assertTrue(all('C05-no-render' in ids for ids in checks.values()))
        self.assertTrue({f'V{i:02}' for i in range(8, 15)} <= all_ids)
        self.assertTrue({'scenario', 'source', 'downloads', 'static-answers'} <= set(checks['domain']))
        self.assertFalse({'reset', 'MAR-03'} & all_ids or any(k.startswith('gate-b-') for k in all_ids))
        self.assertRaises(ValueError, D.required_checks, 'domain', 'B', 'domain', selection=fixed)
        fixed['target'] = 'domain'
        for role in roles:
            original = D.required_checks(role, 'B', 'domain', selection=fixed)
            self.assertEqual(original[-len(D.M2_PAGE_CHECKS[role].split()):], D.M2_PAGE_CHECKS[role].split())
        packet = dict(self.plain_packet([]), role='visual')
        for mode, entry in [('single', 'lesson.html'), ('directory', 'lesson/index.html')]:
            packet['auth']['mode'] = mode
            packet['page']['entry'] = entry
            D.validate_page(packet, {}, self.root)
        packet['auth']['mode'] = 'single'
        self.assertRaises(ValueError, D.validate_page, packet, {}, self.root)
        packet['page']['entry'] = 'lesson.html'
        packet['candidate']['files'] = [dict(path='render.json')]
        self.assertRaises(ValueError, D.validate_page, packet, {}, self.root)

    def test_workbench_control_size_and_terminal_focus(self):
        # Protocol counterexamples only. No browser or screenshot claims.
        controls = [dict(id='forward', disabled=False, box=dict(width=75, height=44)),
                    dict(id='choice', disabled=False, box=dict(width=80, height=40)),
                    dict(text='完成 7/7')]
        frame = dict(width=320, height=640, work=[dict(state='ready', controls=controls)],
                     focus=dict(tag='BODY', id='', box={}))
        rows = [['320x640-js1-z1-f16', 'example-step7', frame]]
        with self.assertRaisesRegex(ValueError, 'lost terminal'):
            D._workbench_controls(rows, 1)
        frame['focus'] = dict(tag='BUTTON', id='forward', box=dict(left=1, top=1, right=76, bottom=45))
        for i, short in [(0, 43), (1, 39)]:
            bad = copy.deepcopy(rows)
            bad[0][2]['work'][0]['controls'][i]['box']['height'] = short
            with self.assertRaisesRegex(ValueError, 'undersized'):
                D._workbench_controls(bad, 1)
        self.assertRaises(ValueError, D._workbench_controls, [], 1)
        packet = dict(self.plain_packet([]), role='visual')
        packet['selection']['target'] = packet['auth']['target'] = 'domain'
        packet['auth']['render'] = 'render.json'
        packet['candidate']['files'] = [dict(path='render.json')]
        packet['research'] = packet['candidate']['evidence']['research'] = dict(
            enhancement=dict(config=dict(workbench=[dict(script='work.js')])))
        self.assertRaises(ValueError, D.validate_page, packet, {}, self.root)
        io.write(self.root / 'coords', E.encode(rows))
        with self.assertRaisesRegex(ValueError, 'incomplete workbench'):
            D.validate_page(packet, dict(coordinates='coords'), self.root)

    def test_external_requests_and_invalid_traces(self):
        entry = self.root / 'lesson.html'
        entry.write_text('fixture')
        rows = [['cell', 'request', entry.as_uri()]]
        self.assertEqual(E._request_cells(rows, self.root, entry), {'cell'})
        for extra in (['cell', 'request', 'https://example.invalid'], ['cell', 'blocked', 'ad'],
                      ['cell', 'request', 'file:///etc/hosts'], ['cell', 'pageerror', 'error']):
            self.assertRaises(ValueError, E._request_cells, rows + [extra], self.root, entry)
        (self.root / 'trace').write_text('[]')
        self.assertRaises(ValueError, E._page_track, self.root, dict(file='trace'))

    def test_mixed_page_causes_are_not_content_repairs(self):
        for resume, diagnosed, expected in [('S3', None, 'S3'), ('S2', None, 'S2'),
                                             ('unknown', 'S2', 'S2'), ('unknown', 'S6', 'S3')]:
            with self.subTest(resume=resume, diagnosed=diagnosed):
                content = dict(accepted={}, attempts={'old': 'replay'})
                slots = {'content.v1': content}
                session = Mock(run=dict(receipts=slots))
                issues = [dict(id=1, severity='P1', resume='S3'), dict(id=2, severity='P1', resume=resume),
                          dict(id=3, severity='P1', resume='S6'),
                          dict(id=4, severity='P2', resume='S6', retest='original')]
                failure = dict(stage='S7', issues=issues, reports=['original'])
                if diagnosed:
                    P._route_page(session, failure)
                    self.assertEqual(slots['page.stop']['duty'], 'diagnose')
                    session._invalidate.reset_mock()
                P._route_page(session, failure, diagnosed)
                session._invalidate.assert_called_once_with(expected)
                pending = slots['page.retest']
                self.assertEqual(pending['reports'], ['original'])
                self.assertEqual([d['id'] for d in pending['issues']], [2, 3, 4] if diagnosed == 'S6' else [3, 4])
                self.assertEqual([d['resume'] for d in content['defects']],
                                 ['S3'] if diagnosed == 'S6' else ['S3', expected])
                self.assertNotIn('retest', pending['issues'][-1])
                self.assertNotIn('attempts', content)
                self.assertEqual(issues[-1]['retest'], 'original')

    def test_p2_replay_without_disposition_routes_to_build(self):
        session = Mock(run=dict(basis={}, candidate=dict(origin=dict(candidateId='c')), page={},
                                receipts={'visual': dict(result='report')}))
        issue = dict(severity='P2', reason='focus lost', resume='S6', retest='original-replay')
        report = dict(taskId='visual', verdicts=dict(focus='FAIL'), defects=[issue])
        P._page_failure(session, 'S7', [report])
        session._invalidate.assert_called_once_with('S6')
        self.assertEqual(session.run['receipts']['page.stop']['issues'], [issue])

    def test_unresolved_or_reused_p2(self):
        for key in ('attempt', 'retest', 'requests'):
            io.write(self.root / key, key.encode())
        issue = dict(resume='S7', attempt='attempt', retest='retest', risk='risk',
                     impact='impact', recommendation='verify', decision='接受残留')
        args = dict(evidence=str(self.root)), dict(requests='requests')
        E._page_residual(*args, issue, set())
        for change in (dict(resume='unknown'), dict(decision='拒绝'), dict(retest='attempt'),
                       dict(attempt='requests'), dict(retest='requests')):
            self.assertRaises(ValueError, E._page_residual, *args, dict(issue, **change), set())

    def test_swapped_scenario_results(self):
        cases = [dict(id='R0-' + i, mode='推演', input='输入' + i, prediction='预测' + i,
                      steps='步骤' + i, snapshot='状态' + i, counts='计数' + i,
                      feedback='反馈' + i, answer='答案' + i) for i in 'AB']
        packet = self.plain_packet(cases)
        path = self.root / '中文 空格/lesson.html'
        path.parent.mkdir()
        good = '\n'.join(' '.join(case.values()) for case in cases)
        path.write_text(good)
        D.validate_page(packet, dict(scenarios=cases), self.root)
        for key in ('snapshot', 'counts', 'feedback', 'answer'):
            a, b = [case[key] for case in cases]
            swapped = good.replace(a, 'TEMP').replace(b, a).replace('TEMP', b)
            path.write_text(swapped)
            self.assertRaises(ValueError, D.validate_visible_scenarios, packet, swapped)
            self.assertRaises(ValueError, D.validate_page, packet, dict(scenarios=cases), self.root)

    def test_endpoint_only_and_reversed_sweeps(self):
        path = self.root / 'track'
        complete = list(range(0, 8001, 80))
        for ys in ([0, 8000], [0, 70, 20, *complete[1:]], complete):
            rows = [dict(speed=speed, dir=sign, y=y, width=320, height=640, scrollWidth=320,
                         toc=dict(width=320), reading=dict(width=320))
                    for speed in ('slow', 'fast') for sign in (1, -1) for y in ys[::sign]]
            path.write_bytes(io.encode(rows))
            track = dict(file='track', count=len(rows), overflow=0, end=0, reach=8000, max=8000)
            if ys == complete:
                E._page_track(self.root, track, (320, 640))
            else:
                self.assertRaises(ValueError, E._page_track, self.root, track, (320, 640))

    def test_page_retest_is_blind_mandatory_and_stable(self):
        issue = dict(severity='P2', reason='private replay', resume='S6', retest='private path')
        old = self.root / 'sealed'
        io.write(old, io.encode(dict(role='visual', agentId='private', verdicts=dict(focus='FAIL'),
                                     defects=[dict(severity='P1', resume='S3'), issue])))
        for mixed in (False, True):
            run = dict(version='m2.v1', runId=str(P.uuid.uuid4()), stage='S7', tasks=[], controllerId='owner',
                       deliveryStatus=None, matrix=dict(visual=['focus']), selection=dict(lessonId='B'),
                       authorization=dict(target='plain'), approvals={}, basis={}, page=dict(pageId='a'*64),
                       candidate=dict(origin=dict(candidateId='b'*64), evidence=dict(research={})),
                       receipts={'content.v1': dict(accepted={}, budgets=dict(page=dict(used=1)))})
            s = Mock(root=self.root, run=run)
            issues = P.load(old)['defects'][0 if mixed else 1:]
            P._route_page(s, dict(stage='S7', issues=issues, reports=[E.ref(self.root, old)]))
            with patch.object(P, '_page_ready', return_value=self.root), patch.object(
                    P, '_reserve_page', side_effect=lambda _, task, packet: packet):
                packet = P.dispatch_page(s, 'visual', 'new')
            key = 'page-retest-2'
            self.assertEqual(packet['checks'], ['focus', key])
            self.assertEqual(packet['retests'][key]['checkKeys'], ['focus'])
            self.assertNotIn(b'private', io.encode(packet))
            self.assertEqual(P._page_retests(s, 'functional'), packet['retests'])
            self.assertFalse(P._page_retests(s, 'delivery'))
            E.persist(Path(packet['evidence']) / 'log', b'fixture')
            E.page_submit(packet, {'focus': 'measured', key: 'unavailable'}, {'focus': 'PASS', key: 'BLOCKED'},
                          dict(browser='unavailable', url='file:///', htmlSha256='c'*64))
            report = P.load(Path(packet['output']))
            self.assertFalse(E.page_report(packet, report, None))
            report['verdicts'].pop(key)
            self.assertRaises(ValueError, E.page_report, packet, report, None)
