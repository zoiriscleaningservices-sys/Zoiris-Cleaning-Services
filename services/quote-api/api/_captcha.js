import crypto from "node:crypto";

const ALLOWED_ORIGINS = new Set([
  "https://www.zoiriscleaningservices.com",
  "https://zoiriscleaningservices.com",
]);

const usedSalts = new Map();

export function getCorsOrigin(origin) {
  if (!origin) return "https://www.zoiriscleaningservices.com";
  if (ALLOWED_ORIGINS.has(origin)) return origin;
  if (/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/i.test(origin)) return origin;
  return "";
}

export function setCors(res, origin, methods = "POST, OPTIONS") {
  const allowed = getCorsOrigin(origin);
  if (allowed) {
    res.setHeader("Access-Control-Allow-Origin", allowed);
    res.setHeader("Vary", "Origin");
  }
  res.setHeader("Access-Control-Allow-Methods", methods);
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Accept");
  res.setHeader("Access-Control-Max-Age", "86400");
}

function getHmacSecret() {
  const raw = (process.env.CAPTCHA_SECRET || process.env.GHL_PRIVATE_TOKEN || "").trim();
  if (!raw) throw new Error("Missing server HMAC secret");
  return crypto.createHash("sha256").update(`zoiris-captcha-v1:${raw}`).digest();
}

function signChallenge(salt, challenge, issuedAt, expiresAt) {
  return crypto
    .createHmac("sha256", getHmacSecret())
    .update(`${salt}|${challenge}|${issuedAt}|${expiresAt}`)
    .digest("hex");
}

export function createChallenge() {
  const salt = crypto.randomBytes(12).toString("hex");
  // Fast enough (~60-140ms in browser WebCrypto) for real humans, costly for automated spam floods
  const secretNumber = crypto.randomInt(3500, 16500);
  const maxnumber = 18000;
  const challenge = crypto.createHash("sha256").update(`${salt}:${secretNumber}`).digest("hex");
  const issuedAt = Date.now();
  const expiresAt = issuedAt + 15 * 60 * 1000;
  const signature = signChallenge(salt, challenge, issuedAt, expiresAt);
  return {
    algorithm: "SHA-256",
    salt,
    challenge,
    maxnumber,
    issuedAt,
    expiresAt,
    signature,
  };
}

export function verifyCaptchaPayload(captcha) {
  if (!captcha || typeof captcha !== "object") {
    return { ok: false, error: "Please complete the human verification check before submitting." };
  }
  const salt = String(captcha.salt || "");
  const challenge = String(captcha.challenge || "");
  const signature = String(captcha.signature || "");
  const issuedAt = Number(captcha.issuedAt || 0);
  const expiresAt = Number(captcha.expiresAt || 0);
  const num = Number(captcha.number);

  if (!/^[a-f0-9]{24}$/.test(salt) || !/^[a-f0-9]{64}$/.test(challenge) || !/^[a-f0-9]{64}$/.test(signature)) {
    return { ok: false, error: "Invalid verification token. Please verify again." };
  }
  if (!Number.isInteger(num) || num < 0 || num > 25000) {
    return { ok: false, error: "Verification check incomplete. Please verify again." };
  }

  const now = Date.now();
  if (!expiresAt || now > expiresAt) {
    return { ok: false, error: "Verification expired. Please tap the verification box again." };
  }

  // Verify HMAC signature (constant-time)
  const expectedSig = signChallenge(salt, challenge, issuedAt, expiresAt);
  const sigBuf = Buffer.from(signature, "hex");
  const expBuf = Buffer.from(expectedSig, "hex");
  if (sigBuf.length !== expBuf.length || !crypto.timingSafeEqual(sigBuf, expBuf)) {
    return { ok: false, error: "Verification signature mismatch. Please refresh and try again." };
  }

  // Replay protection (prune expired nonces)
  for (const [k, exp] of usedSalts.entries()) {
    if (exp < now) usedSalts.delete(k);
  }
  if (usedSalts.has(salt)) {
    return { ok: false, error: "Verification token already used. Please tap the verification box again." };
  }

  // Verify SHA-256 Proof-of-Work solution
  const computed = crypto.createHash("sha256").update(`${salt}:${num}`).digest("hex");
  if (computed !== challenge) {
    return { ok: false, error: "Human verification failed. Please tap the verification box again." };
  }

  usedSalts.set(salt, expiresAt);
  return { ok: true };
}
