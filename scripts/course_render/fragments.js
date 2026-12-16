// LDS owns directory tracking; MAR reveals disclosures and preserves native history offsets.
(() => {
  function fragmentId(hash) {
    try {
      return decodeURIComponent(hash.slice(1));
    } catch {
      return '';
    }
  }

  function reveal(hash) {
    const target = document.getElementById(fragmentId(hash));
    let group = target?.closest('details');
    if (!group) return;
    while (group) {
      group.open = true;
      group = group.parentElement.closest('details');
    }
    return target;
  }

  // Traversal can restore scroll while leaving Tab at the previous chapter.
  window.addEventListener('popstate', () => {
    const active = document.activeElement;
    const target = document.getElementById(fragmentId(location.hash));
    const chapter = '.lds-section > h2[data-n]';
    if (!active?.matches(chapter) || !target?.matches(chapter) || active === target) return;
    requestAnimationFrame(() => {
      if (document.activeElement !== active || fragmentId(location.hash) !== target.id) return;
      const rect = target.getBoundingClientRect();
      if (rect.height && rect.top >= 0 && rect.bottom <= innerHeight) {
        target.focus({ preventScroll: true });
      }
    });
  });

  // Any TOC click queues an LDS realignment. Back can restore the
  // previous entry before that frame runs, with hashchange still pending.
  let pendingLink;
  window.addEventListener('popstate', () => {
    const link = pendingLink;
    if (!link || link.hash === location.hash) return;
    const stale = document.getElementById(fragmentId(link.hash));
    const hash = location.hash;
    // Scroll events precede animation frames. Keep the browser's actual
    // restored offset, including any manual scrolling in the previous entry.
    let restored;
    const remember = () => { restored = scrollY; };
    window.addEventListener('scroll', remember);
    requestAnimationFrame(() => {
      window.removeEventListener('scroll', remember);
      if (!stale || hash !== location.hash || restored === undefined || restored === scrollY) return;
      const margin = parseFloat(getComputedStyle(stale).scrollMarginBlockStart);
      if (Math.abs(stale.getBoundingClientRect().top - margin) <= 1) {
        window.scrollTo({ top: restored, behavior: 'instant' });
      }
    });
  });

  // Native navigation can already have focused the heading. If the reader
  // returns to the select before LDS repeats that focus, keep the next key there.
  document.addEventListener('focusin', event => {
    const nav = event.target;
    const link = pendingLink;
    if (!link || !nav.matches('.lds-compact-nav')) return;
    requestAnimationFrame(() => {
      if (link.hash === location.hash && document.activeElement.id === fragmentId(link.hash)) {
        nav.focus({ preventScroll: true });
      }
    });
  });

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const link = event.target.closest('a[href^="#"]');
    if (link?.closest('.lds-toc')) {
      pendingLink = link;
      requestAnimationFrame(() => { pendingLink = undefined; });
    }
    const href = link?.getAttribute('href');
    if (href) reveal(href);
  });
  function restoreFragment() {
    const target = reveal(location.hash);
    if (!target) return;
    // History may restore an offset saved with a different set of disclosures open.
    const active = document.activeElement;
    requestAnimationFrame(() => {
      if (fragmentId(location.hash) !== target.id || document.activeElement !== active) return;
      const rect = target.getBoundingClientRect();
      if (!rect.height) return;
      if (rect.top < 0 || rect.bottom > innerHeight) target.scrollIntoView({ block: 'start' });
      target.focus({ preventScroll: true });
    });
  }
  window.addEventListener('hashchange', restoreFragment);
  window.addEventListener('load', restoreFragment, { once: true });
})();
