// Zoiris Cleaning Services LLC — Real-Time Step-by-Step CRM Lead Capture + Warm Step 1 Client Welcome
// - Step 1 Continue (<1s):
//     1. Saves First Name, Last Name, Phone, optional Email into GoHighLevel Contact (assigned to Zoiris Cleaning),
//        upserts Opportunity in Pipeline "Zoiris Cleaning Services -> New Lead", creates Note & Follow-Up Task,
//        posts yellow INTERNAL-ONLY CRM card in Conversations, and marks Conversation UNREAD (Row #1).
//     2. If visitor opted into SMS on Step 1: immediately sends ONE sweet, warm, organic welcome SMS from Aurora
//        (ZERO internal step/lead jargon is EVER sent to any client or phone number!).
// - Step 2 Real-Time Field Sync & Continue (<1s):
//     1. Updates that exact same Contact, Address, Custom Fields & Opportunity live in GoHighLevel CRM.
//     2. On Continue (non-silent), posts yellow INTERNAL-ONLY CRM card in Conversations & marks UNREAD.
//     3. Sends ZERO extra messages to the client on Step 2.

import { getCorsOrigin, setCors } from "./_captcha.js";

const GHL_BASE = "https://services.leadconnectorhq.com";
const GHL_VERSION = "2021-07-28";

const LOCATION_ID = process.env.GHL_LOCATION_ID || "MpbUmdHRCJjL5urxlQWn";
const PIPELINE_ID = process.env.GHL_PIPELINE_ID || "cacYugLlZW9QmfdN78KG";
const STAGE_NEW_LEAD = process.env.GHL_STAGE_NEW_LEAD || "ef2f7a21-4f5b-4421-b542-852c26418840";
const ASSIGNED_USER_ID = process.env.GHL_ASSIGNED_USER_ID || "BptLqlXtBM8QOosdJGA7";
const FROM_SMS_NUMBER = process.env.GHL_FROM_NUMBER || "+12512202515";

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

// Sweet, warm, organic client greeting sent right after Step 1 (NEVER exposes internal CRM/step info)
function buildStep1ClientGreeting(firstName, isSpanish) {
  const name = firstName ? titleCase(firstName) : "";
  if (isSpanish) {
    const greet = name ? `¡Hola ${name}!` : "¡Hola!";
    return `${greet} Gracias por comunicarte con Zoiris Cleaning Services. Soy Aurora — puedes terminar de compartir los detalles de tu limpieza en nuestra página, o simplemente responder aquí cuando gustes y con gusto te ayudamos directamente.`;
  }
  const greet = name ? `Hi ${name},` : "Hi there,";
  return `${greet} thank you for reaching out to Zoiris Cleaning Services! This is Aurora — feel free to finish sharing your cleaning details on our page, or simply reply right here anytime and I'll be happy to help you directly.`;
}

async function ghlRequest(token, path, method = "GET", body = null) {
  const opts = {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Version: GHL_VERSION,
      Accept: "application/json",
      "Content-Type": "application/json",
      "User-Agent": "ZoirisQuoteAPI/4.0",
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
    // Fallback below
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
    // Fallback below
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

// Internal-only CRM visibility inside Conversations (yellow internal note — NEVER visible to the client)
async function postInternalCrmNote(token, contactId, message) {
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
    `CRM ONLY — Website Quote Progress (Step ${step} of 3)`,
    `Name: ${fullName}`,
    `Phone: ${phoneRaw || phone}`,
    `Email: ${emailRaw || "Not provided"}`,
    `SMS Opt-In: ${smsConsent ? "Yes" : "No"}`,
    service ? `Service: ${service}` : "Service: Choosing on Step 2...",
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
  if (smsConsent) tags.push("sms:opted-in", "ai:aurora-active");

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

    const oppTitle = service
      ? `${fullName} - ${service} (${parsedAddr.city || parsedAddr.postalCode || "Step 2"})`
      : `${fullName} - Website Quote (Step 1)`;

    const opportunityId = await upsertLiveOpportunity(
      token,
      contactId,
      existingOpportunityId,
      oppTitle,
      STAGE_NEW_LEAD,
      "Website Quote Form (Partial)"
    );

    // Real-time background Step 2 field-by-field sync: updates Contact, Custom Fields & Opportunity silently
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

    // Internal-only yellow CRM comment (NEVER sent to the client!)
    const internalCard =
      step === 1
        ? `[CRM ONLY] Contact info captured on Step 1\nName: ${fullName}\nPhone: ${phoneRaw || phone}${emailRaw ? `\nEmail: ${emailRaw}` : ""}\nSMS Opt-In: ${smsConsent ? "Yes (Sweet Aurora welcome sent)" : "No"}${pageUrl ? `\nPage: ${pageUrl}` : ""}`
        : `[CRM ONLY] Property details saved on Step 2\nService: ${service || "Not selected"}\nAddress: ${parsedAddr.raw || "Not entered"}${spaceSize ? `\nSize: ${spaceSize}` : ""}${timeline || frequency ? `\nTiming: ${[frequency, timeline].filter(Boolean).join(" / ")}` : ""}`;

    // Sweet, organic welcome SMS sent ONLY to the client on Step 1 when SMS consent is checked (skip if this is a repeat call within the same session)
    const shouldSendStep1Welcome = step === 1 && smsConsent && !existingContactId && !body.skipClientSms;

    const parallelOps = [
      postInternalCrmNote(token, contactId, internalCard),
      ghlRequest(token, `/contacts/${contactId}/notes`, "POST", {
        body: summaryText,
        userId: ASSIGNED_USER_ID,
      }),
      shouldSendStep1Welcome
        ? ghlRequest(token, "/conversations/messages", "POST", {
            type: "SMS",
            contactId,
            message: buildStep1ClientGreeting(firstName, isSpanish),
            fromNumber: FROM_SMS_NUMBER,
            toNumber: phone,
          })
        : Promise.resolve(null),
    ];

    if (!partialTaskId) {
      parallelOps.push(
        ghlRequest(token, `/contacts/${contactId}/tasks`, "POST", {
          title: `Quote Follow-Up: ${fullName} (Step ${step})`,
          body: summaryText,
          dueDate,
          completed: false,
          assignedTo: ASSIGNED_USER_ID,
        })
      );
    }

    const results = await Promise.allSettled(parallelOps);
    const inboxInfo = results[0]?.status === "fulfilled" ? results[0].value : { posted: false, unreadMarked: false };
    const welcomeSmsSent = shouldSendStep1Welcome && results[2]?.status === "fulfilled";
    if (!partialTaskId && results[3]?.status === "fulfilled") {
      partialTaskId = results[3].value?.task?.id || results[3].value?.id || "";
    }

    console.log(JSON.stringify({
      event: "partial_lead_saved",
      step,
      contactId,
      opportunityId,
      matchedBy,
      smsConsent,
      welcomeSmsSent,
      inboxCommentPosted: Boolean(inboxInfo?.posted),
      unreadMarked: Boolean(inboxInfo?.unreadMarked),
    }));

    return res.status(200).json({
      ok: true,
      captured: true,
      step,
      contactId,
      opportunityId,
      partialTaskId,
      matchedBy,
      welcomeSmsSent,
      inboxCommentPosted: Boolean(inboxInfo?.posted),
      unreadMarked: Boolean(inboxInfo?.unreadMarked),
    });
  } catch (err) {
    console.error("Partial lead capture error:", err.message);
    return res.status(502).json({ ok: false, error: "Could not save partial lead." });
  }
}
