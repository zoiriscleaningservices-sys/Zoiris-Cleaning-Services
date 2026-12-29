# Conversion Optimization & Lead Attribution Report

## 1. Existing Lead Delivery Audit (Preserved 100%)
- **Primary Quote System:** LeadConnector HQ embedded widget (`formId: "m3o0woPsEENXRbsLsiGM"`, `https://api.leadconnectorhq.com/widget/form/m3o0woPsEENXRbsLsiGM` powered by `https://link.msgsndr.com/js/form_embed.js`).
- **Safety Finding:** In the Dec 22 Next.js build, the LeadConnector iframe was rendered only after React client hydration inside chunk `762-e5e58878c919761e.js`. In our reconstructed static engine, `#quote` includes both a fast intersection/click-activated iframe mount **and** a direct fallback link/frame so lead capture works reliably on slow mobile connections without blocking LCP.
- **Direct Channels Verified:**
  - **Click-to-Call:** `tel:+12512202515` (`(251) 220-2515`)
  - **Click-to-Text (Added Sitewide):** `sms:+12512202515`
  - **WhatsApp (Bilingual EN/ES Friendly):** `https://wa.me/12512202515`
  - **Email:** `mailto:zoiriscleaningservices@gmail.com`

## 2. Mobile Conversion Enhancements
- **Persistent Mobile Quick-Action Bar:** Added a clean, non-intrusive bottom action bar on mobile viewports (`< 1024px`) with 3 high-intent actions: **Call**, **Text / WhatsApp**, and **Get Estimate (`#quote`)**, ensuring visitors reading 1,400-word checklists never have to scroll back up to convert.
- **Friction-Reducing Microcopy Near CTAs:** Highlights **Contract-Free Scheduling**, **Personalized Room-by-Room Estimate**, and **English & Español** right beside `#quote` (without publishing any prohibited prices or hours).

## 3. Privacy-Safe GA4 & `dataLayer` Event Architecture (`/public/assets/js/zoiris.js`)

All 7 required events push structured, **zero-PII** payloads to `window.dataLayer` and `window.gtag` (when `ga4MeasurementId` in `/data/business.json` is populated with `G-XXXXXXXXXX`):

| Event Name | Trigger Condition | Parameters Recorded (Zero PII) |
| :--- | :--- | :--- |
| `click_to_call` | Click on any `a[href^="tel:"]` | `page_path`, `page_type`, `city_slug`, `service_slug`, `cta_location`, `organic_landing_page` |
| `click_to_text` | Click on any `a[href^="sms:"]` | `page_path`, `page_type`, `city_slug`, `service_slug`, `cta_location`, `organic_landing_page` |
| `whatsapp_click` | Click on any `a[href*="wa.me"]` | `page_path`, `page_type`, `city_slug`, `service_slug`, `cta_location`, `organic_landing_page` |
| `email_click` | Click on any `a[href^="mailto:"]` | `page_path`, `page_type`, `city_slug`, `service_slug`, `cta_location`, `organic_landing_page` |
| `quote_request` | Click on any CTA jumping to `#quote` or `/contact/#quote` | `page_path`, `page_type`, `city_slug`, `service_slug`, `cta_location`, `organic_landing_page` |
| `form_start` | First user focus / interaction with the `#quote` LeadConnector widget container or iframe `blur` focus handoff | `form_id` (`m3o0woPsEENXRbsLsiGM`), `page_path`, `organic_landing_page`, `referrer_host` |
| `form_submit` | LeadConnector `postMessage` submission signal from `leadconnectorhq.com` / `msgsndr.com` | `form_id` (`m3o0woPsEENXRbsLsiGM`), `page_path`, `organic_landing_page`, `referrer_host` |

- **First-Touch Organic Attribution:** On initial arrival, `zoiris.js` stores non-PII `sessionStorage` attribution (`landing_path`, `referrer_host`, `utm_source`, `utm_medium`, `utm_campaign`) and attaches `organic_landing_page` and `referrer_host` to every zero-PII `window.dataLayer` / `gtag` conversion event without altering the base LeadConnector widget URL (`m3o0woPsEENXRbsLsiGM`).
