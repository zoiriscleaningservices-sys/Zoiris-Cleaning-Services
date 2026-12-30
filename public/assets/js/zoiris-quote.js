/*! Zoiris Cleaning Services LLC — Integrated 3-Step Quote Concierge, Address Autocomplete & CAPTCHA */
(function () {
  "use strict";

  var form = document.getElementById("z-quote-form");
  if (!form) return;

  var firstEl = document.getElementById("zq-first");
  var lastEl = document.getElementById("zq-last");
  var phoneEl = document.getElementById("zq-phone");
  var emailEl = document.getElementById("zq-email");
  var consent1El = document.getElementById("zq-consent-1");
  var consent3El = document.getElementById("zq-consent");
  var svcEl = document.getElementById("zq-service");
  var svcTiles = form.querySelectorAll("[data-svc-tile]");
  var addrEl = document.getElementById("zq-address");
  var addrList = document.getElementById("zq-addr-list");
  var addrVerified = document.getElementById("zq-addr-verified");
  var zipEl = document.getElementById("zq-zip");
  var cityEl = document.getElementById("zq-city");
  var stateEl = document.getElementById("zq-state");
  var latEl = document.getElementById("zq-lat");
  var lonEl = document.getElementById("zq-lon");
  var bedsEl = document.getElementById("zq-beds");
  var bathsEl = document.getElementById("zq-baths");
  var sqftEl = document.getElementById("zq-sqft");
  var timeEl = document.getElementById("zq-timeline");
  var freqEl = document.getElementById("zq-freq");

  var stepCounter = document.getElementById("zq-step-counter");
  var progressFill = document.getElementById("zq-progress-fill");
  var panes = form.querySelectorAll("[data-pane]");
  var stepBtns = document.querySelectorAll("[data-step-jump]");

  var mapStage = document.getElementById("zq-map-stage");
  var mapFrame = document.getElementById("zq-map-frame");
  var mapUnlock = document.getElementById("zq-map-unlock");
  var mapAddrLabel = document.getElementById("zq-map-addr-label");
  var covTag = document.getElementById("zq-cov-tag");
  var lastMapUrl = "";
  var specChips = document.getElementById("zq-spec-chips");
  var revName = document.getElementById("zq-rev-name");
  var revContact = document.getElementById("zq-rev-contact");
  var revProperty = document.getElementById("zq-rev-property");

  var capWrap = document.getElementById("zq-captcha");
  var capBtn = document.getElementById("zq-captcha-btn");
  var capText = document.getElementById("zq-captcha-text");
  var statusBox = document.getElementById("zq-status");
  var submitBtn = document.getElementById("zq-submit");
  var submitLbl = submitBtn ? submitBtn.querySelector(".z-qf-submit-label") : null;
  var confBox = document.getElementById("zq-confirm");
  var resetBtn = document.getElementById("zq-reset-btn");

  var currentStep = 1;
  var pendingPartial = Promise.resolve();
  var liveStep2Timer = null;
  var partialSession = {
    contactId: "",
    opportunityId: "",
    partialTaskId: "",
    step1Captured: false,
    lastSig1: "",
    lastSig2: "",
    lastLive2Sig: "",
  };

  if (consent1El && consent3El) {
    consent1El.addEventListener("change", function () {
      consent3El.checked = consent1El.checked;
    });
    consent3El.addEventListener("change", function () {
      consent1El.checked = consent3El.checked;
    });
  }

  function isSmsOptedIn() {
    return Boolean((consent3El && consent3El.checked) || (consent1El && consent1El.checked));
  }

  function buildPartialPayload(stepNum, isSilent) {
    var fn = firstEl ? firstEl.value.trim() : "";
    var ln = lastEl ? lastEl.value.trim() : "";
    var ph = phoneEl ? phoneEl.value.trim() : "";
    var em = emailEl ? emailEl.value.trim() : "";
    var svc = svcEl ? svcEl.value.trim() : "";
    var addr = composeFullAddress();
    var size = composeSpaceSize();
    var when = timeEl ? timeEl.value.trim() : "";
    var freq = freqEl ? freqEl.value.trim() : "";
    return {
      step: stepNum,
      silent: Boolean(isSilent),
      firstName: fn,
      lastName: ln,
      fullName: [fn, ln].filter(Boolean).join(" "),
      phone: ph,
      email: em,
      smsConsent: isSmsOptedIn(),
      service: stepNum >= 2 ? svc : "",
      serviceAddress: stepNum >= 2 ? addr : "",
      spaceSize: stepNum >= 2 ? size : "",
      timeline: stepNum >= 2 ? when : "",
      frequency: stepNum >= 2 ? freq : "",
      contactId: partialSession.contactId,
      opportunityId: partialSession.opportunityId,
      partialTaskId: partialSession.partialTaskId,
      website_url: (document.getElementById("zq-website") && document.getElementById("zq-website").value) || "",
      pageUrl: window.location.href,
      citySlug: pageMeta.city_slug,
      language: document.documentElement.lang === "es" ? "Spanish" : "English",
    };
  }

  function syncPartialLead(stepNum, isSilent) {
    var partialUrl = form.getAttribute("data-partial-url");
    if (!partialUrl) return Promise.resolve();
    var fn = firstEl ? firstEl.value.trim() : "";
    var ph = phoneEl ? phoneEl.value.trim() : "";
    if (fn.length < 2 || !isRealUSPhone(ph)) return Promise.resolve();

    var p0 = buildPartialPayload(stepNum, isSilent);
    var sig = stepNum === 1
      ? [p0.firstName, p0.lastName, p0.phone, p0.email, p0.smsConsent].join("|")
      : [p0.firstName, p0.lastName, p0.phone, p0.email, p0.smsConsent, p0.service, p0.serviceAddress, p0.spaceSize, p0.timeline, p0.frequency].join("|");

    if (stepNum === 1) {
      if (sig === partialSession.lastSig1) return pendingPartial;
      partialSession.lastSig1 = sig;
      partialSession.step1Captured = true;
    } else if (isSilent) {
      if (!partialSession.step1Captured) return Promise.resolve();
      if (!p0.service && !p0.serviceAddress && !p0.spaceSize && !p0.timeline && !p0.frequency) return Promise.resolve();
      if (sig === partialSession.lastLive2Sig) return pendingPartial;
      partialSession.lastLive2Sig = sig;
    } else {
      if (sig === partialSession.lastSig2) return pendingPartial;
      partialSession.lastSig2 = sig;
      partialSession.lastLive2Sig = sig;
    }

    var sendNow = function () {
      var payload = buildPartialPayload(stepNum, isSilent);
      var postOnce = function () {
        return fetch(partialUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify(payload),
          keepalive: true,
        }).then(function (r) {
          if (!r.ok) throw new Error("HTTP " + r.status);
          return r.json();
        });
      };

      return postOnce()
        .catch(function () { return postOnce(); })
        .then(function (d) {
          if (!d || !d.ok) return;
          if (d.contactId) partialSession.contactId = d.contactId;
          if (d.opportunityId) partialSession.opportunityId = d.opportunityId;
          if (d.partialTaskId) partialSession.partialTaskId = d.partialTaskId;
        })
        .catch(function () {});
    };

    pendingPartial = pendingPartial.then(sendNow, sendNow);
    return pendingPartial;
  }

  // Real-time detail-by-detail Step 2 CRM sync as fields are filled out (debounced 1.2s)
  function scheduleLiveStep2Sync() {
    if (!partialSession.step1Captured) return;
    clearTimeout(liveStep2Timer);
    liveStep2Timer = setTimeout(function () {
      syncPartialLead(2, true);
    }, 1200);
  }

  // Flush any unsaved Step 2 details immediately if visitor leaves or closes the page
  function flushStep2OnLeave() {
    if (!partialSession.step1Captured || currentStep !== 2) return;
    var partialUrl = form.getAttribute("data-partial-url");
    if (!partialUrl) return;
    var payload = buildPartialPayload(2, true);
    if (!payload.service && !payload.serviceAddress && !payload.spaceSize && !payload.timeline && !payload.frequency) return;
    var sig = [payload.firstName, payload.lastName, payload.phone, payload.email, payload.smsConsent, payload.service, payload.serviceAddress, payload.spaceSize, payload.timeline, payload.frequency].join("|");
    if (sig === partialSession.lastLive2Sig) return;
    partialSession.lastLive2Sig = sig;
    try {
      fetch(partialUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload),
        keepalive: true,
      }).catch(function () {});
    } catch (_) {}
  }
  window.addEventListener("pagehide", flushStep2OnLeave);
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden") flushStep2OnLeave();
  });

  var pageMeta = document.body
    ? {
        city_slug: document.body.getAttribute("data-city-slug") || "",
        service_slug: (document.body.getAttribute("data-service-slug") || "").toLowerCase(),
      }
    : { city_slug: "", service_slug: "" };

  function syncServiceTiles(val) {
    svcTiles.forEach(function (t) {
      t.setAttribute("aria-pressed", t.getAttribute("data-svc-tile") === val ? "true" : "false");
    });
  }

  var presetOpt = svcEl && pageMeta.service_slug
    ? svcEl.querySelector('option[data-slug="' + pageMeta.service_slug + '"]')
    : null;
  if (presetOpt) {
    svcEl.value = presetOpt.value;
    syncServiceTiles(presetOpt.value);
  }

  svcTiles.forEach(function (tile) {
    tile.addEventListener("click", function () {
      fireStart();
      var v = tile.getAttribute("data-svc-tile");
      if (svcEl) svcEl.value = v;
      syncServiceTiles(v);
      hideStatus();
      scheduleLiveStep2Sync();
    });
  });
  if (svcEl) {
    svcEl.addEventListener("change", function () {
      fireStart();
      syncServiceTiles(svcEl.value);
      scheduleLiveStep2Sync();
    });
  }

  // Tactile Bedroom / Bathroom +/- Counters
  var counterState = {};
  form.querySelectorAll("[data-counter]").forEach(function (wrap) {
    var targetId = wrap.getAttribute("data-counter");
    var unit = wrap.getAttribute("data-unit") || "";
    var minV = Number(wrap.getAttribute("data-min") || 0);
    var maxV = Number(wrap.getAttribute("data-max") || 8);
    var valEl = wrap.querySelector(".z-qf-cnt-val");
    var hid = document.getElementById(targetId);
    counterState[targetId] = 0;

    function renderCnt() {
      var n = counterState[targetId];
      if (valEl) valEl.textContent = n === 0 ? "—" : (n === maxV ? n + "+" : String(n));
      if (hid) hid.value = n === 0 ? "" : (n === maxV ? n + "+ " + unit + "s" : n + " " + unit + (n === 1 ? "" : "s"));
    }
    wrap.querySelectorAll("[data-delta]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        fireStart();
        var d = Number(btn.getAttribute("data-delta") || 0);
        counterState[targetId] = Math.max(minV, Math.min(maxV, counterState[targetId] + d));
        renderCnt();
        scheduleLiveStep2Sync();
      });
    });
    wrap._reset = function () { counterState[targetId] = 0; renderCnt(); };
  });

  function fireStart() { if (typeof window.zoirisFormStart === "function") window.zoirisFormStart(); }
  function fireSubmit() { if (typeof window.zoirisFormSubmit === "function") window.zoirisFormSubmit(); }
  function hideStatus() { if (statusBox) statusBox.hidden = true; }
  function showErr(msg) {
    if (!statusBox) return;
    statusBox.hidden = false;
    statusBox.className = "z-qf-status z-qf-status--err";
    statusBox.textContent = msg;
  }

  // Live US Phone Formatter + Strict Real NANP Validator
  function formatUSPhone(val) {
    var d = String(val || "").replace(/\D/g, "");
    if (d.length === 11 && d.charAt(0) === "1") d = d.slice(1);
    d = d.slice(0, 10);
    if (d.length <= 3) return d.length ? "(" + d : "";
    if (d.length <= 6) return "(" + d.slice(0, 3) + ") " + d.slice(3);
    return "(" + d.slice(0, 3) + ") " + d.slice(3, 6) + "-" + d.slice(6);
  }
  function isRealUSPhone(val) {
    var d = String(val || "").replace(/\D/g, "");
    if (d.length === 11 && d.charAt(0) === "1") d = d.slice(1);
    if (d.length !== 10) return false;
    if (d[0] === "0" || d[0] === "1" || d[3] === "0" || d[3] === "1") return false;
    if (/^(\d)\1{9}$/.test(d) || d === "1234567890") return false;
    if (d.slice(3, 6) === "555" && /^01\d\d$/.test(d.slice(6))) return false;
    return true;
  }
  if (phoneEl) {
    phoneEl.addEventListener("input", function () {
      var digits = phoneEl.value.replace(/\D/g, "");
      if (digits.length > 0) phoneEl.value = formatUSPhone(phoneEl.value);
    });
  }

  // 1-Tap Timing & Frequency Chips
  form.querySelectorAll("[data-pill-target]").forEach(function (grp) {
    var hid = document.getElementById(grp.getAttribute("data-pill-target"));
    grp.querySelectorAll("[data-pill-val]").forEach(function (p) {
      p.addEventListener("click", function () {
        fireStart();
        var on = p.getAttribute("aria-pressed") === "true";
        grp.querySelectorAll("[data-pill-val]").forEach(function (x) { x.setAttribute("aria-pressed", "false"); });
        p.setAttribute("aria-pressed", on ? "false" : "true");
        if (hid) hid.value = on ? "" : p.getAttribute("data-pill-val");
        scheduleLiveStep2Sync();
      });
    });
  });

  // Live Nearby Address Autocomplete (Biased to Mobile & Baldwin County, AL)
  var addrTimer = null;
  var addrSeq = 0;

  function closeAddrList() {
    if (addrList) { addrList.hidden = true; addrList.innerHTML = ""; }
    if (addrEl) addrEl.setAttribute("aria-expanded", "false");
  }

  function formatPhotonFeature(f) {
    var p = (f && f.properties) || {};
    var g = (f && f.geometry && f.geometry.coordinates) || [];
    var street = [p.housenumber, p.street].filter(Boolean).join(" ").trim() || p.name || "";
    var city = p.city || p.town || p.village || p.locality || p.county || "";
    var state = p.state === "Alabama" ? "AL" : (p.state || "AL");
    var zip = p.postcode || "";
    if (!street && !city) return null;
    var sub = [city, state].filter(Boolean).join(", ");
    return {
      street: street || city,
      city: city,
      state: state.length > 2 && state.toLowerCase() === "alabama" ? "AL" : state,
      zip: zip,
      sub: sub,
      full: [street, sub + (zip ? " " + zip : "")].filter(Boolean).join(", "),
      lat: g.length >= 2 ? String(g[1]) : "",
      lon: g.length >= 2 ? String(g[0]) : "",
    };
  }

  function applySelectedAddress(item) {
    if (!item) return;
    if (addrEl) addrEl.value = item.street;
    if (cityEl) cityEl.value = item.city || "";
    if (stateEl) stateEl.value = item.state || "AL";
    if (zipEl && item.zip) zipEl.value = item.zip;
    if (latEl) latEl.value = item.lat || "";
    if (lonEl) lonEl.value = item.lon || "";
    if (addrVerified) {
      addrVerified.hidden = false;
      addrVerified.textContent = "Confirmed · " + item.full;
    }
    closeAddrList();
    scheduleLiveStep2Sync();
  }

  function renderAddrSuggestions(items) {
    if (!addrList || !items.length) { closeAddrList(); return; }
    addrList.innerHTML = "";
    items.forEach(function (item) {
      var li = document.createElement("li");
      li.setAttribute("role", "option");
      li.className = "z-qf-addr-opt";
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "z-qf-addr-btn";
      btn.innerHTML =
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" class="z-qf-addr-opt-ico" aria-hidden="true"><path d="M12 21s-6-5.6-6-10.5a6 6 0 1 1 12 0C18 15.4 12 21 12 21z"></path><circle cx="12" cy="10.5" r="2.2"></circle></svg>' +
        '<span class="z-qf-addr-body"><strong></strong><small></small></span>' +
        (item.zip ? '<span class="z-qf-addr-zip"></span>' : "");
      btn.querySelector("strong").textContent = item.street;
      btn.querySelector("small").textContent = item.sub || "Mobile & Baldwin County, AL";
      if (item.zip) btn.querySelector(".z-qf-addr-zip").textContent = item.zip;
      btn.addEventListener("mousedown", function (e) { e.preventDefault(); applySelectedAddress(item); });
      btn.addEventListener("click", function () { applySelectedAddress(item); });
      li.appendChild(btn);
      addrList.appendChild(li);
    });
    addrList.hidden = false;
    if (addrEl) addrEl.setAttribute("aria-expanded", "true");
  }

  function fetchAddressSuggestions(q) {
    var seq = ++addrSeq;
    var query = /\b(al|alabama|365\d\d|366\d\d)\b/i.test(q) ? q : q + " AL";
    var url =
      "https://photon.komoot.io/api/?q=" +
      encodeURIComponent(query) +
      "&lat=30.6954&lon=-88.0399&limit=6&lang=en";
    fetch(url, { headers: { Accept: "application/json" } })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        if (seq !== addrSeq) return;
        var seen = {}, list = [];
        ((data && data.features) || []).forEach(function (f) {
          var item = formatPhotonFeature(f);
          if (!item) return;
          var key = (item.street + "|" + item.sub + "|" + item.zip).toLowerCase();
          if (seen[key]) return;
          seen[key] = true;
          list.push(item);
        });
        list.sort(function (a, b) {
          var aAl = /\b(al|alabama|365|366)\b/i.test(a.sub + " " + a.zip) ? 0 : 1;
          var bAl = /\b(al|alabama|365|366)\b/i.test(b.sub + " " + b.zip) ? 0 : 1;
          return aAl - bAl;
        });
        renderAddrSuggestions(list.slice(0, 5));
      })
      .catch(function () { closeAddrList(); });
  }

  if (addrEl) {
    addrEl.addEventListener("input", function () {
      if (latEl) latEl.value = "";
      if (lonEl) lonEl.value = "";
      if (addrVerified) addrVerified.hidden = true;
      var v = addrEl.value.trim();
      clearTimeout(addrTimer);
      if (v.length >= 4) scheduleLiveStep2Sync();
      if (v.length < 3) { closeAddrList(); return; }
      addrTimer = setTimeout(function () { fetchAddressSuggestions(v); }, 200);
    });
    addrEl.addEventListener("keydown", function (e) { if (e.key === "Escape") closeAddrList(); });
    document.addEventListener("click", function (e) {
      if (addrList && !addrList.hidden && !e.target.closest(".z-qf-addr-wrap")) closeAddrList();
    });
  }
  if (zipEl) zipEl.addEventListener("input", scheduleLiveStep2Sync);
  if (sqftEl) sqftEl.addEventListener("input", scheduleLiveStep2Sync);

  function composeFullAddress() {
    var st = addrEl ? addrEl.value.trim() : "";
    var ct = cityEl ? cityEl.value.trim() : "";
    var sta = stateEl ? stateEl.value.trim() : "AL";
    var zp = zipEl ? zipEl.value.trim() : "";
    if (!st && !zp) return "";
    if (st && ct && st.toLowerCase().indexOf(ct.toLowerCase()) === -1) {
      return st + ", " + ct + (sta ? ", " + sta : "") + (zp ? " " + zp : "");
    }
    if (st && zp && st.indexOf(zp) === -1) return st + ", AL " + zp;
    return st || ("AL " + zp);
  }

  function composeSpaceSize() {
    var beds = bedsEl ? bedsEl.value.trim() : "";
    var baths = bathsEl ? bathsEl.value.trim() : "";
    var sqft = sqftEl ? sqftEl.value.trim() : "";
    var roomStr = [beds, baths].filter(Boolean).join(" / ");
    var sqftStr = sqft ? (/sq/i.test(sqft) ? sqft : sqft + " sq ft") : "";
    return [roomStr, sqftStr].filter(Boolean).join(" - ");
  }

  function validateStep1() {
    var fn = firstEl ? firstEl.value.trim() : "";
    var ln = lastEl ? lastEl.value.trim() : "";
    var ph = phoneEl ? phoneEl.value.trim() : "";
    var em = emailEl ? emailEl.value.trim() : "";
    if (fn.length < 2) { showErr("Please enter your first name."); if (firstEl) firstEl.focus(); return false; }
    if (ln.length < 1) { showErr("Please enter your last name."); if (lastEl) lastEl.focus(); return false; }
    if (!isRealUSPhone(ph)) { showErr("Please enter a valid 10-digit US phone number."); if (phoneEl) phoneEl.focus(); return false; }
    if (em && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em)) { showErr("Please enter a valid email address (or leave it blank)."); if (emailEl) emailEl.focus(); return false; }
    return true;
  }

  function validateStep2() {
    var svc = svcEl ? svcEl.value.trim() : "";
    var addr = composeFullAddress();
    if (!svc) { showErr("Please select a cleaning service above."); return false; }
    if (addr.length < 4) { showErr("Please enter your property address (or tap a nearby match)."); if (addrEl) addrEl.focus(); return false; }
    return true;
  }

  function populateReviewStep() {
    var fullName = [firstEl.value.trim(), lastEl.value.trim()].filter(Boolean).join(" ");
    var phone = phoneEl.value.trim();
    var email = emailEl.value.trim();
    var fullAddr = composeFullAddress();
    var svc = svcEl.value.trim();
    var beds = bedsEl ? bedsEl.value.trim() : "";
    var baths = bathsEl ? bathsEl.value.trim() : "";
    var sqft = sqftEl ? sqftEl.value.trim() : "";
    var when = timeEl ? timeEl.value.trim() : "";
    var freq = freqEl ? freqEl.value.trim() : "";
    var zp = zipEl ? zipEl.value.trim() : "";

    if (revName) revName.textContent = fullName;
    if (revContact) revContact.textContent = [phone, email].filter(Boolean).join(" · ");
    if (revProperty) revProperty.textContent = svc;
    if (mapAddrLabel) mapAddrLabel.textContent = fullAddr || "Mobile & Baldwin County, AL";
    if (covTag) {
      covTag.textContent = /^36[56]\d\d$/.test(zp)
        ? "Confirmed Zoiris Service Area · ZIP " + zp
        : "Mobile & Baldwin County Service Area";
    }

    // Load crisp aerial satellite location map (no Street View / first-person)
    if (mapFrame) {
      var qText = fullAddr || "Mobile, AL";
      var hasHouseNum = /^\d+\s/.test(qText);
      var zoom = hasHouseNum ? 19 : 16;
      var targetQuery = hasHouseNum
        ? qText
        : (latEl && lonEl && latEl.value && lonEl.value ? (latEl.value + "," + lonEl.value) : qText);
      var nextMapUrl =
        "https://maps.google.com/maps?q=" +
        encodeURIComponent(targetQuery) +
        "&t=k&z=" +
        zoom +
        "&ie=UTF8&iwloc=&output=embed";
      if (nextMapUrl !== lastMapUrl) {
        lastMapUrl = nextMapUrl;
        mapFrame.setAttribute("src", nextMapUrl);
      }
      if (mapStage) mapStage.setAttribute("data-interactive", "false");
      if (mapUnlock) {
        mapUnlock.setAttribute("aria-pressed", "false");
        mapUnlock.textContent = "Explore Map";
      }
    }

    if (specChips) {
      specChips.innerHTML = "";
      var tags = [
        beds,
        baths,
        sqft ? (/sq/i.test(sqft) ? sqft : sqft + " sq ft") : "",
        when ? when : "",
        freq,
      ].filter(Boolean);
      tags.forEach(function (t) {
        var sp = document.createElement("span");
        sp.className = "z-qf-spec-chip";
        sp.textContent = t;
        specChips.appendChild(sp);
      });
      specChips.hidden = tags.length === 0;
    }
  }

  function goToStep(step) {
    hideStatus();
    closeAddrList();
    currentStep = step;

    panes.forEach(function (p) {
      p.hidden = Number(p.getAttribute("data-pane")) !== step;
    });
    if (stepCounter) stepCounter.textContent = "0" + step + " / 03";
    if (progressFill) progressFill.style.width = (step === 1 ? "33.33%" : step === 2 ? "66.66%" : "100%");

    document.querySelectorAll(".z-qf-step").forEach(function (b) {
      var n = Number(b.getAttribute("data-step-jump"));
      b.setAttribute("data-active", n === step ? "true" : "false");
      b.setAttribute("data-done", n < step ? "true" : "false");
      if (n === step) b.setAttribute("aria-current", "step");
      else b.removeAttribute("aria-current");
    });

    if (step === 3) populateReviewStep();

    // Gentle mobile anchor lock ONLY if top of card drifted off-screen (prevents jarring jumps!)
    var card = document.getElementById("z-quote-card");
    if (card) {
      var rect = card.getBoundingClientRect();
      if (rect.top < 64 || rect.top > window.innerHeight * 0.5) {
        var y = rect.top + (window.scrollY || window.pageYOffset || 0) - 82;
        window.scrollTo({ top: Math.max(0, y), behavior: "smooth" });
      }
    }
  }

  var next1 = document.getElementById("zq-next-1");
  var back2 = document.getElementById("zq-back-2");
  var next2 = document.getElementById("zq-next-2");
  var back3 = document.getElementById("zq-back-3");

  if (next1) next1.addEventListener("click", function () { fireStart(); if (validateStep1()) { syncPartialLead(1); goToStep(2); } });
  if (back2) back2.addEventListener("click", function () { goToStep(1); });
  if (next2) next2.addEventListener("click", function () { fireStart(); if (validateStep2()) { syncPartialLead(2); goToStep(3); } });
  if (back3) back3.addEventListener("click", function () { goToStep(2); });

  if (mapUnlock && mapStage) {
    mapUnlock.addEventListener("click", function () {
      var next = mapStage.getAttribute("data-interactive") !== "true";
      mapStage.setAttribute("data-interactive", next ? "true" : "false");
      mapUnlock.setAttribute("aria-pressed", next ? "true" : "false");
      mapUnlock.textContent = next ? "Lock Scroll" : "Explore Map";
    });
  }

  stepBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = Number(btn.getAttribute("data-step-jump"));
      if (target < currentStep) { goToStep(target); return; }
      if (target === 2 && validateStep1()) { syncPartialLead(1); goToStep(2); }
      if (target === 3 && validateStep1() && validateStep2()) { syncPartialLead(2); goToStep(3); }
    });
  });

  // Real Server-Signed SHA-256 Proof-of-Work CAPTCHA
  var solvedCaptcha = null;
  var solving = false;

  function setCaptchaState(state, label) {
    if (capWrap) capWrap.setAttribute("data-state", state);
    if (capBtn) capBtn.setAttribute("aria-pressed", state === "verified" ? "true" : "false");
    if (capText) capText.textContent = label;
  }
  function hexFromBuffer(buf) {
    var bytes = new Uint8Array(buf), out = "";
    for (var i = 0; i < bytes.length; i++) {
      var h = bytes[i].toString(16);
      out += h.length === 1 ? "0" + h : h;
    }
    return out;
  }
  async function solveChallenge(ch) {
    var enc = new TextEncoder();
    var maxN = Number(ch.maxnumber || 18000);
    var saltPrefix = ch.salt + ":";
    var target = String(ch.challenge || "");
    for (var n = 0; n <= maxN; n++) {
      var digest = await window.crypto.subtle.digest("SHA-256", enc.encode(saltPrefix + n));
      if (hexFromBuffer(digest) === target) return n;
      if (n % 800 === 0) await new Promise(function (r) { setTimeout(r, 0); });
    }
    return -1;
  }
  async function runCaptchaVerification() {
    if (solving || (solvedCaptcha && Date.now() < solvedCaptcha.expiresAt - 15000)) return;
    fireStart();
    solving = true;
    solvedCaptcha = null;
    hideStatus();
    setCaptchaState("verifying", "Verifying you are human…");
    try {
      var url = form.getAttribute("data-challenge-url");
      var r = await fetch(url, { method: "GET", headers: { Accept: "application/json" } });
      var ch = await r.json();
      if (!r.ok || !ch || !ch.ok || !ch.challenge) throw new Error("Challenge unavailable");
      var num = await solveChallenge(ch);
      if (num < 0) throw new Error("Verification could not complete");
      solvedCaptcha = {
        salt: ch.salt,
        challenge: ch.challenge,
        issuedAt: ch.issuedAt,
        expiresAt: ch.expiresAt,
        signature: ch.signature,
        number: num,
      };
      setCaptchaState("verified", "Verified human");
    } catch (_) {
      solvedCaptcha = null;
      setCaptchaState("error", "Tap again to verify");
      showErr("Verification interrupted — please tap the human check box again.");
    } finally {
      solving = false;
    }
  }
  if (capBtn) capBtn.addEventListener("click", runCaptchaVerification);

  function resetCaptchaUI() {
    solvedCaptcha = null;
    solving = false;
    setCaptchaState("idle", "Verify you are human *");
  }

  if (resetBtn && confBox) {
    resetBtn.addEventListener("click", function () {
      confBox.hidden = true;
      form.hidden = false;
      resetCaptchaUI();
      goToStep(1);
    });
  }

  form.addEventListener("focusin", fireStart);
  form.addEventListener("input", fireStart, { passive: true });

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    fireStart();
    if (!validateStep1()) { goToStep(1); return; }
    if (!validateStep2()) { goToStep(2); return; }
    if (!solvedCaptcha || Date.now() >= solvedCaptcha.expiresAt) {
      return showErr("Please tap the 'Verify you are human' CAPTCHA box before submitting.");
    }

    var fullName = [firstEl.value.trim(), lastEl.value.trim()].filter(Boolean).join(" ");
    var payload = {
      service: svcEl.value.trim(),
      fullName: fullName,
      phone: phoneEl.value.trim(),
      email: emailEl.value.trim(),
      serviceAddress: composeFullAddress(),
      spaceSize: composeSpaceSize(),
      bedsBaths: [bedsEl.value.trim(), bathsEl.value.trim()].filter(Boolean).join(" / "),
      approxSqFt: sqftEl.value.trim(),
      timeline: timeEl ? timeEl.value.trim() : "",
      frequency: freqEl ? freqEl.value.trim() : "",
      smsConsent: isSmsOptedIn(),
      website_url: (document.getElementById("zq-website") && document.getElementById("zq-website").value) || "",
      pageUrl: window.location.href,
      citySlug: pageMeta.city_slug,
      language: document.documentElement.lang === "es" ? "Spanish" : "English",
      contactId: partialSession.contactId,
      opportunityId: partialSession.opportunityId,
      partialTaskId: partialSession.partialTaskId,
      captcha: solvedCaptcha,
    };

    if (submitBtn) submitBtn.disabled = true;
    if (submitLbl) submitLbl.textContent = "Sending…";
    hideStatus();

    var waitStepSync = Promise.race([
      pendingPartial,
      new Promise(function (resolve) { setTimeout(resolve, 1500); }),
    ]);

    waitStepSync.then(function () {
      payload.contactId = partialSession.contactId;
      payload.opportunityId = partialSession.opportunityId;
      payload.partialTaskId = partialSession.partialTaskId;
      return fetch(form.getAttribute("action"), {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload),
      });
    })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, status: r.status, data: d }; }); })
      .then(function (res) {
        if (res.ok && res.data && res.data.ok) {
          fireSubmit();
          if (confBox) {
            var tEl = document.getElementById("zq-confirm-title");
            var sEl = document.getElementById("zq-confirm-sub");
            var uEl = document.getElementById("zq-confirm-steps");
            if (tEl) tEl.textContent = "You're All Set, " + firstEl.value.trim() + "!";
            if (sEl) sEl.textContent = res.data.message || "We received your personalized quote request.";
            if (uEl) {
              uEl.innerHTML = "";
              [
                "✓ Your " + payload.service + " request for " + payload.serviceAddress + " is with our Zoiris team",
                res.data.aurora && res.data.aurora.smsSent
                  ? "✓ Aurora just sent a personalized message to " + payload.phone
                  : "✓ A team member will reach out to " + payload.phone + " shortly",
                "✓ Reply anytime or call (251) 220-2515 if you prefer to speak directly",
              ].forEach(function (line) {
                var li = document.createElement("li");
                li.textContent = line;
                uEl.appendChild(li);
              });
            }
            form.hidden = true;
            confBox.hidden = false;
          }
          form.reset();
          if (cityEl) cityEl.value = "";
          if (latEl) latEl.value = "";
          if (lonEl) lonEl.value = "";
          if (addrVerified) addrVerified.hidden = true;
          lastMapUrl = "";
          if (mapFrame) mapFrame.setAttribute("src", "about:blank");
          partialSession = { contactId: "", opportunityId: "", partialTaskId: "", step1Captured: false, lastSig1: "", lastSig2: "", lastLive2Sig: "" };
          form.querySelectorAll("[data-counter]").forEach(function (w) { if (w._reset) w._reset(); });
          form.querySelectorAll("[data-pill-val]").forEach(function (x) { x.setAttribute("aria-pressed", "false"); });
          if (timeEl) timeEl.value = "";
          if (freqEl) freqEl.value = "";
          syncServiceTiles(presetOpt ? presetOpt.value : "");
          if (presetOpt) svcEl.value = presetOpt.value;
          resetCaptchaUI();
        } else {
          if (res.status === 403) resetCaptchaUI();
          showErr((res.data && res.data.error) || "We could not submit your request right now. Please call (251) 220-2515 directly.");
        }
      })
      .catch(function () {
        showErr("Connection interrupted. Please try again or call (251) 220-2515 directly.");
      })
      .finally(function () {
        if (submitBtn) submitBtn.disabled = false;
        if (submitLbl) submitLbl.textContent = "Request My Personalized Quote →";
      });
  });
})();
