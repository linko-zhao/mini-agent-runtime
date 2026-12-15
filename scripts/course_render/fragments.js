// LDS owns directory tracking; these links only reveal native disclosures.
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

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const href = event.target.closest('a[href^="#"]')?.getAttribute('href');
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
