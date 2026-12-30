// Progressive enhancement for live charts. All content and destinations come
// from the static edition. Leave archives, credited links and rankings intact.
(() => {
  const titles = JSON.parse(document.currentScript.dataset.titles);
  const sections = [...document.querySelectorAll('main > section.col')];
  if (!sections.length || !window.HTMLDialogElement) return;
  const $ = (selector, parent = document) => parent.querySelector(selector);
  function node(tag, cls, label) {
    const el = document.createElement(tag);
    el.className = cls;
    if (label) el.textContent = label;
    return el;
  }
  function button(label, handler) {
    const el = node('button', '', label);
    el.type = 'button';
    el.onclick = handler;
    return el;
  }
  const dialog = node('dialog', 'viewer');
  dialog.setAttribute('aria-label', 'Browse rankings');
  document.body.append(dialog);
  const close = button('← Back to chart', () => dialog.close());
  const counter = node('span', 'counter');
  counter.setAttribute('aria-live', 'polite');
  const bar = node('div', 'viewer-bar');
  bar.append(close, counter);
  const slide = node('article', 'slide');
  let items, index;
  const prev = button('← Previous', () => navigate(-1));
  const next = button('Next meme →', () => navigate(1));
  const controls = node('div', 'viewer-controls');
  controls.append(prev, next);
  dialog.append(bar, slide, controls);
  function navigate(step) {
    const target = items[index + step];
    if (target) show(items, index + step);
  }
  dialog.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') navigate(-1);
    if (event.key === 'ArrowRight') navigate(1);
  });
  let start;
  slide.addEventListener('touchstart', e => {
    start = e.touches.length === 1 ? e.touches[0] : null;
  }, {passive: true});
  slide.addEventListener('touchend', e => {
    if (!start) return;
    const dx = e.changedTouches[0].clientX - start.clientX;
    const dy = e.changedTouches[0].clientY - start.clientY;
    if (Math.abs(dx) > 65 && Math.abs(dx) > 2 * Math.abs(dy)) navigate(dx < 0 ? 1 : -1);
    start = null;
  });
  dialog.onclick = e => { if (e.target === dialog) dialog.close(); };
  function show(list, i) {
    items = list;
    index = i;
    const {link, media, credit, title, rank} = list[i];
    const full = node('a', 'full', 'Meaning & origin ↗');
    full.href = link.href;
    const actions = node('div', 'actions');
    const share = button('Share', async () => {
      const url = full.href;
      try {
        if (navigator.share) await navigator.share({title, url});
        else {
          await navigator.clipboard.writeText(url);
          share.textContent = 'Copied ✓';
        }
      } catch (error) {
        if (error.name !== 'AbortError') window.prompt('Copy this link', url);
      }
    });
    const key = 'memestand:saved:' + full.pathname;
    const save = button('Save', () => {
      try {
        if (localStorage.getItem(key)) localStorage.removeItem(key);
        else localStorage.setItem(key, title);
        updateSaved();
        syncSave();
      } catch { save.textContent = 'Storage unavailable'; }
    });
    function syncSave() {
      try {
        const saved = !!localStorage.getItem(key);
        save.textContent = saved ? 'Saved ✓' : 'Save';
        save.setAttribute('aria-pressed', String(saved));
      } catch { save.hidden = true; }
    }
    syncSave();
    actions.append(full, share, save);
    slide.replaceChildren();
    if (media) {
      const image = media.cloneNode(true);
      image.loading = 'eager';
      slide.append(image);
    }
    slide.append(node('h2', '', title));
    if (credit) slide.append(credit.cloneNode(true));
    slide.append(actions);
    counter.textContent = '#' + rank + ' / ' + list.length;
    prev.disabled = i === 0;
    next.disabled = i === list.length - 1;
    if (!dialog.open) dialog.showModal();
    slide.scrollTop = 0;
  }

  // Bookmarks stay in this browser. Never reconstruct external URLs from storage.
  const savedList = node('details', 'saved-list');
  $('.upd').after(savedList);
  function updateSaved() {
    savedList.hidden = true;
    savedList.replaceChildren(node('summary', '', 'Saved on this device'));
    try {
      for (const key of Object.keys(localStorage)) {
        if (!key.startsWith('memestand:saved:')) continue;
        const path = key.slice('memestand:saved:'.length);
        if (!/^\/(meme|memes)\/[a-z0-9_-]+\/$/i.test(path)) continue;
        const a = node('a', '', localStorage.getItem(key));
        a.href = path;
        const row = node('div', '');
        row.append(a, button('Remove', () => { localStorage.removeItem(key); updateSaved(); }));
        savedList.append(row);
        savedList.hidden = false;
      }
    } catch { savedList.hidden = true; }
  }
  updateSaved();

  // Only compare observed positions within the same Pacific chart period.
  // No inferred movement on first visit, no global "new" claims.
  function compare(section, list) {
    const stamp = $('#upd-time')?.dateTime;
    if (!stamp || !list.length) return;
    const key = 'memestand:chart:' + section.id;
    const period = section.id === 'daily' ? stamp.slice(0,10) : stamp.slice(0,7);
    const ranks = Object.fromEntries(list.map(item => [item.link.pathname, item.rank]));
    try {
      const last = JSON.parse(localStorage.getItem(key));
      if (last && last.stamp >= stamp) return;
      localStorage.setItem(key, JSON.stringify({stamp, period, ranks}));
      if (last?.period !== period) return;
      let changed = false;
      for (const item of list) {
        const prior = last.ranks[item.link.pathname];
        if (prior === item.rank) continue;
        const delta = prior - item.rank;
        const label = !prior ? 'NEW' : delta > 0 ? '↑ ' + delta : '↓ ' + -delta;
        const badge = node('span', 'change ' + (!prior ? 'new' : delta > 0 ? 'up' : 'down'), label);
        item.copy.append(badge);
        changed = true;
      }
      if (changed) $('h2', section).after(node('p', 'legend', 'Changes since your previous visit'));
    } catch { /* Unavailable storage never blocks browsing. */ }
  }
  const names = {daily: 'Today’s Top 10', weekly: 'This Week’s Top 10', monthly: 'This Month’s Top 10'};
  sections.forEach((section, n) => {
    const heading = $('h2 a', section) || $('h2', section);
    heading.textContent = names[section.id];
    const list = [];
    for (const row of section.querySelectorAll('li.plain')) {
      const link = $('.hl a', row);
      const rank = Number($('.rk', row)?.textContent);
      const copy = $('.copy', row);
      if (!rank || !link || !copy || !link.pathname.startsWith('/meme/')) continue;
      const title = titles[section.id]?.[rank] || link.textContent;
      const media = $('.shot img', row);
      const credit = $('.credit', row);
      const i = list.length;
      list.push({copy, rank, title, media, link, credit});
      link.textContent = title;
      row.classList.add('chart-row');
      if (rank === 1) {
        row.classList.add('feature');
        const actions = node('div', 'feature-actions');
        const open = button('Browse Top 10', () => show(list, i));
        open.className = 'open-chart';
        const story = node('a', 'story', 'Meaning & origin');
        story.href = link.href;
        actions.append(open, story);
        copy.append(actions);
        if (media) media.loading = n === 0 ? 'eager' : 'lazy';
      } else {
        const open = button('', () => show(list, i));
        open.className = 'row-open';
        open.setAttribute('aria-label', 'View ' + title);
        copy.append(open);
      }
      if (!media) row.classList.add('no-media');
      for (const a of row.querySelectorAll('.hl a, a.shot')) {
        a.addEventListener('click', event => {
          if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
          event.preventDefault();
          show(list, i);
        });
      }
    }
    // The lead story follows its own no-repeat rule (build.py pick_lead) and is not always the daily #1.
    // Fold it into the #1 feature only when both point to the same meme; otherwise keep the lead.
    const lead = n === 0 ? document.querySelector('.top') : null;
    const leadLink = lead && lead.querySelector('a[href]');
    if (lead && list[0]?.rank === 1 && leadLink && leadLink.pathname === list[0].link.pathname) lead.remove();
    else if (lead) section.after(lead);
    if (!n || section.getBoundingClientRect().top < window.innerHeight) compare(section, list);
  });
  document.querySelectorAll('.periods a').forEach((a, i) => {
    a.textContent = ['Today','Week','Month','Meme Index'][i];
    if (['daily','weekly','monthly'][i] === sections[0].id) a.setAttribute('aria-current','page');
  });
  document.body.classList.add('charts');
})();
