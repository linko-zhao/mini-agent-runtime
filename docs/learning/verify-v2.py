#!/usr/bin/env python3
"""Check the course index, local links, and V2 pages without browser dependencies."""
import argparse
from functools import cache
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

COURSE = Path(__file__).resolve().parent
ROOT = COURSE.parents[1]
HOME = ROOT / "index.html"
INDEX = COURSE / "lesson-index.json"
EXERCISES = COURSE / "exercises"
HISTORY = "7b131553c8493d731ccdc00aa0b0a4f0bdb0a8a7"
PAGE_NAME = re.compile(r"agent-runtime-day-(\d{2})(-v2)?\.html")
SECTIONS = ["intro", "lecture", "lab", "engineering", "practice", "review"]
MAP = COURSE / "assets/v2/knowledge-map.svg"
ASSETS = {"script": ["src"], "link": ["href"], "img": ["src", "srcset"],
          "source": ["src", "srcset"], "audio": ["src"], "video": ["src", "poster"],
          "track": ["src"], "iframe": ["src"], "object": ["data"], "embed": ["src"],
          "use": ["href", "xlink:href"], "image": ["href", "xlink:href"]}
CSS_LINK = re.compile(r"""url\(\s*['"]?([^\s)'"]+)|@import\s+['"]([^'"]+)""", re.I)


class Document(HTMLParser):
    def __init__(self, path, source=None):
        super().__init__()
        self.path = path
        self.source = path.read_text(encoding="utf-8") if source is None else source
        self.tags = []
        self.ids = []
        self.code = {}
        self.code_id = None
        self.nav = []
        self.in_footer_nav = False
        self.feed(self.source)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        element_id = attrs.get("id")
        if element_id:
            self.ids.append(element_id)
            if tag == "code":
                self.code_id = element_id
                self.code[element_id] = ""
        if tag == "nav" and "nav-bottom" in attrs.get("class", "").split():
            self.in_footer_nav = True
        if tag == "a" and self.in_footer_nav:
            self.nav.append(attrs)

    def handle_endtag(self, tag):
        if tag == "code":
            self.code_id = None
        if tag == "nav":
            self.in_footer_nav = False

    def handle_data(self, data):
        if self.code_id:
            self.code[self.code_id] += data

    def select(self, tag, css_class=None):
        return [attrs for name, attrs in self.tags if name == tag
                and (css_class is None or css_class in attrs.get("class", "").split())]


@cache
def document(path):
    return Document(path)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def relative(path):
    return path.relative_to(ROOT).as_posix()


def local_url(source, value, *, asset=False):
    require(value and value.strip() == value, f"{relative(source)}: 缺少有效路径")
    url = urlsplit(value)
    if url.scheme or url.netloc:
        require(not asset and url.scheme == "https" and url.netloc,
                f"{relative(source)}: 不允许的外部资源或链接 {value}")
        return None
    name = unquote(url.path)
    require(not name.startswith("/") and "\\" not in name,
            f"{relative(source)}: 使用相对于课件的路径 {value}")
    target = (source.parent / name).resolve() if name else source
    require(target.is_relative_to(ROOT) and target.exists(),
            f"{relative(source)}: 无法解析 {value}")
    if target.is_dir():
        target = target / "index.html"
        require(target.is_file(), f"{relative(source)}: 目录缺少 index.html {value}")
    if url.fragment and target.suffix == ".html":
        require(unquote(url.fragment) in document(target).ids,
                f"{relative(source)}: 找不到锚点 {value}")
    return target


def verify_links(page, css_seen):
    for tag, attrs in page.tags:
        if tag == "a" and "href" in attrs:
            local_url(page.path, attrs["href"])
        for key in ASSETS.get(tag, ()):
            if key not in attrs:
                continue
            values = attrs[key]
            if key == "srcset":
                values = [part.strip().split()[0] for part in values.split(",") if part.strip()]
            else:
                values = [values]
            for value in values:
                target = local_url(page.path, value, asset=True)
                if target.suffix == ".css":
                    verify_css(target, target.read_text(encoding="utf-8"), css_seen)
        if attrs.get("style"):
            verify_css(page.path, attrs["style"], css_seen)
    for style in re.findall(r"<style\b[^>]*>(.*?)</style>", page.source, re.I | re.S):
        verify_css(page.path, style, css_seen)


def verify_css(source, css, seen):
    for url, imported in CSS_LINK.findall(css):
        target = local_url(source, url or imported, asset=True)
        if target.suffix == ".css" and target not in seen:
            seen.add(target)
            verify_css(target, target.read_text(encoding="utf-8"), seen)


