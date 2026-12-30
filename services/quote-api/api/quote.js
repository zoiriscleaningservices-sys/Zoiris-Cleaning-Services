// Zoiris Cleaning Services LLC — Adaptive Gap-Aware GoHighLevel v2 Lead & Aurora Engine
// Secrets stored exclusively in Vercel Production Environment Variables.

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

const ALLOWED_ORIGINS = new Set([
  "https://www.zoiriscleaningservices.com",
  "https://zoiriscleaningservices.com",
]);

const ipHits = new Map();

function getCorsOrigin(origin) {
  if (!origin) return "https://www.zoiriscleaningservices.com";
  if (ALLOWED_ORIGINS.has(origin)) return origin;
  if (/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(origin)) return origin;
  return "";
}

function setCors(res, origin) {
  const allowed = getCorsOrigin(origin);
  if (allowed) {
    res.setHeader("Access-Control-Allow-Origin", allowed);
    res.setHeader("Vary", "Origin");
  }
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Accept");
  res.setHeader("Access-Control-Max-Age", "86400");
}

function checkRateLimit(ip) {
  const now = Date.now();
  const recent = (ipHits.get(ip) || []).filter((t) => now - t < 10 * 60 * 1000);
  if (recent.length >= 15) {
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

function normalizePhone(raw) {
  const digits = String(raw || "").replace(/\D/g, "");
  if (digits.length === 10) return `+1${digits}`;
  if (digits.length === 11 && digits.startsWith("1")) return `+${digits}`;
  if (digits.length >= 11 && digits.length <= 15) return `+${digits}`;
  return "";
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
  return {
    raw: addr,
    address1: addr,
    city,
    state: "AL",
    postalCode,
    hasStreet,
    hasCityOrZip,
  };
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

function serviceScopeQuestion(serviceLabel, isSpanish) {
  const s = serviceLabel.toLowerCase();
  if (s.includes("window")) {
    return isSpanish
      ? "¿aproximadamente cuántas ventanas son, si es de 1 o 2 pisos, y si necesitas interior y exterior?"
      : "roughly how many windows are there (1-story or 2-story, and inside & out or exterior only)?";
  }
  if (s.includes("pressure") || s.includes("soft wash")) {
    return isSpanish
      ? "¿qué áreas exteriores necesitas lavar (fachada, entrada/driveway, porche o patio)?"
      : "which exterior areas need washing (house siding, driveway, porch, or patio)?";
  }
  if (s.includes("carpet") || s.includes("tile") || s.includes("grout")) {
    return isSpanish
      ? "¿cuántas habitaciones o áreas aproximadamente necesitan limpieza profunda?"
      : "roughly how many rooms or areas need deep cleaning?";
  }
  if (s.includes("commercial") || s.includes("office")) {
    return isSpanish
      ? "¿qué tipo de negocio u oficina es y cuántos pies cuadrados o baños tiene aproximadamente?"
      : "what type of commercial space is it and roughly how many sq ft or restrooms?";
  }
  if (s.includes("post-construction")) {
    return isSpanish
      ? "¿es limpieza inicial de obra o limpieza detallada final para entrega, y de qué tamaño aproximado es?"
      : "is this a rough clean or final move-in detail clean, and roughly how many sq ft?";
  }
  if (s.includes("airbnb") || s.includes("vacation")) {
    return isSpanish
      ? "¿cuántas habitaciones y baños tiene la propiedad, y qué ventana de salida/entrada manejas?"
      : "how many bedrooms & bathrooms is the rental, and what's your checkout/check-in window?";
  }
  if (s.includes("move-in") || s.includes("move-out") || s.includes("real estate") || s.includes("listing")) {
    return isSpanish
      ? "¿cuántas habitaciones y baños tiene, y estará vacía con interior de horno, nevera y gabinetes incluidos?"
      : "how many bedrooms & bathrooms is it, and will it be empty with inside oven/fridge/cabinets needed?";
  }
  if (s.includes("oven") || s.includes("garage") || s.includes("event")) {
    return isSpanish
      ? "¿qué áreas específicas o detalles especiales te gustaría que prioricemos?"
      : "what specific areas or heavy buildup details should we plan for?";
  }
  return isSpanish
    ? "¿cuántas habitaciones y baños tiene aproximadamente y hay alguna área especial (horno, nevera, mascotas)?"
    : "roughly how many bedrooms & bathrooms is the space, and any focus areas like oven, fridge, or pets?";
}

function buildAdaptiveAuroraMessage({
  firstName,
  service,
  parsedAddr,
  sizeSummary,
  timeline,
  frequency,
  isSpanish,
}) {
  const name = firstName ? titleCase(firstName) : (isSpanish ? "hola" : "there");
  const missing = [];
  const questions = [];

  // 1. Address / City check
  if (!parsedAddr.raw) {
    missing.push("Address/City");
    questions.push(
      isSpanish
        ? "en qué ciudad o dirección en Mobile/Baldwin County está la propiedad"
        : "what city or street address in Mobile/Baldwin County is the property in"
    );
  } else if (!parsedAddr.hasCityOrZip) {
    missing.push("City/ZIP");
    questions.push(
      isSpanish
        ? `en qué ciudad o código postal está ${parsedAddr.raw}`
        : `which city or ZIP code is ${parsedAddr.raw} in`
    );
  }

  // 2. Size / service-specific scope check
  const needsSpecialScope = /window|pressure|soft wash|carpet|tile|grout|post-construction|airbnb|vacation|commercial|office|event|garage|oven/i.test(service);
  if (!sizeSummary || needsSpecialScope) {
    if (!sizeSummary) missing.push("Space Size/Scope");
    if (questions.length < 2) {
      questions.push(serviceScopeQuestion(service, isSpanish));
    }
  }

  // 3. Timing / Frequency check (only if we still have room for a 2nd easy question)
  if (!frequency && !timeline) {
    missing.push("Timing/Frequency");
    if (questions.length < 2) {
      questions.push(
        isSpanish
          ? "si buscas limpieza de una sola vez o recurrente y para qué día te gustaría"
          : "whether you're looking for a one-time or recurring clean and your ideal day"
      );
    }
  } else if (!timeline && questions.length < 2) {
    missing.push("Target Date");
    questions.push(
      isSpanish ? "para qué día aproximadamente te gustaría agendarla" : "what target day you have in mind"
    );
  }

  // Compose warm, natural, human message
  let msg = "";
  let nextStepSummary = "";

  if (questions.length === 0) {
    // Lead gave COMPLETE details — go straight for the quote-call close!
    const details = [
      frequency,
      service,
      parsedAddr.raw ? `at ${parsedAddr.raw}` : "",
      sizeSummary ? `(${sizeSummary})` : "",
      timeline ? `— aiming for ${timeline}` : "",
    ]
      .filter(Boolean)
      .join(" ");

    msg = isSpanish
      ? `¡Hola ${name}! Soy Aurora de Zoiris Cleaning Services. Recibimos todos tus datos para ${details}. ¿Hay algún detalle especial (mascotas, horno o nevera) y a qué hora te conviene mejor una llamada rápida de 2 minutos para darte tu presupuesto personalizado? (Responde STOP para cancelar)`
      : `Hi ${name}! This is Aurora with Zoiris Cleaning Services. We've got all your details for ${details}! Any special focus areas like pets or inside the oven/fridge — and what's the best time for a quick call to give you your personalized quote? (Hablamos Español — reply STOP to opt out)`;

    nextStepSummary = "Aurora confirmed all details & asked for best quote-call time";
  } else {
    const locAck = parsedAddr.raw
      ? isSpanish
        ? ` para ${parsedAddr.raw}`
        : ` for ${parsedAddr.raw}`
      : "";
    const joinedQ =
      questions.length === 1
        ? `${questions[0].replace(/\?$/, "")}?`
        : `${questions[0].replace(/\?$/, "")}, ${isSpanish ? "y" : "and"} ${questions[1].replace(/\?$/, "")}?`;

    msg = isSpanish
      ? `¡Hola ${name}! Soy Aurora de Zoiris Cleaning Services. Recibimos tu solicitud de ${service}${locAck}. Para prepararte un presupuesto personalizado exacto y sin contratos, ¿nos confirmas ${joinedQ} (Responde STOP para cancelar)`
      : `Hi ${name}! This is Aurora with Zoiris Cleaning Services. We just got your ${service} request${locAck}! To put together an accurate, contract-free estimate right away, quick check — ${joinedQ} (Hablamos Español — reply STOP to opt out)`;

    nextStepSummary = `Aurora texted to collect: ${missing.join(", ") || "service details"}`;
  }

  return { message: msg, missing, nextStepSummary };
}

async function ghlRequest(token, path, method = "GET", body = null) {
  const opts = {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Version: GHL_VERSION,
      Accept: "application/json",
      "Content-Type": "application/json",
      "User-Agent": "ZoirisQuoteAPI/2.0",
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
  // Phone-first lookup prevents a test or shared email from merging onto an unrelated old contact!
  const digits = phone.replace(/\D/g, "").slice(-10);
  let existingByPhone = null;
  try {
    const search = await ghlRequest(token, `/contacts/?locationId=${LOCATION_ID}&query=${encodeURIComponent(digits)}&limit=5`);
    const list = search?.contacts || [];
    existingByPhone = list.find((c) => normalizePhone(c.phone) === phone) || null;
  } catch {
    existingByPhone = null;
  }

  if (existingByPhone && existingByPhone.id) {
    const updateBody = { ...payload };
    delete updateBody.locationId;
    const upd = await ghlRequest(token, `/contacts/${existingByPhone.id}`, "PUT", updateBody);
    return { contactId: existingByPhone.id, matchedBy: "phone", raw: upd };
  }

  // Try creating a fresh contact so it appears right at the top of Contacts with today's Created date
  try {
    const created = await ghlRequest(token, "/contacts/", "POST", payload);
    const cid = created?.contact?.id || created?.id;
    if (cid) return { contactId: cid, matchedBy: "created", raw: created };
  } catch (createErr) {
    // If GHL rejects duplicate email (400), create contact without duplicate email OR upsert safely
    const msg = String(createErr.message || "").toLowerCase();
    if (email && (msg.includes("duplicate") || msg.includes("already exists") || createErr.status === 400)) {
      const noDupEmailPayload = { ...payload };
      delete noDupEmailPayload.email;
      try {
        const createdNoEmail = await ghlRequest(token, "/contacts/", "POST", noDupEmailPayload);
        const cid = createdNoEmail?.contact?.id || createdNoEmail?.id;
        if (cid) return { contactId: cid, matchedBy: "created_unique_phone", raw: createdNoEmail };
      } catch {
        // Final guaranteed fallback: standard upsert so lead is NEVER lost
      }
    }
  }

  const up = await ghlRequest(token, "/contacts/upsert", "POST", payload);
  return { contactId: up?.contact?.id || up?.id, matchedBy: "upsert", raw: up };
}

export default async function handler(req, res) {
  const origin = req.headers.origin || "";
  setCors(res, origin);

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

  // Silent honeypot spam trap
  if (cleanStr(body.website_url || body.hp_field || "", 50)) {
    return res.status(200).json({ ok: true, message: "Thank you! Your quote request has been received." });
  }

  const service = cleanStr(body.service, 120);
  const fullName = cleanStr(body.fullName || body.name, 120);
  const phoneRaw = cleanStr(body.phone, 40);
  const emailRaw = cleanStr(body.email || "", 160).toLowerCase();
  const serviceAddress = cleanStr(body.serviceAddress || body.address || "", 240);
  const approxSqFt = cleanStr(body.approxSqFt || body.sqft || "", 60);
  const bedsBaths = cleanStr(body.bedsBaths || "", 60);
  const timeline = cleanStr(body.timeline || "", 40);
  const frequency = cleanStr(body.frequency || "", 40);
  const smsConsent = Boolean(body.smsConsent);
  const pageUrl = cleanStr(body.pageUrl || "", 300);
  const language = cleanStr(body.language || "English", 30);
  const isSpanish = language.toLowerCase().includes("span") || language.toLowerCase() === "es";

  // Friction-smart validation: only Service, Name, and valid Phone are strictly required!
  if (!service) return res.status(400).json({ ok: false, error: "Please choose the cleaning service you are looking for." });
  if (!fullName || fullName.length < 2) return res.status(400).json({ ok: false, error: "Please enter your full name." });
  const phone = normalizePhone(phoneRaw);
  if (!phone) return res.status(400).json({ ok: false, error: "Please enter a valid 10-digit phone number." });
  if (emailRaw && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailRaw)) {
    return res.status(400).json({ ok: false, error: "Please enter a valid email address (or leave it blank)." });
  }

  const { firstName, lastName } = splitName(fullName);
  const parsedAddr = parseAddress(serviceAddress);
  const ghlServiceCategory = mapCleaningCategory(service);
  const ghlTimelinePick = mapTimelinePicklist(timeline);
  const propType = inferPropertyType(service);

  const formattedSqFt = approxSqFt ? (/sq/i.test(approxSqFt) ? approxSqFt : `${approxSqFt} sq ft`) : "";
  const sizeParts = [bedsBaths, formattedSqFt].filter(Boolean);
  const sizeSummary = sizeParts.join(" · ");

  // Adaptive Aurora gap-detection & opening text
  const auroraPlan = buildAdaptiveAuroraMessage({
    firstName,
    service,
    parsedAddr,
    sizeSummary,
    timeline,
    frequency,
    isSpanish,
  });

  // Smart Pipeline Stage Routing based on completeness + SMS consent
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
    readinessLabel = "AI QUALIFYING (Aurora collecting missing info)";
  }

  const structuredSummary = [
    `Website Quote Request (${readinessLabel})`,
    `Service Requested: ${service}`,
    `Full Name: ${fullName}`,
    `Phone: ${phone}`,
    `Email: ${emailRaw || "Not provided"}`,
    `Service Address: ${parsedAddr.raw || "Not provided yet (Aurora will ask)"}`,
    `Size / Rooms: ${sizeSummary || "Not provided yet (Aurora will ask)"}`,
    `Timeline: ${timeline || "Not provided"}`,
    `Frequency: ${frequency || "Not provided"}`,
    `SMS Consent: ${smsConsent ? "Yes (Opted-in on website form)" : "No"}`,
    `Pipeline Stage: ${targetStageName}`,
    auroraPlan.missing.length ? `Missing Info: ${auroraPlan.missing.join(", ")}` : "Missing Info: None (Ready to Quote!)",
    pageUrl ? `Submitted From: ${pageUrl}` : "",
  ]
    .filter(Boolean)
    .join("\n");

  // Explicitly overwrite custom fields so stale values from prior tests never linger
  const customFields = [
    { id: CF_TYPE_OF_CLEANING, field_value: ghlServiceCategory },
    { id: CF_PROPERTY_TYPE, field_value: propType },
    { id: CF_BEDS_BATHS_SQFT, field_value: sizeSummary || "" },
    { id: CF_SERVICE_CITY, field_value: parsedAddr.city || "" },
    { id: CF_CLEANING_FREQ, field_value: frequency || "" },
    { id: CF_LANGUAGE, field_value: isSpanish ? "Spanish" : "English" },
    { id: CF_LEAD_NOTES, field_value: structuredSummary },
  ];
  if (ghlTimelinePick) {
    customFields.push({ id: CF_CLEANING_TIMELINE, field_value: ghlTimelinePick });
  }

  const tags = ["source:website-form", isSpanish ? "lang:spanish" : "lang:english"];
  if (smsConsent) tags.push("ai:aurora-active");
  if (isFullyQualified) {
    tags.push("ai:qualified", "ai:needs-quote-call");
  } else if (!smsConsent) {
    tags.push("ai:needs-quote-call");
  }

  try {
    const contactPayload = {
      locationId: LOCATION_ID,
      firstName,
      lastName,
      name: fullName,
      phone,
      address1: parsedAddr.address1 || "",
      city: parsedAddr.city || "",
      state: parsedAddr.state,
      postalCode: parsedAddr.postalCode || "",
      source: "Website Quote Form",
      tags,
      customFields,
    };
    if (emailRaw) contactPayload.email = emailRaw;

    const { contactId, matchedBy } = await findOrCreateLeadContact(token, phone, emailRaw, contactPayload);
    if (!contactId) throw new Error("GoHighLevel did not return a contact ID.");

    const results = {
      contactId,
      matchedBy,
      pipelineStage: targetStageName,
      opportunityCreated: false,
      noteCreated: false,
      taskCreated: false,
      customerSmsSent: false,
      ownerAlertSent: false,
      missingFields: auroraPlan.missing,
    };

    const dueDate = new Date(Date.now() + 60 * 60 * 1000).toISOString();

    // Create a FRESH opportunity for every new quote submission (never silently overwrite old deals)
    const [oppRes, noteRes, taskRes] = await Promise.allSettled([
      ghlRequest(token, "/opportunities/", "POST", {
        pipelineId: PIPELINE_ID,
        locationId: LOCATION_ID,
        contactId,
        name: `${fullName} - ${service}`,
        pipelineStageId: targetStageId,
        status: "open",
        assignedTo: ASSIGNED_USER_ID,
        source: "Website Quote Form",
      }),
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
    ]);

    results.opportunityCreated = oppRes.status === "fulfilled";
    results.noteCreated = noteRes.status === "fulfilled";
    results.taskCreated = taskRes.status === "fulfilled";

    // Instant Adaptive Aurora SMS to customer (strictly if SMS consent checked)
    if (smsConsent) {
      try {
        await ghlRequest(token, "/conversations/messages", "POST", {
          type: "SMS",
          contactId,
          message: auroraPlan.message,
          fromNumber: FROM_SMS_NUMBER,
          toNumber: phone,
        });
        results.customerSmsSent = true;
      } catch (smsErr) {
        console.error("Customer SMS failed:", smsErr.message);
      }
    }

    // Instant Owner Alert SMS to Luciano (+1 251-930-8621)
    try {
      let alertContactId = contactId;
      if (phone !== OWNER_ALERT_PHONE) {
        const digitsOwner = OWNER_ALERT_PHONE.replace(/\D/g, "").slice(-10);
        const searchOwner = await ghlRequest(
          token,
          `/contacts/?locationId=${LOCATION_ID}&query=${encodeURIComponent(digitsOwner)}&limit=5`
        );
        const existingOwner = (searchOwner?.contacts || []).find((c) => normalizePhone(c.phone) === OWNER_ALERT_PHONE);
        if (existingOwner?.id) {
          alertContactId = existingOwner.id;
        } else {
          const createdOwner = await ghlRequest(token, "/contacts/", "POST", {
            locationId: LOCATION_ID,
            firstName: "Zoiris Owner",
            lastName: "Lead Alerts",
            phone: OWNER_ALERT_PHONE,
            source: "Internal System Alerts",
            tags: ["status:do-not-follow-up"],
          });
          alertContactId = createdOwner?.contact?.id || createdOwner?.id;
        }
      }

      if (alertContactId) {
        const ownerMsg = [
          `NEW ZOIRIS LEAD — ${isFullyQualified ? "READY TO QUOTE" : smsConsent ? "AURORA QUALIFYING" : "CALL NOW"}`,
          `Name: ${fullName}`,
          `Phone: ${phoneRaw}`,
          emailRaw ? `Email: ${emailRaw}` : "",
          `Service: ${service}`,
          `Address: ${parsedAddr.raw || "Missing (Aurora asking)"}`,
          sizeSummary ? `Size: ${sizeSummary}` : "",
          timeline || frequency ? `Timing: ${[frequency, timeline].filter(Boolean).join(" / ")}` : "",
          `Stage: ${targetStageName}`,
          smsConsent ? `Next: ${auroraPlan.nextStepSummary}` : `Next: No SMS opt-in — call directly!`,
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
        results.ownerAlertSent = true;
      }
    } catch (alertErr) {
      console.error("Owner alert SMS failed:", alertErr.message);
    }

    return res.status(200).json({
      ok: true,
      message: isSpanish
        ? `¡Gracias, ${firstName || fullName}! Recibimos tu solicitud de ${service}.`
        : `Thank you, ${firstName || fullName}! We received your ${service} quote request.`,
      lead: results,
      aurora: {
        smsSent: results.customerSmsSent,
        nextStep: smsConsent ? auroraPlan.nextStepSummary : "Our Zoiris team will call you promptly with your personalized quote.",
        preview: results.customerSmsSent ? auroraPlan.message : "",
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
