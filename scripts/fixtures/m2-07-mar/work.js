function mount(container, data) {
  const { cases } = data;
  const initial = { state: '等待预测', model: 0, tool: 0, history: '用户消息' };

  // Reuse the same controls for every state, including the terminal frame.
  container.innerHTML = `
    <section class="mar-lab" aria-label="MAR 三案隔离推演">
      <h3>预测尝试次数与接纳历史</h3>
      <p data-case-input></p>
      <p data-progress></p>
      <dl>
        <dt>模型尝试</dt><dd data-model></dd>
        <dt>工具尝试</dt><dd data-tool></dd>
        <dt>接纳历史</dt><dd data-history></dd>
      </dl>
      <label for="case">场景</label>
      <select id="case"></select>
      <form>
        <label for="prediction">预测尝试次数</label>
        <select id="prediction">
          <option value="">请选择预测</option>
          <option value="1/0">模型 1 次，工具 0 次</option>
          <option value="2/1">模型 2 次，工具 1 次</option>
          <option value="1/1">模型 1 次，工具 1 次</option>
        </select>
        <button type="submit" data-submit>提交预测</button>
      </form>
      <div class="actions">
        <button type="button" data-play>播放</button>
        <button type="button" data-pause>暂停</button>
        <button type="button" data-next>单步</button>
        <button type="button" data-reset>复位</button>
        <button type="button" data-reveal aria-controls="answer" aria-expanded="false">显示答案</button>
      </div>
      <p role="status"></p>
      <p id="answer" hidden></p>
    </section>`;

  const query = (selector) => container.querySelector(selector);
  const scenario = query('#case');
  const prediction = query('#prediction');
  const submit = query('[data-submit]');
  const play = query('[data-play]');
  const pause = query('[data-pause]');
  const next = query('[data-next]');
  const reset = query('[data-reset]');
  const reveal = query('[data-reveal]');
  const answer = query('#answer');
  const status = query('[role="status"]');
  const progress = query('[data-progress]');
  const input = query('[data-case-input]');
  const model = query('[data-model]');
  const tool = query('[data-tool]');
  const history = query('[data-history]');
  const root = container.getRootNode();

  for (const item of cases) {
    const option = document.createElement('option');
    option.value = item.id;
    option.textContent = item.name;
    scenario.append(option);
  }

  let selected = cases[0];
  let step = 0;
  let guess = '';
  let timer = null;
  let playing = false;
  const delay = 780;

  function keepFocusVisible() {
    const active = root.activeElement;
    if (!active || !container.contains(active)) return;
    const bounds = active.getBoundingClientRect();
    const header = document.querySelector('.lds-page-header');
    const safeTop = header && getComputedStyle(header).position === 'sticky'
      ? Math.max(8, header.getBoundingClientRect().bottom + 8) : 8;
    if (bounds.top < safeTop) window.scrollBy({ top: bounds.top - safeTop, behavior: 'instant' });
    else if (bounds.bottom > innerHeight - 8) {
      window.scrollBy({ top: bounds.bottom - innerHeight + 8, behavior: 'instant' });
    }
  }

  function render() {
    const frame = selected.frames[step - 1] ?? initial;
    const terminal = step === selected.frames.length;
    input.textContent = selected.input;
    progress.textContent = `第 ${step}/${selected.frames.length} 步 · ${frame.state}`;
    model.textContent = frame.model;
    tool.textContent = frame.tool;
    history.textContent = frame.history;

    // Preserve a usable keyboard destination before disabling an active control.
    if (terminal && [play, pause, next].includes(root.activeElement)) {
      reset.focus({ preventScroll: true });
      keepFocusVisible();
    } else if (!playing && root.activeElement === pause) {
      play.disabled = false;
      play.focus({ preventScroll: true });
      keepFocusVisible();
    }
    prediction.disabled = Boolean(guess);
    submit.setAttribute('aria-disabled', String(!prediction.value || Boolean(guess)));
    play.disabled = !guess || terminal;
    play.setAttribute('aria-disabled', String(playing || play.disabled));
    pause.disabled = !playing;
    next.disabled = !guess || playing || terminal;
    reveal.disabled = step === 0;
  }

  function stop() {
    clearTimeout(timer);
    timer = null;
    playing = false;
  }

  function resetRun(message) {
    stop();
    step = 0;
    guess = '';
    prediction.value = '';
    answer.hidden = true;
    answer.textContent = '';
    reveal.setAttribute('aria-expanded', 'false');
    reveal.textContent = '显示答案';
    status.textContent = message;
    render();
  }

  function advance() {
    step++;
    if (step === selected.frames.length) {
      stop();
      status.textContent = '推演结束。可查看答案或复位。';
    } else {
      status.textContent = '已呈现当前步。';
    }
    render();
  }

  function schedule() {
    timer = setTimeout(() => {
      timer = null;
      if (!playing) return;
      if (document.hidden) {
        hide();
        return;
      }
      advance();
      if (playing) schedule();
    }, delay);
  }

  function hide() {
    if (!playing) return;
    stop();
    status.textContent = '切到后台，推演已暂停。返回后可继续。';
    render();
  }

  scenario.addEventListener('change', () => {
    selected = cases.find((item) => item.id === scenario.value);
    resetRun('已切换场景。请重新预测。');
  });
  prediction.addEventListener('change', render);
  query('form').addEventListener('submit', (event) => {
    event.preventDefault();
    if (guess || !prediction.value) return;
    guess = prediction.value;
    status.textContent = '预测已提交。请播放或单步，首步呈现后可查看答案。';
    render();
  });
  play.addEventListener('click', () => {
    if (play.disabled || playing || document.hidden) return;
    playing = true;
    status.textContent = '准备呈现下一步。';
    render();
    schedule();
  });
  pause.addEventListener('click', () => {
    stop();
    status.textContent = '推演已暂停。';
    render();
  });
  next.addEventListener('click', () => {
    if (!next.disabled && !document.hidden) advance();
  });
  reset.addEventListener('click', () => resetRun('已复位，当前场景未变。'));
  reveal.addEventListener('click', () => {
    if (step === 0) return;
    answer.hidden = !answer.hidden;
    answer.textContent = answer.hidden ? '' : `所选预测 ${guess}。${selected.answer}`;
    reveal.setAttribute('aria-expanded', String(!answer.hidden));
    reveal.textContent = answer.hidden ? '显示答案' : '收起答案';
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) hide();
  });
  window.addEventListener('pagehide', hide);

  // The document can rewrap above the focused control when it crosses a breakpoint.
  let resizeFrame;
  window.addEventListener('resize', () => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(keepFocusVisible);
  });
  resetRun('请先选择场景并提交预测。');
}
