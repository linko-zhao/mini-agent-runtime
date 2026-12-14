(() => {
  for (const root of document.querySelectorAll('[data-mar-scenario]')) {
    const scenario = JSON.parse(root.dataset.marScenario);
    const form = root.querySelector('[data-workbench-predictions]');
    const feedback = root.querySelector('[data-mar-prediction-feedback]');
    const interactive = root.querySelector('[data-mar-interactive]');
    const staticSteps = root.querySelector('[data-mar-static]');
    const controls = ['previous', 'next', 'play'].map(name => root.querySelector(`[data-workbench-${name}]`));
    const reveal = root.querySelectorAll('.lds-workbench-status, [data-workbench-explanation], [data-mar-snapshot]');
    function showResult(show) {
      reveal.forEach(element => { element.hidden = !show; });
    }
    let unlocked = false;
    const controller = window.LearningWorkbench.create(root, {
      steps: scenario.steps,
      onChange(snapshot) {
        root.querySelector('[data-mar-snapshot]').textContent = unlocked ? snapshot.snapshot : '';
        if (!unlocked) controls.forEach(control => { control.disabled = true; });
      },
    });
    form.hidden = false;
    interactive.hidden = false;
    staticSteps.hidden = true;
    showResult(false);
    form.addEventListener('submit', event => {
      event.preventDefault();
      const selected = form.querySelector('input[name="prediction"]:checked');
      if (!selected) return;
      unlocked = true;
      const index = Number(selected.value);
      const verdict = index === scenario.answer ? '预测正确。' : '预测不正确。';
      feedback.textContent = `${verdict}${scenario.feedback[index]}`;
      staticSteps.hidden = false;
      showResult(true);
      controller.reset();
      // LDS reset clears predictions; retain the checked answer after a submission.
      selected.checked = true;
    });
    form.addEventListener('change', () => {
      unlocked = false;
      staticSteps.hidden = true;
      showResult(false);
      feedback.textContent = '';
      const selected = form.querySelector('input[name="prediction"]:checked');
      controller.reset();
      if (selected) selected.checked = true;
    });
    root.querySelector('[data-workbench-reset]').addEventListener('click', () => {
      unlocked = false;
      staticSteps.hidden = true;
      feedback.textContent = '';
      showResult(false);
      root.querySelector('[data-mar-snapshot]').textContent = '';
      controls.forEach(control => { control.disabled = true; });
    });
  }
})();