def build_index(metadata):
    records = []
    pages = {}
    for path in sorted(COURSE.glob("agent-runtime-day-*.html")):
        if match := PAGE_NAME.fullmatch(path.name):
            pages[int(match[1]), bool(match[2])] = path
    days = sorted(day for day, migrated in pages if not migrated)
    require(days and days == list(range(1, days[-1] + 1)) and days[-1] <= 56,
            "正式课件须从 Day 01 连续发布，最多 56 日")
    require(all(day in days for day, _ in pages), "历史 V2 必须有对应的正式原版")
    for day in days:
        canonical = pages[day, False]
        history_v2 = pages.get((day, True))
        native_v2 = document(canonical).select("body")[0].get("data-version") == "2"
        require(not (native_v2 and history_v2), f"Day {day:02}: 当日正式 V2 不能有重复副本")
        require(day > 33 or not native_v2, f"Day {day:02}: 历史正式路径必须保留 V1")
        v2 = canonical if native_v2 else history_v2
        intent = metadata.get(day, {})
        focus = intent.get("mapFocus", [])
        verification = intent.get("verification")
        require(v2 or not (focus or verification), f"Day {day:02}: 找不到登记的 V2 文件")
        if verification:
            require(v2 and (COURSE / verification).is_file()
                    and (COURSE / verification).resolve().is_relative_to(COURSE / "reviews"),
                    f"Day {day:02}: 找不到 V2 验收记录 {verification}")
        preferred = v2 if native_v2 or (v2 and verification) else canonical
        migration = "native-v2" if native_v2 else "migrated" if verification else "candidate" if v2 else "v1"
        records.append({"day": day, "canonical": canonical.name, "v2": v2.name if v2 else None,
                        "preferred": preferred.name, "migration": migration,
                        "verification": verification, "mapFocus": focus})
    for index, record in enumerate(records):
        record["previous"] = records[index - 1]["preferred"] if index else None
        record["next"] = records[index + 1]["preferred"] if index + 1 < len(records) else None
    return records


def verify_homepage(records):
    page = document(HOME)
    verify_links(page, set())
    by_day = {}
    for link in page.select("a", "card"):
        value = link.get("href", "")
        if match := PAGE_NAME.fullmatch(Path(value).name):
            day = int(match[1])
            require(day not in by_day, f"首页重复展示 Day {day:02} 主入口")
            by_day[day] = value
    require(list(by_day) == [record["day"] for record in records],
            "首页须按正式日序各列一个主入口")
    originals = {link["href"] for link in page.select("a", "legacy-edition")}
    for record in records:
        day = record["day"]
        require(by_day[day] == f"docs/learning/{record['preferred']}",
                f"首页 Day {day:02} 未链接首选版本")
        if record["migration"] == "migrated":
            require(f"docs/learning/{record['canonical']}" in originals,
                    f"首页 Day {day:02} 缺少原版入口")


def verify_map(page, focus):
    matches = re.findall(r'<svg\b[^>]*aria-labelledby="map-title map-desc"[^>]*>.*?</svg>',
                         page.source, re.S)
    require(len(matches) == 1, f"{page.path.name}: 缺少唯一的共享地图")
    actual = ElementTree.fromstring(matches[0])
    highlighted = []
    for node in actual.iter():
        classes = node.get("class", "").split()
        if "node" in classes:
            if "focus" in classes:
                highlighted.append(node.get("id"))
            if "focus" in classes or "related" in classes:
                require(set(classes) in ({"node", "focus"}, {"node", "related"}),
                        f"{page.path.name}: 地图节点高亮类别冲突")
                node.set("class", "node")
    require(focus and sorted(highlighted) == sorted(focus),
            f"{page.path.name}: 地图焦点 {highlighted} 与课程索引 {focus} 不符")
    require(ElementTree.tostring(actual) == ElementTree.tostring(ElementTree.parse(MAP).getroot()),
            f"{page.path.name}: 地图须与共享 SVG 一致，仅允许节点高亮")


def verify_attachments(page, lesson):
    expected = {EXERCISES / item[key] for group in ("targets", "tests", "support")
                for item in lesson.get(group, []) for key in ("skeleton", "reference", "file") if key in item}
    require(all("open" not in details for details in page.select("details", "attachment")),
            f"{page.path.name}: 练习附件须默认折叠")
    actual = set()
    copied_ids = set()
    for block in re.findall(r'<details class="attachment"[^>]*>(.*?)</details>', page.source, re.S):
        actions = re.findall(r'<div class="code-actions">(.*?)</div>', block, re.S)
        require(actions, f"{page.path.name}: 练习附件须提供复制和下载入口")
        for action in actions:
            controls = Document(page.path, action)
            buttons = [attrs["data-copy"] for attrs in controls.select("button") if "data-copy" in attrs]
            links = [attrs["href"] for attrs in controls.select("a") if "download" in attrs and "href" in attrs]
            require(len(buttons) == len(links) == 1, f"{page.path.name}: 复制/下载入口必须成对")
            code_id, href = buttons[0], links[0]
            target = local_url(page.path, href, asset=True)
            require(target in expected and target not in actual, f"{page.path.name}: 重复或未登记的附件 {href}")
            require(code_id in page.code and code_id not in copied_ids
                    and page.code[code_id].encode("utf-8") == target.read_bytes(),
                    f"{page.path.name}: 内嵌代码标识或内容与原始文件不一致 {href}")
            actual.add(target)
            copied_ids.add(code_id)
    require(actual == expected, f"{page.path.name}: 缺少固定附件 {sorted(expected - actual)}")
    buttons = [button["data-copy"] for button in page.select("button") if "data-copy" in button]
    require(sorted(buttons) == sorted(copied_ids), f"{page.path.name}: 复制入口须位于练习附件内")


