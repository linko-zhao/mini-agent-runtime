"use strict";

const byId = (id) => document.getElementById(id);
const text = (id) => byId(id).textContent.trim();
const scenario = byId("scenario");
const form = byId("experiment");
const controls = Object.fromEntries(["start", "next", "back", "finish", "reset"].map((id) => [id, byId(id)]));
const conditions = { limit: byId("limit"), tool: byId("tool-name"), fixture: byId("fixture") };
const guesses = [
  ["model", "模型调用"], ["tool", "工具调用"], ["history", "历史消息"], ["end", "停止类型"],
];
const presets = {
  a: { finish: "tool_call", name: "read_document", limit: 4 },
  b: { finish: "final", name: "read_document", limit: 4 },
  c: { finish: "tool_call", name: "other", limit: 4 },
  d: { finish: "tool_call", name: "read_document", limit: 1 },
};
const documentID = "security-policy";
const toolDefinitions = [{
  name: "read_document",
  description: "Read the security policy document.",
  parameters: {
    type: "object",
    properties: { document_id: { const: documentID } },
    required: ["document_id"],
    additionalProperties: false,
  },
}];
const edges = {
  input: ["User", "Driver", "user", "→"],
  request: ["Driver", "Model", "model", "→"],
  response: ["Model", "Driver", "model", "←"],
  read: ["Driver", "Tool", "tool", "↓"],
  result: ["Tool", "Driver", "tool", "↑"],
  done: ["Driver", "User", "user", "←"],
};

function trace(input) {
  let history = [{ role: "user", content: text("user-question") }];
  let model = 0;
  let tool = 0;
  const frames = [];
  const capture = (edge, active, event, payload, end = "") => {
    frames.push({ edge, active, event, payload, end, model, tool, history });
  };
  const callModel = (event) => {
    model += 1;
    capture("request", "Model", event, { messages: history, tools: toolDefinitions });
  };
  const acceptFinal = (content) => {
    const response = { finish: "final", message: { role: "assistant", content } };
    capture("response", "Driver", "Driver 收到 final，先验证响应。", response);
    history = [...history, response.message];
    capture("done", "Driver", "Driver 接纳合法 final，历史增加一条 assistant 消息并结束。", { final: content }, "final");
  };
  const stop = (code, event) => capture("done", "Driver", event, { error: code }, code);

  capture("input", "Driver", "Driver 初始化当前 Run 的用户历史。", history[0]);
  callModel("Driver 发起首轮调用，请求中只有用户消息和固定工具定义。");
  if (input.finish === "final") {
    acceptFinal(text("direct-final"));
    return { id: "R0-X01B", frames };
  }

  const proposal = {
    role: "assistant",
    call: { id: "c1", name: input.name, arguments: { document_id: documentID } },
  };
  capture("response", "Driver", "Driver 收到待验证的提案。这条消息还没有被接纳。", { finish: input.finish, message: proposal });
  if (input.name !== toolDefinitions[0].name) {
    stop("protocol", "响应验证不允许该工具名。Driver 未派发工具，历史仍只有用户问题。");
    return { id: "R0-X02", frames };
  }
  if (model >= input.limit) {
    stop("budget", "工具提案合法，但剩余模型额度为零。Driver 在读取开始前停止。");
    return { id: "R0-X03", frames };
  }

  tool += 1;
  capture("read", "Tool", "读取已经开始，工具调用数增加。历史还没有接纳提案或结果。", proposal.call);
  const content = text(input.fixture === "actual" ? "fixture-text" : "changed-text");
  const result = { role: "tool", tool_call_id: proposal.call.id, content };
  capture("result", "Driver", "Driver 收到候选结果。当前帧仍只记录已接纳的历史。", result);
  history = [...history, proposal, result];
  callModel("结果与请求大小通过检查，提案和同 ID 的结果一起进入历史。第二轮带着三条消息与同一工具定义发出。");
  acceptFinal("安全规范要求：" + content);
  return { id: `R0-X01A · ${input.fixture}`, frames };
}

let run = null;
let prediction = null;
let position = 0;

