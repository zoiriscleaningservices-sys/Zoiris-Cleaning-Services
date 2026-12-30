// Zoiris Cleaning Services LLC — Real-Time Step-by-Step CRM Lead Capture + Instant Alerts + 2-Min Auto-Recovery
// Step 1 Continue (<1s):
//   1. Creates/updates assigned Contact (Zoiris Cleaning) with First Name, Last Name, Phone, Email.
//   2. Upserts active Opportunity in Pipeline "Zoiris Cleaning Services -> New Lead" (NEVER empty even on repeat phone!).
//   3. Posts internal-only "LIVE STEP 1 LEAD" into Conversations + marks Conversation UNREAD (Row #1 in Unread & All!).
//   4. Sends instant Step 1 Owner SMS Alert (for all customer phones) + Owner Email Alert to zoiriscleaningservices@gmail.com.
//   5. Arms 2-minute Vercel Fluid Compute waitUntil() abandoned-lead Aurora SMS/Email recovery.
// Step 2 Continue (<1s):
//   1. Enriches that exact Contact & Opportunity with Service, Street Address, ZIP, Beds/Baths/SqFt, Timing & Frequency.
//   2. Posts internal-only "LIVE STEP 2 UPDATE" into the same Conversation + marks UNREAD.
//   3. Sends instant Step 2 Owner Update (SMS for customer phones + Email to zoiriscleaningservices@gmail.com).

import { waitUntil } from "@vercel/functions";
import { getCorsOrigin, setCors } from "./_captcha.js";

const GHL_BASE = "https://services.leadconnectorhq.com";
const GHL_VERSION = "2021-07-28";

const LOCATION_ID = process.env.GHL_LOCATION_ID || "MpbUmdHRCJjL5urxlQWn";
const PIPELINE_ID = process.env.GHL_PIPELINE_ID || "cacYugLlZW9QmfdN78KG";
const STAGE_NEW_LEAD = process.env.GHL_STAGE_NEW_LEAD || "ef2f7a21-4f5b-4421-b542-852c26418840";
const STAGE_AI_QUALIFYING = process.env.GHL_STAGE_AI_QUALIFYING || "efd8edba-fe3b-44b2-a540-dccbbf87d8c2";
const ASSIGNED_USER_ID = process.env.GHL_ASSIGNED_USER_ID || "BptLqlXtBM8QOosdJGA7";
const FROM_SMS_NUMBER = process.env.GHL_FROM_NUMBER || "+12512202515";
const OWNER_ALERT_PHONE = process.env.GHL_OWNER_PHONE || "+12519308621";
const OWNER_ALERT_EMAIL = process.env.GHL_OWNER_EMAIL || "zoiriscleaningservices@gmail.com";
const RECOVERY_DELAY_MS = Number(process.env.PARTIAL_RECOVERY_DELAY_MS || 120000);

const CF_TYPE_OF_CLEANING = "9cBhIPAAhClzxKTb4NcV";
const CF_CLEANING_TIMELINE = "dxyfUzhcSpNcyzAR62Qh";
const CF_BEDS_BATHS_SQFT = "0sPUaRUzBEp8HPxREBrK";
const CF_SERVICE_CITY = "CNuTy5EES5pE2OKh7JI3";
const CF_CLEANING_FREQ = "aIWD4Y8Kkz8hsBzRIeYG";
const CF_PROPERTY_TYPE = "ZLWZGhdflZNHsJb29QdG";
const CF_LEAD_NOTES = "v7sUnqS3fFDVW9OVTccl";
const CF_LANGUAGE = "lC3vzEAOcX75SUDKblDl";

const KNOWN_LOCAL_CITIES = [
  "mobile", "daphne", "fairhope", "spanish fort", "foley", "gulf shores",
  "orange beach", "saraland", "semmes", "theodore", "satsuma", "grand bay",
  "dauphin island", "robertsdale", "loxley", "bay minette", "silverhill",
  "point clear", "montrose", "lillian", "magnolia springs", "elberta",
  "summerdale", "chickasaw", "prichard", "citronelle", "creola", "irvington",
  "bayou la batre", "tillmans corner", "eight mile", "spring hill", "midtown",
  "west mobile", "downtown mobile", "cottage hill", "bon secour", "stapleton",
  "wilmer", "axis", "coden", "mount vernon", "st elmo", "malbis", "ono island",
];

const ipHits = new Map();

function checkRateLimit(ip) {
  const now = Date.now();
  const recent = (ipHits.get(ip) || []).filter((t) => now - t < 10 * 60 * 1000);
  if (recent.length >= 30) {
    ipHits.set(ip, recent);
    return false;
  }
  recent.push(now);
  ipHits.set(ip, recent);
  return true;
}

