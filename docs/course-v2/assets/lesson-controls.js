(() => {
  const byId = (id) => document.getElementById(id);

  const toc = byId("toc");
  const wide = matchMedia("(min-width: 851px)");
  const navLinks = [...toc.querySelectorAll("a")];
  const sections = navLinks.map((link) => byId(link.hash.slice(1)));
  let currentSection;
  let scrollFrame = 0;

  function markSection(section) {
    if (section === currentSection) return;
    currentSection = section;
    for (const [index, link] of navLinks.entries()) {
      if (sections[index] === section) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
  }

  function onScroll() {
    if (scrollFrame) return;
    scrollFrame = requestAnimationFrame(() => {
      scrollFrame = 0;
      const threshold = Math.min(152, innerHeight * 0.23);
      const atBottom = scrollY > 0 && innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
      const current = atBottom ? sections.at(-1) : sections.findLast((section) => (
        section.getBoundingClientRect().top <= threshold
      ));
      markSection(current ?? sections[0]);
    });
  }

  function onHash() {
    const target = sections.find((section) => "#" + section.id === location.hash);
    if (target) markSection(target);
    onScroll();
  }

  function layoutNav() {
    toc.open = wide.matches;
    onScroll();
  }

  wide.addEventListener("change", layoutNav);
  window.addEventListener("hashchange", onHash);
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll);
  layoutNav();
  onHash();

  for (const button of document.querySelectorAll("[data-copy]")) {
    const feedback = document.createElement("span");
    feedback.setAttribute("role", "status");
    button.after(feedback);
    button.hidden = false;
    button.addEventListener("click", async () => {
      const source = byId(button.dataset.copy).textContent;
      try {
        await navigator.clipboard.writeText(source);
        feedback.textContent = "已复制源码。";
      } catch {
        // A textarea preserves the complete excerpt, including its last newline.
        const field = document.createElement("textarea");
        field.className = "sr-only";
        field.setAttribute("aria-label", "源码复制");
        field.value = source;
        document.body.append(field);
        field.select();
        let copied = false;
        try {
          copied = document.execCommand("copy");
        } catch {
          // Leave the original code selectable when clipboard access is blocked.
        }
        field.remove();
        button.focus({ preventScroll: true });
        if (!copied) {
          const range = document.createRange();
          range.selectNodeContents(byId(button.dataset.copy));
          const selection = window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
        }
        feedback.textContent = copied ? "已复制源码。" : "已选中源码，可手动复制。";
      }
    });
  }
})();
