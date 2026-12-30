/*! Zoiris Cleaning Services LLC — Compact Quote Form & Cryptographic Anti-Spam CAPTCHA */
(function () {
  "use strict";

  var form = document.getElementById("z-quote-form");
  if (!form) return;

  var svcSel = document.getElementById("zq-service");
  var phoneInput = document.getElementById("zq-phone");
  var capWrap = document.getElementById("zq-captcha");
  var capBtn = document.getElementById("zq-captcha-btn");
  var capText = document.getElementById("zq-captcha-text");
  var statusBox = document.getElementById("zq-status");
  var submitBtn = document.getElementById("zq-submit");
  var submitLbl = submitBtn ? submitBtn.querySelector(".z-qf-submit-label") : null;
  var confBox = document.getElementById("zq-confirm");
  var resetBtn = document.getElementById("zq-reset-btn");

  var pageMeta = document.body
    ? {
        city_slug: document.body.getAttribute("data-city-slug") || "",
        service_slug: (document.body.getAttribute("data-service-slug") || "").toLowerCase(),
      }
    : { city_slug: "", service_slug: "" };

  var presetOpt = svcSel && pageMeta.service_slug
    ? svcSel.querySelector('option[data-slug="' + pageMeta.service_slug + '"]')
    : null;
  if (presetOpt) svcSel.value = presetOpt.value;

  function fireStart() {
    if (typeof window.zoirisFormStart === "function") window.zoirisFormStart();
  }
  function fireSubmit() {
    if (typeof window.zoirisFormSubmit === "function") window.zoirisFormSubmit();
  }

  function showErr(msg) {
    if (!statusBox) return;
    statusBox.hidden = false;
    statusBox.className = "z-qf-status z-qf-status--err";
    statusBox.textContent = msg;
  }

  // Live US Phone Number Auto-Formatter: (251) 555-0123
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

  if (phoneInput) {
    phoneInput.addEventListener("input", function () {
      var digits = phoneInput.value.replace(/\D/g, "");
      if (digits.length > 0) phoneInput.value = formatUSPhone(phoneInput.value);
    });
  }

  // 1-Tap Timing & Frequency Pill Toggles
  form.querySelectorAll("[data-pill-target]").forEach(function (grp) {
    var hid = document.getElementById(grp.getAttribute("data-pill-target"));
    grp.querySelectorAll("[data-pill-val]").forEach(function (p) {
      p.addEventListener("click", function () {
        fireStart();
        var on = p.getAttribute("aria-pressed") === "true";
        grp.querySelectorAll("[data-pill-val]").forEach(function (x) {
          x.setAttribute("aria-pressed", "false");
        });
        p.setAttribute("aria-pressed", on ? "false" : "true");
        if (hid) hid.value = on ? "" : p.getAttribute("data-pill-val");
      });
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
    var bytes = new Uint8Array(buf);
    var out = "";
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
    if (statusBox) statusBox.hidden = true;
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

  if (capBtn) {
    capBtn.addEventListener("click", function () {
      runCaptchaVerification();
    });
  }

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
    });
  }

  form.addEventListener("focusin", fireStart);
  form.addEventListener("input", fireStart, { passive: true });

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    fireStart();

    var fd = new FormData(form);
    var g = function (k) { return String(fd.get(k) || "").trim(); };
    var payload = {
      service: g("service"),
      fullName: g("fullName"),
      phone: g("phone"),
      email: g("email"),
      serviceAddress: g("serviceAddress"),
      spaceSize: g("spaceSize"),
      timeline: g("timeline"),
      frequency: g("frequency"),
      smsConsent: !!fd.get("smsConsent"),
      website_url: g("website_url"),
      pageUrl: window.location.href,
      citySlug: pageMeta.city_slug,
      language: document.documentElement.lang === "es" ? "Spanish" : "English",
      captcha: solvedCaptcha,
    };

    if (!payload.service) return showErr("Please choose the cleaning service you are looking for.");
    if (payload.fullName.length < 2) return showErr("Please enter your full name.");
    if (!isRealUSPhone(payload.phone)) return showErr("Please enter a valid 10-digit US phone number.");
    if (payload.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(payload.email)) {
      return showErr("Please enter a valid email address (or leave it blank).");
    }
    if (!solvedCaptcha || Date.now() >= solvedCaptcha.expiresAt) {
      return showErr("Please tap the 'Verify you are human' CAPTCHA box before submitting.");
    }

    if (submitBtn) submitBtn.disabled = true;
    if (submitLbl) submitLbl.textContent = "Sending…";
    if (statusBox) statusBox.hidden = true;

    fetch(form.getAttribute("action"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(payload),
    })
      .then(function (r) {
        return r.json().then(function (d) { return { ok: r.ok, status: r.status, data: d }; });
      })
      .then(function (res) {
        if (res.ok && res.data && res.data.ok) {
          fireSubmit();
          if (confBox) {
            var tEl = document.getElementById("zq-confirm-title");
            var sEl = document.getElementById("zq-confirm-sub");
            var uEl = document.getElementById("zq-confirm-steps");
            if (tEl) tEl.textContent = "You're All Set, " + payload.fullName.split(" ")[0] + "!";
            if (sEl) sEl.textContent = res.data.message || "We received your personalized quote request.";
            if (uEl) {
              uEl.innerHTML = "";
              [
                "✓ Your " + payload.service + " request is with our Zoiris team",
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
          form.querySelectorAll("[data-pill-val]").forEach(function (x) { x.setAttribute("aria-pressed", "false"); });
          form.querySelectorAll('input[type="hidden"]').forEach(function (h) { h.value = ""; });
          if (presetOpt) svcSel.value = presetOpt.value;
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
        if (submitLbl) submitLbl.textContent = "Get my free quote →";
      });
  });
})();