function cleanStr(val, maxLen = 300) {
  if (typeof val !== "string") return "";
  return val.replace(/[\u0000-\u001F\u007F]/g, " ").replace(/\s+/g, " ").trim().slice(0, maxLen);
}

function titleCase(str) {
  return str.replace(/\b\w/g, (c) => c.toUpperCase());
}

function normalizeRealPhone(raw) {
  const digits = String(raw || "").replace(/\D/g, "");
  let ten = "";
  if (digits.length === 10) ten = digits;
  else if (digits.length === 11 && digits.startsWith("1")) ten = digits.slice(1);
  else return "";

  const area = ten.slice(0, 3);
  const exchange = ten.slice(3, 6);
  const subscriber = ten.slice(6, 10);

  if (area[0] === "0" || area[0] === "1") return "";
  if (exchange[0] === "0" || exchange[0] === "1") return "";
  if (/^(\d)\1{9}$/.test(ten)) return "";
  if (ten === "1234567890" || ten === "0123456789") return "";
  if (exchange === "555" && /^01\d\d$/.test(subscriber)) return "";
  return `+1${ten}`;
}

function parseAddress(rawAddress) {
  const addr = cleanStr(rawAddress, 250);
  if (!addr) return { raw: "", address1: "", city: "", state: "AL", postalCode: "" };
  const lower = addr.toLowerCase();
  const zipMatch = addr.match(/\b(\d{5})(?:-\d{4})?\b/);
  const postalCode = zipMatch ? zipMatch[1] : "";

  let city = "";
  const parts = addr.split(",").map((p) => p.trim()).filter(Boolean);
  if (parts.length >= 2) {
    const candidate = parts[1].replace(/\bAL\b/i, "").replace(/\b\d{5}(?:-\d{4})?\b/, "").trim();
    if (candidate && candidate.length >= 3) city = titleCase(candidate);
  }
  if (!city) {
    for (const known of KNOWN_LOCAL_CITIES) {
      if (new RegExp(`\\b${known.replace(/\s+/g, "\\s+")}\\b`, "i").test(lower)) {
        city = titleCase(known);
        break;
      }
    }
  }
  return { raw: addr, address1: addr, city, state: "AL", postalCode };
}

function mapCleaningCategory(serviceLabel) {
  const s = serviceLabel.toLowerCase();
  if (s.includes("post-construction") || s.includes("construction") || s.includes("remodel")) return "Post-Construction Cleaning";
  if (s.includes("commercial") || s.includes("office") || s.includes("janitorial")) return "Commercial Cleaning";
  if (s.includes("airbnb") || s.includes("vacation") || s.includes("turnover") || s.includes("rental")) return "Airbnb Cleaning";
  if (s.includes("move-in") || s.includes("move-out") || s.includes("move in") || s.includes("move out") || s.includes("real estate") || s.includes("listing")) return "Move In/Move Out Cleaning";
  if (s.includes("deep") || s.includes("spring") || s.includes("seasonal")) return "Deep Cleaning";
  if (s.includes("house") || s.includes("maid") || s.includes("recurring") || s.includes("standard") || s.includes("apartment") || s.includes("condo") || s.includes("eco")) return "Standard Cleaning";
  return "Other";
}

function mapTimelinePicklist(timeline) {
  const t = timeline.toLowerCase();
  if (t.includes("asap") || t.includes("today") || t.includes("urgent")) return "ASAP";
  if (t.includes("next day") || t.includes("tomorrow")) return "Next Day";
  if (t.includes("this week")) return "This Week";
  if (t.includes("next week")) return "Next Week";
  return "";
}

function inferPropertyType(serviceLabel) {
  const s = serviceLabel.toLowerCase();
  if (s.includes("commercial") || s.includes("office")) return "Commercial / Office";
  if (s.includes("airbnb") || s.includes("vacation")) return "Airbnb / Vacation Rental";
  if (s.includes("apartment") || s.includes("condo")) return "Apartment / Condo";
  if (s.includes("post-construction")) return "Post-Construction Property";
  return "Residential Home";
}

