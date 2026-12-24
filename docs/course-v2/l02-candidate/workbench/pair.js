function mount(container, data) {
  const content = "发布前必须由人工审核；工具建议不是执行授权。"
  const panel = document.createElement("section")
  panel.setAttribute("aria-label", "消息配对模拟")
  panel.innerHTML = `
    <header>
      <strong>检查请求副本</strong>
      <label>输入
        <select>
          <option value="c1">A · tool c1</option>
          <option value="c2">B · tool c2</option>
          <option value="">C · 无结果</option>
        </select>
      </label>
    </header>
    <p>本地模拟 · 上下文有效。把副本直接交给 Scripted.Generate，不运行 Driver，不读文档，也不改写历史。</p>
    <ol>
      <li><b>user</b><span>Agent 安全规范要求什么？</span></li>
      <li><b>assistant</b><span><code>Call.ID = c1</code><br>read_document · document_id = security-policy</span></li>
      <li><b>tool</b><span><code></code><br>${content}</span></li>
    </ol>
    <div class="predict" role="group" aria-label="提交预测">
      <strong>脚本会怎样回应？</strong>
      <button type="button">预测作答</button>
      <button type="button">预测报错</button>
    </div>
    <div class="review" hidden>
      <div class="step" tabindex="-1" role="group" aria-label="核对记录" aria-live="polite" aria-atomic="true">
        <strong></strong>
        <p></p>
        <p></p>
      </div>
      <div class="controls">
        <button type="button">上一步</button>
        <button type="button">下一步</button>
        <button type="button">复位重试</button>
      </div>
    </div>`
  const find = selector => panel.querySelector(selector)
  const input = find("select")
  const result = find("li:last-child")
  const predict = find(".predict")
  const review = find(".review")
  const step = find(".step")
  const [answer, error, back, next, reset] = panel.querySelectorAll("button")
  let steps, index, guess

  function restart() {
    result.hidden = !input.value
    result.querySelector("code").textContent = "ToolCallID = " + input.value
    predict.hidden = false
    review.hidden = true
    index = 0
    steps = []
    guess = undefined
    step.querySelectorAll("strong, p").forEach(el => { el.textContent = "" })
  }

  function show() {
    const [title, detail] = steps[index]
    step.children[0].textContent = `${index + 1} / ${steps.length} · ${title}`
    step.children[1].textContent = detail
    step.children[2].textContent = "你的预测 · " + (guess ? "作答" : "报错")
    back.disabled = index === 0
    next.disabled = index === steps.length - 1
    step.focus()
  }

  function submit(prediction) {
    guess = prediction
    const id = input.value
    const matches = id === "c1"
    steps.push(["检查长度", id
      ? "脚本收到三条消息，进入三条消息的分支。"
      : "脚本只收到两条消息。它只处理一条或三条的情况，因而跳过角色和编号检查。"])
    if (id) {
      steps.push(["检查角色", "第二条是带 Call 的 assistant，第三条是 tool。接着比较它们的编号。"])
      steps.push(["比较回指", `tool 消息的 ToolCallID（${id}）与提案的 Call.ID（c1）${matches ? "相同" : "不同"}。`])
    }
    const verdict = matches === guess ? "预测正确" : "预测有误"
    const reason = matches
      ? "第 3 步回指相同，脚本给结果正文加上前缀。"
      : id ? "第 3 步回指不同，紧挨着也无法配对。" : "第 1 步长度就不符合条件，提案不能代替结果。"
    const output = matches
      ? "返回 final · 安全规范要求：" + content
      : "返回错误 · scripted model received unexpected history"
    steps.push([verdict + " · " + (matches ? "脚本作答" : "脚本报错"), reason + output])
    predict.hidden = true
    review.hidden = false
    show()
  }

  input.onchange = restart
  reset.onclick = () => { restart(); answer.focus() }
  answer.onclick = () => submit(true)
  error.onclick = () => submit(false)
  back.onclick = () => { index--; show() }
  next.onclick = () => { index++; show() }
  restart()
  container.append(panel)
}
