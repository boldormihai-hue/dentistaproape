/* GA4 basic consent mode. No Google resource is requested before opt-in. */
(() => {
  'use strict';
  const cfg = document.getElementById('da-analytics-config');
  if (!cfg) return;
  let c;
  try { c = JSON.parse(cfg.textContent); } catch { return; }
  const id = c.measurement_id;
  if (!c.enabled || !/^G-[A-Z0-9]{6,15}$/.test(id)) return;
  const key = 'dentistaproape_analytics_consent_v1';
  const opt = document.querySelector('[data-analytics-preferences]');
  const panel = document.querySelector('[data-analytics-panel]');
  const status = document.querySelector('[data-analytics-status]');
  if (!opt || !panel || !status) return;
  const safe = new Map([
    ['/', 'Acasă'], ['/index.html', 'Acasă'],
    ['/despre-noi.html', 'Despre Dentist Aproape'],
    ['/pentru-clinici.html', 'Pentru clinici']
  ]);
  let choice = null, loaded = false;
  try {
    const stored = JSON.parse(localStorage.getItem(key) || 'null');
    if (stored && ['granted', 'denied'].includes(stored.choice) && Number.isFinite(stored.until) && stored.until > Date.now()) choice = stored.choice;
  } catch { /* No persistent storage; a new visit may ask again. */ }
  function save(value) {
    choice = value;
    try { localStorage.setItem(key, JSON.stringify({choice:value,until:Date.now()+90*24*60*60*1000})); } catch {}
  }
  function pathAllowed() {
    return location.origin === 'https://dentistaproape.com' &&
      safe.has(location.pathname) && !location.search && !location.hash;
  }
  function safeReferrer() {
    try {
      if (!document.referrer) return '';
      const ref = new URL(document.referrer);
      if (!['https:', 'http:'].includes(ref.protocol) || ref.username || ref.password) return '';
      // Keep origin only; never send path, search string or fragment.
      return ref.origin + '/';
    } catch { return ''; }
  }
  function arrivedFromSensitivePage() {
    try {
      if (!document.referrer) return false;
      const ref = new URL(document.referrer);
      // Do not load the tag on a navigation back from a clinical, search, or contact page.
      return ref.origin === location.origin && (!safe.has(ref.pathname) || !!ref.search || !!ref.hash);
    } catch { return true; }
  }
  function start() {
    if (choice !== 'granted' || loaded || !pathAllowed() || arrivedFromSensitivePage()) return;
    loaded = true;
    window['ga-disable-' + id] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    const gtag = window.gtag;
    gtag('consent', 'default', {
      analytics_storage: 'denied', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied'
    });
    gtag('consent', 'update', {
      analytics_storage: 'granted', ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied'
    });
    gtag('js', new Date());
    const page = location.origin + (location.pathname === '/index.html' ? '/' : location.pathname);
    const title = safe.get(location.pathname);
    const referrer = safeReferrer();
    gtag('set', {page_location: page, page_title: title, page_referrer: referrer,
      allow_google_signals: false, allow_ad_personalization_signals: false});
    gtag('config', id, {send_page_view: false, allow_google_signals: false,
      allow_ad_personalization_signals: false, page_location: page, page_title: title,
      page_referrer: referrer, cookie_expires: 60 * 60 * 24 * 90, cookie_update: false});
    gtag('event', 'page_view', {
      send_to: id, page_location: page, page_title: title, page_referrer: referrer
    });
    const tag = document.createElement('script');
    tag.async = true;
    tag.referrerPolicy = 'no-referrer';
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    document.head.appendChild(tag);
  }
  function clearAnalyticsCookies() {
    const names = ['_ga', '_ga_' + id.substring(2), '_gid', '_gat'];
    for (const name of names) {
      // Delete first-party GA cookies on this site; preference itself is necessary storage.
      document.cookie = name + '=; Max-Age=0; Path=/; SameSite=Lax';
      document.cookie = name + '=; Max-Age=0; Path=/; Domain=.dentistaproape.com; SameSite=Lax';
    }
  }
  function updateStatus() {
    status.textContent = choice === 'granted' ? 'Statistici Google acceptate' :
      choice === 'denied' ? 'Statistici Google refuzate' : 'Alegerea nu a fost salvată';
  }
  function closePanel() { panel.hidden = true; opt.setAttribute('aria-expanded', 'false'); }
  function openPanel() { panel.hidden = false; opt.setAttribute('aria-expanded', 'true'); updateStatus(); }
  opt.addEventListener('click', () => panel.hidden ? openPanel() : closePanel());
  panel.querySelector('[data-analytics-accept]').addEventListener('click', () => {
    save('granted'); closePanel(); updateStatus(); start();
  });
  panel.querySelector('[data-analytics-decline]').addEventListener('click', () => {
    const hadLoaded = loaded;
    save('denied'); window['ga-disable-' + id] = true; clearAnalyticsCookies(); closePanel(); updateStatus();
    // Reload a page with the tag in memory, preventing subsequent event collection.
    if (hadLoaded) location.reload();
  });
  panel.querySelector('[data-analytics-close]').addEventListener('click', closePanel);
  updateStatus();
  if (choice === 'granted') start();
  else if (choice === null && pathAllowed() && !arrivedFromSensitivePage()) openPanel();
})();
