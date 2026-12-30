// Zoiris Cleaning Services LLC — Official GoHighLevel v2 Quote Form Relay
// Zero external dependencies; secrets stored exclusively in Vercel Environment Variables.

const GHL_BASE = "https://services.leadconnectorhq.com";
const GHL_VERSION = "2021-07-28";

const LOCATION_ID = process.env.GHL_LOCATION_ID || "MpbUmdHRCJjL5urxlQWn";
const PIPELINE_ID = process.env.GHL_PIPELINE_ID || "cacYugLlZW9QmfdN78KG";
const STAGE_NEW_LEAD = process.env.GHL_STAGE_NEW_LEAD || "ef2f7a21-4f5b-4421-b542-852c26418840";
const ASSIGNED_USER_ID = process.env.GHL_ASSIGNED_USER_ID || "BptLqlXtBM8QOosdJGA7"; // Zoiris Cleaning
const FROM_SMS_NUMBER = process.env.GHL_FROM_NUMBER || "+12512202515";
const OWNER_ALERT_PHONE = process.env.GHL_OWNER_PHONE || "+12519308621";

// Verified custom field IDs in location MpbUmdHRCJjL5urxlQWn
const CF_TYPE_OF_CLEANING = "9cBhIPAAhClzxKTb4NcV"; // SINGLE_OPTIONS
const CF_BEDS_BATHS_SQFT = "0sPUaRUzBEp8HPxREBrK"; // TEXT
const CF_SERVICE_CITY = "CNuTy5EES5pE2OKh7JI3";    // TEXT
const CF_LEAD_NOTES = "v7sUnqS3fFDVW9OVTccl";      // LARGE_TEXT
const CF_LANGUAGE = "lC3vzEAOcX75SUDKblDl";        // TEXT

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
  const windowMs = 10 * 60 * 1000;
  const maxReqs = 12;
  const recent = (ipHits.get(ip) || []).filter((t) => now - t < windowMs);
  if (recent.length >= maxReqs) {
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

function parseAddress(rawAddress, fallbackCity = "") {
  const addr = cleanStr(rawAddress, 250);
  const zipMatch = addr.match(/\b(\d{5})(?:-\d{4})?\b/);
  const postalCode = zipMatch ? zipMatch[1] : "";

  let city = cleanStr(fallbackCity, 80);
  const parts = addr.split(",").map((p) => p.trim()).filter(Boolean);
  if (parts.length >= 2) {
    // e.g. "412 Pine Rd, Daphne, AL 36526" or "123 Main St, Mobile 36602"
    const candidate = parts[1].replace(/\bAL\b/i, "").replace(/\b\d{5}(?:-\d{4})?\b/, "").trim();
    if (candidate) city = candidate;
  }
  return {
    address1: addr,
    city: city || "",
    state: "AL",
    postalCode,
  };
}

function mapCleaningCategory(serviceLabel) {
  const s = serviceLabel.toLowerCase();
  if (s.includes("post-construction") || s.includes("construction") || s.includes("remodel")) {
    return "Post-Construction Cleaning";
  }
  if (s.includes("commercial") || s.includes("office") || s.includes("janitorial")) {
    return "Commercial Cleaning";
  }
  if (s.includes("airbnb") || s.includes("vacation") || s.includes("turnover") || s.includes("rental")) {
    return "Airbnb Cleaning";
  }
  if (s.includes("move-in") || s.includes("move-out") || s.includes("move in") || s.includes("move out") || s.includes("real estate") || s.includes("listing")) {
    return "Move In/Move Out Cleaning";
  }
  if (s.includes("deep") || s.includes("spring") || s.includes("seasonal")) {
    return "Deep Cleaning";
  }
  if (s.includes("house") || s.includes("maid") || s.includes("recurring") || s.includes("standard") || s.includes("apartment") || s.includes("condo") || s.includes("eco")) {
    return "Standard Cleaning";
  }
  return "Other";
}

async function ghlRequest(token, path, method = "GET", body = null) {
  const opts = {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Version: GHL_VERSION,
      Accept: "application/json",
      "Content-Type": "application/json",
      "User-Agent": "ZoirisQuoteAPI/1.0",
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
    const err = new Error(`GHL ${method} ${path} failed (${res.status}): ${text.slice(0, 300)}`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export default async function handler(req, res) {
  const origin = req.headers.origin || "";
  setCors(res, origin);

  if (req.method === "OPTIONS") {
    return res.status(204).end();
  }
  if (req.method !== "POST") {
    return res.status(405).json({ ok: false, error: "Method not allowed" });
  }

  const token = (process.env.GHL_PRIVATE_TOKEN || "").trim();
  if (!token) {
    return res.status(500).json({ ok: false, error: "Server integration token is not configured." });
  }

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
  if (!body || typeof body !== "object") {
    return res.status(400).json({ ok: false, error: "Missing request body." });
  }

  // Silent honeypot check for automated spam bots
  if (cleanStr(body.website_url || body.hp_field || "", 50)) {
    return res.status(200).json({ ok: true, message: "Thank you! Your quote request has been received." });
  }

  const service = cleanStr(body.service, 120);
  const fullName = cleanStr(body.fullName || body.name, 120);
  const phoneRaw = cleanStr(body.phone, 40);
  const email = cleanStr(body.email, 160).toLowerCase();
  const serviceAddress = cleanStr(body.serviceAddress || body.address, 240);
  const approxSqFt = cleanStr(body.approxSqFt || body.sqft || "", 60);
  const smsConsent = Boolean(body.smsConsent);
  const pageUrl = cleanStr(body.pageUrl || "", 300);
  const pageCity = cleanStr(body.citySlug || "", 80).replace(/-/g, " ");
  const language = cleanStr(body.language || "English", 30);

  if (!service) {
    return res.status(400).json({ ok: false, error: "Please select the cleaning service you are looking for." });
  }
  if (!fullName || fullName.length < 2) {
    return res.status(400).json({ ok: false, error: "Please enter your full name." });
  }
  const phone = normalizePhone(phoneRaw);
  if (!phone) {
    return res.status(400).json({ ok: false, error: "Please enter a valid 10-digit phone number." });
  }
  if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return res.status(400).json({ ok: false, error: "Please enter a valid email address." });
  }
  if (!serviceAddress || serviceAddress.length < 4) {
    return res.status(400).json({ ok: false, error: "Please enter your service address (street, city, ZIP)." });
  }

  const { firstName, lastName } = splitName(fullName);
  const parsedAddr = parseAddress(serviceAddress, pageCity);
  const ghlServiceCategory = mapCleaningCategory(service);
  const formattedSqFt = approxSqFt ? (/sq/i.test(approxSqFt) ? approxSqFt : `${approxSqFt} sq ft`) : "";

  const structuredSummary = [
    `Website Quote Request`,
    `Service Requested: ${service}`,
    `Full Name: ${fullName}`,
    `Phone: ${phone}`,
    `Email: ${email}`,
    `Service Address: ${serviceAddress}`,
    `Approx Sq Ft: ${formattedSqFt || "Not provided"}`,
    `SMS Consent: ${smsConsent ? "Yes (Opted-in on website form)" : "No"}`,
    pageUrl ? `Submitted From: ${pageUrl}` : "",
  ]
    .filter(Boolean)
    .join("\n");

  const customFields = [
    { id: CF_TYPE_OF_CLEANING, field_value: ghlServiceCategory },
    { id: CF_LEAD_NOTES, field_value: structuredSummary },
    { id: CF_LANGUAGE, field_value: language || "English" },
  ];
  if (formattedSqFt) {
    customFields.push({ id: CF_BEDS_BATHS_SQFT, field_value: formattedSqFt });
  }
  if (parsedAddr.city) {
    customFields.push({ id: CF_SERVICE_CITY, field_value: parsedAddr.city });
  }

  const tags = ["source:website-form", "ai:aurora-active", "ai:needs-quote-call"];
  if (language.toLowerCase().includes("span") || language.toLowerCase() === "es") {
    tags.push("lang:spanish");
  } else {
    tags.push("lang:english");
  }

  try {
    // 1. Upsert Contact in GoHighLevel with full details & custom fields
    const contactPayload = {
      locationId: LOCATION_ID,
      firstName,
      lastName,
      name: fullName,
      email,
      phone,
      address1: parsedAddr.address1,
      city: parsedAddr.city || undefined,
      state: parsedAddr.state,
      postalCode: parsedAddr.postalCode || undefined,
      source: "Website Quote Form",
      tags,
      customFields,
    };

    const upsertRes = await ghlRequest(token, "/contacts/upsert", "POST", contactPayload);
    const contactId = upsertRes?.contact?.id || upsertRes?.id;
    if (!contactId) {
      throw new Error("GoHighLevel did not return a contact ID on upsert.");
    }

    // 2. Run downstream CRM actions independently so no lead is ever lost
    const results = {
      contactId,
      opportunityCreated: false,
      noteCreated: false,
      taskCreated: false,
      customerSmsSent: false,
      ownerAlertSent: false,
    };

    const dueDate = new Date(Date.now() + 60 * 60 * 1000).toISOString();

    const [oppRes, noteRes, taskRes] = await Promise.allSettled([
      ghlRequest(token, "/opportunities/upsert", "POST", {
        pipelineId: PIPELINE_ID,
        locationId: LOCATION_ID,
        contactId,
        name: `${fullName} - ${service}`,
        pipelineStageId: STAGE_NEW_LEAD,
        status: "open",
        assignedTo: ASSIGNED_USER_ID,
        source: "Website Quote Form",
      }),
      ghlRequest(token, `/contacts/${contactId}/notes`, "POST", {
        body: structuredSummary,
        userId: ASSIGNED_USER_ID,
      }),
      ghlRequest(token, `/contacts/${contactId}/tasks`, "POST", {
        title: `Quote Call: ${fullName} (${service})`,
        body: structuredSummary,
        dueDate,
        completed: false,
        assignedTo: ASSIGNED_USER_ID,
      }),
    ]);

    results.opportunityCreated = oppRes.status === "fulfilled";
    results.noteCreated = noteRes.status === "fulfilled";
    results.taskCreated = taskRes.status === "fulfilled";

    // 3. Instant organic Aurora confirmation SMS to customer (strictly if SMS consent checked)
    if (smsConsent) {
      try {
        const customerMsg =
          `Hi ${firstName || "there"}! This is Aurora with Zoiris Cleaning Services. ` +
          `We just received your ${service} quote request for ${serviceAddress}! ` +
          `To make sure your personalized estimate is spot-on, is this a one-time clean or recurring, and what's the best time for a quick quote call? ` +
          `(Hablamos Español — reply STOP to opt out)`;

        await ghlRequest(token, "/conversations/messages", "POST", {
          type: "SMS",
          contactId,
          message: customerMsg,
          fromNumber: FROM_SMS_NUMBER,
          toNumber: phone,
        });
        results.customerSmsSent = true;
      } catch (smsErr) {
        console.error("Customer SMS failed:", smsErr.message);
      }
    }

    // 4. Instant Owner Alert SMS to Luciano (+1 251-930-8621) with complete lead breakdown
    try {
      let alertContactId = contactId;
      if (phone !== OWNER_ALERT_PHONE) {
        const ownerUpsert = await ghlRequest(token, "/contacts/upsert", "POST", {
          locationId: LOCATION_ID,
          firstName: "Zoiris Owner",
          lastName: "Lead Alerts",
          phone: OWNER_ALERT_PHONE,
          source: "Internal System Alerts",
          tags: ["status:do-not-follow-up"],
        });
        alertContactId = ownerUpsert?.contact?.id || ownerUpsert?.id;
      }

      if (alertContactId) {
        const ownerMsg =
          `NEW ZOIRIS WEBSITE QUOTE!\n` +
          `Name: ${fullName}\n` +
          `Phone: ${phoneRaw}\n` +
          `Email: ${email}\n` +
          `Service: ${service}\n` +
          `Address: ${serviceAddress}\n` +
          `Sq Ft: ${formattedSqFt || "Not provided"}\n` +
          `SMS Opt-In: ${smsConsent ? "Yes" : "No"}` +
          (pageUrl ? `\nPage: ${pageUrl}` : "");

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
      message: "Thank you! Your quote request has been received and our Zoiris team has been notified.",
      lead: {
        contactId: results.contactId,
        opportunityCreated: results.opportunityCreated,
        customerSmsSent: results.customerSmsSent,
        ownerAlertSent: results.ownerAlertSent,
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
