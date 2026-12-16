"""MAR provenance and simulated scenario rendering."""

import html
import json
import re
from urllib.parse import unquote, urlsplit

from .resources import data_url, load_json


_ORIGIN = "https://github.com/linko-zhao/mini-agent-runtime/blob/"
_SHA = re.compile(r"[0-9a-f]{40}")
_SOURCE_LINE = re.compile(r"- sourceSha: (?:`([0-9a-f]{40})`|([0-9a-f]{40}))")
_LINE_ANCHOR = re.compile(r"L([1-9][0-9]*)(?:-L([1-9][0-9]*))?")
_STATUSES = {"initial", "running", "paused", "wait", "success", "error", "empty", "changed", "unknown"}


def source_sha(metadata):
    declarations = [line for line in metadata if line.startswith("- sourceSha:")]
    if not declarations:
        return None
    match = _SOURCE_LINE.fullmatch(declarations[0].rstrip())
    if len(declarations) != 1 or match is None:
        raise ValueError("expected exactly one standalone sourceSha with a complete lowercase SHA")
    return match.group(1) or match.group(2)


def _source_url(href):
    if not href.startswith(_ORIGIN):
        raise ValueError("source must be a fixed MAR GitHub blob URL")
    parts = urlsplit(href)
    rest = parts.path.removeprefix("/linko-zhao/mini-agent-runtime/blob/")
    sha, separator, path = rest.partition("/")
    if not separator or not _SHA.fullmatch(sha) or not path or parts.query:
        raise ValueError("source URL requires a complete lowercase commit SHA and path")
    path = unquote(path)
    if any(part in {"", ".", ".."} for part in path.split("/")):
        raise ValueError("invalid source path")
    return sha, path, _LINE_ANCHOR.fullmatch(parts.fragment)


def validate_source_link(checker, repo_root, href):
    parts = urlsplit(href)
    if parts.hostname != "github.com" or not parts.path.startswith("/linko-zhao/mini-agent-runtime/blob/"):
        return
    sha, path, match = _source_url(href)
    if path.endswith((".go", ".py")) and not match:
        raise ValueError("Go and Python source links require a line anchor")
    if match:
        checker.fixed_source_lines(repo_root, sha, path, match.group(1), match.group(2) or match.group(1))
    else:
        checker.require_fixed_source(repo_root, sha, path)


def render_code(kind, label, content, cue, language=None):
    language_class = f' class="language-{html.escape(language)}"' if language else ""
    return (f'<p class="lds-scroll-cue" id="{cue}">长行可横向滚动，聚焦后可用左右方向键。</p>'
            f'<pre class="lds-code lds-local-scroll" data-code-kind="{kind}" tabindex="0" role="region" '
            f'aria-label="{label}" aria-describedby="{cue}"><code{language_class}>{html.escape(content)}</code></pre>')


