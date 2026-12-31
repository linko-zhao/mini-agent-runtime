#!/usr/bin/env python3
"""Join the canonical learning plan, engineering status, and publication manifest."""

import argparse
import hashlib
from functools import lru_cache
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys


class MapError(Exception):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise MapError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(), object_pairs_hook=unique_object)


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table_rows(text, pattern):
    return [(match.group(1), cells(match.group(0)), match.group(0)) for match in re.finditer(pattern, text, re.M)]


def unique_rows(rows, label):
    result = {}
    for identifier, row, raw in rows:
        if identifier in result:
            raise MapError(f"duplicate {label} ID: {identifier}")
        result[identifier] = {"cells": row, "raw": raw}
    return result


def reject_cycles(nodes, label):
    visiting, visited = set(), set()

    def visit(identifier):
        if identifier in visiting:
            raise MapError(f"{label} dependency cycle at {identifier}")
        if identifier in visited:
            return
        visiting.add(identifier)
        for dependency in nodes[identifier]["prerequisites"]:
            visit(dependency)
        visiting.remove(identifier)
        visited.add(identifier)

    for identifier in nodes:
        visit(identifier)


@lru_cache(maxsize=None)
def require_git_object(root, spec):
    result = subprocess.run(
        ["git", "cat-file", "-e", spec], cwd=root, text=True, capture_output=True
    )
    if result.returncode:
        raise MapError(f"unresolvable Git object {spec}: {result.stderr.strip()}")


def require_stage(entry, stages, context):
    stage = entry.get("stage")
    if stage not in stages:
        raise MapError(f"{context}: unknown or missing stage {stage!r}")
    return stage


def local_path(base, reference):
    if not isinstance(reference, str) or not reference:
        raise MapError("missing evidence path reference")
    path = (base.parent / reference).resolve()
    if not path.is_file():
        raise MapError(f"missing evidence file: {reference}")
    return path


def require_gate_a(path, sha, scenarios):
    evidence = path.read_text()
    if not re.search(rf"^\| 已验收基线 \| `{sha}` \|$", evidence, re.M):
        raise MapError(f"{path.name}: Gate A baseline mismatch for {sha}")
    if not scenarios:
        raise MapError(f"{path.name}: no accepted Scenario IDs")
    table = re.search(r"^## 行为证据\n\n\| 场景 \| 测试断言 \|\n\|[- |]+\|\n((?:\|.*\|\n)+)", evidence, re.M)
    if not table:
        raise MapError(f"{path.name}: missing Gate A behavior table")
    recorded = set()
    for row in table[1].splitlines():
        for scenario in cells(row)[0].split("、"):
            scenario = scenario.strip()
            if scenario in recorded:
                raise MapError(f"{path.name}: duplicate accepted Scenario ID {scenario}")
            recorded.add(scenario)
    for scenario in scenarios:
        if scenario not in recorded:
            raise MapError(f"Scenario {scenario} absent from {path.name}")


