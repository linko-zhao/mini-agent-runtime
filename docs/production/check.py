"""Test synthetic decisions only. No course, dispatch, or publication operations."""

import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
PAIRS = {"S4": ("teaching", "technical"), "S7": ("functional", "visual")}
PAIRS["S5"] = PAIRS["S4"]
NO_READBACK = object()


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def check(case, actual, expected):
    if actual != expected:
        raise AssertionError(f"{case}: expected {expected!r}, got {actual!r}")
    print(f"{case} = {actual}")


def contracts():
    fixtures = json.loads(read("record-fixtures.json"))
    schemas = {name: json.loads(read(name + ".schema.json")) for name in ("run", "review")}
    defs = schemas["run"]["$defs"]
    schemas["result"] = {"$defs": defs, "$ref": "#/$defs/result"}
    for name, schema in schemas.items():
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        for prefix, expected in (("valid", True), ("invalid", False)):
            key = prefix + name.title()
            check(key, validator.is_valid(fixtures[key]), expected)

    guide = read("README.md")
    for name in ("domain.md", "prompts.md", "records.md", "tests.md",
                 "run.schema.json", "review.schema.json"):
        check(name, f"({name})" in guide and bool(read(name).strip()), True)
    for key in ("id", "text", "sha", "path", "file", "files", "check"):
        check(f"shared/{key}", defs[key] == schemas["review"]["$defs"][key], True)
    for key, sample in (("id", "unit-1"), ("path", "tasks/a/report.json"),
                        ("commit", "a" * 40), ("commit", "b" * 64), ("sha", "c" * 64)):
        validator = Draft202012Validator(defs[key])
        label = f"{key}/{len(sample)}"
        check(label, validator.is_valid(sample), True)
        check(label + "/newline", validator.is_valid(sample + "\n"), False)
        if key in ("commit", "sha"):
            check(label + "/short", validator.is_valid(sample[:-1]), False)
            check(label + "/long", validator.is_valid(sample + "a"), False)
    validator = Draft202012Validator(defs["path"])
    check("path/chinese", validator.is_valid("任务/报告.json"), True)
    for control in ("\u007f", "\u0080", "\u0085", "\u009f"):
        label = f"path/U+{ord(control):04X}"
        check(label + "/first", validator.is_valid(f"a{control}b/report.json"), False)
        check(label + "/second", validator.is_valid(f"tasks/a{control}b.json"), False)
    for stage in defs["stage"]["enum"]:
        check(stage, f"| {stage} " in guide, True)
    roles = sorted(defs["task"]["properties"]["role"]["enum"])
    review_roles = schemas["review"]["properties"]["role"]["enum"]
    result_roles = defs["result"]["properties"]["role"]["enum"]
    check("report roles", sorted(review_roles + result_roles), roles)
    prompts = re.findall(r"^### ([a-z-]+) · (S[1-8]) ", read("prompts.md"), re.M)
    check("prompt roles", sorted(role for role, stage in prompts), roles)
    for role, stage in prompts:
        row = next(line for line in guide.splitlines() if line.startswith(f"| {stage} "))
        check(f"{stage}/{role}", f"`{role}`" in row, True)
    check("limit", defs["budget"]["properties"]["limit"]["default"], 3)


