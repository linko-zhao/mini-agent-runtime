(() => {
  "use strict";
  const root = document.body;
  if (!root.matches(".lesson-v2")) return;
  const copy = async (button) => {
    const target = document.getElementById(button.dataset.copy);
    const status = button.parentElement.querySelector(".copy-status");
    if (!target) { status.textContent = "未找到代码。"; return; }
    const value = target.textContent;
    try {
      if (!navigator.clipboard?.writeText) throw new Error("clipboard unavailable");
      await navigator.clipboard.writeText(value);
      status.textContent = "已复制完整代码";
    } catch {
      const area = document.createElement("textarea");
      area.value = value;
      area.style.position = "absolute";
      area.style.left = "-9999px";
      document.body.append(area);
      area.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch {}
      area.remove(); button.focus();
      status.textContent = ok ? "已复制完整代码" : "复制未成功，请手动选择代码。";
    }
  };
  document.querySelectorAll("[data-copy]").forEach(button => button.addEventListener("click", () => copy(button)));
  if (location.protocol === "file:") {
    // Chrome can open the text file instead of honoring download on a file:// link.
    for (const action of document.querySelectorAll(".code-actions")) {
      const link = action.querySelector("a[download]");
      const copyButton = action.querySelector("[data-copy]");
      const code = copyButton && document.getElementById(copyButton.dataset.copy);
      if (!link || !code) continue;
      link.addEventListener("click", event => {
        event.preventDefault();
        const url = URL.createObjectURL(new Blob([code.textContent], { type: "text/plain;charset=utf-8" }));
        const download = document.createElement("a");
        download.href = url;
        download.download = link.download;
        document.body.append(download);
        download.click();
        download.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      });
    }
  }
  const checks = [...document.querySelectorAll("[data-check]")];
  const progress = document.querySelector("#learning-progress");
  const label = document.querySelector("#progress-label");
  const stateKey = "agent-runtime:v2:" + root.dataset.lesson;
  let stored = {};
  let canSave = true;
  try { stored = JSON.parse(localStorage.getItem(stateKey) || "{}") || {}; } catch { canSave = false; }
  checks.forEach(check => { check.checked = !!stored[check.dataset.check]; });
  function refresh(save = false) {
    if (save) {
      try { localStorage.setItem(stateKey, JSON.stringify(Object.fromEntries(checks.map(c => [c.dataset.check,c.checked])))); }
      catch { canSave = false; }
    }
    const done = checks.filter(c => c.checked).length;
    if (progress) { progress.max = checks.length || 1; progress.value = done; }
    if (label) label.textContent = done + "/" + checks.length + " 自评项目（不代表通过测试或掌握知识）" + (canSave ? "" : " · 本地保存不可用");
  }
  checks.forEach(check => check.addEventListener("change", () => refresh(true)));
  refresh();
  const links = Array.from(document.querySelectorAll(".side nav a[href^='#']"));
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) if (entry.isIntersecting) {
        links.forEach(link => {
          if (link.hash === "#" + entry.target.id) link.setAttribute("aria-current","location");
          else link.removeAttribute("aria-current");
        });
      }
    }, {rootMargin:"-8% 0px -70% 0px"});
    for (const link of links) { const target = document.getElementById(link.hash.slice(1)); if(target) observer.observe(target); }
  }
})();