def validate(root):
    root = root.resolve()
    index_path = root / "docs/course-v2/knowledge-map.json"
    index = read_json(index_path)
    if index.get("schemaVersion") != 1:
        raise MapError("unsupported knowledge-map schemaVersion")
    sources = index["sources"]
    plan_path = local_path(index_path, sources["knowledge"])
    status_path = local_path(index_path, sources["engineeringStatus"])
    manifest_path = local_path(index_path, sources["publication"])
    plan = plan_path.read_text()
    status = status_path.read_text()
    manifest = read_json(manifest_path)
    if manifest.get("schemaVersion") != 1:
        raise MapError("unsupported manifest schemaVersion")

    topic_rows = table_rows(plan, r"^\| (K\d+) \|.*$")
    topics = unique_rows(topic_rows, "plan knowledge")
    for kid, topic in topics.items():
        row = topic["cells"]
        if len(row) != 5:
            raise MapError(f"{kid}: expected five knowledge-table columns")
        topic["prerequisites"] = re.findall(r"K\d+", row[2])
        topic["stages"] = re.findall(r"R\d+[a-z]?", row[3])
        if not topic["stages"]:
            raise MapError(f"{kid}: missing target stage")

    stage_rows = table_rows(status, r"^\| (R\d+[a-z]?) \|.*$")
    stages = unique_rows(stage_rows, "STATUS stage")
    accepted = {}
    for stage, entry in stages.items():
        row = entry["cells"]
        if len(row) != 6:
            raise MapError(f"{stage}: expected six STATUS stage columns")
        if "Accepted" in row[2]:
            match = re.search(r"\b[0-9a-f]{40}\b", row[2])
            if not match:
                raise MapError(f"{stage}: Accepted stage lacks a full SHA in STATUS")
            accepted[stage] = match.group(0)
            require_git_object(root, f"{accepted[stage]}^{{commit}}")
    stage_order = list(stages)
    for kid, topic in topics.items():
        expanded_stages = list(topic["stages"])
        for start, end in re.findall(r"(R\d+[a-z]?)–(R\d+[a-z]?)", topic["cells"][3]):
            if start not in stages or end not in stages:
                raise MapError(f"{kid}: unknown stage range {start}–{end}")
            start_index, end_index = stage_order.index(start), stage_order.index(end)
            if start_index > end_index:
                raise MapError(f"{kid}: reversed stage range {start}–{end}")
            expanded_stages.extend(stage_order[start_index:end_index + 1])
        topic["stages"] = list(dict.fromkeys(expanded_stages))
        for dependency in topic["prerequisites"]:
            if dependency not in topics:
                raise MapError(f"{kid}: unknown prerequisite {dependency}")
        for stage in topic["stages"]:
            require_stage({"stage": stage}, stages, kid)

    reject_cycles(topics, "knowledge")
    planned_scenarios = unique_rows(
        table_rows(plan, r"^\| (X\d+[A-Z]?) \|.*$"), "planned Scenario"
    )

    indexed_topics = {}
    for topic in index.get("topics", []):
        kid = topic.get("id")
        if kid in indexed_topics:
            raise MapError(f"duplicate knowledge index ID: {kid}")
        indexed_topics[kid] = topic
    if set(indexed_topics) != set(topics):
        raise MapError(
            f"knowledge index mismatch: missing={sorted(set(topics)-set(indexed_topics))}, "
            f"extra={sorted(set(indexed_topics)-set(topics))}"
        )

    for kid, topic in indexed_topics.items():
        required_keys = {"implemented", "pendingContracts", "acceptedEvidence", "missingEvidence"}
        if set(topic) != required_keys | {"id"}:
            raise MapError(f"{kid}: expected exactly {sorted(required_keys | {'id'})}")
        if not topic["implemented"] and not topic["pendingContracts"]:
            raise MapError(f"{kid}: no implemented type or pending contract")
        accepted_evidence_stages = set()
        for item in topic["implemented"]:
            stage = require_stage(item, stages, f"{kid} implementation")
            sha = item.get("sha", accepted.get(stage))
            if not sha or not re.fullmatch(r"[0-9a-f]{40}", sha):
                raise MapError(f"{kid}: implementation at {stage} lacks a resolvable full SHA")
            if stage in accepted and sha != accepted[stage]:
                raise MapError(f"{kid}: implementation SHA differs from Accepted stage {stage}")
            require_git_object(root, f"{sha}^{{commit}}")
            if not item.get("paths"):
                raise MapError(f"{kid}: implementation at {stage} has no source paths")
            for source_path in item["paths"]:
                pure = PurePosixPath(source_path)
                if pure.is_absolute() or ".." in pure.parts:
                    raise MapError(f"{kid}: unsafe source path {source_path}")
                require_git_object(root, f"{sha}:{source_path}")
        for item in topic["pendingContracts"]:
            stage = require_stage(item, stages, f"{kid} pending contract")
            if stage in accepted:
                raise MapError(f"{kid}: pending contract contradicts Accepted stage {stage}")
            if not item.get("contract"):
                raise MapError(f"{kid}: empty pending contract at {stage}")
        for item in topic["acceptedEvidence"]:
            stage = require_stage(item, stages, f"{kid} accepted evidence")
            if stage not in accepted:
                raise MapError(f"{kid}: accepted evidence contradicts unaccepted stage {stage}")
            accepted_evidence_stages.add(stage)
            evidence_path = local_path(index_path, item.get("source", ""))
            if not evidence_path.is_relative_to(root):
                raise MapError(f"{kid}: Gate A evidence outside project root")
            require_gate_a(evidence_path, accepted[stage], item.get("scenarios"))
            item["source"] = evidence_path.relative_to(root).as_posix()
        for item in topic["implemented"]:
            stage = item["stage"]
            if stage in accepted and stage not in accepted_evidence_stages:
                raise MapError(f"{kid}: accepted implementation at {stage} lacks accepted evidence")
        for item in topic["missingEvidence"]:
            stage = require_stage(item, stages, f"{kid} missing evidence")
            if stage in accepted:
                raise MapError(f"{kid}: missing evidence contradicts Accepted stage {stage}")
            if not item.get("required"):
                raise MapError(f"{kid}: missing evidence at {stage} has no required task")
            for scenario in item.get("scenarios", []):
                if scenario not in planned_scenarios:
                    raise MapError(f"{kid}: Scenario {scenario} absent from Learning Plan")
        pending_stages = {item["stage"] for item in topic["pendingContracts"]}
        missing_stages = {item["stage"] for item in topic["missingEvidence"]}
        for stage in topics[kid]["stages"]:
            if stage in accepted:
                if stage not in accepted_evidence_stages:
                    raise MapError(f"{kid}: Accepted target stage {stage} lacks accepted evidence")
            else:
                if stage not in pending_stages:
                    raise MapError(f"{kid}: unaccepted target stage {stage} lacks a pending contract")
                if stage not in missing_stages:
                    raise MapError(f"{kid}: unaccepted target stage {stage} lacks required evidence")

    unit_rows = table_rows(plan, r"^\| (L\d+) \|.*$")
    units = unique_rows(unit_rows, "plan unit")
    for unit_id, unit in units.items():
        row = unit["cells"]
        if len(row) != 5:
            raise MapError(f"{unit_id}: expected five unit-table columns")
        unit["topicAndType"], unit["objective"] = row[1], row[4]
        unit["prerequisites"] = re.findall(r"L\d+", row[2])
        unit["stages"] = re.findall(r"R\d+[a-z]?", row[3])
        unit["knowledge"] = re.findall(r"K\d+", row[3])
        if len(unit["stages"]) != 1 or not unit["knowledge"]:
            raise MapError(f"{unit_id}: unit needs one stage and at least one K ID")
        stage = require_stage({"stage": unit["stages"][0]}, stages, unit_id)
        for kid in unit["knowledge"]:
            if kid not in topics:
                raise MapError(f"{unit_id}: unknown knowledge topic {kid}")
            if stage not in topics[kid]["stages"]:
                raise MapError(f"{unit_id}: {kid} does not target stage {stage}")
        for dependency in unit["prerequisites"]:
            if dependency not in units:
                raise MapError(f"{unit_id}: unknown unit prerequisite {dependency}")

    reject_cycles(units, "unit")

    manifest_units = manifest.get("units", [])
    manifest_ids = [unit.get("id") for unit in manifest_units]
    if len(manifest_ids) != len(set(manifest_ids)):
        raise MapError("duplicate manifest unit ID")
    published = {}
    for unit in manifest_units:
        unit_id = unit.get("id")
        if unit_id not in units:
            raise MapError(f"manifest references unknown unit {unit_id}")
        if unit.get("status") != "published":
            raise MapError(f"{unit_id}: manifest must contain only published units")
        stage = unit.get("stage")
        if stage != units[unit_id]["stages"][0]:
            raise MapError(f"{unit_id}: manifest/Plan stage mismatch")
        if stage not in accepted:
            raise MapError(f"{unit_id}: Published unit contradicts unaccepted stage {stage}")
        sha = unit.get("sourceSha", "")
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise MapError(f"{unit_id}: Published unit lacks a full sourceSha")
        if sha != accepted[stage]:
            raise MapError(f"{unit_id}: sourceSha differs from Accepted stage {stage}")
        local_path(manifest_path, unit.get("path", ""))
        evidence = unit.get("evidence", {})
        gate_a = local_path(manifest_path, evidence.get("gateA", ""))
        require_gate_a(gate_a, sha, evidence.get("scenarios"))
        for key in ("gateB", "attachment"):
            local_path(manifest_path, evidence.get(key, ""))
        published[unit_id] = unit
        for dependency in units[unit_id]["prerequisites"]:
            if dependency not in manifest_ids:
                raise MapError(f"{unit_id}: Published unit lacks published prerequisite {dependency}")
    status_releases = {}
    for stage, entry in stages.items():
        status_publication = entry["cells"][3].split("；", 1)[0]
        for unit_id, version in re.findall(r"\*\*(L\d+) v([^\s*]+) Published\*\*", status_publication):
            if unit_id in status_releases:
                raise MapError(f"duplicate STATUS publication ID: {unit_id}")
            status_releases[unit_id] = (stage, version)
    if status_releases != {unit_id: (unit["stage"], unit["version"]) for unit_id, unit in published.items()}:
        raise MapError("STATUS/manifest publication mismatch (ID, stage or version)")
    if "L01" in published:
        l01 = published["L01"]
        if f"v{l01['version']}" not in units["L01"]["raw"] or l01["sourceSha"] not in units["L01"]["raw"]:
            raise MapError("L01 Plan/manifest version or source SHA mismatch")

    return {
        "topics": topics,
        "indexed_topics": indexed_topics,
        "units": units,
        "accepted": accepted,
        "published": published,
    }


