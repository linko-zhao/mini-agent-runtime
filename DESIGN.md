# Agent Runtime 教材设计系统 · V2

> **正式设计规范**。适用于今后新增的 V2 正式课件、历史 V2 迁移、样板及后续 V2 课程索引/教学组件。本文件是视觉与交互设计的唯一依据；教学写作、六章节内容与工程验收分别由 [teaching-guide](docs/learning/teaching-guide.md)、[daily-lesson-standard](docs/learning/daily-lesson-standard.md) 管理。
>
> V1 历史课件、旧版首页及既有生命周期画布保持其原有资源和行为；不得为了统一外观批量修改历史文件。首页在正式迁移时采用本设计系统。新版课程资源为 `docs/learning/assets/v2/lesson.css`、`lesson.js`；[完整 HTML 模板](docs/learning/page-template.html) 和 Day15/29 V2 已使用此规范。

## 1. 设计原则

- **阅读优先**：接近白色的灰度界面、连续正文、稳定层级、适度留白。不要让视觉装饰、悬浮控件或大面积色块占据注意力。
- **中性为主，颜色有功能**：背景、文字、导航、普通边界、常规按钮、代码、表格均采用灰度。只在确有教学语义时使用低饱和度功能色；同一个颜色在全课程中保持一致含义。不要把理论绿作为全站品牌色。
- **降低阅读负担而非减少知识**：段落自然排列，不把每段包成卡片；每个分组有明确目的。复杂知识通过小标题、具体示例、图解和操作反馈渐进展开。
- **界面稳定、可操作、可离线**：原生 HTML/CSS/JS、无 CDN/外部字体、键盘可用、显式标签和状态反馈。操作不依赖 hover 或单一颜色；移动端不发生页面级横向滚动。
- **设计系统统一**：优先使用 CSS token 与复用组件；除 SVG 单独打开所需的 token fallback，不允许课件内重复声明主题、单独发明颜色或覆盖共享样式。

## 2. 色彩系统

以下为正式浅色主题 token，与 [lesson.css](docs/learning/assets/v2/lesson.css) 内的 `:root` 保持一致。避免新增无明确语义的强调色、渐变、投影和高饱和度色块。

```css
:root {
  /* Neutral surfaces */
  --bg-page: #FAFAFA;
  --bg-surface: #FFFFFF;
  --bg-subtle: #F4F4F4;
  --bg-hover: #EEEEEE;

  /* Typography */
  --text-heading: #383838;
  --text-primary: #525252;
  --text-secondary: #737373;
  --text-disabled: #A3A3A3;

  /* Boundaries */
  --border-default: #E5E5E5;
  --border-strong: #D4D4D4;

  /* Theory */
  --theory-bg: #EFF2EF;
  --theory-border: #DCE3DC;
  --theory-text: #536B58;

  /* Architecture */
  --architecture-bg: #EDF1F4;
  --architecture-border: #DCE3E9;
  --architecture-text: #536979;

  /* Practice */
  --practice-bg: #F3F0EB;
  --practice-border: #E5DFD5;
  --practice-text: #77674F;

  /* Warning */
  --warning-bg: #F4EEEC;
  --warning-border: #E7DAD6;
  --warning-text: #8B6159;

  /* Extended knowledge */
  --extension-bg: #F0EDF3;
  --extension-border: #E2DCE8;
  --extension-text: #71617F;
}
```

| 语义 | 背景 / 边界 / 文字 | 使用场景 |
| --- | --- | --- |
| 页面 | bg-page / border-default / text-primary | 连续阅读区、外围背景 |
| 局部表面 | bg-surface / border-default / text-primary | 实验结果、独立面板、次级按钮 |
| 次级表面 | bg-subtle / border-default / text-primary | 代码块、表头、实验区 |
| 交互反馈 | bg-hover / border-strong / text-heading | hover、目录当前项、普通选中状态 |
| Theory | theory-* | 概念总结、原理提示，不是正文常驻背景 |
| Architecture | architecture-* | 全局地图 今日模块/关联模块、状态流与控制关系、架构提示 |
| Practice | practice-* | Go 实践提示、操作目标、兼容性契约提示 |
| Warning | warning-* | 故障、拒绝、未验证、风险及边界 |
| Extension | extension-* | 可选补充、延伸阅读 |

