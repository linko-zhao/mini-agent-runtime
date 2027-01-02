function mount(container) {
  // R0 78be98ad. Each frame is a teaching checkpoint, not an emitted Go event.
  const U = "U";
  const pair = "U · P(c1) · T(c1)";
  const text = "发布前必须由人工审核；工具建议不是执行授权。";
  const initial = ["用户 → Driver", "接纳 U。Agent 安全规范要求什么？", 0, 0, U];
  const first = [initial, ["Driver → 模型", "发送第一份请求。Tools 只描述读法，尚无文档正文。", 1, 0, U]];
  const read = [...first,
    ["模型 → Driver", "提出 P(c1)，Call.ID = c1。提案还在等待校验。", 1, 0, U],
    ["Driver → 读函数", "编号、参数、预算与上下文通过检查，调用 read_document 读取 security-policy。", 1, 1, U]];
  const draft = [...read,
    ["读函数 → Driver", "正文通过检查，暂存 T(c1)。“" + text + "”", 1, 1, U],
    ["Driver · 草稿", "P(c1) ↔ T(c1)。ToolCallID 取自 Call.ID。把这份草稿连同 Tools 一起算大小。", 1, 1, U]];
  const second = [...draft,
    ["Driver · 接纳", "下一请求未超限，上下文有效。一起写入 P 和 T，登记已用编号 c1。", 1, 1, pair],
    ["Driver → 模型", "第二轮才送出正文。看看请求里有没有终答 F。", 2, 1, pair]];
  const cases = [
    {id:"R0-X01A", input:"申请 c1，读取成功，若有第二轮则给出合法终答。", frames:[...second,
      ["模型 → Driver", "收到 F，等待校验。第二轮的输入保持不变。", 2, 1, pair],
      ["Driver · 完成", "接纳 F。Final 为“安全规范要求：" + text + "”", 2, 1, pair + " · F"]],
      why:"第 6 步才接纳相邻的一组。第 7 步的请求含正文，终答要等模型返回。"},
    {id:"R0-X01B", input:"第一轮直接给出合法终答。", frames:[...first,
      ["模型 → Driver", "收到 F，内容为 direct answer。", 1, 0, U],
      ["Driver · 完成", "接纳 F。Final 为 direct answer。", 1, 0, "U · F"]],
      why:"第 2 步收到的是终答，没有调用申请。即使提供了工具也不发生读取。"},
    {id:"R0-X02", input:"首组已接纳，第二次又申请 c1。", frames:[...second,
      ["模型 → Driver", "收到新的 P(c1)。核对这次申请的编号和已用编号。", 2, 1, pair],
      ["Driver · ErrProtocol", "新申请重复使用 c1，停止。Final 为空。", 2, 1, pair]],
      why:"第 8 步的新提案必须换号。首组结果回指 c1 合法，保留首组，不再读。"},
    {id:"R0-X04", input:"读取成功。下一轮整份请求超出上限 1 字节。", frames:[...draft,
      ["Driver · ErrBudget", "整份请求超限，停止。Final 为空。", 1, 1, U]],
      why:"第 5 步的草稿尚未接纳。尝试数已经增加，P 和 T 都未写入，也没有第二次发送。"},
    {id:"R0-X05", input:"读取报错，上下文仍有效。", frames:[...read,
      ["读函数 → Driver", "读函数返回 dependency unavailable。", 1, 1, U],
      ["Driver · ErrToolFailure", "检查上下文后处理工具错误，停止。Final 为空。", 1, 1, U]],
      why:"第 4 步没有得到合格正文，连草稿都未形成。与 X04 次数相同，失败位置不同。"}
  ];

  container.innerHTML = `
    <section aria-label="消息运行工作台">
      <header><strong>消息运行工作台</strong><small>R0 · 教学模拟</small></header>
      <p>按固定测试与 Driver 分支推演，浏览器不执行 Go。先预测停止时的历史，再逐步核对。</p>
      <label>场景<select id="case"></select></label>
      <p id="input"></p>
      <form>
        <label>停止时 History<select required id="guess">
          <option value="">选择你的预测</option>
          <option>U</option>
          <option>U · F</option>
          <option>U · P(c1)</option>
          <option>U · P(c1) · T(c2)</option>
          <option>U · P(c1) · T(c1)</option>
          <option>U · P(c1) · T(c1) · F</option>
        </select></label>
        <button id="submit">提交预测</button>
      </form>
      <div class="frame" role="status" aria-atomic="true">
        <div class="title"><strong id="event"></strong><span id="step"></span></div>
        <p id="detail"></p>
        <dl>
          <dt>模型 / 工具尝试</dt><dd id="attempts"></dd>
          <dt>已接纳历史</dt><dd id="history"></dd>
          <dt>最近发送</dt><dd id="request"></dd>
        </dl>
        <div id="feedback"></div>
      </div>
      <div class="controls">
        <button id="back">上一步</button><button id="next">下一步</button>
        <button id="play">播放</button><button id="reset">复位</button>
      </div>
      <small>回退只回看快照。复位保留场景，换案或复位都会清空预测。</small>
    </section>`;
  const get = id => container.querySelector('#' + id);
  const selector = get('case');
  const guess = get('guess');
  const play = get('play');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  for (const c of cases) selector.add(new Option(c.id, c.id));
  let current = cases[0], step = 0, prediction = '', timer = null;

  // Keep controls mounted and focusable at both ends of the timeline.
  function render(note = '') {
    const [event, detail, model, tool, history] = current.frames[step];
    const end = step === current.frames.length - 1;
    get('input').textContent = current.input;
    get('event').textContent = event;
    get('step').textContent = end ? '第 ' + step + ' 步 · 结束' : '第 ' + step + ' 步';
    get('detail').textContent = detail;
    get('attempts').textContent = model + ' / ' + tool;
    get('history').textContent = history;
    get('request').textContent = model
      ? '第 ' + model + ' 轮 [' + (model === 1 ? U : pair) + '] + Tools'
      : '尚未发送';
    guess.disabled = Boolean(prediction);
    get('submit').setAttribute('aria-disabled', String(Boolean(prediction)));
    get('submit').textContent = prediction ? '已提交' : '提交预测';
    get('back').setAttribute('aria-disabled', String(!step));
    get('next').setAttribute('aria-disabled', String(!prediction || end));
    play.setAttribute('aria-disabled', String(!prediction || end || reduced.matches));
    play.textContent = reduced.matches ? '仅手动' : timer === null ? '播放' : '暂停';
    const mismatch = prediction === 'U · P(c1)' ? '不能只接纳半组。'
      : prediction === 'U · P(c1) · T(c2)' ? 'c2 无法回指 c1。' : '';
    get('feedback').textContent = end
      ? (prediction === history ? '历史预测正确。' : '历史预测有误。' + mismatch) + current.why
      : note || (timer !== null ? '播放中' : prediction ? '可手动步进，末步核对预测。' : '请先选择并提交预测。');
    keepFocus();
  }
  function keepFocus() {
    const active = container.getRootNode().activeElement;
    if (!active || !container.contains(active)) return;
    const rect = active.getBoundingClientRect();
    const header = document.querySelector('.lds-page-header');
    const top = header && getComputedStyle(header).position === 'sticky'
      ? Math.max(8, header.getBoundingClientRect().bottom + 8) : 8;
    if (rect.top < top || rect.bottom > innerHeight - 8)
      active.scrollIntoView({block:'center', behavior:'instant'});
  }
  function stop() {
    clearTimeout(timer);
    timer = null;
  }
  function reset() {
    stop();
    step = 0;
    prediction = guess.value = '';
    render();
  }
  function tick() {
    timer = null;
    if (document.hidden || reduced.matches) return render('已暂停。');
    step++;
    if (step < current.frames.length - 1) timer = setTimeout(tick, 3500);
    render();
  }
  function pause() {
    if (timer === null) return;
    stop();
    render('已暂停。');
  }
  function move(delta) {
    if (!prediction || document.hidden || !current.frames[step + delta]) return;
    stop();
    step += delta;
    render();
  }
  selector.onchange = () => {
    current = cases[selector.selectedIndex];
    reset();
  };
  container.querySelector('form').onsubmit = event => {
    event.preventDefault();
    if (prediction || !guess.value) return;
    prediction = guess.value;
    get('next').focus({preventScroll:true});
    render();
  };
  get('next').onclick = () => move(1);
  get('back').onclick = () => move(-1);
  get('reset').onclick = reset;
  play.onclick = () => {
    if (timer !== null) return pause();
    if (!prediction || reduced.matches || document.hidden || !current.frames[step + 1]) return;
    timer = setTimeout(tick, 3500);
    render();
  };
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  window.addEventListener('pagehide', pause);
  reduced.addEventListener('change', () => { stop(); render(); });
  window.addEventListener('resize', () => requestAnimationFrame(keepFocus));
  reset();
}
