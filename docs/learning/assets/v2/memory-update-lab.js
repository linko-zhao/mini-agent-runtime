(() => {
  "use strict";
  const get = id => document.getElementById(id);
  if (!get("memory34-lab")) return;
  const old = { key: "tenant-a/summary", conversation: "c1", revision: 7, range: "[0,2)", summary: "部署仍未完成" };
  const fresh = { ...old, revision: 8, range: "[0,4)", summary: "部署已完成" };
  let current, observed, phase, result;
  function reset() {
    current = { ...old };
    observed = null;
    phase = 0;
    result = "先观察旧记录，然后模拟另一维护者发布新摘要。";
    render();
  }
  function render() {
    get("memory34-current").textContent = current ? JSON.stringify(current, null, 2) : "未命中（ErrNotFound）";
    get("memory34-observed").textContent = observed ? JSON.stringify(observed, null, 2) : "尚无观察值";
    get("memory34-result").textContent = result;
    get("memory34-step").textContent = phase===0 ? "读取 r7" : phase===1 ? "推进到维护时刻" : phase===2 ? "处理旧观察" : "推演完成";
    get("memory34-step").disabled = phase===3;
    get("memory34-recall").textContent = !current ? "r7 / r8 请求均未命中" :
      current.revision===8 ? "r7 来源不匹配；r8 来源命中" : "r7 来源命中；r8 来源不匹配";
  }
  get("memory34-step").addEventListener("click", () => {
    if (phase===0) { observed = { ...current }; phase=1; result="维护者 A 观察到 r7；稍后才作决定。"; }
    else if (phase===1) {
      const concurrent = get("memory34-race").value === "race";
      if (concurrent) current = { ...fresh };
      phase=2;
      result=concurrent ? "维护者 B 已发布 r8。预测 A 现在操作会发生什么。" : "没有其他维护者写入，当前仍为 r7。预测 A 的操作。";
    }
    else if (phase===2) {
      const strategy=get("memory34-strategy").value, action=get("memory34-action").value;
      const matches=current && Object.keys(observed).every(k=>current[k]===observed[k]);
      if (strategy==="conditional" && !matches) result="条件不成立：false/nil，不改变 r8。重新观察后由宿主决定是否维护。";
      else if (action==="invalidate") {
        current=null;
        result=matches ? "观察仍匹配：成功删除 r7。读取未命中。" : "删除成功：r8 被过期判断误删。无条件删除为反例模拟，不是 Day34 API。";
      } else {
        current=matches ? { ...fresh } : { ...fresh, summary:"A 按旧信息生成的过时摘要" };
        result=matches ? "观察仍匹配：成功替换为 r8，旧来源不再匹配。" : "无条件写入覆盖 B 的摘要。版本数字相同也不能说明两个摘要相同。";
      }
      phase=3;
    }
    render();
  });
  get("memory34-reset").addEventListener("click", reset);
  reset();
})();