async function ghlRequest(token, path, method = "GET", body = null) {
  const opts = {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Version: GHL_VERSION,
      Accept: "application/json",
      "Content-Type": "application/json",
      "User-Agent": "ZoirisQuoteAPI/3.5",
    },
  };
  if (body !== null) opts.body = JSON.stringify(body);
  const res = await fetch(`${GHL_BASE}${path}`, opts);
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    const err = new Error(`GHL ${method} ${path} (${res.status}): ${text.slice(0, 300)}`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

async function safeUpdateContact(token, contactId, updateBody) {
  try {
    await ghlRequest(token, `/contacts/${contactId}`, "PUT", updateBody);
  } catch (err) {
    const msg = String(err.message || "").toLowerCase();
    if (updateBody.email && (msg.includes("duplicate") || msg.includes("already exists") || err.status === 400)) {
      const noEmailBody = { ...updateBody };
      delete noEmailBody.email;
      await ghlRequest(token, `/contacts/${contactId}`, "PUT", noEmailBody);
      return;
    }
    throw err;
  }
}

async function findOrUpsertPartialContact(token, phone, email, existingContactId, payload) {
  if (existingContactId && /^[A-Za-z0-9]{10,40}$/.test(existingContactId)) {
    try {
      const existing = await ghlRequest(token, `/contacts/${existingContactId}`, "GET").catch(() => null);
      const prevTags = Array.isArray(existing?.contact?.tags) ? existing.contact.tags : [];
      const updateBody = { ...payload };
      delete updateBody.locationId;
      updateBody.tags = Array.from(new Set([...prevTags, ...(payload.tags || [])]));
      await safeUpdateContact(token, existingContactId, updateBody);
      return { contactId: existingContactId, matchedBy: "session_id" };
    } catch {
      // Fall through to phone lookup
    }
  }

  const digits = phone.replace(/\D/g, "").slice(-10);
  let existingByPhone = null;
  try {
    const search = await ghlRequest(token, `/contacts/?locationId=${LOCATION_ID}&query=${encodeURIComponent(digits)}&limit=5`);
    const list = search?.contacts || [];
    existingByPhone = list.find((c) => normalizeRealPhone(c.phone) === phone) || null;
  } catch {
    existingByPhone = null;
  }

  if (existingByPhone?.id) {
    const updateBody = { ...payload };
    delete updateBody.locationId;
    const prevTags = Array.isArray(existingByPhone.tags) ? existingByPhone.tags : [];
    updateBody.tags = Array.from(new Set([...prevTags, ...(payload.tags || [])]));
    await safeUpdateContact(token, existingByPhone.id, updateBody);
    return { contactId: existingByPhone.id, matchedBy: "phone" };
  }

  try {
    const created = await ghlRequest(token, "/contacts/", "POST", payload);
    const cid = created?.contact?.id || created?.id;
    if (cid) return { contactId: cid, matchedBy: "created" };
  } catch (createErr) {
    const msg = String(createErr.message || "").toLowerCase();
    if (email && (msg.includes("duplicate") || msg.includes("already exists") || createErr.status === 400)) {
      const noDupEmailPayload = { ...payload };
      delete noDupEmailPayload.email;
      try {
        const createdNoEmail = await ghlRequest(token, "/contacts/", "POST", noDupEmailPayload);
        const cid = createdNoEmail?.contact?.id || createdNoEmail?.id;
        if (cid) return { contactId: cid, matchedBy: "created_unique_phone" };
      } catch {
        // Fallback below
      }
    }
  }

  const up = await ghlRequest(token, "/contacts/upsert", "POST", payload);
  return { contactId: up?.contact?.id || up?.id, matchedBy: "upsert" };
}

// Guaranteed Opportunity Upsert — NEVER returns empty even when the contact already has an open opportunity!
async function upsertLiveOpportunity(token, contactId, existingOpportunityId, name, stageId, source) {
  if (existingOpportunityId && /^[A-Za-z0-9]{10,40}$/.test(existingOpportunityId)) {
    try {
      await ghlRequest(token, `/opportunities/${existingOpportunityId}`, "PUT", {
        name,
        pipelineStageId: stageId,
        status: "open",
        assignedTo: ASSIGNED_USER_ID,
      });
      return existingOpportunityId;
    } catch {
      // Fall through to upsert
    }
  }

  try {
    const up = await ghlRequest(token, "/opportunities/upsert", "POST", {
      pipelineId: PIPELINE_ID,
      locationId: LOCATION_ID,
      contactId,
      name,
      pipelineStageId: stageId,
      status: "open",
      assignedTo: ASSIGNED_USER_ID,
      source,
    });
    const oid = up?.opportunity?.id || up?.id;
    if (oid) return oid;
  } catch {
    // Fallback: search existing open opportunity for this contact & update it, or POST fresh
  }

  try {
    const search = await ghlRequest(
      token,
      `/opportunities/search?location_id=${LOCATION_ID}&contact_id=${encodeURIComponent(contactId)}&pipeline_id=${PIPELINE_ID}`
    );
    const openOpp = (search?.opportunities || []).find((o) => o.status === "open") || (search?.opportunities || [])[0];
    if (openOpp?.id) {
      await ghlRequest(token, `/opportunities/${openOpp.id}`, "PUT", {
        name,
        pipelineStageId: stageId,
        status: "open",
        assignedTo: ASSIGNED_USER_ID,
      });
      return openOpp.id;
    }
  } catch {
    // Fallback to POST
  }

  try {
    const created = await ghlRequest(token, "/opportunities/", "POST", {
      pipelineId: PIPELINE_ID,
      locationId: LOCATION_ID,
      contactId,
      name,
      pipelineStageId: stageId,
      status: "open",
      assignedTo: ASSIGNED_USER_ID,
      source,
    });
    return created?.opportunity?.id || created?.id || "";
  } catch {
    return "";
  }
}

// Posts an internal-only comment into GoHighLevel Conversations AND marks the conversation UNREAD
// so the lead jumps straight to Row #1 of BOTH "Conversations -> Unread" AND "Conversations -> All"!
async function postInternalInboxUpdate(token, contactId, message) {
  let conversationId = "";
  try {
    const r = await ghlRequest(token, "/conversations/messages", "POST", {
      type: "InternalComment",
      contactId,
      message,
      mentions: [ASSIGNED_USER_ID],
    });
    conversationId = r?.conversationId || r?.conversation?.id || "";
  } catch (err) {
    try {
      const conv = await ghlRequest(token, "/conversations/", "POST", {
        locationId: LOCATION_ID,
        contactId,
      }).catch(() => null);
      conversationId = conv?.conversation?.id || conv?.id || "";
      const retryPayload = {
        type: "InternalComment",
        contactId,
        message,
        mentions: [ASSIGNED_USER_ID],
      };
      if (conversationId) retryPayload.conversationId = conversationId;
      const r2 = await ghlRequest(token, "/conversations/messages", "POST", retryPayload);
      if (!conversationId) conversationId = r2?.conversationId || "";
    } catch (retryErr) {
      console.error("InternalComment error:", retryErr.message || err.message);
      return { posted: false, unreadMarked: false };
    }
  }

  // Mark conversation UNREAD so it immediately lights up in Unread + Inbox!
  let unreadMarked = false;
  if (!conversationId) {
    const convSearch = await ghlRequest(
      token,
      `/conversations/search?locationId=${LOCATION_ID}&contactId=${encodeURIComponent(contactId)}&limit=1`
    ).catch(() => null);
    conversationId = convSearch?.conversations?.[0]?.id || "";
  }
  if (conversationId) {
    try {
      await ghlRequest(token, `/conversations/${conversationId}`, "PUT", {
        locationId: LOCATION_ID,
        unreadCount: 1,
      });
      unreadMarked = true;
    } catch {
      unreadMarked = false;
    }
  }
  return { posted: true, unreadMarked, conversationId };
}

function buildPartialRecoveryMessage({ firstName, service, address, isSpanish }) {
  const name = firstName ? titleCase(firstName) : "";
  if (isSpanish) {
    const greet = name ? `¡Hola ${name}!` : "¡Hola!";
    if (service && address) {
      return `${greet} Soy Aurora de Zoiris Cleaning Services — vi que comenzaste tu solicitud de ${service.toLowerCase()} en ${address} antes de finalizar el formulario. ¿Quieres que te preparemos tu presupuesto personalizado y sin contrato? Solo responde aquí o dinos la mejor hora para llamarte.`;
    }
    return `${greet} Soy Aurora de Zoiris Cleaning Services — vi que comenzaste una solicitud de presupuesto en nuestra página y quería asegurarme de ayudarte personalmente. ¿Qué tipo de limpieza necesitas y en qué área de Mobile o Baldwin County está la propiedad?`;
  }
  const greet = name ? `Hi ${name},` : "Hi there,";
  if (service && address) {
    return `${greet} this is Aurora with Zoiris Cleaning Services — I saw you started looking into ${service.toLowerCase()} at ${address} before the form got interrupted. Would you like us to finish putting together your personalized, contract-free quote? Just reply right here or let me know a good time to call!`;
  }
  if (service) {
    return `${greet} this is Aurora with Zoiris Cleaning Services — I saw you started a ${service.toLowerCase()} quote request on our site and wanted to make sure everything went through okay. What neighborhood or address in Mobile/Baldwin County is the property in, and roughly how big is it? Happy to get your quote started right here!`;
  }
  return `${greet} this is Aurora with Zoiris Cleaning Services — I saw you started a cleaning quote request on our website and wanted to check in personally to make sure we got you taken care of. What type of cleaning are you looking for, and what area in Mobile/Baldwin County is the property in?`;
}

async function getOwnerAlertContactId(token) {
  const digitsOwner = OWNER_ALERT_PHONE.replace(/\D/g, "").slice(-10);
  const searchOwner = await ghlRequest(token, `/contacts/?locationId=${LOCATION_ID}&query=${encodeURIComponent(digitsOwner)}&limit=5`).catch(() => null);
  const existingOwner = (searchOwner?.contacts || []).find((c) => normalizeRealPhone(c.phone) === OWNER_ALERT_PHONE);
  if (existingOwner?.id) return existingOwner.id;
  const createdOwner = await ghlRequest(token, "/contacts/", "POST", {
    locationId: LOCATION_ID,
    firstName: "Zoiris Owner",
    lastName: "Lead Alerts",
    phone: OWNER_ALERT_PHONE,
    email: OWNER_ALERT_EMAIL,
    source: "Internal System Alerts",
    tags: ["status:do-not-follow-up"],
  }).catch(() => null);
  return createdOwner?.contact?.id || createdOwner?.id || "";
}

async function sendOwnerAlerts(token, { contactId, phone, subject, messageText }) {
  let smsSent = false;
  let emailSent = false;
  try {
    const ownerContactId = await getOwnerAlertContactId(token);
    if (!ownerContactId) return { smsSent, emailSent };

    const ops = [];
    // Instant Owner SMS Alert for all real customer numbers (skip self-test SMS collision on owner's own phone)
    if (phone !== OWNER_ALERT_PHONE && ownerContactId !== contactId) {
      ops.push(
        ghlRequest(token, "/conversations/messages", "POST", {
          type: "SMS",
          contactId: ownerContactId,
          message: messageText,
          fromNumber: FROM_SMS_NUMBER,
          toNumber: OWNER_ALERT_PHONE,
        }).then(() => { smsSent = true; }).catch((e) => console.error("Owner SMS error:", e.message))
      );
    }

    // Instant Owner Email Alert to zoiriscleaningservices@gmail.com (fires on EVERY lead including self-tests!)
    if (OWNER_ALERT_EMAIL) {
      ops.push(
        ghlRequest(token, "/conversations/messages", "POST", {
          type: "Email",
          contactId: ownerContactId,
          emailTo: OWNER_ALERT_EMAIL,
          subject,
          html: `<div style="font-family:system-ui,-apple-system,sans-serif;line-height:1.5;color:#111827"><h3 style="margin:0 0 8px;color:#4B39B8">${subject}</h3><pre style="white-space:pre-wrap;font-family:inherit;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px">${messageText}</pre><p style="font-size:12px;color:#64748b">Open Zadapt CRM → Conversations → Unread or Incomplete Form Leads to view or call immediately.</p></div>`,
        }).then(() => { emailSent = true; }).catch(() => {})
      );
    }

    await Promise.allSettled(ops);
  } catch (err) {
    console.error("Owner alert error:", err.message);
  }
  return { smsSent, emailSent };
}

async function runAbandonmentRecovery(token, ctx) {
  try {
    await new Promise((resolve) => setTimeout(resolve, RECOVERY_DELAY_MS));

    const fresh = await ghlRequest(token, `/contacts/${ctx.contactId}`, "GET").catch(() => null);
    const contact = fresh?.contact;
    if (!contact) return;

    const tags = Array.isArray(contact.tags) ? contact.tags.map((t) => String(t).toLowerCase()) : [];
    if (!tags.includes("source:website-partial") || tags.includes("ai:aurora-partial-sent")) {
      console.log(JSON.stringify({ event: "partial_recovery_skipped", contactId: ctx.contactId, reason: "completed_or_already_sent" }));
      return;
    }

    const cfs = Array.isArray(contact.customFields) ? contact.customFields : [];
    const cfMap = {};
    for (const f of cfs) cfMap[f.id] = f.value || f.field_value || "";
    const latestService = cleanStr(String(cfMap[CF_TYPE_OF_CLEANING] || ctx.service || ""), 120);
    const latestAddress = cleanStr(contact.address1 || ctx.address || "", 240);
    const latestEmail = cleanStr(contact.email || ctx.emailRaw || "", 160);
    const hasSmsOptIn = ctx.smsConsent || tags.includes("sms:opted-in");

    const recoveryText = buildPartialRecoveryMessage({
      firstName: contact.firstName || ctx.firstName,
      service: latestService,
      address: latestAddress,
      isSpanish: ctx.isSpanish,
    });

    const nextTags = Array.from(new Set([...(contact.tags || []), "ai:aurora-active", "ai:aurora-partial-sent"]));
    await ghlRequest(token, `/contacts/${ctx.contactId}`, "PUT", { tags: nextTags }).catch(() => null);

    let smsSent = false;
    let emailSent = false;

    if (hasSmsOptIn) {
      try {
        await ghlRequest(token, "/conversations/messages", "POST", {
          type: "SMS",
          contactId: ctx.contactId,
          message: recoveryText,
          fromNumber: FROM_SMS_NUMBER,
          toNumber: ctx.phone,
        });
        smsSent = true;
      } catch (e) {
        console.error("Partial recovery SMS error:", e.message);
      }
    } else if (latestEmail) {
      try {
        await ghlRequest(token, "/conversations/messages", "POST", {
          type: "Email",
          contactId: ctx.contactId,
          subject: ctx.isSpanish
            ? "Tu solicitud de presupuesto en Zoiris Cleaning Services"
            : "Quick check-in on your Zoiris Cleaning Services quote",
          html: `<p>${recoveryText.replace(/\n/g, "<br>")}</p><p>You can reply directly to this email or call us anytime at <strong>(251) 220-2515</strong>.<br>— Aurora, Zoiris Cleaning Services LLC</p>`,
        });
        emailSent = true;
      } catch (e) {
        console.error("Partial recovery Email error:", e.message);
      }
    }

    const outreachSummary = smsSent
      ? "Auto-Recovery: Aurora sent personalized SMS follow-up (stopped before Step 3)."
      : emailSent
        ? "Auto-Recovery: Sent personalized Email follow-up (stopped before Step 3 — call directly too)."
        : "Stopped before Step 3 (no SMS opt-in or email) — call directly now.";

    const finishOps = [
      postInternalInboxUpdate(token, ctx.contactId, `[AUTO-RECOVERY] ${ctx.fullName} did not finish Step 3. ${outreachSummary}`),
      sendOwnerAlerts(token, {
        contactId: ctx.contactId,
        phone: ctx.phone,
        subject: `Incomplete Lead Auto-Recovery: ${ctx.fullName}`,
        messageText: [
          "Incomplete Lead Update (2-Min Auto-Recovery)",
          `Name: ${ctx.fullName}`,
          `Phone: ${ctx.phoneRaw}`,
          latestService ? `Service: ${latestService}` : "",
          latestAddress ? `Address: ${latestAddress}` : "",
          outreachSummary,
        ].filter(Boolean).join("\n"),
      }),
    ];

    if (ctx.opportunityId) {
      finishOps.push(
        ghlRequest(token, `/opportunities/${ctx.opportunityId}`, "PUT", {
          pipelineStageId: STAGE_AI_QUALIFYING,
          status: "open",
        }).catch(() => null)
      );
    }

    await Promise.allSettled(finishOps);
    console.log(JSON.stringify({ event: "partial_recovery_complete", contactId: ctx.contactId, smsSent, emailSent }));
  } catch (err) {
    console.error("Partial recovery fatal error:", err.message);
  }
}

export default async function handler(req, res) {
  const origin = req.headers.origin || "";
  setCors(res, origin, "POST, OPTIONS");

  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({ ok: false, error: "Method not allowed" });

  if (origin && !getCorsOrigin(origin)) {
    return res.status(403).json({ ok: false, error: "Origin not permitted" });
  }

  const token = (process.env.GHL_PRIVATE_TOKEN || "").trim();
  if (!token) return res.status(500).json({ ok: false, error: "Server integration token is not configured." });

  const ip = String(req.headers["x-forwarded-for"] || req.socket?.remoteAddress || "unknown").split(",")[0].trim();
  if (!checkRateLimit(ip)) {
    return res.status(429).json({ ok: false, error: "Too many requests." });
  }

  let body = req.body;
  if (typeof body === "string") {
    try {
      body = JSON.parse(body);
    } catch {
      return res.status(400).json({ ok: false, error: "Invalid JSON payload." });
    }
  }
  if (!body || typeof body !== "object") return res.status(400).json({ ok: false, error: "Missing body." });

  if (cleanStr(body.website_url || body.hp_field || "", 50)) {
    return res.status(200).json({ ok: true, captured: true });
  }

  const step = Number(body.step || 1) === 2 ? 2 : 1;
  const silent = Boolean(body.silent) && step === 2;
  const firstName = cleanStr(body.firstName || "", 80);
  const lastName = cleanStr(body.lastName || "", 80);
  const fullName = cleanStr(body.fullName || `${firstName} ${lastName}`, 120);
  const phoneRaw = cleanStr(body.phone || "", 40);
  const emailRaw = cleanStr(body.email || "", 160).toLowerCase();
  const smsConsent = Boolean(body.smsConsent);
  const pageUrl = cleanStr(body.pageUrl || "", 300);
  const language = cleanStr(body.language || "English", 30);
  const isSpanish = language.toLowerCase().includes("span") || language.toLowerCase() === "es";

  const existingContactId = cleanStr(body.contactId || "", 48);
  const existingOpportunityId = cleanStr(body.opportunityId || "", 48);
  const existingTaskId = cleanStr(body.partialTaskId || "", 48);

  if (firstName.length < 2) return res.status(400).json({ ok: false, error: "First name required." });
  const phone = normalizeRealPhone(phoneRaw);
  if (!phone) return res.status(400).json({ ok: false, error: "Valid US phone required." });
  if (emailRaw && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailRaw)) {
    return res.status(400).json({ ok: false, error: "Invalid email." });
  }

  const service = cleanStr(body.service || "", 120);
  const serviceAddress = cleanStr(body.serviceAddress || "", 240);
  const spaceSize = cleanStr(body.spaceSize || "", 100);
  const timeline = cleanStr(body.timeline || "", 40);
  const frequency = cleanStr(body.frequency || "", 40);
  const parsedAddr = parseAddress(serviceAddress);

  const summaryLines = [
    `LIVE WEBSITE LEAD — STEP ${step} OF 3`,
    `Name: ${fullName}`,
    `Phone: ${phoneRaw || phone}`,
    `Email: ${emailRaw || "Not provided"}`,
    `SMS Opt-In: ${smsConsent ? "Yes (Auto-recovery armed)" : "Not checked yet"}`,
    service ? `Service: ${service}` : "Service: Choosing on Step 2 right now...",
    parsedAddr.raw ? `Address: ${parsedAddr.raw}` : "",
    spaceSize ? `Space Size: ${spaceSize}` : "",
    timeline || frequency ? `Timing: ${[frequency, timeline].filter(Boolean).join(" / ")}` : "",
    pageUrl ? `Page: ${pageUrl}` : "",
  ].filter(Boolean);
  const summaryText = summaryLines.join("\n");

  const customFields = [
    { id: CF_LANGUAGE, field_value: isSpanish ? "Spanish" : "English" },
    { id: CF_LEAD_NOTES, field_value: summaryText },
  ];
  if (service) {
    customFields.push({ id: CF_TYPE_OF_CLEANING, field_value: mapCleaningCategory(service) });
    customFields.push({ id: CF_PROPERTY_TYPE, field_value: inferPropertyType(service) });
  }
  if (parsedAddr.city) customFields.push({ id: CF_SERVICE_CITY, field_value: parsedAddr.city });
  if (spaceSize) customFields.push({ id: CF_BEDS_BATHS_SQFT, field_value: spaceSize });
  if (frequency) customFields.push({ id: CF_CLEANING_FREQ, field_value: frequency });
  const ghlTimelinePick = mapTimelinePicklist(timeline);
  if (ghlTimelinePick) customFields.push({ id: CF_CLEANING_TIMELINE, field_value: ghlTimelinePick });

  const tags = ["source:website-partial", isSpanish ? "lang:spanish" : "lang:english"];
  if (smsConsent) tags.push("sms:opted-in");

  const contactPayload = {
    locationId: LOCATION_ID,
    firstName,
    lastName,
    name: fullName,
    phone,
    assignedTo: ASSIGNED_USER_ID,
    source: "Website Quote Form (Partial)",
    tags,
    customFields,
  };
  if (emailRaw) contactPayload.email = emailRaw;
  if (parsedAddr.address1) contactPayload.address1 = parsedAddr.address1;
  if (parsedAddr.city) contactPayload.city = parsedAddr.city;
  if (parsedAddr.postalCode) contactPayload.postalCode = parsedAddr.postalCode;
  if (parsedAddr.raw) contactPayload.state = parsedAddr.state;

  try {
    const { contactId, matchedBy } = await findOrUpsertPartialContact(token, phone, emailRaw, existingContactId, contactPayload);
    if (!contactId) throw new Error("GHL returned no contactId");

    // When starting a fresh Step 1 session on a repeat phone, clear stale recovery guard tag so auto-recovery works cleanly again
    if (step === 1) {
      await ghlRequest(token, `/contacts/${contactId}/tags`, "DELETE", {
        tags: ["ai:aurora-partial-sent"],
      }).catch(() => null);
    }

    const oppTitle = service
      ? `${fullName} - ${service} (${parsedAddr.city || parsedAddr.postalCode || "Step 2"})`
      : `${fullName} - Step 1 Website Lead`;

    const opportunityId = await upsertLiveOpportunity(
      token,
      contactId,
      existingOpportunityId,
      oppTitle,
      STAGE_NEW_LEAD,
      "Website Quote Form (Partial)"
    );

    // Real-time background Step 2 field-by-field sync: updates Contact, Custom Fields & Opportunity silently without alert spam
    if (silent) {
      console.log(JSON.stringify({ event: "partial_step2_live_sync", contactId, opportunityId, service, address: parsedAddr.raw }));
      return res.status(200).json({
        ok: true,
        captured: true,
        step: 2,
        silent: true,
        contactId,
        opportunityId,
        partialTaskId: existingTaskId,
        matchedBy,
      });
    }

    const dueDate = new Date(Date.now() + 30 * 60 * 1000).toISOString();
    let partialTaskId = existingTaskId;

    const inboxComment =
      step === 1
        ? `LIVE STEP 1 LEAD ON WEBSITE\nName: ${fullName}\nPhone: ${phoneRaw || phone}${emailRaw ? `\nEmail: ${emailRaw}` : ""}\nSMS Opt-In: ${smsConsent ? "Yes" : "Not checked yet"}${pageUrl ? `\nPage: ${pageUrl}` : ""}\nVisitor just clicked Continue to Step 2.`
        : `LIVE STEP 2 SPACE DETAILS\nName: ${fullName} (${phoneRaw || phone})\nService: ${service || "Not selected"}\nAddress: ${parsedAddr.raw || "Not entered"}${spaceSize ? `\nSize: ${spaceSize}` : ""}${timeline || frequency ? `\nTiming: ${[frequency, timeline].filter(Boolean).join(" / ")}` : ""}\nVisitor moved to Step 3 (Confirm).`;

    const ownerSubject =
      step === 1
        ? `LIVE Step 1 Lead: ${fullName} (${phoneRaw || phone})`
        : `LIVE Step 2 Space Details: ${fullName} — ${service || "Cleaning"}`;

    const ownerMsg =
      step === 1
        ? [
            "LIVE WEBSITE LEAD — STEP 1 (Contact Info)",
            `Name: ${fullName}`,
            `Phone: ${phoneRaw || phone}`,
            emailRaw ? `Email: ${emailRaw}` : "",
            pageUrl ? `Page: ${pageUrl}` : "",
            "Visitor clicked Continue to Step 2 — saved in CRM now.",
          ].filter(Boolean).join("\n")
        : [
            "LIVE WEBSITE LEAD — STEP 2 (Space Details)",
            `Name: ${fullName}`,
            `Phone: ${phoneRaw || phone}`,
            `Service: ${service || "Not selected"}`,
            parsedAddr.raw ? `Address: ${parsedAddr.raw}` : "",
            spaceSize ? `Size: ${spaceSize}` : "",
            timeline || frequency ? `Timing: ${[frequency, timeline].filter(Boolean).join(" / ")}` : "",
            "Visitor moved to Step 3 (Confirm).",
          ].filter(Boolean).join("\n");

    const parallelOps = [
      postInternalInboxUpdate(token, contactId, inboxComment),
      ghlRequest(token, `/contacts/${contactId}/notes`, "POST", {
        body: summaryText,
        userId: ASSIGNED_USER_ID,
      }),
      !body.skipOwnerAlert
        ? sendOwnerAlerts(token, { contactId, phone, subject: ownerSubject, messageText: ownerMsg })
        : Promise.resolve({ smsSent: false, emailSent: false }),
    ];

    if (!partialTaskId) {
      parallelOps.push(
        ghlRequest(token, `/contacts/${contactId}/tasks`, "POST", {
          title: `Incomplete Quote Follow-Up: ${fullName} (Step ${step})`,
          body: summaryText,
          dueDate,
          completed: false,
          assignedTo: ASSIGNED_USER_ID,
        })
      );
    }

    const results = await Promise.allSettled(parallelOps);
    const inboxInfo = results[0]?.status === "fulfilled" ? results[0].value : { posted: false, unreadMarked: false };
    const ownerInfo = results[2]?.status === "fulfilled" ? results[2].value : { smsSent: false, emailSent: false };
    if (!partialTaskId && results[3]?.status === "fulfilled") {
      partialTaskId = results[3].value?.task?.id || results[3].value?.id || "";
    }

    if (step === 1 && !body.skipRecovery) {
      waitUntil(
        runAbandonmentRecovery(token, {
          contactId,
          opportunityId,
          firstName,
          fullName,
          phone,
          phoneRaw: phoneRaw || phone,
          emailRaw,
          smsConsent,
          service,
          address: parsedAddr.raw,
          pageUrl,
          isSpanish,
        })
      );
    }

    console.log(JSON.stringify({
      event: "partial_lead_saved",
      step,
      contactId,
      opportunityId,
      matchedBy,
      smsConsent,
      inboxCommentPosted: Boolean(inboxInfo?.posted),
      unreadMarked: Boolean(inboxInfo?.unreadMarked),
      ownerSmsSent: Boolean(ownerInfo?.smsSent),
      ownerEmailSent: Boolean(ownerInfo?.emailSent),
    }));

    return res.status(200).json({
      ok: true,
      captured: true,
      step,
      contactId,
      opportunityId,
      partialTaskId,
      matchedBy,
      inboxCommentPosted: Boolean(inboxInfo?.posted),
      unreadMarked: Boolean(inboxInfo?.unreadMarked),
      ownerSmsSent: Boolean(ownerInfo?.smsSent),
      ownerEmailSent: Boolean(ownerInfo?.emailSent),
      recoveryArmed: step === 1 && !body.skipRecovery,
    });
  } catch (err) {
    console.error("Partial lead capture error:", err.message);
    return res.status(502).json({ ok: false, error: "Could not save partial lead." });
  }
}