普通链接为中性 `text-primary` 并保留下划线；hover 为 `text-heading`。普通主要按钮使用 `text-primary` 背景 + 白色文字，hover 用 `text-heading`，不使用功能色作为默认 CTA。功能色用于说明**内容类别**而不是重要程度。功能色的浅边界仅作区域分组；需显式辨认的高亮、焦点、警示边界使用该类别的 text 色，保证可辨性。普通控件边界使用 border-strong，必须有文字标签/轮廓，键盘焦点采用 architecture-text 实线。

正文以 text-primary 为准，标题 text-heading，注释 text-secondary；禁用色仅用于不操作项，不作为可读正文或关键说明。长正文不要用低对比度浅灰。维持正常字号文本至少 4.5:1 的目标；功能提示在自己的浅色背景上用对应 text 色（正文仍优先中性 text-primary）。浅边界不承担唯一状态表达。

## 3. 布局与响应式

| 元素 | 桌面 | 移动端 |
| --- | --- | --- |
| 页面外框 | 宽度上限 1190px，居中；左右留白 18–44px | 单列，左右 18px 起，自适应 |
| 侧边导航 | 170–210px，sticky top 24px；只展示课程返回、日序、章节索引和学习提示 | ≤850px 移至正文前；目录两列，内容自然换行 |
| 阅读栏 | 最大 760px，不在正文外围额外加卡片边框；图与操作区同宽 | 单列，布局子项 min-width:0 |
| 页眉 | 日序 eyebrow、标题、导语、建议时间、原版/新版入口；无大头像、无 hero 大色块 | 标题自然换行，元信息可折行 |
| 一级章节 | 固定六章节，ID 稳定；34px 上下间距，以细分隔线组织 | ≤530px 28px 上下间距 |
| 实验区 | 单独局部面板；需要并排比较时双列，其他内容纵向 | ≤530px 双列变单列；控件换行或满宽 |
| 页脚 | 上一课、首页、下一课，保持真实路径和版本标识 | 链接可换行，未发布或首末边界明确 |

示例的桌面和 390px 移动布局以 [Day15](docs/learning/agent-runtime-day-15-v2.html)、[Day29](docs/learning/agent-runtime-day-29-v2.html) 为基准。章节导航当前项使用中性灰背景、加粗及 `aria-current`，不是仅靠颜色。导航需要适应长标题和短视窗，侧栏超过视窗时允许内部垂直滚动。避免固定浮层遮挡正文。

正文图片/SVG 可缩放；地图等必须保留文字清晰度的图，移动端局部横向滚动，并有可键盘聚焦的容器和说明。代码/复杂表格横向滚动仅限自身，不影响页面宽度。

## 4. 排版、间距与形状

| 元素 | 规则 |
| --- | --- |
| 字体 | 系统无衬线 system-ui / PingFang SC / Microsoft YaHei；代码仅系统等宽 |
| H1 | 29–42px，行高 1.3，字重 700，标题色 |
| H2 | 25px（窄屏 22px），行高 1.4；章节编号 15px、次级灰 |
| H3 | 20px（窄屏 18px），行高 1.5 |
| H4 | 17px，标题色 |
| 正文 | 桌面 17px/1.85，窄屏 16px/1.8；段后 15px；阅读内容允许自然展开 |
| 导语 | 18px/1.7，次级灰 |
| 元数据 / 图注 | 14px/1.65（窄屏 13px 元数据），不承担核心知识 |
| 代码 | 13px/1.55，等宽；完整附件使用预格式化文本、内部滚动 |
| 间距 | 控件 8px 左右；面板 12–18px；段落约 15px；图 20px；章节 28–34px |
| 圆角 | 控件 7px，代码/结果面板 8px，实验/图解 10px；不要层层嵌套圆角 |
| 边框 | 常规 1px border-default；选中/焦点使用清楚实线；不以阴影制造层级 |

字号和行高由 token 控制。段落不加背景，不强制每段字数。一个重要设计结论可使用 `.takeaway`（默认 theory）；注意事项和延伸知识可使用 `.callout[data-tone="warning"]`、`.callout[data-tone="extension"]` 等。仅在教学需要时使用；不为每节强行设置提示框。

## 5. 控件与反馈