function updateConditions() {
  const preset = presets[scenario.value];
  const direct = preset.finish === "final";
  conditions.tool.disabled = direct;
  conditions.fixture.disabled = direct;
  byId("first-response").textContent = preset.finish;
  byId("conditions-note").textContent = direct
    ? "首轮只返回一条合法 assistant 文本，工具参数不适用。"
    : '调用 ID 为 c1，参数为 {"document_id":"security-policy"}。工具额度固定为 2。';
}

function renderHistory(history) {
  byId("history").replaceChildren(...history.map((message) => {
    const row = document.createElement("li");
    const role = document.createElement("code");
    role.textContent = message.role;
    const detail = message.call
      ? `提案 ${message.call.id} · ${message.call.name} ${JSON.stringify(message.call.arguments)}`
      : [message.tool_call_id && `结果 ${message.tool_call_id} ·`, message.content].filter(Boolean).join(" ");
    row.append(role, " " + detail);
    return row;
  }));
}

function renderFeedback(frame) {
  const box = byId("prediction-feedback");
  box.hidden = !frame.end;
  box.replaceChildren();
  if (!frame.end) return;
  const actual = { model: frame.model, tool: frame.tool, history: frame.history.length, end: frame.end };
  const differences = guesses.filter(([key]) => prediction[key] !== String(actual[key]));
  const message = document.createElement("p");
  message.textContent = differences.length
    ? differences.map(([key, label]) => `${label}预测 ${prediction[key]}，实际 ${actual[key]}`).join("。") + "。"
    : "四项预测均与实际结果一致。";
  const reason = document.createElement("p");
  const reasons = {
    protocol: "Driver 不允许该工具名。更大的模型额度也无法通过这条协议检查。",
    budget: "剩余模型额度为零。即使读到正文，也没有下一轮可接收它。",
    final: frame.tool === 0 ? "首轮已提供有效答案，不需要工具结果。" : "最终文本引用了工具返回的正文，可以在最后两条消息中对照。",
  };
  reason.textContent = reasons[frame.end];
  box.append(message, reason);
}

function render(announce = false) {
  byId("run").hidden = !run;
  byId("conditions").disabled = Boolean(run);
  byId("prediction").disabled = Boolean(run);
  controls.start.disabled = Boolean(run);
  const atEnd = run && position === run.frames.length - 1;
  controls.next.disabled = controls.finish.disabled = !run || atEnd;
  controls.back.disabled = !run || position === 0;
  if (!run) return;

  const frame = run.frames[position];
  const [from, to, linkName, arrow] = edges[frame.edge];
  for (const node of byId("flow").querySelectorAll("[data-node]")) {
    node.classList.toggle("current", node.dataset.node === frame.active);
  }
  for (const link of byId("flow").querySelectorAll("[data-link]")) {
    link.textContent = link.dataset.link === linkName ? arrow : "·";
    link.classList.toggle("current", link.dataset.link === linkName);
  }
  byId("scenario-code").textContent = frame.end ? run.id : `配置 ${scenario.value.toUpperCase()}`;
  byId("position").textContent = `第 ${position + 1} / ${run.frames.length} 帧`;
  byId("edge").textContent = `${from} → ${to} · 当前处理：${frame.active}`;
  byId("event").textContent = frame.event;
  byId("model-count").textContent = frame.model;
  byId("tool-count").textContent = frame.tool;
  byId("payload").textContent = JSON.stringify(frame.payload, null, 2);
  byId("state").dataset.tone = frame.end && frame.end !== "final" ? "warning" : "";
  renderHistory(frame.history);
  renderFeedback(frame);
  if (announce) {
    byId("announcement").textContent =
      `${from} 到 ${to}。${frame.event} 模型 ${frame.model} 次，工具 ${frame.tool} 次，历史 ${frame.history.length} 条。`;
  }
}

function reset() {
  run = prediction = null;
  position = 0;
  for (const [key] of guesses) byId(`guess-${key}`).value = "";
  updateConditions();
  render();
  byId("announcement").textContent = "已清空预测与轨迹。";
}

function step(newPosition) {
  const previousFocus = document.activeElement;
  position = newPosition;
  render(true);
  if (previousFocus.disabled) (position === 0 ? controls.next : controls.back).focus();
}

