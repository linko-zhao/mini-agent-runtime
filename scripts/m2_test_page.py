"""Disposable S7–S8 protocol fixtures. No browser run or professional attestation."""
import copy
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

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
        self.enterContext(patch.object(E, "screenshot_width", side_effect=int))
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
        item = P.deliver_page(self.s)
        self.assertEqual(self.s.run['deliveryStatus']['status'], 'Delivered')
        self.assertIsNone(self.s.run['publicationStatus'])
        shutil.rmtree(Path(self.auth['roots']['temp']) / 'runs')
        self.assertEqual(E.verify_delivery(self.s.root, item['deliveryId']), item)
        self.assertEqual(self.audit(), 'S8')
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
        (Path(p['evidence']) / 'coordinates').write_text('[]')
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