def engineering_blocker(stage, reason):
    return {
        "type": "engineering",
        "stage": stage,
        "reason": reason,
        "task": f"Issue #23: complete {stage} spec/ADR, authorized implementation and Gate A acceptance",
    }


def evidence_blocker(kid, item):
    return {
        "type": "evidence",
        "stage": item["stage"],
        "scenarioIds": item.get("scenarios", []),
        "task": f"{kid}: {item['required']}",
    }


def select_next(context, requested_topic=None):
    if requested_topic:
        if requested_topic not in context["topics"]:
            raise MapError(f"unknown knowledge topic {requested_topic}")
        blockers = []
        seen = set()

        def inspect(kid):
            for dependency in context["topics"][kid]["prerequisites"]:
                inspect(dependency)
            for stage in context["topics"][kid]["stages"]:
                if stage not in context["accepted"]:
                    blocker = engineering_blocker(stage, f"knowledge {kid} is not accepted")
                    key = json.dumps(blocker, sort_keys=True)
                    if key not in seen:
                        seen.add(key)
                        blockers.append(blocker)
            for item in context["indexed_topics"][kid]["missingEvidence"]:
                blocker = evidence_blocker(kid, item)
                key = json.dumps(blocker, sort_keys=True, ensure_ascii=False)
                if key not in seen:
                    seen.add(key)
                    blockers.append(blocker)

        inspect(requested_topic)
        if blockers:
            return {"status": "blocked", "topic": requested_topic, "blockers": blockers}
        return {"status": "ready", "topic": requested_topic}

    for unit_id, unit in context["units"].items():
        if unit_id in context["published"]:
            continue
        stage = unit["stages"][0]
        blockers = []
        for dependency in unit["prerequisites"]:
            if dependency not in context["published"]:
                blockers.append({"type": "publication", "task": f"publish prerequisite {dependency} first"})
        if stage not in context["accepted"]:
            blockers.append(engineering_blocker(stage, f"unit {unit_id} lacks its engineering baseline"))
        source_paths = []
        evidence_by_source = {}
        for kid in unit["knowledge"]:
            evidence = [
                item for item in context["indexed_topics"][kid]["acceptedEvidence"]
                if item["stage"] == stage
            ]
            if not evidence:
                blockers.append({
                    "type": "evidence",
                    "stage": stage,
                    "task": f"{kid}: no accepted evidence for unit {unit_id} at {stage}",
                })
            for item in evidence:
                evidence_by_source.setdefault(item["source"], {}).update(dict.fromkeys(item["scenarios"]))
            for item in context["indexed_topics"][kid]["implemented"]:
                if item["stage"] == stage:
                    source_paths.extend(item["paths"])
        if blockers:
            return {"status": "blocked", "unit": unit_id, "blockers": blockers}
        evidence = [
            {"source": source, "scenarioIds": list(ids)}
            for source, ids in evidence_by_source.items()
        ]
        return {
            "status": "ready",
            "unit": unit_id,
            "knowledge": unit["knowledge"],
            "stage": stage,
            "sourceSha": context["accepted"][stage],
            "scenarioIds": list(dict.fromkeys(sid for item in evidence for sid in item["scenarioIds"])),
            "context": {
                "topicAndType": unit["topicAndType"],
                "objective": unit["objective"],
                "unitPrerequisites": unit["prerequisites"],
                "knowledgePrerequisites": {
                    kid: context["topics"][kid]["prerequisites"] for kid in unit["knowledge"]
                },
                "sourcePaths": list(dict.fromkeys(source_paths)),
                "evidence": evidence,
            },
        }
    return {"status": "none", "reason": "all planned units are published"}


