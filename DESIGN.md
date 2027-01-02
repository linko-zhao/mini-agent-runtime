# Agent Runtime 教材界面设计规范

> **保留的视觉与交互基线**。本文件只规范视觉原则、色彩、排版、控件和可访问性；不指定旧教材章节、日序、模板或资源。新课程内容组织与样板以 [Learning System V2 Plan](docs/refactoring/03-Learning-System-V2-Plan.md) 为准，正式页面、共享资源与后续设计变更须在用户授权后新建并验收。

本基线继续适用于现有页面。共享 Tokens、组件、交互与无障碍规范由 LDS 维护；采用版本、兼容检查与 MAR 专属要求见 [Roadmap](docs/refactoring/04-Refactoring-Roadmap.md#mar-与共享工具链)。

Markdown 构建预览采用 [LDS 固定版本与渲染契约](docs/markdown-render-contract.md)，共享 Tokens、壳、目录、Figure 与控件遵循固定发行版。本文件的历史配色和尺寸不覆盖 LDS；MAR 仍规定图中 Runtime 关系及实测／模拟的区分。既有页面不重新构建。下文旧页面的布局、样式类及资源约定只适用于相应页面。新课按[领域索引](docs/production/domain.md)执行图解、阅读和实测要求，页面审查与整改按[单课生产契约](docs/production/README.md)执行。

首课适用的 LDS 版本、冻结预览与实测证据见 [L01 冻结基线](docs/acceptance/L01/README.md)。

## 1. 设计原则

- **阅读优先**：接近白色的灰度界面、连续正文、稳定层级、适度留白。不要让视觉装饰、悬浮控件或大面积色块占据注意力。
- **中性为主，颜色有功能**：背景、文字、导航、普通边界、常规按钮、代码、表格均采用灰度。只在确有教学语义时使用低饱和度功能色；同一个颜色在全课程中保持一致含义。不要把理论绿作为全站品牌色。
- **降低阅读负担而非减少知识**：段落自然排列，不把每段包成卡片；每个分组有明确目的。复杂知识通过小标题、具体示例、图解和操作反馈渐进展开。
- **界面稳定、可操作、可离线**：原生 HTML/CSS/JS、无 CDN/外部字体、键盘可用、显式标签和状态反馈。操作不依赖 hover 或单一颜色；移动端不发生页面级横向滚动。
- **设计系统统一**：优先使用 CSS token 与复用组件；除 SVG 单独打开所需的 token fallback，不允许课件内重复声明主题、单独发明颜色或覆盖共享样式。

## 2. 色彩系统

以下为保留的浅色主题 token，未来作为新资源的视觉基线。避免新增无明确语义的强调色、渐变、投影和高饱和度色块。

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
| Architecture | architecture-* | 全局地图 当前模块/关联模块、状态流与控制关系、架构提示 |
| Practice | practice-* | Go 实践提示、操作目标、兼容性契约提示 |
| Warning | warning-* | 故障、拒绝、未验证、风险及边界 |
| Extension | extension-* | 可选补充、延伸阅读 |

普通链接为中性 `text-primary` 并保留下划线；hover 为 `text-heading`。普通主要按钮使用 `text-primary` 背景 + 白色文字，hover 用 `text-heading`，不使用功能色作为默认 CTA。功能色用于说明**内容类别**而不是重要程度。功能色的浅边界仅作区域分组；需显式辨认的高亮、焦点、警示边界使用该类别的 text 色，保证可辨性。普通控件边界使用 border-strong，必须有文字标签/轮廓，键盘焦点采用 architecture-text 实线。

正文以 text-primary 为准，标题 text-heading，注释 text-secondary；禁用色仅用于不操作项，不作为可读正文或关键说明。长正文不要用低对比度浅灰。维持正常字号文本至少 4.5:1 的目标；功能提示在自己的浅色背景上用对应 text 色（正文仍优先中性 text-primary）。浅边界不承担唯一状态表达。

## 3. 布局与响应式

| 元素 | 桌面 | 移动端 |
| --- | --- | --- |
| 页面外框 | 宽度上限 1190px，居中；左右留白 18–44px | 单列，左右 18px 起，自适应 |
| 侧边导航 | 170–210px，sticky top 24px；与正文固定留出 32–48px；只展示单元标识、内容锚点和必要导航 | ≤850px 优先展示页眉和导读，之后提供默认折叠的目录，内容自然换行 |
| 阅读栏 | 最大 760px，不在正文外围额外加卡片边框；图与操作区同宽 | 单列，布局子项 min-width:0 |
| 页眉 | 单元标识、标题、导语、建议时间、能力与版本状态；无大头像、无 hero 大色块 | 标题自然换行，元信息可折行 |
| 一级章节 | 按教学单元类型组织内容，锚点 ID 稳定；34px 上下间距，以细分隔线组织 | ≤530px 28px 上下间距 |
| 实验区 | 单独局部面板；需要并排比较时双列，其他内容纵向 | ≤530px 双列变单列；控件换行或满宽 |
| 页脚 | 上一课、首页、下一课，保持真实路径和版本标识 | 链接可换行，未发布或首末边界明确 |

样板的实测范围见 §7。章节导航当前项使用中性灰背景、加粗及 `aria-current`，不是仅靠颜色。滚动更新当前章节时同步 aria-current，保留深链接和键盘跳转；自动高亮不写入浏览器历史。导航需要适应长标题和短视窗，侧栏超过视窗时允许内部垂直滚动。避免固定浮层遮挡正文。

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
| 折叠 `details/summary` | 原生语义和指示符、中性标题、上分隔线；源码实现、教学伪代码、附件、参考答案和验证日志默认关闭；工程设计讲解和必要图解保持展开 |
| 复选框 / progress | 中性灰；可见标签；自评与工程完成区分，localStorage 写失败时提示 |
| 焦点 | `:focus-visible` 清楚的 2px architecture-text 轮廓和 3px offset；不可移除焦点 |
| 状态轨迹 `.phase-track` | 普通阶段白底，当前阶段使用 architecture 背景、实线和文字/圆点；失败/取消使用 warning，并明示结果，不能仅靠颜色 |
| 实验 `.lab` / `.state-display` | 中性分区，输入与控制、运行画布、运行证据清楚分组，窄屏自然单列；状态反馈使用 aria-live/role=status；故障时可标为 warning，必须给原因 |
| 代码复制/下载 | `.code-actions` 内按钮/链接及复制反馈；真实内容与附件逐字一致。Clipboard API 不可用则尝试已有 fallback，失败提示手工复制 |
| 表格 | 轻量表头、行分隔、左对齐；只在横向比较确有价值时使用 |
| 动画 | 只保留必要导航、交互反馈；尊重 prefers-reduced-motion，不自动播放、闪烁或制造视觉干扰 |

交互必须有明确目标、可复现操作、状态反馈与重置；普通按钮不能承担无关导航。避免悬浮工具栏、高饱和徽章、无意义按钮。完整信息在禁用状态与无 JS 情况下仍可读。

## 6. 图解与功能色组件约定

- 新全局知识地图应有单一规范源、保持节点 ID 稳定，使用独立或内嵌 SVG 兼容离线读取；旧地图资源不作为新课件依据。
- 图示普通节点 = bg-surface + border-strong，分组 bg-subtle；边与注释 text-secondary，当前核心/关联模块使用 architecture-*。当前核心实线、关联虚线，图注与文字分别说明语义；图示不是实际调用链的声明。
- 图中关键机制使用同一颜色和节点语义；正常/异常用明确标签与不同边型。新图优先 CSS token，必要时使用固定 fallback，独立 SVG 不依赖外部 CSS。
- 提示区用 `.callout[data-tone="theory|architecture|practice|warning|extension"]` 与语义标题（原有 `.takeaway` 为 theory 的兼容入口）。不将整章全部染色；默认 `.callout` 为中性，用于其他必要单元。
- 代码、历史数据、模型输入使用中性等宽区域；通过标题解释所有权和真实/模拟差异，不以彩色代码块替代教学解释。

## 7. 生成者与设计验收

V3 日常按[日常生产契约](docs/production/README.md#日常生产v3)由一个独立页面席断网实测桌面和窄屏，按核心可用性判定。以下双席及扩展视口用于原预览和对应专项。

新预览用本仓 Builder 内嵌固定 LDS，不逐篇拼接脚本或样式。在断网 Chromium 从 `file://` 打开待交付 HTML，覆盖 320px、390px、宽屏和原生 200% 缩放。两席各自记录浏览器版本、视口、操作步骤、截图、预期、观察和未验证项，首样板与新课型同样执行。

- **功能席**实测目录 H2、滚动中心轴、深链与折叠、键盘顺序及焦点、无 JS 阅读与本地资源。验证核心解释默认展开，讲义可单独阅读，具体实现、伪代码和答案默认折叠，源码复制与附件下载可用且字节与来源一致。按 Scenario ID 操作预测、反馈、步进、播放、复位与减少动效，对照工程证据和静态路径，检查尝试、接纳和终止语义。
- **视觉席**查看各视口和交互前后的层级、正文、目录、图例、状态、代码、折叠与按钮。核对图中方向、快照及实测与模拟标注，检查字号、对比、点击区域、焦点可见、状态不只靠颜色。页面无整体横向溢出或裁剪，宽图、长代码与复杂表格只在局部滚动，等价文字清晰可读。
- **整改**在授权范围内修正问题来源，按生产契约重新构建和实测。候选输入变化先回内容审查。既有页面和归档不动。

设计修改应先审查本文件及共用 token，随后验证新样板。