def review(stage, reports=({}, {}), content=0, page=0, limit=3, conflict=False,
           mandatory="pass", findings=(), attempted=False, riskCleared=True, slots=2,
           prior=(), root=None, contentLimit=None, pageLimit=None):
    # Each patch modifies one otherwise valid submission to a specified seat.
    roles = PAIRS[stage]
    current = "page" if stage == "S7" else "content"
    root = current if root is None else root
    if root not in ("content", current):
        raise ValueError(root)
    used = {"page": page, "content": content}
    limits = {"page": limit if pageLimit is None else pageLimit,
              "content": limit if contentLimit is None else contentLimit}
    if any(not 0 <= used[k] <= limits[k] or limits[k] < 1 for k in limits):
        return "Blocked"
    if conflict or not riskCleared or not slots:
        return "Blocked"
    if len(reports) != len(roles):
        return "reassign"
    # At S7 the latest content pair has already signed off. The current
    # page pair is still under review. A fix precedes its same-round recheck.
    history = {"controller", "preflight", "research", "design", "author", "builder", *prior}
    content_rounds = content + 1 if stage == "S7" else content
    for pair, rounds in ((PAIRS["S4"], content_rounds), (PAIRS["S7"], page)):
        history.update(f"{role}-{i}" for role in pair for i in range(rounds))
    for role, rounds in (("content-fix", content), ("page-fix", page)):
        history.update(f"{role}-{i}" for i in range(1, rounds + 1))
    if stage == "S7":
        history.update(f"build-{i}" for i in range(page + 1))
    seen = {key: history.copy() for key in ("agentId", "receipt", "context")}
    for role, patch in zip(roles, reports):
        task_id = f"{role}-{used[current]}"
        while task_id in history:
            task_id += "-new"
        task = dict(version="1.0.0", runId="run", lessonId="unit", role=role, taskId=task_id,
                    round=used[current], candidateId="source", pageId="html" if stage == "S7" else None)
        report = dict(task, evidence=True, blind=True, execution="completed", result="pass",
                      **dict.fromkeys(seen, task["taskId"]))
        check_keys = patch.keys() - report.keys()
        if check_keys:
            raise ValueError(check_keys)
        report.update(patch)
        if any(report[k] != v for k, v in task.items()):
            return "reassign"
        if not (report["blind"] and report["evidence"] and report["context"]):
            return "reassign"
        if not (report["agentId"] or report["receipt"]) or report["execution"] != "completed":
            return "reassign"
        for key, previous in seen.items():
            value = report[key]
            if value in previous:
                return "reassign"
            if value:
                previous.add(value)
    fix = root + "-fix"
    exhausted = used[root] == limits[root]
    hard = set(findings).intersection({"P0", "P1"})
    if hard:
        return "Blocked" if exhausted else fix
    if mandatory != "pass" or any(r.get("result", "pass") != "pass" for r in reports):
        return "Blocked" if exhausted else "hold"
    if "P2" in findings and not attempted:
        return "isolated-trial" if exhausted else fix
    return {"S4": "S5", "S5": "Content Ready", "S7": "Verified"}[stage]


def resume(changed=(), pending=False):
    if pending:
        return "reconcile"
    for stage, fields in [
        ("S1", {"authorization", "mainCommit", "policy"}),
        ("Draft", {"source", "attachment", "binding"}),
        ("S6", {"builder", "lock", "html"}),
        ("S7", {"browser", "pageEvidence"}),
        ("S8", {"delivery"}),
    ]:
        if fields.intersection(changed):
            return stage
    return "checkpoint"


def deliver(target="preview", ready=True, verified=True, delivery="pass",
            allowPublish=False, formal=False, transaction="absent", releaseCheck=NO_READBACK):
    if target == "publish":
        if not allowPublish or not formal or transaction not in ("absent", "identical"):
            return "Blocked"
        # Any readback presupposes an existing transaction.
        if releaseCheck is not NO_READBACK and (transaction != "identical" or releaseCheck != "pass"):
            return "Blocked"
    if not ready or delivery != "pass":
        return "hold"
    if target == "content":
        return "content-only"
    if not verified:
        return "hold"
    if target == "preview":
        return "preview-only"
    if target != "publish":
        return "Blocked"
    if transaction == "absent":
        return "write-once"
    return "Published" if releaseCheck == "pass" else "release-check"


if __name__ == "__main__":
    contracts()
    rules = {"review": review, "resume": resume, "deliver": deliver}
    cases = json.loads(read("cases.json"))
    ids = [case["id"] for case in cases]
    check("cases", len(set(ids)), len(cases))
    for case in cases:
        check(case["id"], rules[case["rule"]](**case["input"]), case["expect"])
