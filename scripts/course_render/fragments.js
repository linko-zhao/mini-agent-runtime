function fragmentId(hash) {
  try {
    return decodeURIComponent(hash.slice(1));
  } catch {
    return '';
  }
}

// LDS owns directory tracking; these links only reveal native disclosures.
(() => {
  function reveal(hash) {
    const target = document.getElementById(fragmentId(hash));
    let group = target?.closest('details');
    let changed = false;
    while (group) {
      if (!group.open) {
        group.open = true;
        changed = true;
      }
      group = group.parentElement.closest('details');
    }
    return changed ? target : null;
  }

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const href = event.target.closest('a[href^="#"]')?.getAttribute('href');
    if (href) reveal(href);
  });
  const restoreFragment = () => reveal(location.hash)?.scrollIntoView({ block: 'start' });
  window.addEventListener('hashchange', restoreFragment);
  window.addEventListener('load', restoreFragment, { once: true });
})();
