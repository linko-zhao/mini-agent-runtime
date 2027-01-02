# Learning Toolkit 1.1.0 独立安装

日常使用 GitHub Release 的正式包和仓内固定消费锁。先从仓根在干净目录安装（Node 22.13+、npm、GitHub CLI、Python 3.12，Mermaid 另需本地 Chromium 和字体）。

~~~bash
set -eu
export PROJECT="$(mktemp -d)"
cp -r tools/learning-toolkit/{package.json,package-lock.json,toolkit.lock.json,authoring} "$PROJECT/"
(
  cd "$PROJECT"
  tag=$(node -p "require('./toolkit.lock.json').release.tag")
  gh release download "$tag" -R linko-zhao/learning-toolkit -p '*.tgz'
  node -p "require('./toolkit.lock.json').release.assets.find(x=>x.name.endsWith('.tgz')).sha256+'  learning-toolkit-'+require('./toolkit.lock.json').cliVersion+'.tgz'" | sha256sum -c -
  npm ci --ignore-scripts --no-audit --no-fund
)
~~~

将 PROJECT 传给[日常生产命令](../../docs/production/README.md#日常生产v3)。不要在仓根安装或调用全局 CLI。下文 V01/V02 完整矩阵仅供升级及复核。历史运行由原提交回读。

## 许可与规范复核

先确认权利人对工具使用、指定仓保存规范和受托环境的授权。核对正式提交的 LICENSE、NOTICE、vendor/lds/LICENSE 及[作者规范原件](authoring/learning-toolkit-authoring-1.1.md)末尾授权，摘要见 [toolkit.lock.json](toolkit.lock.json)。公开可下载不授予使用权。仅限指定课程生产、维护和重建，规范可供获授权协作者及受托 AI 使用，禁无关训练或独立公开再分发。规范授权不授予工具或 LDS 权利。LDS 专项仅涵盖随包八件与锁。课件输出例外允许获授权使用者随课件交付组件，禁止单独提取复用或分发。两种首页保留第三方 MIT 版权与许可注释，另按实装版本核依赖和浏览器许可，核正文、附件、图片、脚本、字体、图标及可见署名。缺权即停。

写作与审查以锁中正式规范为准，旧版保留在原提交。

- 正式件明确 Toolkit 1.1.0、设计 1.0、LDS 0.3.1 和授权，增加本地 CLI 示例与包内比对。工具转换和连接控件，LDS 负责通用表现，课程方仍负责教学、事实、实验、审查和发布。
- Mermaid 禁初始化和前置配置。共享资源显式指定共同根，路径起点仍为正文目录。折叠 section 用数组，按去格式标题精确匹配，保留编号、大小写和标点，有重名写完整祖先路径，复查旧绑定。
- 增强须显式指定，检查与构建不执行工作台脚本。阅读时脚本有整页权限，Shadow DOM 仅隔离样式，逐项审阅可信脚本。目录搬移须含隐藏文件。
- 同版异摘要先隔离，保留两份与差异，独立复核许可和兼容性，重验规范样例及两仓受影响固定样本，获准后另换锁。歧义带最小样例和诊断交维护者，不补丁原件。

## V01 取件与核验

用 Bash，从本目录开始。仅授权准备期可联网。按锁中 release.url 的 [正式发行](https://github.com/linko-zhao/learning-toolkit/releases/tag/v1.1.0) 取五件。用 GitHub Release、标签和两份 commit API 记录逐项比对锁中 ID、tag、commit、buildCommit 及相同的 gitTree。用正式提交 package-lock.json 核 developmentLockSha256，用 docs/authoring.md 与独立副本做 cmp。保留记录供断网复查。源码压缩包和试包均不可替代正式包。

~~~bash
set -euo pipefail
umask 077
export PROJECT="$PWD" WORK="$(mktemp -d /tmp/learning-toolkit.XXXXXXXX)"
cd "$WORK"
mkdir assets
for file in SHA256SUMS learning-toolkit-1.1.0.tgz learning-toolkit-authoring-1.1.md package-files.json release-notes.md; do
  curl -fLsS "https://github.com/linko-zhao/learning-toolkit/releases/download/v1.1.0/$file" -o "assets/$file"
done
~~~

缓存恢复时跳过下载，复制核准的五件到空 assets 目录。两种路径都在安装前执行下列检查。

~~~bash
mkdir package
cp -r "$PROJECT"/{package.json,package-lock.json,toolkit.lock.json,authoring} package/
cp assets/learning-toolkit-1.1.0.tgz package/
cat > "$WORK/verify.py" <<'PY'
import hashlib, json, os, sys, tarfile
from pathlib import Path

def require(ok, name):
    if not ok:
        sys.exit(f"核验失败: {name}")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    p = Path(path)
    require(p.exists(), f"缺少文件 {p}")
    require(p.is_file() and not p.is_symlink(), f"不是普通文件或为链接 {p}")
    return p.read_bytes()

lock = json.loads(read('toolkit.lock.json'))
r = lock['release']
root = Path(sys.argv[1])
sums = read(root/'SHA256SUMS')
require(any(a['name'] == 'SHA256SUMS' for a in r['assets']), 'SHA256SUMS')
lines = []
for item in r['assets']:
    name = item['name']
    data = read(root/name)
    print(name, len(data), digest(data))
    require((len(data), digest(data)) == (item['size'], item['sha256']), name)
    if name != 'SHA256SUMS':
        lines.append(item['sha256'] + '  ' + name)
require(len(lines) == 4 and sorted(lines) == sorted(sums.decode().splitlines()), '清单')
for path, sha in lock['files'].items():
    require(digest(read(path)) == sha, path)
m = json.loads(read(root/'package-files.json'))
require(m['gitCommit'] == r['buildCommit'] and m['developmentLockSha256'] == r['developmentLockSha256'], '来源')
tgz = read(m['filename'])
require(tgz == read(root/m['filename']) and digest(tgz) == m['sha256'],
        f"{m['filename']} 错包或损坏，实际 SHA-256 {digest(tgz)}，期望 {m['sha256']}")
files = {f['path']: f for f in m['files']}
content = {}
with tarfile.open(m['filename']) as archive:
    for entry in archive:
        path = entry.name.removeprefix('package/')
        require(entry.isfile() and entry.name == 'package/'+path and path in files and path not in content, entry.name)
        data = archive.extractfile(entry).read()
        require(files[path] == dict(path=path, size=len(data), mode=entry.mode, sha256=digest(data)), path)
        content[path] = data
require(len(content) == len(files) == 31 and sum(map(len, content.values())) == m['unpackedSize'], '包内清单')
spec = Path(lock['authoring']['path'])
require(read(spec) == read(root/spec.name) == content['docs/authoring.md'], spec)
vendor = content['vendor/lds/vendor-lock.json']
require(digest(vendor) == lock['lds']['vendorLockSha256'] and json.loads(vendor) == m['lds'], 'LDS')
pkg = json.loads(content['package.json'])
require(pkg['dependencies'] == m['dependencies'] and pkg['bin']['learning-toolkit'] == 'dist/cli.js', '依赖与入口')
if sys.argv[2:] == ['installed']:
    base = Path('node_modules/learning-toolkit')
    for path, data in content.items():
        require(read(base/path) == data, path)
    cli = Path('node_modules/.bin/learning-toolkit')
    require(cli.resolve() == (base/'dist/cli.js').resolve() and os.access(cli, os.X_OK), cli)
print('核验通过')
PY
cd package
python3 "$WORK/verify.py" "$WORK/assets"
sha256sum package*.json toolkit.lock.json > "$WORK/locks.sha256"
~~~

## V02 安装、搬移与断网恢复

使用 Debian 13 x86_64、Node 22.13.0（官方 linux-x64.tar.xz 摘要见锁）、npm 10.9.2、Python 3.12.14，准备 unzip、fontconfig、fonts-noto-cjk、iproute2、util-linux。使用普通用户、干净 HOME 和独占缓存，禁止关闭浏览器沙箱。仅在授权联网阶段从锁中 browser.url 获取 Chrome Headless Shell 158.0.8127.88 到仓外 chrome.zip 并先核验再解压。离线复用已核验归档。浏览器路径变动后重新设置和复核。

~~~bash
test "$(node -v)" = v22.13.0
test "$(npm -v)" = 10.9.2
python3 -V
export npm_config_cache="$WORK/npm-cache"
unset LEARNING_TOOLKIT_NO_SANDBOX
cat > "$WORK/install.sh" <<'SH'
set -euo pipefail
sha256sum -c "$WORK/locks.sha256"
python3 "$WORK/verify.py" "$WORK/assets"
npm ci --ignore-scripts --no-audit --no-fund "$@"
sha256sum -c "$WORK/locks.sha256"
python3 "$WORK/verify.py" "$WORK/assets" installed
npm ls --all
CLI=./node_modules/.bin/learning-toolkit
test "$("$CLI" --version)" = "$(node -p "require('./toolkit.lock.json').cliVersion")"
SH
bash "$WORK/install.sh"
cd "$WORK"
mv package moved
cd moved
bash "$WORK/install.sh"
npm cache verify
cd "$WORK"
echo '63401333cc587645bfaeea7f0c90958b327d249251e23954a47f30112ca23d5b  chrome.zip' | sha256sum -c -
unzip -q chrome.zip
export PUPPETEER_EXECUTABLE_PATH="$WORK/chrome-headless-shell-linux64/chrome-headless-shell"
echo "ff725c1ed878243206416340acd981e9f60bb8265557f927967c782cfa480db4  $PUPPETEER_EXECUTABLE_PATH" | sha256sum -c -
test -x "$PUPPETEER_EXECUTABLE_PATH"
"$PUPPETEER_EXECUTABLE_PATH" --version
ldd "$PUPPETEER_EXECUTABLE_PATH" > libraries.log
if grep 'not found' libraries.log; then exit 1; fi
dpkg-query -W fonts-noto-cjk
font=$(fc-match -f '%{file}' 'Noto Sans CJK SC:lang=zh')
echo "b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a  $font" | sha256sum -c -
stat -c '%a %n' "$font" "$PUPPETEER_EXECUTABLE_PATH" "$npm_config_cache"
~~~

核依赖树中 Mermaid CLI 12.2.0 和 Puppeteer 25.19.0。保存五件、三锁、规范、安装脚本、校验记录、完整 npm 缓存和匹配的运行环境。恢复时重设 WORK、npm_config_cache 和浏览器绝对路径，不复用 node_modules。以下例在新网络命名空间运行，保留网络接口和路由记录。环境不能创建命名空间时使用已断网的受控主机，单加 npm 离线标志不足以证明断网。

~~~bash
mkdir restored
cp -r moved/{package.json,package-lock.json,toolkit.lock.json,authoring,learning-toolkit-1.1.0.tgz} restored/
cd restored
unshare --user --map-current-user --net bash -eu <<'SH'
ip addr
ip route
bash "$WORK/install.sh" --offline
CLI=./node_modules/.bin/learning-toolkit
printf '# 重试\n\n## 结论\n\n先查原单。\n' > note.md
printf '# 流程\n\n## 重试\n\n```mermaid\nflowchart LR\n A[查询] --> B[确认]\n```\n\n先查原单再确认。\n' > diagram.md
missing="$PWD/absent-chrome"
test ! -e "$missing"
for cmd in check build; do
  PUPPETEER_EXECUTABLE_PATH="$missing" "$CLI" "$cmd" note.md
  status=0
  PUPPETEER_EXECUTABLE_PATH="$missing" "$CLI" "$cmd" diagram.md 2>"$cmd.stderr" || status=$?
  printf '%s\n' "$status" > "$cmd.exit"
  test "$status" = 2
  grep -F 'CONVERSION_ERROR Mermaid 无法启动浏览器' "$cmd.stderr"
  "$CLI" "$cmd" diagram.md
done
python3 - <<'PY'
import base64, re, xml.etree.ElementTree as ET
from pathlib import Path

html = Path('diagram.html').read_text(encoding='utf-8')
image, = re.findall(r'<img src="data:image/svg\+xml;base64,([^"]+)"', html)
svg = ET.fromstring(base64.b64decode(image, validate=True))
ns = '{http://www.w3.org/2000/svg}'
labels = {''.join(g.itertext()).strip() for g in svg.iter(ns+'g')
          if 'node' in g.get('class', '').split()}
if svg.tag != ns+'svg' or labels != {'查询', '确认'}:
    raise SystemExit(f'Mermaid 节点异常 {labels}')
PY
"$PUPPETEER_EXECUTABLE_PATH" --window-size=1024,720 --screenshot="$PWD/sample.png" --virtual-time-budget=1500 "file://$PWD/diagram.html"
SH
~~~

检查截图的中文节点、连线与结论。无效显式路径下普通笔记须成功，图稿须明确报浏览器环境错误。每次保留命令、退出码、原始诊断、版本树、摘要、权限、网络记录及图。

另取相互独立的仓外副本，逐例移走 tgz、用发行说明替换 tgz、翻转包内一个字节、追加内容至 SHA256SUMS、以试产规范替换原件。执行安装脚本均须在 npm 前报对应缺件或校验失败。用新空 npm_config_cache 断网执行安装脚本并加 --offline，须报缓存缺失。若缺依赖、缓存损坏、沙箱不可用或禁安装脚本后无法工作，保留失败现场，授权补齐后新建副本重验，不自动联网或降级。
