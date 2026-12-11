/**
 * Web Palm Beaches — analytics consent + Microsoft Clarity loader.
 * Clarity project ID lives in CLARITY_PROJECT_ID below (single source of truth).
 * Script loads only after Accept. Choice is stored in localStorage.
 */
(function () {
  'use strict';

  var CLARITY_PROJECT_ID = 'zrfgur59r4';
  var STORAGE_KEY = 'wpb-analytics-consent';
  var ACCEPTED = 'accepted';
  var DECLINED = 'declined';

  function readConsent() {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch (e) {
      return null;
    }
  }

  function writeConsent(value) {
    try {
      localStorage.setItem(STORAGE_KEY, value);
    } catch (e) { /* private mode / blocked storage */ }
  }

  function clearConsent() {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch (e) { /* ignore */ }
  }

  function prefersOptOut() {
    try {
      if (navigator.globalPrivacyControl === true) return true;
      var dnt = navigator.doNotTrack || window.doNotTrack || navigator.msDoNotTrack;
      if (dnt === '1' || dnt === 'yes') return true;
    } catch (e) { /* ignore */ }
    return false;
  }

  function ensureClarityStub() {
    window.clarity = window.clarity || function () {
      (window.clarity.q = window.clarity.q || []).push(arguments);
    };
  }

  function signalConsentGranted() {
    ensureClarityStub();
    // Consent API v2 only — the legacy boolean consent signal grants both
    // storages and would override ad_Storage: 'denied'.
    window.clarity('consentv2', {
      ad_Storage: 'denied',
      analytics_Storage: 'granted'
    });
  }

  function stopClarityCollection() {
    ensureClarityStub();
    // Withdraw analytics consent so an already-loaded Clarity instance stops.
    // Removing the script tag alone does not undo an executed tag.
    window.clarity('consentv2', {
      ad_Storage: 'denied',
      analytics_Storage: 'denied'
    });
  }

  function loadClarity() {
    ensureClarityStub();
    signalConsentGranted();
    if (document.getElementById('wpb-clarity-script')) return;
    var s = document.createElement('script');
    s.id = 'wpb-clarity-script';
    s.async = true;
    s.src = 'https://www.clarity.ms/tag/' + encodeURIComponent(CLARITY_PROJECT_ID);
    document.head.appendChild(s);
  }

  function removeBanner() {
    var el = document.getElementById('wpb-consent-banner');
    if (el && el.parentNode) el.parentNode.removeChild(el);
  }

  function injectStyles() {
    if (document.getElementById('wpb-consent-styles')) return;
    var css = document.createElement('style');
    css.id = 'wpb-consent-styles';
    css.textContent = [
      '#wpb-consent-banner{position:fixed;z-index:10000;left:0;right:0;bottom:0;',
      'padding:1rem clamp(1rem,4vw,1.5rem);',
      'padding-bottom:calc(1rem + env(safe-area-inset-bottom,0px));',
      'background:#051639;color:#e8eef5;',
      'border-top:1px solid rgba(255,255,255,.13);',
      'box-shadow:0 -12px 40px -20px rgba(0,0,0,.55);',
      'font-family:var(--body,Lato,system-ui,sans-serif);',
      'animation:wpb-consent-in .35s cubic-bezier(.22,.61,.36,1)}',
      '@keyframes wpb-consent-in{from{transform:translateY(100%);opacity:0}',
      'to{transform:translateY(0);opacity:1}}',
      '#wpb-consent-banner .wpb-consent-inner{max-width:1140px;margin:0 auto;',
      'display:flex;flex-wrap:wrap;align-items:center;gap:1rem 1.25rem}',
      '#wpb-consent-banner .wpb-consent-copy{flex:1 1 18rem;min-width:0}',
      '#wpb-consent-banner .wpb-consent-title{margin:0 0 .35rem;',
      'font-family:var(--heading,Montserrat,system-ui,sans-serif);',
      'font-weight:700;font-size:.95rem;letter-spacing:.02em;text-transform:uppercase;color:#ffffff}',
      '#wpb-consent-banner .wpb-consent-text{margin:0;font-size:.875rem;line-height:1.55;',
      'color:#e8eef5}',
      '#wpb-consent-banner .wpb-consent-text a{color:#ffffff;text-decoration:underline;',
      'text-underline-offset:2px;font-weight:700}',
      '#wpb-consent-banner .wpb-consent-text a:hover{color:#f5d0cc}',
      '#wpb-consent-banner .wpb-consent-actions{display:flex;flex-wrap:wrap;gap:.65rem}',
      '#wpb-consent-banner .wpb-consent-btn{appearance:none;cursor:pointer;',
      'font-family:var(--heading,Montserrat,system-ui,sans-serif);',
      'font-weight:700;font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;',
      'padding:.7rem 1.25rem;border:2px solid transparent;transition:transform .25s,background .2s,border-color .2s,color .2s}',
      '#wpb-consent-banner .wpb-consent-btn:hover{transform:translateY(-1px)}',
      '#wpb-consent-banner .wpb-consent-btn:focus-visible{outline:3px solid #c44d41;',
      'outline-offset:3px}',
      '#wpb-consent-banner .wpb-consent-accept{background:#c44d41;color:#ffffff}',
      '#wpb-consent-banner .wpb-consent-accept:hover{background:#a93f34}',
      '#wpb-consent-banner .wpb-consent-decline{background:transparent;color:#ffffff;',
      'border-color:rgba(255,255,255,.35)}',
      '#wpb-consent-banner .wpb-consent-decline:hover{border-color:#ffffff}',
      '@media (prefers-reduced-motion:reduce){#wpb-consent-banner{animation:none}}'
    ].join('');
    document.head.appendChild(css);
  }

  function showBanner() {
    if (document.getElementById('wpb-consent-banner')) return;
    injectStyles();

    var banner = document.createElement('div');
    banner.id = 'wpb-consent-banner';
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-modal', 'false');
    banner.setAttribute('aria-labelledby', 'wpb-consent-title');
    banner.setAttribute('aria-describedby', 'wpb-consent-desc');

    banner.innerHTML =
      '<div class="wpb-consent-inner">' +
        '<div class="wpb-consent-copy">' +
          '<p class="wpb-consent-title" id="wpb-consent-title">Help us improve this site</p>' +
          '<p class="wpb-consent-text" id="wpb-consent-desc">' +
            'We use Microsoft Clarity for anonymous session analytics (heatmaps and replays). ' +
            'Form field values are masked. Accept to enable; Decline keeps Clarity off. ' +
            '<a href="/privacy">Learn more</a>.' +
          '</p>' +
        '</div>' +
        '<div class="wpb-consent-actions">' +
          '<button type="button" class="wpb-consent-btn wpb-consent-decline" data-wpb-consent="decline">Decline</button>' +
          '<button type="button" class="wpb-consent-btn wpb-consent-accept" data-wpb-consent="accept">Accept</button>' +
        '</div>' +
      '</div>';

    document.body.appendChild(banner);

    banner.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-wpb-consent]');
      if (!btn) return;
      var choice = btn.getAttribute('data-wpb-consent');
      if (choice === 'accept') {
        writeConsent(ACCEPTED);
        removeBanner();
        loadClarity();
      } else if (choice === 'decline') {
        writeConsent(DECLINED);
        stopClarityCollection();
        removeBanner();
      }
    });

    var acceptBtn = banner.querySelector('.wpb-consent-accept');
    if (acceptBtn) acceptBtn.focus();
  }

  function resetCookieChoice() {
    clearConsent();
    stopClarityCollection();
    removeBanner();
    if (prefersOptOut()) {
      writeConsent(DECLINED);
      return;
    }
    showBanner();
  }

  function bindResetControls() {
    var nodes = document.querySelectorAll('[data-wpb-consent-reset]');
    for (var i = 0; i < nodes.length; i++) {
      nodes[i].addEventListener('click', function (e) {
        e.preventDefault();
        resetCookieChoice();
      });
    }
  }

  function onStorageConsentChange(e) {
    if (!e || e.key !== STORAGE_KEY) return;
    if (e.newValue === ACCEPTED) {
      if (!prefersOptOut()) loadClarity();
      removeBanner();
      return;
    }
    // Cleared or declined in another tab — stop collection immediately.
    stopClarityCollection();
    removeBanner();
    if (e.newValue === DECLINED || prefersOptOut()) return;
    showBanner();
  }

  function init() {
    bindResetControls();
    try {
      window.addEventListener('storage', onStorageConsentChange);
    } catch (err) { /* ignore */ }

    var stored = readConsent();

    // Global Privacy Control / Do Not Track: never load Clarity while active.
    if (prefersOptOut()) {
      if (stored !== ACCEPTED) writeConsent(DECLINED);
      return;
    }

    if (stored === ACCEPTED) {
      loadClarity();
      return;
    }
    if (stored === DECLINED) return;

    showBanner();
  }

  window.WPBClarityConsent = {
    reset: resetCookieChoice,
    projectId: CLARITY_PROJECT_ID
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
