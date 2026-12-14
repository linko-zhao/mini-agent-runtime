(() => {
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  for (const root of document.querySelectorAll('[data-mar-scenario]')) {
    const scenario = JSON.parse(root.dataset.marScenario);
    const form = root.querySelector('[data-workbench-predictions]');
    const verdict = root.querySelector('[data-mar-prediction-feedback]');
    const guidance = root.querySelector('[data-workbench-feedback]');
    const snapshot = root.querySelector('[data-mar-snapshot]');
    const controls = [...root.querySelectorAll('.lds-workbench-controls button')];
    const results = root.querySelectorAll('.lds-workbench-status, [data-workbench-explanation], [data-mar-static]');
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
        if (locked) {
          for (const button of controls) button.disabled = !button.hasAttribute('data-workbench-reset');
        }
        results.forEach(element => { element.hidden = locked; });
        snapshot.parentElement.hidden = locked;
        snapshot.textContent = locked ? '' : step.snapshot;
        guidance.textContent = instructions(index);
      },
    });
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

    // Keep keyboard focus in the controls when a boundary disables the active button.
    root.addEventListener('focusout', event => {
      if (!controls.includes(event.target) || !event.target.disabled) return;
      queueMicrotask(() => {
        if (document.activeElement === document.body) controls.find(button => !button.disabled).focus();
      });
    });
  }
})();
