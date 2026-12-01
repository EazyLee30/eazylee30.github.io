/* Public GitHub metadata: a fresh browser snapshot with a tracked offline fallback. */
(() => {
  const DEFAULT_EXCLUDED = ['EazyLee30', 'eazylee30.github.io', 'whooper-privacy', 'shadow-mirror'];
  const ACRONYMS = {
    ai: 'AI', api: 'API', ar: 'AR', vr: 'VR', ui: 'UI', ux: 'UX',
    cli: 'CLI', sdk: 'SDK', llm: 'LLM', mcp: 'MCP', iot: 'IoT',
    gps: 'GPS', cjk: 'CJK', ios: 'iOS', macos: 'macOS', ide: 'IDE',
    '3dof': '3DoF', '6dof': '6DoF', esp32: 'ESP32', ble: 'BLE',
    ocr: 'OCR', asr: 'ASR', tts: 'TTS', svg: 'SVG', pdf: 'PDF', gpt: 'GPT'
  };
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const ICON_SPRITE = '/assets/icons.svg?v=20261012h';
  const language = document.documentElement?.lang || 'en';
  const defaults = language === 'en'
    ? { updated: 'Updated', unavailable: 'Saved GitHub snapshot', source: 'Source', visit: 'Visit', fallbackLang: 'GitHub', emptyDesc: 'Public repository on GitHub.' }
    : language === 'zh-TW'
      ? { updated: '更新於', unavailable: 'GitHub 已儲存的快照', source: '原始碼', visit: '開啟', fallbackLang: 'GitHub', emptyDesc: 'GitHub 上的公開儲存庫。' }
      : { updated: '更新于', unavailable: 'GitHub 已保存的快照', source: '源码', visit: '打开', fallbackLang: 'GitHub', emptyDesc: 'GitHub 上的公开仓库。' };

  let worksConfig = {};
  try {
    const configEl = document.getElementById?.('works-config');
    if (configEl?.textContent) worksConfig = JSON.parse(configEl.textContent) || {};
  } catch (_) {}

  const owner = typeof worksConfig.owner === 'string' && worksConfig.owner ? worksConfig.owner : 'EazyLee30';
  const excludedSet = new Set(Array.isArray(worksConfig.excluded) && worksConfig.excluded.length ? worksConfig.excluded : DEFAULT_EXCLUDED);
  const localized = Object.assign({}, defaults, worksConfig.labels || {});

  const activity = document.querySelector?.('[data-github-activity]') || null;
  const gallery = document.querySelector?.('.works-grid') || null;
  const cardMap = new Map(
    (gallery ? Array.from(gallery.querySelectorAll('[data-project-name]')) : [])
      .filter(card => card?.dataset?.projectName)
      .map(card => [card.dataset.projectName, card])
  );
  const status = document.querySelector?.('[data-github-status]') || null;
  const key = 'eazylee-github-v2';
  const motion = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false, addEventListener() {} };
  const date = value => value?.slice(0, 10).replaceAll('-', '.') || '';

  function isValidRepoName(name) {
    return typeof name === 'string' && /^[A-Za-z0-9_.-]+$/.test(name);
  }

  function humanizeRepoName(name) {
    const parts = String(name || '').split(/[-_]+/).filter(Boolean);
    if (!parts.length) return String(name || '');
    return parts.map(part => {
      const low = part.toLowerCase();
      if (Object.prototype.hasOwnProperty.call(ACRONYMS, low)) return ACRONYMS[low];
      if (/[A-Z]/.test(part)) return part;
      return part.charAt(0).toUpperCase() + part.slice(1);
    }).join(' ');
  }

  function normalizeVisit(url, repoName) {
    const value = String(url || '').trim();
    if (!value || /\s/.test(value)) return null;
    if (!/^https?:\/\//i.test(value)) return null;
    if (repoName && value.replace(/\/+$/, '') === `https://github.com/${owner}/${repoName}`) return null;
    return value;
  }

  function shouldIncludeRepo(repo, isCurated = false) {
    if (!repo || !isValidRepoName(repo.name)) return false;
    if (repo.private || repo.fork || repo.archived) return false;
    if (excludedSet.has(repo.name)) return false;
    if (!isCurated && repo.size === 0 && !String(repo.description || '').trim()) return false;
    return true;
  }

  function svgIcon(name) {
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(SVG_NS, 'use');
    use.setAttribute('href', `${ICON_SPRITE}#${name}`);
    svg.append(use);
    return svg;
  }

  function createAutoCard(repo) {
    const name = repo.name;
    const title = humanizeRepoName(name);
    const repoUrl = `https://github.com/${owner}/${encodeURIComponent(name)}`;
    const langLabel = repo.language || localized.fallbackLang;
    const pushed = String(repo.pushed_at || '');
    const description = String(repo.description || '').trim() || localized.emptyDesc;

    const article = document.createElement('article');
    article.className = 'work-card reveal in-view';
    article.dataset.projectName = name;
    article.dataset.autoProject = 'true';

    const media = document.createElement('a');
    media.className = 'work-media work-media-auto';
    media.href = repoUrl;
    media.setAttribute('aria-label', `${title} — GitHub`);

    const badge = document.createElement('span');
    badge.className = 'repo-cover-badge';
    badge.setAttribute('aria-hidden', 'true');
    badge.append(svgIcon('github'));

    const coverTitle = document.createElement('span');
    coverTitle.className = 'repo-cover-title';
    coverTitle.textContent = title;

    const coverCaption = document.createElement('span');
    coverCaption.className = 'repo-cover-caption';
    coverCaption.dataset.autoCaption = 'true';
    coverCaption.textContent = `${String(langLabel).toUpperCase()} · ${owner}/${name}`;

    media.append(badge, coverTitle, coverCaption);

    const copy = document.createElement('div');
    copy.className = 'work-card-copy';

    const meta = document.createElement('div');
    meta.className = 'project-meta';
    const langEl = document.createElement('span');
    langEl.dataset.projectLanguage = '';
    langEl.textContent = langLabel;
    const timeEl = document.createElement('time');
    timeEl.dateTime = pushed;
    timeEl.textContent = pushed.slice(0, 10);
    meta.append(langEl, timeEl);

    const heading = document.createElement('h2');
    heading.textContent = title;

    const summary = document.createElement('p');
    summary.dataset.autoDescription = 'true';
    summary.textContent = description;

    const links = document.createElement('div');
    links.className = 'project-links';
    const visitUrl = normalizeVisit(repo.homepage, name);
    if (visitUrl) {
      const visitLink = document.createElement('a');
      visitLink.className = 'inline-link';
      visitLink.href = visitUrl;
      visitLink.append(document.createTextNode(`${localized.visit} `), svgIcon('arrow-up-right'));
      links.append(visitLink);
    }
    const sourceLink = document.createElement('a');
    sourceLink.className = 'inline-link';
    sourceLink.href = repoUrl;
    sourceLink.append(svgIcon('github'), document.createTextNode(`${localized.source} `), svgIcon('arrow-up-right'));
    links.append(sourceLink);

    copy.append(meta, heading, summary, links);
    article.append(media, copy);
    return article;
  }

  function render(data, saved = false) {
    if (!Array.isArray(data?.repositories)) return;
    if (gallery) {
      const repositories = new Map();
      for (const repo of data.repositories) {
        if (repo && isValidRepoName(repo.name)) repositories.set(repo.name, repo);
      }
      for (const repo of repositories.values()) {
        if (!cardMap.has(repo.name) && shouldIncludeRepo(repo, false)) {
          cardMap.set(repo.name, createAutoCard(repo));
        }
      }
      const ordered = Array.from(cardMap.entries()).sort(([aName], [bName]) => {
        const aDate = repositories.get(aName)?.pushed_at || '';
        const bDate = repositories.get(bName)?.pushed_at || '';
        return bDate.localeCompare(aDate) || bName.localeCompare(aName);
      });
      for (const [name, card] of ordered) {
        const repo = repositories.get(name);
        const isCurated = card.dataset.autoProject !== 'true';
        const visible = shouldIncludeRepo(repo, isCurated);
        card.hidden = !visible;
        if (visible) {
          const time = card.querySelector('time');
          if (time) {
            time.dateTime = repo.pushed_at || '';
            time.textContent = (repo.pushed_at || '').slice(0, 10);
          }
          const langEl = card.querySelector('[data-project-language]');
          if (langEl) {
            if (repo.language) langEl.textContent = repo.language;
            else if (!isCurated) langEl.textContent = localized.fallbackLang;
          }
          if (!isCurated) {
            const caption = card.querySelector('[data-auto-caption]');
            if (caption) caption.textContent = `${String(repo.language || localized.fallbackLang).toUpperCase()} · ${owner}/${name}`;
            const desc = card.querySelector('[data-auto-description]');
            if (desc) desc.textContent = String(repo.description || '').trim() || localized.emptyDesc;
          }
        }
        gallery.append(card);
      }
      if (status) status.textContent = (saved ? localized.unavailable : localized.updated) + ' ' + date(data.fetched_at);
    }
    if (!activity) return;
    const rows = data.repositories
      .filter(r => shouldIncludeRepo(r, false))
      .sort((a, b) => (b.pushed_at || '').localeCompare(a.pushed_at || ''))
      .slice(0, 4);
    if (!rows.length) return;
    const fragment = document.createDocumentFragment();
    for (const repo of rows) {
      const row = document.createElement('a');
      row.className = 'activity-row';
      row.href = `https://github.com/${owner}/` + encodeURIComponent(repo.name);
      const label = document.createElement('span');
      label.append(svgIcon('github'));
      const title = document.createElement('strong');
      title.textContent = repo.name;
      const detail = document.createElement('span');
      detail.append(title);
      if (repo.description) {
        const summary = document.createElement('small');
        summary.lang = 'en';
        summary.textContent = repo.description;
        detail.append(summary);
      }
      label.append(detail);
      const time = document.createElement('time');
      time.dateTime = repo.pushed_at || '';
      time.textContent = date(repo.pushed_at);
      row.append(label, time, svgIcon('arrow-up-right'));
      fragment.append(row);
    }
    if (!fragment.childNodes.length) return;
    activity.replaceChildren(fragment);
    if (status) status.textContent = (saved ? localized.unavailable : localized.updated) + ' ' + date(data.fetched_at);
  }

  async function fetchPublicRepos() {
    const all = [];
    for (let page = 1; page <= 5; page++) {
      const response = await fetch(`https://api.github.com/users/${owner}/repos?per_page=100&sort=pushed&page=${page}`, { signal: AbortSignal.timeout(8000) });
      if (!response.ok) throw new Error('GitHub unavailable');
      const batch = await response.json();
      if (!Array.isArray(batch)) throw new Error('Invalid response');
      all.push(...batch);
      if (batch.length < 100) break;
    }
    return all;
  }

  async function sync() {
    let cached;
    try { cached = JSON.parse(localStorage.getItem(key)); if (cached?.repositories) render(cached, true); } catch (_) {}
    if (cached?.fetched_at && Date.now() - Date.parse(cached.fetched_at) < 300000) { render(cached); return; }
    try {
      const repositories = await fetchPublicRepos();
      const data = { repositories, fetched_at: new Date().toISOString() };
      render(data);
      try { localStorage.setItem(key, JSON.stringify(data)); } catch (_) {}
    } catch (_) {
      if (cached?.repositories) return;
      try { const response = await fetch('/assets/data/github.json'); if (response.ok) render(await response.json(), true); } catch (_) { /* Server-rendered snapshot remains readable. */ }
    }
  }

  if (typeof globalThis !== 'undefined') {
    globalThis.__portfolioWorks = { humanizeRepoName, normalizeVisit, shouldIncludeRepo, render, cardMap, excludedSet };
  }

  if (activity || gallery) {
    if (typeof window !== 'undefined' && typeof fetch === 'function') {
      sync();
      document.addEventListener?.('visibilitychange', () => { if (!document.hidden) sync(); });
      setInterval(() => { if (!document.hidden) sync(); }, 300000);
    }
  }
  // The latest contribution weeks stay in view on narrow screens.
  const calendar = document.querySelector?.('.contribution-scroll');
  if (calendar) calendar.scrollLeft = calendar.scrollWidth;
  document.querySelectorAll?.('.demo-switch').forEach(button => button.addEventListener('click', () => {
    const ink = button.getAttribute('aria-pressed') !== 'true';
    button.setAttribute('aria-pressed', String(ink));
    button.closest('.muse-art').dataset.ink = String(ink);
  }));
  // A still firmware render replaces its animated image when the reader requests less motion.
  const muse = document.querySelector?.('.muse-screen img');
  const updateMotion = () => { if (muse) muse.src = 'https://raw.githubusercontent.com/EazyLee30/muse-charm/main/docs/charm-ui.' + (motion.matches ? 'png' : 'gif'); };
  updateMotion();
  motion.addEventListener?.('change', updateMotion);
})();
