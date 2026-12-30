// Zoiris Cleaning Services LLC — Real CAPTCHA-Protected Direct GoHighLevel v2 Lead & Aurora Engine
// Secrets stored exclusively in Vercel Production Environment Variables.

import { setCors, verifyCaptchaPayload } from "./_captcha.js";

const GHL_BASE = "https://services.leadconnectorhq.com";
const GHL_VERSION = "2021-07-28";

const LOCATION_ID = process.env.GHL_LOCATION_ID || "MpbUmdHRCJjL5urxlQWn";
const PIPELINE_ID = process.env.GHL_PIPELINE_ID || "cacYugLlZW9QmfdN78KG";
const STAGE_NEW_LEAD = process.env.GHL_STAGE_NEW_LEAD || "ef2f7a21-4f5b-4421-b542-852c26418840";
const STAGE_AI_QUALIFYING = process.env.GHL_STAGE_AI_QUALIFYING || "efd8edba-fe3b-44b2-a540-dccbbf87d8c2";
const STAGE_QUALIFIED = process.env.GHL_STAGE_QUALIFIED || "215ccc54-421a-4144-867d-e24b0bdbcf09";
const ASSIGNED_USER_ID = process.env.GHL_ASSIGNED_USER_ID || "BptLqlXtBM8QOosdJGA7"; // Zoiris Cleaning
const FROM_SMS_NUMBER = process.env.GHL_FROM_NUMBER || "+12512202515";
const OWNER_ALERT_PHONE = process.env.GHL_OWNER_PHONE || "+12519308621";

