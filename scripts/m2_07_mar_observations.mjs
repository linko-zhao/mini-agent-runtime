// Predicates for the isolated browser diagnostic. The plan holds the fixed
// expectations. Both collection and sealed replay use the raw observations.
const phase = (state, number, total) => state?.progress?.startsWith(`第 ${number}/${total} 步 · `) === true;
const focused = (state, key, height, visible = false) => {
  const box = state?.active;
  return box?.key === key && Number.isFinite(box.top) && Number.isFinite(box.bottom)
    && box.top >= 0 && box.bottom >= box.top && box.bottom <= height
    && (!visible || (box.width >= 44 && box.height >= 44 && box.visibleOutline === true));
};

function offlineLayout(raw, url, hidden = false) {
  return raw?.url === url && raw.hidden === hidden && raw.online === false && raw.reducedMotion === true
    && Number.isFinite(raw.width) && raw.width > 0 && Number.isFinite(raw.height) && raw.height > 0
    && Number.isFinite(raw.clientWidth) && raw.clientWidth > 0 && raw.clientWidth <= raw.width
    && raw.pageWidth === raw.clientWidth && Number.isFinite(raw.dpr) && raw.dpr > 0;
}

function reading(plan, raw) {
  return offlineLayout(raw, plan.url) && raw.entry === plan.entry
    && raw.width === plan.width && raw.height === plan.height && raw.dpr === 1
    && Array.isArray(raw.net) && raw.net.length === 0 && raw.staticContent === true
    && raw.answerVisible === true && raw.controls === Number(plan.enhanced && plan.js)
    && raw.originallyHidden === plan.enhanced
    && (plan.screenshot ? raw.screenshot?.file === plan.screenshot : raw.screenshot === null);
}

function manual(plan, raw) {
  const { id, frames, answer } = plan.scenario;
  return phase(raw.begin, 0, frames.length)
    && raw.playInitiallyEnabled === false && raw.nextInitiallyEnabled === false
    && raw.playAfterEmptySubmit === false && raw.answerLockedAfterPrediction === true
    && raw.tabTarget === 'data-next' && raw.backtabTarget === 'data-play' && raw.sameControl === true
    && offlineLayout(raw.layout, plan.url) && raw.layout.width === 320 && raw.layout.height === 640
    && focused(raw.narrow, 'data-next', raw.layout.height, true)
    && Array.isArray(raw.sizes) && raw.sizes.length === plan.controlCount
    && raw.sizes.every((box) => box.width >= 44 && box.height >= 44)
    && Array.isArray(raw.steps) && raw.steps.length === frames.length
    && frames.every((frame, i) => {
      const actual = raw.steps[i];
      return phase(actual, i + 1, frames.length) && actual.progress.includes(frame.state)
        && actual.model === frame.model && actual.tool === frame.tool && actual.history === frame.history
        && actual.revealDisabled === false;
    })
    && raw.steps[0].answerHidden === true && raw.steps[0].answer === '' && raw.revealedAnswer === '所选预测 1/0。' + answer
    && focused(raw.terminal, 'data-reset', raw.layout.height)
    && raw.nextAtTerminal === false && raw.playAtTerminal === false
    && phase(raw.reset, 0, frames.length) && raw.resetScenario === id && raw.resetPrediction === '';
}

function race(plan, raw) {
  const { clicks } = raw;
  return offlineLayout(raw.layout, plan.url)
    && Array.isArray(clicks) && clicks.length === 2 && clicks[0].name === 'play' && clicks[1].name === 'pause'
    && clicks.every((click) => click.trusted === true && Number.isFinite(click.at))
    && clicks[1].at >= clicks[0].at && clicks[1].step?.startsWith(`第 0/${plan.initialSteps} 步 · `) === true
    && clicks[1].revealDisabled === true && phase(raw.cancelled, 0, plan.initialSteps) && raw.cancelled.revealDisabled === true
    && phase(raw.first, 1, plan.initialSteps) && raw.first.revealDisabled === false && raw.first.answerHidden === true
    && raw.heldAfterPause?.progress === raw.first.progress
    && raw.switchedScenario === plan.switchedScenario && phase(raw.switched, 0, plan.finalSteps) && raw.switched.revealDisabled === true
    && phase(raw.ended, plan.finalSteps, plan.finalSteps) && raw.heldAtTerminal?.progress === raw.ended.progress
    && raw.ended.active?.key === 'data-reset' && raw.ended.model === plan.final.model
    && raw.ended.tool === plan.final.tool && raw.ended.history === plan.final.history
    && phase(raw.resetBeforeFrame, 0, plan.finalSteps) && raw.resetBeforeFrame.revealDisabled === true;
}

function visibility(plan, raw) {
  return Array.isArray(raw.retained) && raw.retained.length === 2
    && raw.retained.every(({ switchEvent, hidden, after, returnEvent, returned }, i) =>
      switchEvent?.hidden === true && switchEvent?.trusted === true
      && switchEvent.step?.startsWith(`第 ${i}/${plan.steps} 步 · `) === true
      && switchEvent.revealDisabled === (i === 0)
      && offlineLayout(hidden, plan.url, true) && switchEvent.step === after?.progress
      && switchEvent.revealDisabled === after.revealDisabled
      && returnEvent?.hidden === false && returnEvent.trusted === true
      && Number.isFinite(switchEvent.at) && Number.isFinite(returnEvent.at) && returnEvent.at > switchEvent.at
      && returnEvent.step === switchEvent.step && returnEvent.revealDisabled === switchEvent.revealDisabled
      && switchEvent.step === returned?.progress && returned.revealDisabled === switchEvent.revealDisabled
      && typeof returned.status === 'string' && returned.status.includes('后台'));
}

function zoom(plan, raw) {
  const { original, zoomed } = raw;
  return offlineLayout(original, plan.url) && offlineLayout(zoomed, plan.url)
    && original.dpr === 1 && zoomed.dpr === 2 && Math.abs(2 * zoomed.width - original.width) <= 2
    && raw.originalFocus?.key === 'data-play'
    && focused({ active: raw.focused }, 'data-play', zoomed.height, true)
    && raw.screenshot?.file === plan.screenshot;
}

const predicates = { matrix: reading, manual, race, visibility, zoom };

export function browserObservationPass(plan, raw) {
  return predicates[plan.kind](plan, raw);
}