def verify_v2(record, exercises):
    name = record["v2"]
    page = document(COURSE / name)
    body = page.select("body")[0]
    day = record["day"]
    require(body.get("data-version") == "2" and body.get("data-lesson") == f"day-{day:02}",
            f"{name}: 页面版本/日序不符")
    require([attrs.get("id") for attrs in page.select("section", "lesson-section")] == SECTIONS,
            f"{name}: 六章节缺失或顺序不符")
    require(len(set(page.ids)) == len(page.ids), f"{name}: 重复 ID")
    require(any(link.get("href") == "assets/v2/lesson.css" for link in page.select("link"))
            and any(script.get("src") == "assets/v2/lesson.js" for script in page.select("script")),
            f"{name}: 缺少 V2 共享资源")
    verify_links(page, set())
    verify_map(page, record["mapFocus"])
    verify_attachments(page, exercises.get(str(day), {}))
    expected = {"home": "../../index.html"}
    for direction in ("previous", "next"):
        if record[direction]:
            expected[direction] = record[direction]
    if name != record["canonical"]:
        expected["original"] = record["canonical"]
    require(len(page.nav) == len(expected) and
            {link.get("data-nav"): link.get("href") for link in page.nav} == expected,
            f"{name}: 底部导航应与索引一致 {expected}")


def verify_history(base):
    """Protect all checked-in V1 pages, V1 assets, fixed attachments and existing canvas."""
    legacy = ["docs/learning/agent-runtime-day-??.html",
              "docs/learning/agent-runtime-day-15-snapshot-reference.html",
              "docs/learning/assets/learning.css", "docs/architecture", "docs/learning/exercises"]
    tracked = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", base], cwd=ROOT, text=True)
    canonical_v1 = []
    if base != HISTORY:
        for path in tracked.splitlines():
            if path.startswith("docs/learning/agent-runtime-day-") and PAGE_NAME.fullmatch(Path(path).name):
                if not path.endswith("-v2.html"):
                    content = subprocess.check_output(["git", "show", f"{base}:{path}"], cwd=ROOT, text=True)
                    if 'data-version="2"' not in content:
                        canonical_v1.append(path)
        legacy = canonical_v1
    changed = subprocess.check_output(
        ["git", "diff", "--name-status", "--diff-filter=DMRT", base, "--", *legacy],
        cwd=ROOT, text=True) if legacy else ""
    # Tools and metadata may evolve; exercise files recorded in the baseline keep their bytes.
    changed = [line for line in changed.splitlines() if not line.endswith(
        ("/exercises/README.md", "/exercises/manifest.json", "/exercises/prepare.py", "/exercises/verify.py"))]
    require(not changed, "历史发布资产发生变化：\n" + "\n".join(changed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update-index", action="store_true", help="更新索引的派生字段")
    parser.add_argument("--base", help="额外保护指定 Git 基线中的 V1 正式课件")
    args = parser.parse_args()
    saved = json.loads(INDEX.read_text(encoding="utf-8"))
    metadata = {item["day"]: item for item in saved}
    require(len(metadata) == len(saved), "版本索引存在重复日序")
    records = build_index(metadata)
    if args.update_index:
        INDEX.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已刷新 {len(records)} 个正式日的版本索引。")
        return
    require(records == saved, "版本索引与正式页面不一致；运行 --update-index 后复核首页和导航")
    verify_history(HISTORY)
    if args.base and args.base != HISTORY:
        verify_history(args.base)
    verify_homepage(records)
    exercises = json.loads((EXERCISES / "manifest.json").read_text(encoding="utf-8"))
    v2 = [record for record in records if record["v2"]]
    for record in v2:
        verify_v2(record, exercises)
    print(f"通过：{len(records)} 个正式日，{len(v2)} 个 V2 页面，首页、导航、附件及历史文件核验。")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, ElementTree.ParseError) as error:
        sys.exit(str(error))
