"""MAR m2.v1 handoffs in five synthetic roots. S4/S5 receipts are fixtures only."""
from pathlib import Path
import tempfile
import unittest

import course as P
import course_domain as D
import course_engine as E
import m2_test_freeze
import m2_test_selection
from m2_test_recovery import basis
import toolkit_evidence_inputs as io


class Handoffs(unittest.TestCase):
    def prepare(self, lesson="B", resource="src", target="plain"):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.main = self.root / "main"
        args = m2_test_freeze.fixture(self.root, lesson=lesson, resource=resource)
        self.repo, self.research = args["repo"], args["research"]
        self.addCleanup(self.assert_main_unchanged, io.tree(self.main))
        self.auth, self.ctx = m2_test_selection.fixture(
            args["authorization"]["roots"], self.research["main"],
            lesson=lesson, resource=resource, target=target)
        self.ctx["engineering"]["G"]["sourceSha"] = self.research["sourceSha"]
        self.ctx["graph"]["units"][1]["scenarioIds"] = [s["id"] for s in self.research["scenarios"]]
        self.auth.update(baseline=self.research["sourceSha"], destinations=["one", "two"],
                         mappingDigest=io.digest(self.ctx["graph"]))
        self.run_id = P.M2Run.reserve(self.auth)
        self.ctx.update(runId=self.run_id, lock=None)
        current = D.select(self.main, "next", self.auth, context=self.ctx)
        self.assertEqual(current, D.select(self.main, lesson, self.auth, context=self.ctx))
        self.fixed = current["selection"]
        self.assertEqual(self.fixed["lessonId"], lesson)
        self.assertNotEqual(self.fixed["main"], self.fixed["sourceSha"])
        self.assertEqual(self.fixed["authorizationDigest"], io.digest(self.auth))
        self.ctx["lock"] = self.run_id
        return P.M2Run.start(self.auth, current, controller="ctl", basis=basis(),
                             matrix={"author": ["extra"]}, run_id=self.run_id)

    def assert_main_unchanged(self, before):
        self.assertEqual(io.tree(self.main), before)
        for directory in ("temp", "out"):
            self.assertEqual(list((self.root / directory).iterdir()), [])

    def candidate(self, **changes):
        lesson = self.fixed["lessonId"]
        current = D.select(self.main, lesson, self.auth, context=self.ctx, selection=self.fixed)
        args = dict(repo=self.repo, lesson=lesson, selection=self.fixed, current=current,
                    authorization=self.auth, research=self.research)
        return D.candidate_files(**{**args, **changes})

    def recover(self):
        return P.M2Run.recover(self.root / "log", self.run_id, controller="ctl")

    def audit(self, session, **changes):
        return session.audit(self.auth, dict(basis(), **changes), select=D.select, context=self.ctx)

    def review(self, session):
        for stage in ("S4", "S5"):
            receipt = session.root / stage
            receipt.write_bytes(io.encode(dict(fixture=stage, candidate=session.run["candidate"]["inputDigest"])))
            session.record(stage, E.ref(session.root, receipt))

    def test_plain_recovery_and_requalification(self):
        with self.prepare() as session:
            for role in E.ROLES:
                checks = D.required_checks(role, "B", "plain", selection=self.fixed)
                self.assertEqual(session.run["matrix"][role], checks + (["extra"] if role == "author" else []))
            with self.assertRaises(ValueError):
                P.checks("C2", "plain", session.run["matrix"], selection=self.fixed)
            self.assertRaises(BlockingIOError, self.recover)
            receipt = self.candidate()
            files = io.inventory(self.repo / "src")
            origin = receipt["origin"]
            self.assertEqual([f["path"] for f in files], ["content.md", "data.txt"])
            self.assertEqual(io.extract(self.repo, origin["archiveCommit"], "src"), files)
            self.assertEqual(io.digest(dict(schema="candidate.v1", files=files)), origin["candidateId"])
            session.freeze(receipt)
            self.assertEqual(session.run["contentStatus"], "Draft")
            self.assertFalse(session.run["qualifications"]["build"]["ok"])
            self.assertRaises(ValueError, session.adapter_id)
        before = io.tree(self.repo)
        with self.recover() as session:
            self.assertEqual(session.run["runId"], self.run_id)
            self.assertEqual(session.run["candidate"], receipt)
            self.assertEqual(self.audit(session), "S4")
            self.assertEqual(self.candidate(frozen=session.run["candidate"]), receipt)
            self.review(session)
            self.assertRaises(ValueError, session.adapter_id)
            self.assertEqual(self.audit(session), "S6")
            self.assertEqual(session.run["selection"], self.fixed)
            self.assertEqual(session.run["contentStatus"], "Content Ready")
            q = session.run["qualifications"]
            self.assertEqual([q[k]["ok"] for k in ("content", "build", "handoff", "publish")],
                             [True, True, False, False])
            self.assertEqual(session.run["calls"], [])
            for key in ("page", "buildStatus", "deliveryStatus", "publicationStatus", "learning"):
                self.assertIsNone(session.run[key])
        self.assertEqual(io.tree(self.repo), before)
        with self.recover() as session:
            self.assertEqual(self.audit(session), "S6")
            self.assertEqual(self.audit(session, research="v2"), "S2")
            self.assertEqual(session.run["candidate"], receipt)
            self.assertFalse(session.run["approvals"])
            self.assertFalse(session.run["qualifications"]["build"]["ok"])

    def test_same_number_content_only(self):
        with self.prepare("L02", "native/l02", "content") as session:
            legacy = D._source("L02")
            self.assertEqual(legacy, "docs/course-v2/l02-candidate/content.md")
            self.assertEqual(D._source("L02", selection=self.fixed), "native/l02/content.md")
            wrong = dict(self.fixed, resourceRoot=str(Path(legacy).parent))
            self.assertRaisesRegex(ValueError, "S1", self.candidate, selection=wrong)
            receipt = self.candidate()
            self.assertEqual(receipt["origin"]["lessonId"], "L02")
            session.freeze(receipt)
            self.review(session)
        with self.recover() as session:
            self.assertEqual(self.audit(session), "S8")
            self.assertEqual(session.run["selection"], self.fixed)
            self.assertFalse(session.run["qualifications"]["build"]["ok"])
            self.assertRaises(ValueError, session.adapter_id)

    def test_content_handoff_bound_to_recovered_candidate_and_approval(self):
        with self.prepare(target="content") as session:
            session.freeze(self.candidate())
            self.review(session)
            current = {key: self.fixed[key] for key in ("courseId", "version", "target")}
            current.update(candidateId=session.run["candidate"]["origin"]["candidateId"],
                           approval=session.run["approvals"]["S5"]["receipt"]["sha256"])
            proofs = ("materials", "professional", "practice", "transfer")
            current.update({key: io.digest([key, current["approval"]]) for key in proofs})
        with self.recover() as session:
            for change in (dict(version="old"), dict(courseId="other"), dict(target="plain"),
                           dict(candidateId=io.digest("prior draft")), dict(approval=io.digest("prior S5")), {}):
                with self.subTest(change=change):
                    self.ctx["states"]["B"] = {**current, **change}
                    self.assertEqual(self.audit(session), "S8")
                    self.assertEqual(session.run["status"], "Running")
                    self.assertEqual(session.run["selection"], self.fixed)
                    q = session.run["qualifications"]
                    self.assertTrue(q["content"]["ok"])
                    self.assertEqual(q["handoff"]["ok"], not change)
                    self.assertEqual(set(q["handoff"]["missing"]), set(proofs) if change else set())
                    self.assertFalse(q["publish"]["ok"])
                    self.assertIsNone(session.run["deliveryStatus"])

    def test_wrong_root_version_authority_and_lock(self):
        with self.prepare() as session:
            before = io.tree(self.repo)
            self.assertRaisesRegex(ValueError, "S1", self.candidate, repo=self.main)
            self.assertRaisesRegex(ValueError, "S1", self.candidate, selection=dict(self.fixed, version="2"))
            self.assertEqual(io.tree(self.repo), before)
            frozen = self.candidate()
            self.assertRaisesRegex(ValueError, "S3", session.freeze,
                                   dict(frozen, manifestBlob="0" * len(frozen["manifestBlob"])))
            self.assertIsNone(session.run["candidate"])
            session.freeze(frozen)
        with self.recover() as session:
            self.ctx["lock"] = "outside"
            self.assertEqual(self.audit(session), "S1")
            self.assertEqual(session.run["status"], "Blocked")
            self.ctx["lock"] = self.run_id
            self.auth["destinations"].append("three")
            self.assertEqual(self.audit(session), "S1")
            self.assertEqual(session.run["status"], "Blocked")
            self.auth["destinations"].pop()
            self.ctx["facts"]["handoff"].pop("Prior")
            self.assertEqual(self.audit(session), "S1")
            self.assertIn("handoff:Prior", session.run["reason"])
            self.assertEqual(session.run["selection"], self.fixed)
