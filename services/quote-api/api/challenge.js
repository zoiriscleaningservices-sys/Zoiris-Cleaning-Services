import { createChallenge, setCors } from "./_captcha.js";

export default function handler(req, res) {
  const origin = req.headers.origin || "";
  setCors(res, origin, "GET, OPTIONS");
  res.setHeader("Cache-Control", "no-store, max-age=0");

  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "GET") return res.status(405).json({ ok: false, error: "Method not allowed" });

  try {
    const ch = createChallenge();
    return res.status(200).json({ ok: true, ...ch });
  } catch (err) {
    console.error("Challenge generation error:", err.message);
    return res.status(500).json({ ok: false, error: "Could not initialize verification challenge." });
  }
}
