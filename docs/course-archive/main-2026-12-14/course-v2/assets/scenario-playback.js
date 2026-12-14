(() => {
  const byId = (id) => document.getElementById(id);
  const scenario = byId("scenario");
  const form = byId("prediction");
  const run = byId("run");
  const previous = byId("prev-step");
  const next = byId("next-step");
  const feedback = byId("feedback");

  const traces = [...byId("transcripts").querySelectorAll(".trace")].map((trace) => ({
    input: trace.querySelector(".trace-input").textContent,
    steps: [...trace.querySelectorAll(".trace-steps > li")],
    terminal: trace.querySelector(".trace-terminal").textContent,
    end: trace.dataset.end,
    scenario: trace.dataset.scenario,
  }));

  let step = 0;
  let prediction;
  const selectedTrace = () => traces[Number(scenario.value)];

  function reset() {
    step = 0;
    form.reset();
    run.hidden = true;
    byId("current-step").replaceChildren();
    feedback.textContent = "";
    byId("scenario-input").textContent = selectedTrace().input;
  }

  function render() {
    const trace = selectedTrace();
    const snapshot = trace.steps[step];
    const done = step === trace.steps.length - 1;
    byId("step-label").textContent = `${trace.scenario} · 第 ${step + 1}／${trace.steps.length} 步`;
    byId("current-step").replaceChildren(...[...snapshot.children].map((child) => child.cloneNode(true)));
    previous.setAttribute("aria-disabled", String(step === 0));
    next.setAttribute("aria-disabled", String(done));

    feedback.hidden = !done;
    feedback.textContent = "";
    if (done) {
      const { model, tool } = snapshot.dataset;
      const differences = [];
      if (prediction.end !== trace.end) differences.push(`终止类别应为「${trace.end}」`);
      if (prediction.attempts !== `${model}/${tool}`) differences.push(`尝试数应为 ${model}／${tool}`);
      const result = differences.length ? differences.join("，") + "。" : "终止类别与尝试数均预测正确。";
      feedback.textContent = result + trace.terminal;
    }
  }

  scenario.addEventListener("change", reset);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    prediction = Object.fromEntries(new FormData(form));
    step = 0;
    run.hidden = false;
    render();
    next.focus();
  });
  previous.addEventListener("click", () => {
    if (step === 0) return;
    step -= 1;
    render();
  });
  next.addEventListener("click", () => {
    if (step === selectedTrace().steps.length - 1) return;
    step += 1;
    render();
  });
  byId("reset-run").addEventListener("click", () => {
    reset();
    form.elements.end.focus();
  });

  byId("transcripts").hidden = true;
  byId("scenario-lab").hidden = false;
  reset();

  const progress = byId("progress");
  const status = byId("storage-status");
  for (const input of progress.querySelectorAll("input")) {
    const key = `mini-agent-runtime:course-v2:${document.body.dataset.unit.toLowerCase()}:${input.id}`;
    try {
      input.checked = localStorage.getItem(key) === "true";
    } catch {
      status.textContent = "无法读取当前浏览器的学习记录。";
    }
    input.addEventListener("change", () => {
      try {
        localStorage.setItem(key, String(input.checked));
        status.textContent = "已保存在当前浏览器。";
      } catch {
        status.textContent = "当前浏览器无法保存，本次勾选将在离开页面后丢失。";
      }
    });
  }
  progress.hidden = false;
})();
