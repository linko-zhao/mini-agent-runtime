"use strict";

const byId = (id) => document.getElementById(id);
const text = (id) => byId(id).textContent.trim();
const lab = byId("lab");
const select = byId("scenario");
const prediction = byId("prediction");
const options = [...prediction.querySelectorAll("input")];
const buttons = {
  next: byId("next"),
  back: byId("back"),
  finish: byId("finish"),
  reset: byId("reset"),
};

const initial = {
  edge: "User → Driver",
  model: "0",
  tool: "0",
  history: "user",
  event: "Driver 收到用户问题，准备首次模型调用。",
};
const scenarios = new Map([...select.options].map(({ value }) => {
  const transcript = byId(`trace-${value}`);
  const frames = [...transcript.querySelectorAll("[data-model]")].map((step) => ({
    ...step.dataset,
    event: step.textContent.trim(),
  }));
  return [value, { code: transcript.dataset.code, frames: [initial, ...frames] }];
}));
const outcome = {
  read: "读取并再次调用模型",
  direct: "直接交回 final",
  unknown: "拒绝未知工具",
  budget: "因预算不足停止",
};

let position = 0;

function renderHistory(frame) {
  const messages = [["user", text("user-question")]];
  if (frame.history === "pair" || frame.history === "final-pair") {
    messages.push(
      ["assistant", '提案 c1 · read_document {"document_id":"security-policy"}'],
      ["tool", `结果 c1 · ${text("fixture-text")}`],
    );
  }
  if (frame.terminal === "final") {
    messages.push(["assistant", text(select.value === "read" ? "read-final" : "direct-final")]);
  }
  byId("history").replaceChildren(...messages.map(([role, content]) => {
    const item = document.createElement("li");
    const tag = document.createElement("code");
    tag.textContent = role;
    item.append(tag, ` ${content}`);
    return item;
  }));
}

function render(announce = false) {
  const { code, frames } = scenarios.get(select.value);
  const frame = frames[position];
  const guess = options.find((option) => option.checked)?.value;
  const atEnd = position === frames.length - 1;
  const failed = frame.terminal === "protocol" || frame.terminal === "budget";
  const feedback = byId("prediction-feedback");

  byId("scenario-code").textContent = code;
  byId("position").textContent = position === 0 ? "准备开始" : `第 ${position} / ${frames.length - 1} 步`;
  byId("edge").textContent = frame.edge;
  byId("event").textContent = frame.event;
  byId("model-count").textContent = frame.model;
  byId("tool-count").textContent = frame.tool;
  byId("state").dataset.tone = failed ? "warning" : "";

  renderHistory(frame);
  feedback.hidden = !atEnd;
  feedback.textContent = atEnd
    ? `${guess === select.value ? "预测正确。" : "实际结果与预测不同。"} Driver 的处理是：${outcome[select.value]}。`
    : "";

  buttons.next.disabled = !guess || atEnd;
  buttons.back.disabled = position === 0;
  buttons.finish.disabled = !guess || atEnd;
  prediction.disabled = position !== 0;
  if (announce) {
    byId("announcement").textContent =
      `${code}，${frame.edge}。${frame.event} 模型 ${frame.model} 次，工具 ${frame.tool} 次。${feedback.textContent}`;
  }
}

function reset() {
  position = 0;
  for (const option of options) option.checked = false;
  render();
  byId("announcement").textContent = `已重置：${select.selectedOptions[0].textContent}，请先预测。`;
}

function step(offset) {
  const activeButton = document.activeElement;
  const { frames } = scenarios.get(select.value);
  position = Math.max(0, Math.min(position + offset, frames.length - 1));
  render(true);
  // Keep keyboard focus on a working control when this button just became disabled.
  if (activeButton instanceof HTMLButtonElement && activeButton.disabled) {
    if (position === 0) {
      options.find((option) => option.checked)?.focus();
    } else if (!buttons.back.disabled) {
      buttons.back.focus();
    }
  }
}

buttons.next.addEventListener("click", () => step(1));
buttons.back.addEventListener("click", () => step(-1));
buttons.finish.addEventListener("click", () => step(scenarios.get(select.value).frames.length));
buttons.reset.addEventListener("click", () => {
  reset();
  options[0].focus();
});
select.addEventListener("change", reset);
prediction.addEventListener("change", () => render());

const navLinks = [...document.querySelectorAll(".sidebar nav a")];
function updateCurrentSection() {
  const current = navLinks.find((link) => link.hash === location.hash) ?? navLinks[0];
  for (const link of navLinks) {
    if (link === current) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}
window.addEventListener("hashchange", updateCurrentSection);
updateCurrentSection();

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
reset();
lab.hidden = false;