# Independent from the legacy selector and publication catalog. These are
# instructional requirements, never claims of implementation or completion.
STATIONS = {
    "R0": ("K0 K1 K2 K3 K8 K13", "唯一调用、配对、预算与接纳", "R0-X01A R0-X01B R0-X02 R0-X03 R0-X04 R0-X05 R0-X06 R0-X07"),
    "R1a": ("K3", "注册、预检、授权、派发与分类", "X02"),
    "R1b": ("K2 K4", "两端映射、计量与会话管理", "X03"),
    "R2": ("K5 K15 K11", "纯转移、账本和单写提交 重规划与停止", "X04"),
    "R3": ("K6 K7", "暂停释放、审批绑定、去重和恢复 验 推演控制权", "X05"),
    "R4a": ("K7", "原子提交、重载和确认核验", "真重启"),
    "R4b": ("K7", "操作身份、意图、核验和重放计划", "X06"),
    "R4c": ("K7", "单活接管、拒旧提交与派发限制", "X07"),
    "R5a": ("K8 K16", "视图选择与独立计账 标注来源", "X08"),
    "R5b": ("K9 K16", "检索与维护 来源和缺证处理", "X09"),
    "R6": ("K10 K11", "队列、取消、续租与有界并行 只读脱敏观测", "X10 X07 X11"),
    "R7": ("K12 K13 K14", "评分、受限重试、安全、排空迁移、装配与回归", "X12 X13"),
    "R8": ("K17", "公共接口、交付库、分别写 A/B 适配与验证", "两组消费"),
}
PLAN = "docs/refactoring/03-Learning-System-V2-Plan.md"
ROADMAP = "docs/curriculum/runtime-roadmap.md"
R0_SHA = "78be98ad43752c007767bf1e66d4d8bd3e09ab59"