scenario.addEventListener("change", () => {
  const preset = presets[scenario.value];
  conditions.limit.value = preset.limit;
  conditions.tool.value = preset.name;
  conditions.fixture.value = "actual";
  reset();
});
form.addEventListener("submit", (event) => {
  event.preventDefault();
  prediction = Object.fromEntries(guesses.map(([key]) => [key, byId(`guess-${key}`).value]));
  run = trace({
    finish: presets[scenario.value].finish,
    name: conditions.tool.value,
    limit: Number(conditions.limit.value),
    fixture: conditions.fixture.value,
  });
  position = 0;
  render(true);
  controls.next.focus();
});
controls.next.addEventListener("click", () => step(position + 1));
controls.back.addEventListener("click", () => step(position - 1));
controls.finish.addEventListener("click", () => step(run.frames.length - 1));
controls.reset.addEventListener("click", () => {
  reset();
  byId("guess-model").focus();
});

const toc = byId("toc");
const wide = matchMedia("(min-width: 851px)");
const navLinks = [...toc.querySelectorAll("a")];
const sections = navLinks.map((link) => byId(link.hash.slice(1)));
let currentSection;
let scrollFrame = 0;

function markSection(section) {
  if (section === currentSection) return;
  currentSection = section;
  for (const [index, link] of navLinks.entries()) {
    if (sections[index] === section) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}

function onScroll() {
  if (scrollFrame) return;
  scrollFrame = requestAnimationFrame(() => {
    scrollFrame = 0;
    const threshold = Math.min(152, innerHeight * 0.23);
    const atBottom = scrollY > 0 && innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
    const current = atBottom ? sections.at(-1) : sections.findLast((section) => (
      section.getBoundingClientRect().top <= threshold
    ));
    markSection(current ?? sections[0]);
  });
}

function onHash() {
  const target = sections.find((section) => "#" + section.id === location.hash);
  if (target) markSection(target);
  onScroll();
}

function layoutNav() {
  toc.open = wide.matches;
  onScroll();
}

wide.addEventListener("change", layoutNav);
window.addEventListener("hashchange", onHash);
window.addEventListener("scroll", onScroll, { passive: true });
window.addEventListener("resize", onScroll);
layoutNav();
onHash();

for (const button of document.querySelectorAll("[data-copy]")) {
  const feedback = document.createElement("span");
  feedback.setAttribute("role", "status");
  button.after(feedback);
  button.hidden = false;
  button.addEventListener("click", async () => {
    const source = byId(button.dataset.copy).textContent;
    try {
      await navigator.clipboard.writeText(source);
      feedback.textContent = "已复制源码。";
    } catch {
      // A textarea preserves the complete excerpt, including its last newline.
      const field = document.createElement("textarea");
      field.className = "sr-only";
      field.setAttribute("aria-label", "源码复制");
      field.value = source;
      document.body.append(field);
      field.select();
      let copied = false;
      try {
        copied = document.execCommand("copy");
      } catch {
        // Leave the original code selectable when clipboard access is blocked.
      }
      field.remove();
      button.focus({ preventScroll: true });
      if (!copied) {
        const range = document.createRange();
        range.selectNodeContents(byId(button.dataset.copy));
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
      }
      feedback.textContent = copied ? "已复制源码。" : "已选中源码，可手动复制。";
    }
  });
}

const storageStatus = byId("storage-status");
for (const checkbox of byId("progress").querySelectorAll("input")) {
  const storageKey = `mini-agent-runtime:l01:${checkbox.id}`;
  try {
    checkbox.checked = localStorage.getItem(storageKey) === "true";
  } catch {
    storageStatus.textContent = "浏览器无法读取学习记录，本页仍可勾选。";
  }
  checkbox.addEventListener("change", () => {
    try {
      localStorage.setItem(storageKey, String(checkbox.checked));
      storageStatus.textContent = "学习记录已保存到当前浏览器。";
    } catch {
      storageStatus.textContent = "浏览器未保存这项记录，勾选仅在本页有效。";
    }
  });
}
byId("progress").hidden = false;
byId("lab").hidden = false;
updateConditions();
render();
