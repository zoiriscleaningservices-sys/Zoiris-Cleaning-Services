/*! Zoiris Cleaning Services LLC - Progressive UI & Privacy-Safe GA4 Conversion Engine */
(function () {
  "use strict";

  var VERIFIED_ZIPS = {
    "36602": "Downtown Mobile, AL",
    "36603": "Mobile, AL",
    "36604": "Midtown Mobile, AL",
    "36605": "Mobile, AL",
    "36606": "Midtown / Mobile, AL",
    "36607": "Midtown Mobile, AL",
    "36608": "Spring Hill / West Mobile, AL",
    "36609": "West Mobile, AL",
    "36610": "Mobile, AL",
    "36611": "Chickasaw / North Mobile, AL",
    "36612": "Mobile, AL",
    "36613": "Eight Mile / Semmes Corridor, AL",
    "36617": "Mobile, AL",
    "36618": "Mobile, AL",
    "36619": "Tillmans Corner / Mobile, AL",
    "36693": "Mobile, AL",
    "36695": "West Mobile, AL",
    "36526": "Daphne, AL",
    "36527": "Spanish Fort, AL",
    "36528": "Dauphin Island, AL",
    "36532": "Fairhope, AL",
    "36533": "Fairhope, AL",
    "36535": "Foley, AL",
    "36541": "Grand Bay, AL",
    "36542": "Gulf Shores / Fort Morgan, AL",
    "36544": "Irvington / Grand Bay Corridor, AL",
    "36551": "Loxley / Eastern Shore Corridor, AL",
    "36559": "Montrose, AL",
    "36561": "Orange Beach, AL",
    "36564": "Point Clear, AL",
    "36567": "Robertsdale / Central Baldwin, AL",
    "36568": "Saint Elmo / Grand Bay Corridor, AL",
    "36571": "Saraland, AL",
    "36572": "Satsuma, AL",
    "36575": "Semmes, AL",
    "36576": "Silverhill / Fairhope Corridor, AL",
    "36582": "Theodore, AL"
  };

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

  // 2. Delegated Click Conversion Tracking (Zero PII)
  document.addEventListener("click", function (ev) {
    var link = ev.target && ev.target.closest ? ev.target.closest("a") : null;
    if (!link) return;
    var href = (link.getAttribute("href") || "").trim();
    var loc = link.getAttribute("data-cta-loc") || (link.closest("header") ? "header" : link.closest("footer") ? "footer" : link.closest("#z-mobile-cta-bar") ? "mobile_sticky_bar" : link.closest("#quote") ? "quote_section" : "body");
    var lower = href.toLowerCase();

    if (lower.indexOf("tel:") === 0) {
      trackConversion("click_to_call", { cta_location: loc });
    } else if (lower.indexOf("sms:") === 0) {
      trackConversion("click_to_text", { cta_location: loc });
    } else if (lower.indexOf("wa.me") !== -1 || lower.indexOf("whatsapp") !== -1) {
      trackConversion("whatsapp_click", { cta_location: loc });
    } else if (lower.indexOf("mailto:") === 0) {
      trackConversion("email_click", { cta_location: loc });
    } else if (href.indexOf("#quote") !== -1) {
      trackConversion("quote_request", { cta_location: loc });
      mountLeadConnector();
    }
  }, { passive: true });

  // 3. LeadConnector Form Mount + form_start & form_submit Tracking
  var lcMounted = false;
  var formStarted = false;
  function fireFormStart() {
    if (formStarted) return;
    formStarted = true;
    trackConversion("form_start", { form_id: "m3o0woPsEENXRbsLsiGM" });
  }

  function mountLeadConnector() {
    if (lcMounted) return;
    var container = document.getElementById("z-lc-mount");
    if (!container) return;
    lcMounted = true;

    if (!container.querySelector("iframe")) {
      var iframe = document.createElement("iframe");
      var src = "https://api.leadconnectorhq.com/widget/form/m3o0woPsEENXRbsLsiGM";
      iframe.src = src;
      iframe.id = "inline-m3o0woPsEENXRbsLsiGM";
      iframe.title = "Zoiris Cleaning Services Official Website Estimate Form";
      iframe.setAttribute("data-layout", "{'id':'INLINE'}");
      iframe.setAttribute("data-trigger-type", "alwaysShow");
      iframe.setAttribute("data-activation-type", "alwaysActivated");
      iframe.setAttribute("data-deactivation-type", "neverDeactivate");
      iframe.setAttribute("data-form-name", "Website form");
      iframe.setAttribute("data-height", "680");
      iframe.setAttribute("data-layout-iframe-id", "inline-m3o0woPsEENXRbsLsiGM");
      iframe.setAttribute("data-form-id", "m3o0woPsEENXRbsLsiGM");
      iframe.style.width = "100%";
      iframe.style.minHeight = "680px";
      iframe.style.border = "none";
      iframe.style.borderRadius = "12px";
      container.innerHTML = "";
      container.appendChild(iframe);
    }

    if (!document.querySelector('script[data-zoiris-lc="true"]')) {
      var s = document.createElement("script");
      s.src = "https://link.msgsndr.com/js/form_embed.js";
      s.async = true;
      s.setAttribute("data-zoiris-lc", "true");
      document.body.appendChild(s);
    }
  }

  var quoteSec = document.getElementById("quote");
  if (quoteSec) {
    if (window.location.hash === "#quote") {
      mountLeadConnector();
    } else if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        if (entries[0] && entries[0].isIntersecting) {
          io.disconnect();
          mountLeadConnector();
        }
      }, { rootMargin: "450px 0px" });
      io.observe(quoteSec);
    } else {
      setTimeout(mountLeadConnector, 1500);
    }
    quoteSec.addEventListener("pointerdown", fireFormStart, { passive: true });
    quoteSec.addEventListener("focusin", fireFormStart);
  }

  // Detect focus handoff into LeadConnector iframe as form_start
  window.addEventListener("blur", function () {
    var active = document.activeElement;
    if (active && active.tagName === "IFRAME" && active.id === "inline-m3o0woPsEENXRbsLsiGM") {
      fireFormStart();
    }
  });

  // Listen for LeadConnector postMessage submission signal (zero PII extracted)
  var formSubmitted = false;
  window.addEventListener("message", function (ev) {
    if (!ev.origin || (ev.origin.indexOf("leadconnectorhq.com") === -1 && ev.origin.indexOf("msgsndr.com") === -1)) {
      return;
    }
    var d = ev.data;
    var rawStr = typeof d === "string" ? d : "";
    try { if (typeof d === "object" && d !== null) rawStr = JSON.stringify(d); } catch (_) {}
    if (!formSubmitted && /submit|thank|completed|form-submit|set-sticky-contacts/i.test(rawStr)) {
      if (/set-sticky-contacts|form.*submit|submitted/i.test(rawStr)) {
        formSubmitted = true;
        fireFormStart();
        trackConversion("form_submit", { form_id: "m3o0woPsEENXRbsLsiGM" });
      }
    }
  });

  // 4. Header Scroll Glassmorphism & Top Progress Bar (rAF-throttled, zero startup forced reflow)
  var navPill = document.getElementById("z-primary-nav");
  var headerEl = document.getElementById("z-site-header");
  var progressBar = document.getElementById("z-scroll-progress");
  var scrollTicking = false;
  var headerScrolled = false;
  function applyScroll() {
    scrollTicking = false;
    var y = window.scrollY || window.pageYOffset || 0;
    if (progressBar) {
      if (y <= 0) {
        progressBar.style.transform = "scaleX(0)";
      } else {
        var maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        var pct = Math.min(1, Math.max(0, y / maxScroll));
        progressBar.style.transform = "scaleX(" + pct.toFixed(4) + ")";
      }
    }
    if (!navPill || !headerEl) return;
    var wantScrolled = y > 32;
    if (wantScrolled === headerScrolled) return;
    headerScrolled = wantScrolled;
    if (wantScrolled) {
      headerEl.classList.remove("py-4", "sm:py-6");
      headerEl.classList.add("py-2.5", "sm:py-3");
      navPill.className = "flex items-center justify-between gap-2 rounded-full transition-colors duration-300 border border-white/15 bg-[#090A14]/88 px-3.5 py-2 text-white shadow-[0_18px_46px_-18px_rgba(0,0,0,0.65)] backdrop-blur-xl sm:px-5";
    } else {
      headerEl.classList.add("py-4", "sm:py-6");
      headerEl.classList.remove("py-2.5", "sm:py-3");
      navPill.className = "flex items-center justify-between gap-2 rounded-full transition-colors duration-300 border border-transparent bg-transparent px-1 py-1 text-white sm:px-2";
    }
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
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setDrawer(false);
  });

  // 6. Progressive FAQ Button Accordions (works for both harvested SSR button accordions & <details>)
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

  // 7. Interactive Click-to-Load Aerial Satellite Map (0 KB upfront cost!)
  document.querySelectorAll("[data-map-trigger]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var lat = btn.getAttribute("data-lat") || "30.6954";
      var lng = btn.getAttribute("data-lng") || "-88.0399";
      var box = btn.closest(".relative");
      if (!box) return;
      var mapIframe = document.createElement("iframe");
      mapIframe.title = "Interactive Aerial Satellite Map of Service Territory";
      mapIframe.src = "https://maps.google.com/maps?q=" + encodeURIComponent(lat + "," + lng) + "&t=k&z=13&ie=UTF8&iwloc=&output=embed";
      mapIframe.style.width = "100%";
      mapIframe.style.height = "100%";
      mapIframe.style.border = "0";
      mapIframe.loading = "lazy";
      mapIframe.referrerPolicy = "no-referrer-when-downgrade";
      box.innerHTML = "";
      box.appendChild(mapIframe);
    });
  });

  // 8. Interactive ZIP Code Coverage Checker (Homepage)
  var zipSection = document.getElementById("zip-checker");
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
          resBox.innerHTML = "<strong class='text-emerald-700'>Confirmed Primary Service Area:</strong> ZIP <strong>" + z + " (" + VERIFIED_ZIPS[z] + ")</strong> is actively served by our local crews. <a href='#quote' class='ml-1 font-semibold text-[#4B39B8] underline'>Request your custom estimate →</a>";
        } else if (/^3[56]\d{3}$/.test(z)) {
          resBox.innerHTML = "<strong class='text-[#4B39B8]'>Alabama ZIP — Confirm Crew Availability:</strong> ZIP <strong>" + z + "</strong> is outside our daily core Mobile/Baldwin list. <a href='#quote' class='ml-1 font-semibold text-[#4B39B8] underline'>Submit an inquiry</a> or call <a href='tel:+12512202515' class='font-semibold underline'>(251) 220-2515</a>.";
        } else {
          resBox.innerHTML = "<strong>Outside Primary Gulf Coast Territory:</strong> Call <a href='tel:+12512202515' class='font-semibold text-[#4B39B8] underline'>(251) 220-2515</a> if you are coordinating an Alabama property.";
        }
      });
    }
  }

  // 9. Interactive Before/After Kitchen Comparison Slider (#transformation & /Gallery/)
  document.querySelectorAll("#transformation").forEach(function (sec) {
    var slider = sec.querySelector('.compare[role="slider"]');
    if (!slider) return;
    var beam = slider.querySelector(".compare-beam");
    var seam = slider.querySelector(".compare-seam");
    var clipBox = slider.querySelector('[style*="clip-path"]');
    var presetBtns = sec.querySelectorAll("button");

    function setPct(p) {
      var clamped = Math.max(4, Math.min(96, p));
      if (beam) beam.style.left = clamped + "%";
      if (seam) seam.style.left = clamped + "%";
      if (clipBox) clipBox.style.clipPath = "inset(0 " + (100 - clamped).toFixed(2) + "% 0 0)";
      slider.setAttribute("aria-valuenow", String(Math.round(clamped)));
      slider.setAttribute("aria-valuetext", Math.round(clamped) + "% After");
    }

    function updateFromClientX(clientX) {
      var rect = slider.getBoundingClientRect();
      if (!rect.width) return;
      setPct(((clientX - rect.left) / rect.width) * 100);
    }

    var dragging = false;
    slider.addEventListener("pointerdown", function (e) {
      dragging = true;
      if (slider.setPointerCapture) { try { slider.setPointerCapture(e.pointerId); } catch (_) {} }
      updateFromClientX(e.clientX);
    });
    slider.addEventListener("pointermove", function (e) {
      if (dragging) updateFromClientX(e.clientX);
    });
    slider.addEventListener("pointerup", function () { dragging = false; });
    slider.addEventListener("pointercancel", function () { dragging = false; });
    slider.addEventListener("keydown", function (e) {
      var cur = parseFloat(slider.getAttribute("aria-valuenow") || "50");
      if (e.key === "ArrowLeft") { e.preventDefault(); setPct(cur - 5); }
      if (e.key === "ArrowRight") { e.preventDefault(); setPct(cur + 5); }
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var label = (btn.textContent || "").trim().toLowerCase();
        if (label.indexOf("before") !== -1 || label.indexOf("antes") !== -1) setPct(8);
        else if (label.indexOf("50") !== -1) setPct(50);
        else if (label.indexOf("after") !== -1 || label.indexOf("despu") !== -1) setPct(92);
        presetBtns.forEach(function (b) {
          var active = (b === btn);
          b.className = active
            ? "rounded-full px-4 py-1.5 text-xs font-semibold transition-all bg-[#090A14] text-white"
            : "rounded-full px-4 py-1.5 text-xs font-semibold transition-all text-[#4C5166] hover:text-[#0D0F18]";
        });
      });
    });
  });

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
          b.classList.add("bg-gradient-to-r", "from-[#4B39B8]", "to-[#00A8FF]", "text-white");
        } else {
          b.classList.remove("bg-gradient-to-r", "from-[#4B39B8]", "to-[#00A8FF]");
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