def projection(root, *, electives=True):
    # These names and ranges refer to the approved originals. A changed
    # design needs a new mapping review before it can acquire the same IDs.
    plan, roadmap = (root / PLAN).read_bytes(), (root / ROADMAP).read_bytes()
    if (hashlib.sha256(plan).hexdigest() != "25acaeaf3b78af4af15ec30e514f3c1993d941de5c42de53dca3d3f88f45ed8c"
            or hashlib.sha256(roadmap).hexdigest() != "50fce2e3eb7e9002e0e00fa1fc1798fd7718636372547a75a02c2863e0b4d692"):
        raise MapError("unapproved MAR plan or roadmap")
    plan, roadmap = plan.decode(), roadmap.decode()
    graph = {}
    topics = {}
    for row in plan.splitlines():
        if re.match(r"^\| [^|]+ \| K\d+ \|", row) and "→" in row:
            _, key, _, deps, stages, transfer, _ = cells(row)
            dependencies = re.findall(r"K\d+", deps)
            if key in graph or not set(dependencies) <= graph.keys():
                raise MapError("invalid topic order or dependency")
            graph[key] = dependencies
            first, final = stages.split(" → ")
            topics[key] = dict(first=first, mastery=final, transfer=transfer)
    edges = [(a, b) for b, deps in graph.items() for a in deps]
    drawn = re.findall(r'^  (K\d+)(?:\[.*?\])? --> (K\d+)', plan, re.M)
    if (set(graph) != {f"K{i}" for i in range(19)} or len(edges) != 30 or sorted(edges) != sorted(drawn)
            or graph["K18"] != ["K17"] or {a for a, _ in edges} != graph.keys() - {"K18"}
            or {b for _, b in edges} != graph.keys() - {"K0"}):
        raise MapError("knowledge graph differs from design")
    rows = unique_rows(table_rows(roadmap, r"^\| \[(R\d+[a-z]?)\].*$"), "station")
    if list(rows) != list(STATIONS):
        raise MapError("incomplete base route")
    units, lessons, taught, mastered = [], [], set(), set()
    # §2.2: requirements for the local introduction only. Full topic
    # dependencies remain mandatory at the designated mastery station.
    local_deps = {"K13": ["K3"], "K11": ["K5"], "K16": ["K8"]}

    def add(name, uid, stage, keys, scenarios, evidence, *, legacy=False, level="base", checkpoint=None):
        first = [k for k in keys if k not in taught]
        if level == "base":
            taught.update(keys)
        before = [checkpoint] if checkpoint else [units[-1]["unitId"]] if units else []
        mastery = []
        if level == "base":
            needed = set()
            for key in keys:
                complete = topics[key]["mastery"] == stage
                deps = graph[key] if complete else local_deps.get(key, graph[key])
                needed.update(set(deps) - set(keys))
                if complete and key not in mastered:
                    if not set(deps) <= mastered:
                        raise MapError("unreachable mastery: " + key)
                    mastery.append(key)
                    mastered.add(key)
            if not needed <= mastered:
                raise MapError("unreachable unit: " + uid)
        else:
            needed = set(keys) - {"K18"}
        old = [dict(id=name, version="v2", first=1, last=1)] if legacy else []
        units.append(dict(unitId=uid, stageId=stage, level=level, segments=1, legacyIds=old,
                          kind="review" if name == "L06" else "implementation",
                          knowledge=keys, first=first, mastery=mastery, transfer={k: topics[k]["transfer"] for k in keys},
                          scenarioIds=scenarios, evidence=evidence, checkpoint=checkpoint,
                          prerequisites=dict(knowledge=sorted(needed), handoff=before, publish=before)))
        lessons.append(dict(lessonId=name, version="1", parts=[[uid, 1]], capacity=1))

    local = ["01A 01B 02", "01A 01B 02 04 05", "01A 01B", "02 03 04 05", "01A 01B 02 03 04 05 06 07"]
    for name, row, _ in table_rows(plan, r"^\| (L0[1-5]) \|.*$"):
        add(name, "U-" + name, "R0", re.findall(r"K\d+", row[3]),
            ["R0-X" + s for s in local[int(name[1:]) - 1].split()], row[4], legacy=True)
    for stage, (keys, required, scenarios) in STATIONS.items():
        row = rows[stage]["cells"]
        task = row[2].replace("X12/13", "X12/X13").replace("R0-X01A/B、R0-X02–07", STATIONS["R0"][2])
        if any(term not in task for term in (required + " " + scenarios).split()):
            raise MapError("missing required practice at " + stage)
        if stage == "R3" and ("内存" not in row[1] or not re.search("暂停释放.*审批绑定.*去重.*恢复.*X05.*推演控制权", task)):
            raise MapError("invalid R3 sequence")
        add("Lab-" + stage, "U-" + stage, stage, keys.split(), scenarios.split(), row[1:4])
        if stage == "R0":
            name, row, _ = table_rows(plan, r"^\| (L06) \|.*$")[0]
            add(name, "U-L06", stage, re.findall(r"K\d+", row[3]), scenarios.split(), row[4], legacy=True)
    if mastered != graph.keys() - {"K18"}:
        raise MapError("incomplete base mastery")
    if not electives:
        del graph["K18"], topics["K18"]
    else:
        codes = iter("provider graph store search summary scheduling multi evaluation endurance api velora".split())
        for line in plan.splitlines():
            if not re.match(r"^\| [^|]+ \| R\w+ 后 K", line):
                continue
            row = cells(line)
            stage = row[1].split()[0]
            keys = re.findall(r"K\d+", row[1].split("，")[0])
            for a, b in re.findall(r"K(\d+)–K(\d+)", row[1]):
                keys.extend(f"K{i}" for i in range(int(a)+1, int(b)))
            code = next(codes)
            if code == "velora":
                keys.append("K18")
            add("Opt-" + code, "O-" + code, stage, keys, re.findall(r"X\d+", row[4]), row,
                level="expert" if stage in ("R7", "R8") else "advanced", checkpoint="U-" + stage)
    return dict(courseId="mini-agent-runtime", version="v3", stages=list(STATIONS), knowledge=graph,
                topics=topics, retired=[], units=units, lessons=lessons)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate all canonical sources")
    next_parser = commands.add_parser("next", help="select the next unit or explain a K-ID blocker")
    next_parser.add_argument("topic", nargs="?", help="optional knowledge ID such as K4")
    args = parser.parse_args(argv)
    try:
        context = validate(args.root)
        selection = select_next(context, args.topic if args.command == "next" else None)
        if args.command == "check":
            output = {
                "status": "ok",
                "topicCount": len(context["topics"]),
                "acceptedStages": context["accepted"],
                "publishedUnits": list(context["published"]),
                "next": selection,
            }
        else:
            output = selection
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except (MapError, json.JSONDecodeError, OSError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