// Verified custom field IDs in location MpbUmdHRCJjL5urxlQWn
const CF_TYPE_OF_CLEANING = "9cBhIPAAhClzxKTb4NcV"; // SINGLE_OPTIONS
const CF_CLEANING_TIMELINE = "dxyfUzhcSpNcyzAR62Qh"; // SINGLE_OPTIONS: ASAP | Next Day | This Week | Next Week
const CF_BEDS_BATHS_SQFT = "0sPUaRUzBEp8HPxREBrK"; // TEXT
const CF_SERVICE_CITY = "CNuTy5EES5pE2OKh7JI3";    // TEXT
const CF_CLEANING_FREQ = "aIWD4Y8Kkz8hsBzRIeYG";   // TEXT
const CF_PROPERTY_TYPE = "ZLWZGhdflZNHsJb29QdG";   // TEXT
const CF_LEAD_NOTES = "v7sUnqS3fFDVW9OVTccl";      // LARGE_TEXT
const CF_LANGUAGE = "lC3vzEAOcX75SUDKblDl";        // TEXT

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
  if (recent.length >= 10) {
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

// Strict NANP real-phone validator (blocks bogus spam numbers like 000, 111, 555-01xx, 1234567890)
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

function splitName(fullName) {
  const parts = fullName.split(/\s+/).filter(Boolean);
  if (parts.length === 0) return { firstName: "", lastName: "" };
  if (parts.length === 1) return { firstName: parts[0], lastName: "" };
  return { firstName: parts[0], lastName: parts.slice(1).join(" ") };
}

function parseAddress(rawAddress) {
  const addr = cleanStr(rawAddress, 250);
  if (!addr) {
    return { raw: "", address1: "", city: "", state: "AL", postalCode: "", hasStreet: false, hasCityOrZip: false };
  }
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
  const hasStreet = /\d+\s+[A-Za-z]/.test(addr);
  const hasCityOrZip = Boolean(city || postalCode);
  return { raw: addr, address1: addr, city, state: "AL", postalCode, hasStreet, hasCityOrZip };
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

function naturalServicePhrase(service, frequency, isSpanish) {
  const svc = service.toLowerCase().replace(/\bairbnb\b/i, "Airbnb");
  const freq = (frequency || "").toLowerCase();
  if (isSpanish) {
    const fMap = { "one-time": "de una sola vez", weekly: "semanal", "bi-weekly": "quincenal", monthly: "mensual" };
    return fMap[freq] ? `${svc} (${fMap[freq]})` : svc;
  }
  if (freq === "one-time") return `a one-time ${svc}`;
  if (freq === "weekly" || freq === "bi-weekly" || freq === "monthly") return `${freq} ${svc}`;
  return svc;
}

function naturalTimelinePhrase(timeline, isSpanish) {
  const t = (timeline || "").toLowerCase();
  if (isSpanish) {
    if (t === "asap") return "lo antes posible";
    if (t === "this week") return "para esta semana";
    if (t === "next week") return "para la próxima semana";
    if (t === "flexible") return "con horario flexible";
    return "";
  }
  if (t === "asap") return "as soon as possible";
  if (t === "this week") return "by this week";
  if (t === "next week") return "for next week";
  if (t === "flexible") return "with flexible timing";
  return "";
}

// Creative, direct, human-feeling opening message tailored to the EXACT details this person submitted
function buildPersonalAuroraMessage({
  firstName,
  service,
  parsedAddr,
  sizeSummary,
  timeline,
  frequency,
  isSpanish,
}) {
  const name = firstName ? titleCase(firstName) : "";
  const svcPhrase = naturalServicePhrase(service, frequency, isSpanish);
  const timePhrase = naturalTimelinePhrase(timeline, isSpanish);

  const missing = [];
  if (!parsedAddr.raw) missing.push("Address/City");
  else if (!parsedAddr.hasCityOrZip) missing.push("City/ZIP");
  if (!sizeSummary) missing.push("Space Size");
  if (!frequency && !timeline) missing.push("Timing");

  if (isSpanish) {
    const greet = name ? `¡Hola ${name}!` : "¡Hola!";
    const parts = [`Soy Aurora de Zoiris Cleaning Services — vi que nos contactaste por ${svcPhrase}`];
    if (sizeSummary) parts[0] += ` (${sizeSummary})`;
    if (parsedAddr.raw) parts[0] += ` en ${parsedAddr.raw}`;
    if (timePhrase) parts[0] += `, y que lo necesitas ${timePhrase}`;
    parts[0] += ".";

    if (!parsedAddr.raw && !sizeSummary) {
      parts.push("¿En qué área o dirección está la propiedad y de qué tamaño aproximado es para comunicarnos contigo con tu presupuesto personalizado?");
    } else if (!parsedAddr.raw) {
      parts.push("¿En qué dirección o área en Mobile/Baldwin County está la propiedad para comunicarnos contigo pronto con tu presupuesto?");
    } else if (!parsedAddr.hasCityOrZip) {
      parts.push(`¿Nos confirmas en qué ciudad o código postal está ${parsedAddr.raw}? Nos pondremos en contacto contigo pronto para darte tu presupuesto personalizado.`);
    } else if (!sizeSummary) {
      parts.push("¿Aproximadamente cuántas habitaciones/baños o pies cuadrados tiene? Con eso nos comunicamos contigo enseguida para darte tu presupuesto.");
    } else {
      parts.push("Nos pondremos en contacto contigo muy pronto para darte tu presupuesto personalizado — si hay algún detalle especial o una mejor hora para llamarte, solo responde aquí.");
    }

    return {
      message: `${greet} ${parts.join(" ")}`,
      missing,
      nextStepSummary: "Aurora te envió un mensaje personalizado y nuestro equipo se comunicará pronto contigo.",
    };
  }

  // English — direct, warm, conversational, speaking right to that exact person
  const greet = name ? `Hi ${name},` : "Hi there,";
  let opener = `${greet} this is Aurora with Zoiris Cleaning Services — I saw you reached out about ${svcPhrase}`;
  if (sizeSummary) {
    const cleanSize = /^\d[\d,]*$/.test(sizeSummary.trim()) ? `~${sizeSummary.trim()} sq ft` : sizeSummary;
    opener += ` for your ${cleanSize} space`;
  }
  if (parsedAddr.raw) {
    const prep = parsedAddr.hasStreet ? "on" : "in";
    opener += ` ${prep} ${parsedAddr.raw}`;
  }
  if (timePhrase) {
    opener += ` and saw you're looking to get it done ${timePhrase}`;
  }
  opener += ".";

  let closer = "";
  if (!parsedAddr.raw && !sizeSummary) {
    closer = "What neighborhood or address is the space in, and roughly how big is it? Once you let me know, our team will reach right out to give you a personalized quote.";
  } else if (!parsedAddr.raw) {
    closer = "What neighborhood or address in Mobile/Baldwin County is it in? As soon as you drop that here, we'll be reaching out to give you your personalized quote.";
  } else if (!parsedAddr.hasCityOrZip) {
    closer = `Just to be sure we route the right crew, which city or ZIP is ${parsedAddr.raw} in? We'll be reaching out shortly to give you a personalized quote.`;
  } else if (!sizeSummary) {
    closer = "Roughly how many bedrooms & bathrooms (or sq ft) are we working with? We'll be reaching out shortly to walk through your personalized quote.";
  } else {
    closer = "We'll be reaching out to you shortly to give you your personalized quote — if there's a best time to call or any special focus area, just reply right here.";
  }

  return {
    message: `${opener} ${closer}`,
    missing,
    nextStepSummary: "Aurora sent a personalized welcome message and our team will reach out shortly with your quote.",
  };
}

async function ghlRequest(token, path, method = "GET", body = null) {
  const opts = {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Version: GHL_VERSION,
      Accept: "application/json",
      "Content-Type": "application/json",
      "User-Agent": "ZoirisQuoteAPI/3.0",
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

async function findOrCreateLeadContact(token, phone, email, payload) {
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
    try {
      await ghlRequest(token, `/contacts/${existingByPhone.id}`, "PUT", updateBody);
    } catch (err) {
      const msg = String(err.message || "").toLowerCase();
      if (updateBody.email && (msg.includes("duplicate") || msg.includes("already exists") || err.status === 400)) {
        const noEmailBody = { ...updateBody };
        delete noEmailBody.email;
        await ghlRequest(token, `/contacts/${existingByPhone.id}`, "PUT", noEmailBody);
      } else {
        throw err;
      }
    }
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

async function sendOwnerAlert(token, { contactId, phone, phoneRaw, fullName, emailRaw, service, parsedAddr, sizeSummary, timeline, frequency, targetStageName, smsConsent }) {
  if (phone === OWNER_ALERT_PHONE) return false;
  const digitsOwner = OWNER_ALERT_PHONE.replace(/\D/g, "").slice(-10);
  const searchOwner = await ghlRequest(token, `/contacts/?locationId=${LOCATION_ID}&query=${encodeURIComponent(digitsOwner)}&limit=5`);
  const existingOwner = (searchOwner?.contacts || []).find((c) => normalizeRealPhone(c.phone) === OWNER_ALERT_PHONE);
  let alertContactId = existingOwner?.id || "";
  if (!alertContactId) {
    const createdOwner = await ghlRequest(token, "/contacts/", "POST", {
      locationId: LOCATION_ID,
      firstName: "Zoiris Owner",
      lastName: "Lead Alerts",
      phone: OWNER_ALERT_PHONE,
      source: "Internal System Alerts",
      tags: ["status:do-not-follow-up"],
    });
    alertContactId = createdOwner?.contact?.id || createdOwner?.id || "";
  }
  if (!alertContactId || alertContactId === contactId) return false;

  const ownerMsg = [
    `New Zoiris Website Lead (${targetStageName})`,
    `Name: ${fullName}`,
    `Phone: ${phoneRaw}`,
    emailRaw ? `Email: ${emailRaw}` : "",
    `Service: ${service}`,
    parsedAddr.raw ? `Address: ${parsedAddr.raw}` : "Address: Not entered yet",
    sizeSummary ? `Size: ${sizeSummary}` : "",
    timeline || frequency ? `Timing: ${[frequency, timeline].filter(Boolean).join(" / ")}` : "",
    smsConsent ? "Aurora sent personalized welcome text." : "No SMS opt-in — call directly.",
  ]
    .filter(Boolean)
    .join("\n");

  await ghlRequest(token, "/conversations/messages", "POST", {
    type: "SMS",
    contactId: alertContactId,
    message: ownerMsg,
    fromNumber: FROM_SMS_NUMBER,
    toNumber: OWNER_ALERT_PHONE,
  });
  return true;
}

export default async function handler(req, res) {
  const origin = req.headers.origin || "";
  setCors(res, origin, "POST, OPTIONS");

  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({ ok: false, error: "Method not allowed" });

  const token = (process.env.GHL_PRIVATE_TOKEN || "").trim();
  if (!token) return res.status(500).json({ ok: false, error: "Server integration token is not configured." });

  const ip = String(req.headers["x-forwarded-for"] || req.socket?.remoteAddress || "unknown").split(",")[0].trim();
  if (!checkRateLimit(ip)) {
    return res.status(429).json({ ok: false, error: "Too many requests. Please call (251) 220-2515 directly." });
  }

  let body = req.body;
  if (typeof body === "string") {
    try {
      body = JSON.parse(body);
    } catch {
      return res.status(400).json({ ok: false, error: "Invalid JSON payload." });
    }
  }
  if (!body || typeof body !== "object") return res.status(400).json({ ok: false, error: "Missing request body." });

  // 1. Silent honeypot spam trap
  if (cleanStr(body.website_url || body.hp_field || "", 50)) {
    return res.status(200).json({ ok: true, message: "Thank you! Your quote request has been received." });
  }

  // 2. Cryptographic server-signed Anti-Spam CAPTCHA verification
  const capCheck = verifyCaptchaPayload(body.captcha);
  if (!capCheck.ok) {
    return res.status(403).json({ ok: false, error: capCheck.error });
  }

  const existingContactId = cleanStr(body.contactId || "", 48);
  const existingOpportunityId = cleanStr(body.opportunityId || "", 48);
  const partialTaskId = cleanStr(body.partialTaskId || "", 48);
  const service = cleanStr(body.service, 120);
  const fullName = cleanStr(body.fullName || body.name, 120);
  const phoneRaw = cleanStr(body.phone, 40);
  const emailRaw = cleanStr(body.email || "", 160).toLowerCase();
  const serviceAddress = cleanStr(body.serviceAddress || body.address || "", 240);
  const spaceSize = cleanStr(body.spaceSize || "", 100);
  const approxSqFt = cleanStr(body.approxSqFt || body.sqft || "", 60);
  const bedsBaths = cleanStr(body.bedsBaths || "", 60);
  const timeline = cleanStr(body.timeline || "", 40);
  const frequency = cleanStr(body.frequency || "", 40);
  const smsConsent = Boolean(body.smsConsent);
  const pageUrl = cleanStr(body.pageUrl || "", 300);
  const language = cleanStr(body.language || "English", 30);
  const isSpanish = language.toLowerCase().includes("span") || language.toLowerCase() === "es";

  if (!service) return res.status(400).json({ ok: false, error: "Please choose the cleaning service you are looking for." });
  if (!fullName || fullName.length < 2) return res.status(400).json({ ok: false, error: "Please enter your full name." });
  const phone = normalizeRealPhone(phoneRaw);
  if (!phone) return res.status(400).json({ ok: false, error: "Please enter a real 10-digit US phone number." });
  if (emailRaw && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailRaw)) {
    return res.status(400).json({ ok: false, error: "Please enter a valid email address (or leave it blank)." });
  }

  const { firstName, lastName } = splitName(fullName);
  const parsedAddr = parseAddress(serviceAddress);
  const ghlServiceCategory = mapCleaningCategory(service);
  const ghlTimelinePick = mapTimelinePicklist(timeline);
  const propType = inferPropertyType(service);

  const formattedSqFt = approxSqFt ? (/sq/i.test(approxSqFt) ? approxSqFt : `${approxSqFt} sq ft`) : "";
  const sizeSummary = spaceSize || [bedsBaths, formattedSqFt].filter(Boolean).join(" · ");

  const auroraPlan = buildPersonalAuroraMessage({
    firstName,
    service,
    parsedAddr,
    sizeSummary,
    timeline,
    frequency,
    isSpanish,
  });

  const isFullyQualified = parsedAddr.hasCityOrZip && Boolean(sizeSummary) && Boolean(timeline || frequency);
  let targetStageId = STAGE_NEW_LEAD;
  let targetStageName = "New Lead";
  let readinessLabel = "CALL DIRECT (No SMS Opt-In)";

  if (isFullyQualified) {
    targetStageId = STAGE_QUALIFIED;
    targetStageName = "Qualified - Ready for Quote Call";
    readinessLabel = "HOT QUALIFIED LEAD (Complete Details!)";
  } else if (smsConsent) {
    targetStageId = STAGE_AI_QUALIFYING;
    targetStageName = "AI Qualifying / Missed Call";
    readinessLabel = "AI QUALIFYING";
  }

  const structuredSummary = [
    `Website Quote Request (${readinessLabel})`,
    `Service Requested: ${service}`,
    `Full Name: ${fullName}`,
    `Phone: ${phone}`,
    `Email: ${emailRaw || "Not provided"}`,
    `Service Address: ${parsedAddr.raw || "Not provided yet"}`,
    `Space Size: ${sizeSummary || "Not provided yet"}`,
    `Timeline: ${timeline || "Not provided"}`,
    `Frequency: ${frequency || "Not provided"}`,
    `SMS Consent: ${smsConsent ? "Yes (Opted-in + CAPTCHA verified)" : "No (CAPTCHA verified)"}`,
    `Pipeline Stage: ${targetStageName}`,
    pageUrl ? `Submitted From: ${pageUrl}` : "",
  ]
    .filter(Boolean)
    .join("\n");

  const customFields = [
    { id: CF_TYPE_OF_CLEANING, field_value: ghlServiceCategory },
    { id: CF_PROPERTY_TYPE, field_value: propType },
    { id: CF_BEDS_BATHS_SQFT, field_value: sizeSummary || "" },
    { id: CF_SERVICE_CITY, field_value: parsedAddr.city || "" },
    { id: CF_CLEANING_FREQ, field_value: frequency || "" },
    { id: CF_LANGUAGE, field_value: isSpanish ? "Spanish" : "English" },
    { id: CF_LEAD_NOTES, field_value: structuredSummary },
  ];
  if (ghlTimelinePick) customFields.push({ id: CF_CLEANING_TIMELINE, field_value: ghlTimelinePick });

  const tags = ["source:website-form", isSpanish ? "lang:spanish" : "lang:english"];
  if (smsConsent) tags.push("ai:aurora-active");
  if (isFullyQualified) tags.push("ai:qualified", "ai:needs-quote-call");
  else if (!smsConsent) tags.push("ai:needs-quote-call");

  try {
    const contactPayload = {
      locationId: LOCATION_ID,
      firstName,
      lastName,
      name: fullName,
      phone,
      assignedTo: ASSIGNED_USER_ID,
      address1: parsedAddr.address1 || "",
      city: parsedAddr.city || "",
      state: parsedAddr.state,
      postalCode: parsedAddr.postalCode || "",
      source: "Website Quote Form",
      tags,
      customFields,
    };
    if (emailRaw) contactPayload.email = emailRaw;

    let contactId = "";
    let matchedBy = "";
    if (existingContactId && /^[A-Za-z0-9]{10,40}$/.test(existingContactId)) {
      try {
        const updateBody = { ...contactPayload };
        delete updateBody.locationId;
        await ghlRequest(token, `/contacts/${existingContactId}`, "PUT", updateBody);
        contactId = existingContactId;
        matchedBy = "partial_session";
      } catch {
        contactId = "";
      }
    }
    if (!contactId) {
      const found = await findOrCreateLeadContact(token, phone, emailRaw, contactPayload);
      contactId = found.contactId;
      matchedBy = found.matchedBy;
    }
    if (!contactId) throw new Error("GoHighLevel did not return a contact ID.");

    const dueDate = new Date(Date.now() + 60 * 60 * 1000).toISOString();

    // Update the Step-1 opportunity in place (zero duplicate opportunities!) or create if none
    const oppAction = existingOpportunityId && /^[A-Za-z0-9]{10,40}$/.test(existingOpportunityId)
      ? ghlRequest(token, `/opportunities/${existingOpportunityId}`, "PUT", {
          name: `${fullName} - ${service}`,
          pipelineStageId: targetStageId,
          status: "open",
          assignedTo: ASSIGNED_USER_ID,
        }).catch(() =>
          ghlRequest(token, "/opportunities/", "POST", {
            pipelineId: PIPELINE_ID,
            locationId: LOCATION_ID,
            contactId,
            name: `${fullName} - ${service}`,
            pipelineStageId: targetStageId,
            status: "open",
            assignedTo: ASSIGNED_USER_ID,
            source: "Website Quote Form",
          })
        )
      : ghlRequest(token, "/opportunities/", "POST", {
          pipelineId: PIPELINE_ID,
          locationId: LOCATION_ID,
          contactId,
          name: `${fullName} - ${service}`,
          pipelineStageId: targetStageId,
          status: "open",
          assignedTo: ASSIGNED_USER_ID,
          source: "Website Quote Form",
        });

    // Clear partial tags & complete partial follow-up task now that Step 3 is finished!
    const cleanupPartialTag = ghlRequest(token, `/contacts/${contactId}/tags`, "DELETE", {
      tags: ["source:website-partial", "ai:aurora-partial-sent"],
    }).catch(() => null);

    const cleanupPartialTask = partialTaskId && /^[A-Za-z0-9]{10,40}$/.test(partialTaskId)
      ? ghlRequest(token, `/contacts/${contactId}/tasks/${partialTaskId}`, "PUT", { completed: true }).catch(() => null)
      : Promise.resolve(null);

    const customerOutreach = smsConsent
      ? ghlRequest(token, "/conversations/messages", "POST", {
          type: "SMS",
          contactId,
          message: auroraPlan.message,
          fromNumber: FROM_SMS_NUMBER,
          toNumber: phone,
        })
      : emailRaw
        ? ghlRequest(token, "/conversations/messages", "POST", {
            type: "Email",
            contactId,
            subject: isSpanish
              ? `Recibimos tu solicitud de ${service} — Zoiris Cleaning Services`
              : `We received your ${service} quote request — Zoiris Cleaning Services`,
            html: `<p>${auroraPlan.message.replace(/\n/g, "<br>")}</p><p>You can reply directly to this email or call us at <strong>(251) 220-2515</strong>.<br>— Aurora, Zoiris Cleaning Services LLC</p>`,
          })
        : Promise.resolve(null);

    const postCompletionComment = ghlRequest(token, "/conversations/messages", "POST", {
      type: "InternalComment",
      contactId,
      message: `STEP 3 QUOTE COMPLETED (${targetStageName})\n${structuredSummary}`,
      mentions: [ASSIGNED_USER_ID],
    }).catch(() => null);

    // Run ALL downstream CRM & instant SMS/Email actions in parallel for fastest possible delivery (<1.5s)!
    const [oppRes, noteRes, taskRes, outreachRes, alertRes] = await Promise.allSettled([
      oppAction,
      ghlRequest(token, `/contacts/${contactId}/notes`, "POST", {
        body: structuredSummary,
        userId: ASSIGNED_USER_ID,
      }),
      ghlRequest(token, `/contacts/${contactId}/tasks`, "POST", {
        title: `${isFullyQualified ? "HOT Quote Call" : "Quote Follow-Up"}: ${fullName} (${service})`,
        body: structuredSummary,
        dueDate,
        completed: false,
        assignedTo: ASSIGNED_USER_ID,
      }),
      customerOutreach,
      sendOwnerAlert(token, {
        contactId,
        phone,
        phoneRaw,
        fullName,
        emailRaw,
        service,
        parsedAddr,
        sizeSummary,
        timeline,
        frequency,
        targetStageName,
        smsConsent,
      }),
      cleanupPartialTag,
      cleanupPartialTask,
      postCompletionComment,
    ]);

    const customerSmsSent = smsConsent && outreachRes.status === "fulfilled";
    const customerEmailSent = !smsConsent && Boolean(emailRaw) && outreachRes.status === "fulfilled";
    const ownerAlertSent = alertRes.status === "fulfilled" && Boolean(alertRes.value);
    console.log(JSON.stringify({ event: "quote_submitted", contactId, matchedBy, customerSmsSent, customerEmailSent, ownerAlertSent }));

    return res.status(200).json({
      ok: true,
      message: isSpanish
        ? `¡Gracias, ${firstName || fullName}! Recibimos tu solicitud de ${service}.`
        : `Thank you, ${firstName || fullName}! We received your ${service} quote request.`,
      lead: {
        contactId,
        matchedBy,
        pipelineStage: targetStageName,
        opportunityCreated: oppRes.status === "fulfilled",
        noteCreated: noteRes.status === "fulfilled",
        taskCreated: taskRes.status === "fulfilled",
        customerSmsSent,
        ownerAlertSent,
      },
      aurora: {
        smsSent: customerSmsSent,
        nextStep: auroraPlan.nextStepSummary,
      },
    });
  } catch (err) {
    console.error("Quote submission fatal error:", err.message);
    return res.status(502).json({
      ok: false,
      error: "We could not submit your request right now. Please call (251) 220-2515 directly.",
    });
  }
}