| 控件 | 视觉与行为 |
| --- | --- |
| 主要按钮 `.primary` | 中性深灰实底、白字；当前实验只有一个最主要操作；hover 加深；禁用灰度 |
| 次级按钮 | 白底、1px border-strong、text-primary、7px 圆角；重置等用此类 |
| select / input | 白底、可见 label、常规边界、可换行；触控/键盘可用；移动端选择器最大宽度不超过容器 |
| 点击区 | 常规按钮/选择器最小 40px，窄屏主要控件最小 44px；链接及 summary 保留足够点击区域，不强求段内链接 44px |
| 折叠 `details/summary` | 原生语义和指示符、中性标题、上分隔线；完整附件/测试/参考/验证日志默认关闭；讲义不能被折叠 |
| 复选框 / progress | 中性灰；可见标签；自评与工程完成区分，localStorage 写失败时提示 |
| 焦点 | `:focus-visible` 清楚的 2px architecture-text 轮廓和 3px offset；不可移除焦点 |
| 状态轨迹 `.phase-track` | 普通阶段白底，当前阶段使用 architecture 背景、实线和文字/圆点；失败/取消使用 warning，并明示结果，不能仅靠颜色 |
| 实验 `.lab` / `.state-display` | 中性分区，输入、状态、中间值、结果与解释分开；状态反馈使用 aria-live/role=status；故障时可标为 warning，必须给原因 |
| 代码复制/下载 | `.code-actions` 内按钮/链接及复制反馈；真实内容与附件逐字一致。Clipboard API 不可用则尝试已有 fallback，失败提示手工复制 |
| 表格 | 轻量表头、行分隔、左对齐；只在横向比较确有价值时使用 |
| 动画 | 只保留必要导航、交互反馈；尊重 prefers-reduced-motion，不自动播放、闪烁或制造视觉干扰 |

交互必须有明确目标、可复现操作、状态反馈与重置；普通按钮不能承担无关导航。避免悬浮工具栏、高饱和徽章、无意义按钮。完整信息在禁用状态与无 JS 情况下仍可读。

## 6. 图解与功能色组件约定

- 全局知识地图以 `assets/v2/knowledge-map.svg` 为唯一源；课件内嵌同一份 SVG 快照（ID 不变、仅添加 focus/related 类），不使用跨文件 SVG use，以兼容离线读取。
- 图示普通节点 = bg-surface + border-strong，分组 bg-subtle；边与注释 text-secondary，今日核心/关联模块使用 architecture-*。当前核心实线、关联虚线，图注与文字分别说明语义；图示不是实际调用链的声明。
- 图中关键机制使用同一颜色和节点语义；正常/异常用明确标签与不同边型。新图优先 CSS token，必要时使用固定 fallback，独立 SVG 不依赖外部 CSS。
- 提示区用 `.callout[data-tone="theory|architecture|practice|warning|extension"]` 与语义标题（原有 `.takeaway` 为 theory 的兼容入口）。不将整章全部染色；默认 `.callout` 为中性，用于其他必要单元。
- 代码、历史数据、模型输入使用中性等宽区域；通过标题解释所有权和真实/模拟差异，不以彩色代码块替代教学解释。

## 7. 生成者与设计验收

所有 V2 页面使用 `body.lesson-v2[data-version="2"]`、相对路径加载共享 CSS/JS 和模板；不要每篇复制整套 CSS。样板与共享资源更新后先回归 Day15/29。确认以下事项：

- [ ] 正文、导航、普通控件、页面背景以灰度为主，功能色仅有语义用途，token 与共享 CSS 一致。
- [ ] 页面结构与样板稳定、主讲义默认展开、附件/答案默认折叠；阅读层级和点击区明确。
- [ ] 实际浏览器桌面与 390px 移动端验证，页面无横向溢出/裁剪；局部图解/代码滚动可操作。
- [ ] 状态颜色不独占语义，键盘焦点、折叠、按钮、选择器、反馈、重置、进度保存正常。
- [ ] 图示快照与 canonical 版本一致；导航、附件下载、复制与离线资源可用，失败/未验证明确记录。
- [ ] V1 CSS、历史页面、已有生命周期画布和 Go 契约不变；不得把设计修改当作源码重构。

设计修改应先更新本文件和共用 token，再更新样板与模板，之后由迁移批次复用。
