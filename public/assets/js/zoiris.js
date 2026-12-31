/*! Zoiris Cleaning Services LLC - Progressive UI & Privacy-Safe GA4 Conversion Engine */
(function () {
  "use strict";

  var VERIFIED_ZIPS = {"36602":"Downtown Mobile, AL","36603":"South Downtown Mobile, AL","36604":"Midtown & Oakleigh, AL","36605":"Dog River & Mobile Bay, AL","36606":"Midtown West Mobile, AL","36608":"Spring Hill & Mobile, AL","36609":"Cottage Hill & West Mobile, AL","36610":"Prichard & Mobile, AL","36611":"Chickasaw & North Mobile, AL","36613":"Eight Mile, AL","36618":"North West Mobile, AL","36619":"Tillmans Corner, AL","36693":"South Mobile & Dog River, AL","36695":"West Mobile, Hillcrest & Dawes, AL","36507":"Bay Minette, AL","36509":"Bayou La Batre, AL","36522":"Citronelle, AL","36525":"Creola, AL","36526":"Daphne, Lake Forest & Malbis, AL","36527":"Spanish Fort & Stonebridge, AL","36528":"Dauphin Island, AL","36530":"Elberta, AL","36532":"Fairhope, AL","36535":"Foley, AL","36541":"Grand Bay & St. Elmo, AL","36542":"Gulf Shores & Fort Morgan, AL","36544":"Irvington, AL","36549":"Lillian, AL","36551":"Loxley, AL","36555":"Magnolia Springs, AL","36559":"Montrose, AL","36561":"Orange Beach & Ono Island, AL","36564":"Point Clear, AL","36567":"Robertsdale, AL","36571":"Saraland, AL","36572":"Satsuma, AL","36575":"Semmes, AL","36576":"Silverhill, AL","36580":"Summerdale, AL","36582":"Theodore, AL"};
  var EXTRA_ZIPS = { "36607": "Ashland Place & Midtown, AL", "36612": "Whistler & Prichard, AL", "36617": "Toulminville & North Mobile, AL", "36505": "Axis, AL", "36511": "Bon Secour, AL", "36523": "Coden, AL", "36533": "Fairhope, AL", "36560": "Mount Vernon, AL", "36568": "St. Elmo, AL", "36578": "Stapleton, AL", "36587": "Wilmer, AL" };

  // 1. Non-PII First-Touch Organic Attribution
  window.dataLayer = window.dataLayer || [];
  var ATTR_KEY = "zoiris_organic_attr_v1";
  var attr = null;
  try {
    var existing = sessionStorage.getItem(ATTR_KEY);
    if (existing) {
      attr = JSON.parse(existing);
    } else {
      var params = new URLSearchParams(window.location.search);
      var refHost = "(direct)";
      if (document.referrer) {
        try { refHost = new URL(document.referrer).hostname || "(direct)"; } catch (_) {}
      }
      attr = {
        landing_path: window.location.pathname,
        referrer_host: refHost,
        utm_source: params.get("utm_source") || "",
        utm_medium: params.get("utm_medium") || "",
        utm_campaign: params.get("utm_campaign") || ""
      };
      sessionStorage.setItem(ATTR_KEY, JSON.stringify(attr));
    }
  } catch (_) {
    attr = { landing_path: window.location.pathname, referrer_host: "(unknown)" };
  }

  var pageMeta = document.body ? {
    page_type: document.body.getAttribute("data-page-type") || "page",
    city_slug: document.body.getAttribute("data-city-slug") || "",
    service_slug: document.body.getAttribute("data-service-slug") || ""
  } : {};

  function trackConversion(eventName, extra) {
    var payload = {
      event: eventName,
      page_path: window.location.pathname,
      page_type: pageMeta.page_type,
      city_slug: pageMeta.city_slug,
      service_slug: pageMeta.service_slug,
      organic_landing_page: attr ? attr.landing_path : window.location.pathname,
      referrer_host: attr ? attr.referrer_host : ""
    };
    if (extra) {
      for (var k in extra) {
        if (Object.prototype.hasOwnProperty.call(extra, k)) payload[k] = extra[k];
      }
    }
    window.dataLayer.push(payload);
    if (typeof window.gtag === "function") {
      var gtagParams = {};
      for (var gk in payload) {
        if (gk !== "event" && Object.prototype.hasOwnProperty.call(payload, gk)) {
          gtagParams[gk] = payload[gk];
        }
      }
      window.gtag("event", eventName, gtagParams);
    }
  }
  window.zoirisTrack = trackConversion;

  // 2. Click Tracking (Zero PII)
  document.addEventListener("click", function (ev) {
    var link = ev.target && ev.target.closest ? ev.target.closest("a") : null;
    if (!link) return;
    var href = (link.getAttribute("href") || "").trim();
    var loc = link.getAttribute("data-cta-loc") || (link.closest("header") ? "header" : link.closest("footer") ? "footer" : link.closest("#z-mobile-cta-bar") ? "mobile_sticky_bar" : link.closest("#quote") ? "quote_section" : "body");
    var lower = href.toLowerCase();

    if (lower.indexOf("tel:") === 0) {
      trackConversion("click_to_call", { cta_location: loc });
    } else if (lower.indexOf("mailto:") === 0) {
      trackConversion("email_click", { cta_location: loc });
    } else if (href.indexOf("#quote") !== -1) {
      trackConversion("quote_request", { cta_location: loc });
    }
  }, { passive: true });

  // 2b. Smart Scroll to Quote Card
  function scrollToQuoteForm() {
    var drawerEl = document.getElementById("z-mobile-drawer");
    var menuEl = document.getElementById("z-mobile-menu-btn");
    if (drawerEl && drawerEl.getAttribute("aria-hidden") === "false") {
      drawerEl.setAttribute("aria-hidden", "true");
      if (menuEl) menuEl.setAttribute("aria-expanded", "false");
      document.body.style.overflow = "";
    }
    var card = document.getElementById("z-quote-card");
    var sec = document.getElementById("quote");
    var target = (window.innerWidth < 1024 && card) ? card : (sec || card);
    if (!target) return false;
    var y = target.getBoundingClientRect().top + (window.scrollY || window.pageYOffset || 0) - (window.innerWidth < 1024 ? 76 : 48);
    window.scrollTo({ top: Math.max(0, y), behavior: "smooth" });
    return true;
  }
  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href="#quote"]') : null;
    if (!a) return;
    if (scrollToQuoteForm()) {
      ev.preventDefault();
      try { history.replaceState(null, "", "#quote"); } catch (_) {}
    }
  });
  if (window.location.hash === "#quote" && window.innerWidth < 1024) {
    setTimeout(scrollToQuoteForm, 120);
  }

  // 3. Quote Form Hooks (Zero PII)
  var formStarted = false;
  window.zoirisFormStart = function () {
    if (!formStarted) { formStarted = true; trackConversion("form_start", { form_id: "zoiris-ghl-quote" }); }
  };
  window.zoirisFormSubmit = function () {
    window.zoirisFormStart();
    trackConversion("form_submit", { form_id: "zoiris-ghl-quote" });
  };

  // 4. Header Scroll & Post-Hero Back-to-Top
  var navPill = document.getElementById("z-primary-nav");
  var headerEl = document.getElementById("z-site-header");
  var heroEl = document.getElementById("home") || document.getElementById("top");
  var bttBtn = document.getElementById("z-back-to-top");
  var bttProg = document.getElementById("z-btt-prog");
  var BTT_CIRC = 131.95;
  var scrollTicking = false;
  var headerScrolled = false;
  function applyScroll() {
    scrollTicking = false;
    var y = window.scrollY || window.pageYOffset || 0;
    if (bttBtn) {
      var heroEnd = heroEl ? Math.max(420, heroEl.offsetHeight - 160) : 520;
      bttBtn.setAttribute("data-visible", y >= heroEnd ? "true" : "false");
      if (bttProg) {
        var maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        var pct = Math.min(1, Math.max(0, y / maxScroll));
        bttProg.style.strokeDashoffset = (BTT_CIRC * (1 - pct)).toFixed(2);
      }
    }
    if (!navPill || !headerEl) return;
    var wantScrolled = y > 32;
    if (wantScrolled === headerScrolled) return;
    headerScrolled = wantScrolled;
    if (wantScrolled) {
      headerEl.classList.remove("py-3", "sm:py-4");
      headerEl.classList.add("py-2", "sm:py-2.5");
      navPill.className = "flex items-center justify-between gap-2 rounded-full border border-[#4835B5]/15 bg-white/98 px-3.5 py-2 text-[#1A1B2E] shadow-md backdrop-blur-xl transition-all duration-300 sm:px-5";
    } else {
      headerEl.classList.add("py-3", "sm:py-4");
      headerEl.classList.remove("py-2", "sm:py-2.5");
      navPill.className = "flex items-center justify-between gap-2 rounded-full border border-[#4835B5]/12 bg-white/95 px-3.5 py-2 text-[#1A1B2E] shadow-sm backdrop-blur-xl transition-all duration-300 sm:px-5";
    }
  }
  if (bttBtn) {
    bttBtn.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
  function onScroll() {
    if (!scrollTicking) {
      scrollTicking = true;
      window.requestAnimationFrame(applyScroll);
    }
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  if ((window.scrollY || window.pageYOffset || 0) > 0) applyScroll();

  // 5. Mobile Navigation Drawer
  var menuBtn = document.getElementById("z-mobile-menu-btn");
  var closeBtn = document.getElementById("z-mobile-close-btn");
  var drawer = document.getElementById("z-mobile-drawer");
  function setDrawer(open) {
    if (!drawer || !menuBtn) return;
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    document.body.style.overflow = open ? "hidden" : "";
  }
  if (menuBtn) menuBtn.addEventListener("click", function () { setDrawer(drawer.getAttribute("aria-hidden") !== "false"); });
  if (closeBtn) closeBtn.addEventListener("click", function () { setDrawer(false); });
  if (drawer) {
    drawer.addEventListener("click", function (e) {
      if (e.target === drawer || (e.target.closest && e.target.closest("a"))) setDrawer(false);
    });
  }
  // 5b. Desktop Nav Mega-Menus
  var navDds = document.querySelectorAll(".z-nav-dd");
  function closeAllNavDds(except) {
    navDds.forEach(function (wrap) {
      if (wrap === except) return;
      var b = wrap.querySelector("[data-nav-dd]");
      var p = b ? document.getElementById(b.getAttribute("data-nav-dd")) : null;
      if (b) b.setAttribute("aria-expanded", "false");
      if (p) p.hidden = true;
    });
  }
  navDds.forEach(function (wrap) {
    var btn = wrap.querySelector("[data-nav-dd]");
    var panel = btn ? document.getElementById(btn.getAttribute("data-nav-dd")) : null;
    if (!btn || !panel) return;
    var timer = null;
    function setOpen(open) {
      if (open) closeAllNavDds(wrap);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      panel.hidden = !open;
    }
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      setOpen(panel.hidden);
    });
    wrap.addEventListener("pointerenter", function (e) {
      if (e.pointerType === "mouse") {
        if (timer) { clearTimeout(timer); timer = null; }
        setOpen(true);
      }
    });
    wrap.addEventListener("pointerleave", function (e) {
      if (e.pointerType === "mouse") {
        timer = setTimeout(function () { setOpen(false); }, 140);
      }
    });
  });
  document.addEventListener("click", function (e) {
    if (!e.target || !e.target.closest || !e.target.closest(".z-nav-dd")) closeAllNavDds(null);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { setDrawer(false); closeAllNavDds(null); }
  });

  // 6. FAQ Accordions
  document.querySelectorAll("#faq button[aria-expanded]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var expanded = btn.getAttribute("aria-expanded") === "true";
      var panelId = btn.getAttribute("aria-controls");
      var panel = panelId ? document.getElementById(panelId) : btn.nextElementSibling;
      btn.setAttribute("aria-expanded", expanded ? "false" : "true");
      if (panel) {
        panel.hidden = expanded;
        panel.style.display = expanded ? "none" : "block";
      }
    });
  });

  // 7. Lazy Satellite Maps
  var satLoader = null;
  function loadSatelliteEngine(cb) {
    if (window.zoirisInitSatellite) { cb(window.zoirisInitSatellite); return; }
    if (!satLoader) {
      satLoader = new Promise(function (resolve) {
        var sc = document.createElement("script");
        sc.src = "/assets/js/zoiris-satellite.js";
        sc.async = true;
        sc.onload = function () { resolve(window.zoirisInitSatellite || null); };
        sc.onerror = function () { resolve(null); };
        document.head.appendChild(sc);
      });
    }
    satLoader.then(function (api) { if (api) cb(api); });
  }

  document.querySelectorAll("[data-map-trigger]").forEach(function (btn) {
    function go() { loadSatelliteEngine(function (api) { api.city(btn); }); }
    btn.addEventListener("click", go);
    var box = btn.closest(".relative");
    if (box && "IntersectionObserver" in window) {
      var mio = new IntersectionObserver(function (entries) {
        if (entries[0] && entries[0].isIntersecting) { mio.disconnect(); go(); }
      }, { rootMargin: "260px 0px" });
      mio.observe(box);
    }
  });

  // 7b. Homepage Interactive 3D Multi-Region Satellite Map Explorer (#areas)
  var areasSec = document.getElementById("areas");
  var homeMapFrameHost = document.getElementById("z-home-map-stage");
  if (areasSec && homeMapFrameHost) {
    function mountHomeSat() {
      loadSatelliteEngine(function (api) { api.home(homeMapFrameHost, areasSec); });
    }
    if ("IntersectionObserver" in window) {
      var hio = new IntersectionObserver(function (entries) {
        if (entries[0] && entries[0].isIntersecting) { hio.disconnect(); mountHomeSat(); }
      }, { rootMargin: "260px 0px" });
      hio.observe(homeMapFrameHost);
    }
    var launchHomeBtn = document.getElementById("z-home-map-launch");
    if (launchHomeBtn) launchHomeBtn.addEventListener("click", mountHomeSat);

    var regionTabs = areasSec.querySelectorAll("[data-map-tab]");
    var regionPanels = areasSec.querySelectorAll("[data-map-panel]");
    regionTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var key = tab.getAttribute("data-map-tab");
        regionTabs.forEach(function (t) {
          var on = t === tab;
          t.setAttribute("aria-selected", on ? "true" : "false");
          t.className = on
            ? "rounded-2xl border border-[#4B39B8] bg-[#4B39B8] px-3.5 py-2.5 text-left text-xs font-semibold text-white shadow-sm transition-all"
            : "rounded-2xl border border-[#0D0F18]/12 bg-white px-3.5 py-2.5 text-left text-xs font-semibold text-[#090A14] transition-all hover:border-[#4B39B8]";
        });
        regionPanels.forEach(function (p) {
          p.hidden = p.getAttribute("data-map-panel") !== key;
        });
      });
    });
  }

  // 8. Interactive ZIP Code Coverage Checker (Homepage — matches #zip-check & #zip-checker)
  var zipSection = document.getElementById("zip-check") || document.getElementById("zip-checker");
  if (zipSection) {
    var zipInput = zipSection.querySelector("input");
    var zipForm = zipSection.querySelector("form");
    if (zipForm && zipInput) {
      var resBox = document.createElement("div");
      resBox.className = "mt-4 rounded-2xl border border-[#4B39B8]/25 bg-white p-4 text-left text-sm text-[#090A14] hidden";
      zipForm.parentNode.appendChild(resBox);
      zipForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var z = (zipInput.value || "").trim();
        resBox.classList.remove("hidden");
        if (!/^\d{5}$/.test(z)) {
          resBox.innerHTML = "<strong class='text-rose-700'>Please enter a valid 5-digit ZIP code.</strong>";
        } else if (VERIFIED_ZIPS[z]) {
          resBox.innerHTML = "<strong class='text-emerald-700'>Confirmed Service Area:</strong> ZIP <strong>" + z + " (" + VERIFIED_ZIPS[z] + ")</strong> is actively served by our local crews. <a href='/zip/" + z + "/' class='ml-1 font-semibold text-[#4B39B8] underline'>Open ZIP " + z + " Page →</a> · <a href='#quote' class='ml-1 font-semibold text-[#4B39B8] underline'>Request Estimate</a>";
        } else if (EXTRA_ZIPS[z]) {
          resBox.innerHTML = "<strong class='text-emerald-700'>Confirmed Service Area:</strong> ZIP <strong>" + z + " (" + EXTRA_ZIPS[z] + ")</strong> is actively served by our local crews. <a href='/zip/' class='ml-1 font-semibold text-[#4B39B8] underline'>Browse ZIP Directory →</a> · <a href='#quote' class='ml-1 font-semibold text-[#4B39B8] underline'>Request Estimate</a>";
        } else if (/^3[56]\d{3}$/.test(z)) {
          resBox.innerHTML = "<strong class='text-[#4B39B8]'>Alabama ZIP — Confirm Crew Availability:</strong> ZIP <strong>" + z + "</strong> is outside our core Mobile/Baldwin ZIP list. <a href='#quote' class='ml-1 font-semibold text-[#4B39B8] underline'>Submit an inquiry</a> or call <a href='tel:+12512202515' class='font-semibold underline'>(251) 220-2515</a>.";
        } else {
          resBox.innerHTML = "<strong>Outside Primary Gulf Coast Territory:</strong> Call <a href='tel:+12512202515' class='font-semibold text-[#4B39B8] underline'>(251) 220-2515</a> if you are coordinating an Alabama property.";
        }
      });
    }
  }

  // 8b. Staggered Scroll Choreography (Zero CLS)
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduceMotion && "IntersectionObserver" in window) {
    var vh = window.innerHeight || 800, revealTargets = [];
    document.querySelectorAll("main > section:not(#home):not(#top):not(#quote):not([aria-label='Service Highlights'])").forEach(function (sec) {
      var idx = 0;
      sec.querySelectorAll("h2, .grid > *, details.z-faq-details").forEach(function (el) {
        if (el.querySelector("#z-quote-form, #z-home-map-stage")) return;
        var r = el.getBoundingClientRect();
        if (r.top > vh * 0.96 && r.height > 0 && r.height < vh * 1.2) {
          el.classList.add("z-sr-pending"); if (idx % 4) el.classList.add("z-sr-d" + (idx % 4));
          revealTargets.push(el); idx++;
        }
      });
    });
    if (revealTargets.length) {
      var srio = new IntersectionObserver(function (entries) {
        entries.forEach(function (ent) { if (ent.isIntersecting) { ent.target.classList.add("z-sr-in"); ent.target.classList.remove("z-sr-pending"); srio.unobserve(ent.target); } });
      }, { rootMargin: "0px 0px -4% 0px", threshold: 0.05 });
      revealTargets.forEach(function (el) { srio.observe(el); });
    }
  }

  // 9. Interactive Editorial Craft Switcher (#gulf-coast-overview)
  var craftSec = document.getElementById("gulf-coast-overview");
  if (craftSec) {
    var craftTabs = craftSec.querySelectorAll("[data-craft-tab]");
    var craftPanels = craftSec.querySelectorAll("[data-craft-panel]");
    craftTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var idx = tab.getAttribute("data-craft-tab");
        craftTabs.forEach(function (t) {
          var on = t === tab;
          t.setAttribute("aria-selected", on ? "true" : "false");
          t.setAttribute("data-active", on ? "true" : "false");
        });
        craftPanels.forEach(function (p) {
          p.hidden = p.getAttribute("data-craft-panel") !== idx;
        });
      });
    });
  }

  // 9b. Interactive 01 / 02 / 03 Zoiris Standard Switcher (#standard)
  var stdSec = document.getElementById("standard");
  if (stdSec) {
    var STD_DATA = [
      {
        num: "01 / 03",
        badge: "Surface-Mindful Methods",
        kicker: "Detailed Residential Surfaces",
        title: "Care engineered for natural stone, glass & woodwork.",
        desc: "Every surface responds differently to humidity, coastal dust, and daily wear. Our crews pair non-abrasive microfiber techniques with surface-appropriate solutions to preserve marble, quartz, cabinetry, and glass clarity without harsh residue.",
        cap: "Architectural stone, glass & fixture precision"
      },
      {
        num: "02 / 03",
        badge: "Dedicated Pro Tools",
        kicker: "Professional Cleaning Equipment",
        title: "Color-coded textiles & HEPA filtration for every zone.",
        desc: "Kitchens, baths, and living areas never share the same cloths. We bring commercial-grade sealed HEPA vacuums, zone-separated microfiber systems, and gentle degreasers so dust and coastal grit leave your home for good.",
        cap: "Commercial tools & zone-separated textiles"
      },
      {
        num: "03 / 03",
        badge: "Consistent Walkthroughs",
        kicker: "Beautiful Finished Interiors",
        title: "Calm, spotless rooms ready to live and work in.",
        desc: "Before our team locks up, every room is checked against your custom scope — crisp lines, dry fixtures, fresh floors, and direct communication in English or Español whenever you want to adjust priorities.",
        cap: "Calm, livable clarity after every visit"
      }
    ];
    var slides = stdSec.querySelectorAll("[data-std-slide]");
    var bar = stdSec.querySelector("[data-std-bar]");
    var elNum = stdSec.querySelector("[data-std-count]");
    var elBadge = stdSec.querySelector("[data-std-badge]");
    var elKick = stdSec.querySelector("[data-std-kicker]");
    var elTitle = stdSec.querySelector("[data-std-title]");
    var elDesc = stdSec.querySelector("[data-std-desc]");
    var elMobCap = stdSec.querySelector("[data-std-mobcap]");
    function setStd(idx) {
      var d = STD_DATA[idx] || STD_DATA[0];
      slides.forEach(function (s) {
        var on = Number(s.getAttribute("data-std-slide")) === idx;
        s.style.opacity = on ? "1" : "0";
        s.style.zIndex = on ? "10" : "0";
        s.style.pointerEvents = on ? "auto" : "none";
      });
      if (bar) bar.style.transform = "scaleX(" + ((idx + 1) / 3).toFixed(4) + ")";
      if (elNum) elNum.textContent = d.num;
      if (elBadge) elBadge.textContent = d.badge;
      if (elKick) elKick.textContent = d.kicker;
      if (elTitle) elTitle.textContent = d.title;
      if (elDesc) elDesc.textContent = d.desc;
      if (elMobCap) elMobCap.textContent = d.cap;
      stdSec.querySelectorAll("[data-std-btn]").forEach(function (btn) {
        var on = Number(btn.getAttribute("data-std-btn")) === idx;
        if (btn.getAttribute("role") === "tab") {
          btn.setAttribute("aria-selected", on ? "true" : "false");
        } else {
          btn.setAttribute("aria-pressed", on ? "true" : "false");
        }
        btn.setAttribute("data-active", on ? "true" : "false");
      });
    }
    stdSec.querySelectorAll("[data-std-btn]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        setStd(Number(btn.getAttribute("data-std-btn") || 0));
      });
    });
    setStd(0);
  }

  // 10. Bilingual EN / ES Quick Switcher on Homepage
  var langBtns = document.querySelectorAll("[data-lang-switch]");
  if (langBtns.length) {
    var ES_MAP = {
      "Professional Cleaning Services": "Servicios Profesionales de Limpieza",
      "in Mobile, Alabama": "en Mobile, Alabama",
      "Request Your Estimate": "Solicita Tu Cotización",
      "Request Estimate": "Cotizar",
      "Explore Services": "Explorar Servicios"
    };
    var EN_MAP = {};
    for (var ek in ES_MAP) EN_MAP[ES_MAP[ek]] = ek;

    function applyLang(lang) {
      document.documentElement.lang = lang === "es" ? "es" : "en";
      langBtns.forEach(function (b) {
        var active = b.getAttribute("data-lang-switch") === lang;
        b.setAttribute("aria-pressed", active ? "true" : "false");
        if (active) {
          b.classList.add("bg-[#4835B5]", "text-white");
        } else {
          b.classList.remove("bg-[#4835B5]", "text-white");
        }
      });
      var dict = lang === "es" ? ES_MAP : EN_MAP;
      document.querySelectorAll("h1 span, a span").forEach(function (el) {
        var t = (el.textContent || "").trim();
        if (dict[t]) el.textContent = dict[t];
      });
    }
    langBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        applyLang(b.getAttribute("data-lang-switch"));
      });
    });
  }
})();