def render_source(checker, repo_root, source_sha, href, title, label_html, attachment, cue):
    url = href if attachment is None else title
    if not url:
        raise ValueError("source excerpt requires a fixed source URL as its link title")
    sha, path, match = _source_url(url)
    if sha != source_sha:
        raise ValueError("source URL does not match sourceSha")
    if not match:
        raise ValueError("source evidence requires a line anchor")
    start, end = match.group(1), match.group(2) or match.group(1)
    lines = checker.fixed_source_lines(repo_root, sha, path, start, end)
    content = attachment.read_bytes() if attachment is not None else None
    excerpt = "\n".join(lines) if content is None else content.decode("utf-8")
    if not checker.excerpt_matches(excerpt, lines):
        raise ValueError("source excerpt does not match fixed source")
    esc = html.escape
    if attachment is None:
        anchor = f'<a href="{esc(url)}">{label_html}</a>'
    else:
        anchor = (f'<a href="{data_url("text/plain;charset=utf-8", content)}"'
                  f' download="{esc(attachment.name)}">{label_html}</a> '
                  f'<a href="{esc(url)}">固定源码</a>')
    return (f'<details class="lds-source source-evidence" data-path="{esc(path, quote=True)}" '
            f'data-start="{start}" data-end="{end}"><summary>源码证据</summary>{anchor}'
            f'{render_code("source", "源码摘录", excerpt, cue)}</details>')


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def render_workbench(adapter, attachment, link_html, cue):
    if adapter != "mar.scenario":
        raise ValueError(f"unknown workbench adapter: {adapter}")
    if attachment.suffix != ".json":
        raise ValueError("scenario attachment must be a JSON file")
    scenario = load_json(attachment)
    if not isinstance(scenario, dict) or set(scenario) != {"scenarioId", "input", "evidence", "prediction", "steps"}:
        raise ValueError("scenario requires exactly scenarioId, input, evidence, prediction and steps")
    if not all(_text(scenario[key]) for key in ("scenarioId", "input", "evidence")):
        raise ValueError("scenarioId, input and evidence must be nonempty text")
    prediction = scenario["prediction"]
    if not isinstance(prediction, dict) or prediction.keys() != {"question", "choices", "answer", "feedback"}:
        raise ValueError("prediction requires exactly question, choices, answer and feedback")
    choices, feedback = prediction["choices"], prediction["feedback"]
    if (not _text(prediction["question"]) or not isinstance(choices, list) or len(choices) < 2
            or not all(_text(choice) for choice in choices) or len(set(choices)) != len(choices)
            or type(prediction["answer"]) is not int or not 0 <= prediction["answer"] < len(choices)
            or not isinstance(feedback, list) or len(feedback) != len(choices) or not all(map(_text, feedback))):
        raise ValueError("invalid prediction: each choice needs explanatory feedback")
    steps = scenario["steps"]
    if not isinstance(steps, list) or len(steps) < 2:
        raise ValueError("scenario needs at least two steps")
    for step in steps:
        if (not isinstance(step, dict) or set(step) != {"status", "explanation", "snapshot"}
                or not isinstance(step["status"], str) or step["status"] not in _STATUSES
                or not _text(step["explanation"]) or not _text(step["snapshot"])):
            raise ValueError("invalid scenario step")
    esc = html.escape
    data = esc(json.dumps({"answer": prediction["answer"], "feedback": feedback, "steps": steps},
                          ensure_ascii=True, separators=(",", ":")))
    options = "".join(f'<label class="lds-choice"><input type="radio" name="prediction" value="{i}" required>'
                      f'<span>{esc(choice)}</span></label>'
                      for i, choice in enumerate(choices))
    nodes = "".join(f'<b class="lds-workbench-node">{i}</b>' for i in range(len(steps)))
    rows = "".join(
        f'<tr><th scope="row">{i}</th><td><strong>{esc(step["status"])}</strong></td>'
        f'<td>{esc(step["explanation"])}</td><td>'
        f'<pre class="lds-code" data-code-kind="run-data" role="region" aria-label="模拟状态">'
        f'<code>{esc(step["snapshot"])}</code></pre></td></tr>'
        for i, step in enumerate(steps))
    name = esc(scenario["scenarioId"])
    return f'''<section class="lds-workbench-panel" aria-label="模拟回放：{name}" data-mar-scenario="{data}" tabindex="-1">
<div class="lds-workbench-observation"><strong>模拟回放：{name}</strong><span data-workbench-step></span></div>
<div class="lds-workbench-flow" data-workbench-canvas aria-hidden="true">{nodes}</div>
<div class="lds-workbench-line" role="status" aria-atomic="true" hidden>
<strong data-workbench-status></strong><div class="mar-stack"><p data-workbench-explanation></p></div></div>
<pre class="lds-code" data-code-kind="run-data" role="region" aria-label="当前模拟状态" hidden><code class="mar-stack"><span data-mar-snapshot></span></code></pre>
<div class="lds-workbench-field mar-input"><strong>场景输入</strong><select data-mar-jump aria-label="定位实验场景" hidden></select>
<pre class="lds-code" data-code-kind="run-data" role="region" aria-label="模拟输入"><code>{esc(scenario["input"])}</code></pre></div>
<form class="lds-workbench-section" data-workbench-predictions hidden>
<fieldset><legend>{esc(prediction["question"])}</legend>{options}</fieldset>
<button class="lds-button" type="submit">检查预测</button></form>
<div class="lds-workbench-actions" data-mar-interactive hidden>
<div class="lds-workbench-controls" role="group" aria-label="快照播放控制">
<button type="button" data-workbench-previous>上一步</button><button type="button" data-workbench-next>下一步</button>
<button type="button" data-workbench-play>播放</button><button type="button" data-workbench-reset>复位</button></div>
<p class="lds-workbench-feedback" data-workbench-feedback role="status"></p>
<p class="lds-workbench-feedback" data-mar-prediction-feedback role="status"></p></div>
<details class="lds-disclosure" data-mar-static><summary>查看全部模拟步骤（无脚本时可用）</summary>
<p class="lds-scroll-cue" id="{cue}">表格超出区域时可横向滚动。</p>
<div class="lds-table-scroll lds-local-scroll" tabindex="0" role="region" aria-label="{name} 步骤对照" aria-describedby="{cue}">
<table class="lds-workbench-matrix"><thead><tr><th>步骤</th><th>状态</th><th>解释</th><th>快照</th></tr></thead>
<tbody>{rows}</tbody></table></div></details>
<div class="lds-meta">模拟，不代表实测。{esc(scenario["evidence"])} {link_html}</div></section>'''
