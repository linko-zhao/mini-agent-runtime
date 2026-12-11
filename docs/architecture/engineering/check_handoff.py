#!/usr/bin/env python3
"""Validate one machine-readable daily engineering handoff."""

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys


SHA = re.compile(r"[0-9a-f]{40}")
IMPLEMENTATION_CATEGORIES = ("regular", "race", "vet", "build", "architecture", "scenario")


class HandoffError(Exception):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise HandoffError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def require_keys(value, keys, context):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise HandoffError(f"{context}: expected exactly {sorted(keys)}")
    return value


def require_text(value, context):
    if not isinstance(value, str) or not value.strip():
        raise HandoffError(f"{context}: expected non-empty text")
    return value


def require_list(value, context, allow_empty=True):
    if not isinstance(value, list) or (not allow_empty and not value):
        raise HandoffError(f"{context}: expected {'a' if allow_empty else 'a non-empty'} list")
    for index, item in enumerate(value):
        require_text(item, f"{context}[{index}]")
    return value


def require_path(value, context):
    require_text(value, context)
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or ".." in path.parts:
        raise HandoffError(f"{context}: unsafe repository-relative path {value!r}")
    return path


def validate(record):
    require_keys(record, (
        "schemaVersion", "id", "kind", "problem", "baseSha", "prerequisites",
        "spec", "adrs", "authorization", "scope", "nonGoals", "invariants",
        "testMatrix", "results", "unverified", "handoff",
    ), "handoff")
    if record["schemaVersion"] != 1:
        raise HandoffError("handoff: unsupported schemaVersion")
    identifier = require_text(record["id"], "id")
    kind = record["kind"]
    if kind not in ("design", "theory", "implementation"):
        raise HandoffError("kind: expected design, theory, or implementation")
    require_text(record["problem"], "problem")
    if not isinstance(record["baseSha"], str) or not SHA.fullmatch(record["baseSha"]):
        raise HandoffError("baseSha: expected a full lowercase Git SHA")
    require_list(record["prerequisites"], "prerequisites")
    require_list(record["adrs"], "adrs")
    require_list(record["nonGoals"], "nonGoals", allow_empty=False)
    require_list(record["invariants"], "invariants", allow_empty=False)
    require_list(record["unverified"], "unverified")

    spec = require_keys(record["spec"], ("path", "approved"), "spec")
    require_text(spec["path"], "spec.path")
    if not isinstance(spec["approved"], bool):
        raise HandoffError("spec.approved: expected a boolean")
    authorization = require_keys(
        record["authorization"], ("issue", "implementation", "writePaths"), "authorization"
    )
    require_text(authorization["issue"], "authorization.issue")
    if not isinstance(authorization["implementation"], bool):
        raise HandoffError("authorization.implementation: expected a boolean")
    write_paths = require_list(authorization["writePaths"], "authorization.writePaths")
    authorized_roots = [
        require_path(path, f"authorization.writePaths[{index}]")
        for index, path in enumerate(write_paths)
    ]
    scope = require_keys(record["scope"], ("summary", "paths"), "scope")
    require_text(scope["summary"], "scope.summary")
    scope_paths = require_list(scope["paths"], "scope.paths", allow_empty=kind == "theory")
    safe_scope_paths = [
        require_path(path, f"scope.paths[{index}]")
        for index, path in enumerate(scope_paths)
    ]

    matrix = record["testMatrix"]
    if not isinstance(matrix, list) or not matrix:
        raise HandoffError("testMatrix: expected a non-empty list")
    tests = {}
    for index, item in enumerate(matrix):
        require_keys(item, ("id", "category", "command", "purpose"), f"testMatrix[{index}]")
        test_id = require_text(item["id"], f"testMatrix[{index}].id")
        if test_id in tests:
            raise HandoffError(f"testMatrix: duplicate ID {test_id}")
        require_text(item["category"], f"testMatrix[{index}].category")
        require_text(item["command"], f"testMatrix[{index}].command")
        require_text(item["purpose"], f"testMatrix[{index}].purpose")
        tests[test_id] = item

    results = record["results"]
    if not isinstance(results, list):
        raise HandoffError("results: expected a list")
    observed = {}
    for index, item in enumerate(results):
        require_keys(item, ("id", "exitCode", "sha", "evidence"), f"results[{index}]")
        result_id = require_text(item["id"], f"results[{index}].id")
        if result_id in observed or result_id not in tests:
            raise HandoffError(f"results[{index}].id: duplicate or unknown ID {result_id}")
        if not isinstance(item["exitCode"], int) or isinstance(item["exitCode"], bool):
            raise HandoffError(f"results[{index}].exitCode: expected an integer")
        require_text(item["sha"], f"results[{index}].sha")
        require_text(item["evidence"], f"results[{index}].evidence")
        observed[result_id] = item

    handoff = require_keys(record["handoff"], ("commitSha", "artifacts"), "handoff")
    commit_sha = handoff["commitSha"]
    commit_valid = isinstance(commit_sha, str) and SHA.fullmatch(commit_sha)
    artifacts = require_list(handoff["artifacts"], "handoff.artifacts")

    blockers = []
    if not spec["approved"]:
        blockers.append("spec is not approved")
    if safe_scope_paths and not authorized_roots:
        blockers.append("no authorized write paths")
    if kind == "implementation" and not authorization["implementation"]:
        blockers.append("implementation is not authorized")
    for path in safe_scope_paths:
        if not any(
            path == root or path.parts[:len(root.parts)] == root.parts
            for root in authorized_roots
        ):
            blockers.append(f"unauthorized scope path: {path}")
    categories = {item["category"] for item in tests.values()}
    if kind == "implementation":
        for category in IMPLEMENTATION_CATEGORIES:
            if category not in categories:
                blockers.append(f"missing required test category: {category}")
    for test_id in tests:
        result = observed.get(test_id)
        if result is None or result["exitCode"] != 0:
            blockers.append(f"missing successful result: {test_id}")
        elif commit_valid and result["sha"] != commit_sha:
            blockers.append(f"result SHA does not match handoff commit: {test_id}")
    if not commit_valid:
        blockers.append("handoff commit SHA is missing or invalid")
    if not artifacts:
        blockers.append("no handoff artifacts")
    return {"id": identifier, "status": "blocked" if blockers else "ready", "blockers": blockers}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="validate one JSON handoff")
    check.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    try:
        record = json.loads(
            args.path.read_text(encoding="utf-8"), object_pairs_hook=unique_object
        )
        output = validate(record)
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 1 if output["status"] == "blocked" else 0
    except (HandoffError, json.JSONDecodeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
