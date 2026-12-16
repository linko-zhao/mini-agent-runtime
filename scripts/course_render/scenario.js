(() => {
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const panels = [...document.querySelectorAll('[data-mar-scenario]')];
  for (const root of panels) {
    const scenario = JSON.parse(root.dataset.marScenario);
    const form = root.querySelector('[data-workbench-predictions]');
    const verdict = root.querySelector('[data-mar-prediction-feedback]');
    const guidance = root.querySelector('[data-workbench-feedback]');
    const snapshot = root.querySelector('[data-mar-snapshot]');
    const controls = [...root.querySelectorAll('.lds-workbench-controls button')];
    const results = root.querySelectorAll('.lds-workbench-line, [data-mar-static]');
    const nodes = root.querySelectorAll('.lds-workbench-node');

    // Let CSS size each track to the tallest authored step, also after reflow.
    for (const step of scenario.steps) {
      for (const [track, text] of [[snapshot.parentElement, step.snapshot],
        [root.querySelector('.lds-workbench-line .mar-stack'), step.explanation]]) {
        const spacer = document.createElement('span');
        spacer.setAttribute('aria-hidden', 'true');
        spacer.textContent = text;
        track.append(spacer);
      }
    }
    let phase = 'initial';

    function instructions(index) {
      const preference = motion.matches ? '已启用减少动态效果。' : '';
      if (phase === 'selected') return preference + '已选好预测，请按“检查预测”。';
      if (phase !== 'submitted') {
        const reset = phase === 'reset' ? '已复位，保留输入并清空预测。' : '';
        return reset + preference + '请选择一项，再按“检查预测”。';
      }
      const end = index === scenario.steps.length - 1 ? '已到最后一步。' : '';
      const actions = controls.filter(button => !button.disabled).map(button => button.textContent);
      return end + preference + '可用操作：' + actions.join('、') + '。';
    }

    // Restart LDS playback on edits and submissions without resetting the form.
    let restarting = false;
    form.addEventListener('reset', event => {
      if (restarting) event.preventDefault();
      else {
        phase = 'reset';
        verdict.textContent = '';
      }
    });
    const controller = window.LearningWorkbench.create(root, {
      steps: scenario.steps,
      onChange(step, { index }) {
        const locked = phase !== 'submitted';
        nodes.forEach((node, i) => {
          node.dataset.nodeState = i === index ? "fresh" : i < index ? "busy" : "";
          node.textContent = i === index ? '● ' + i : i;
        });
        if (locked) {
          for (const button of controls) button.disabled = !button.hasAttribute('data-workbench-reset');
        }
        results.forEach(element => { element.hidden = locked; });
        snapshot.closest('pre').hidden = locked;
        snapshot.textContent = locked ? '' : step.snapshot;
        guidance.textContent = instructions(index);
      },
    });
    if (panels.length > 1) {
      const jump = root.querySelector('[data-mar-jump]');
      for (const panel of panels) {
        const name = panel.querySelector('a[download]').textContent.trim() || panel.getAttribute('aria-label');
        jump.add(new Option(name, name, false, panel === root));
      }
      jump.hidden = false;
      jump.addEventListener('change', () => {
        const destination = panels[jump.selectedIndex];
        jump.selectedIndex = panels.indexOf(root);
        if (root.dataset.state === 'running' && root.querySelector('[data-workbench-play]').textContent === '暂停') {
          controller.pause();
        }
        for (let fold = destination.closest('details'); fold; fold = fold.parentElement.closest('details')) {
          fold.open = true;
        }
        destination.focus({ preventScroll: true });
        destination.scrollIntoView({ block: 'start' });
      });
    }
    form.hidden = false;
    root.querySelector('[data-mar-interactive]').hidden = false;

    function restart(nextPhase) {
      phase = nextPhase;
      restarting = true;
      controller.reset();
      restarting = false;
    }
    form.addEventListener('change', () => {
      verdict.textContent = '';
      restart('selected');
    });
    form.addEventListener('submit', event => {
      event.preventDefault();
      const selected = form.querySelector('input[name="prediction"]:checked');
      if (!selected) return;
      const index = Number(selected.value);
      const result = index === scenario.answer ? '预测正确。' : '预测不正确。';
      verdict.textContent = result + scenario.feedback[index];
      restart('submitted');
    });

  }
})();
