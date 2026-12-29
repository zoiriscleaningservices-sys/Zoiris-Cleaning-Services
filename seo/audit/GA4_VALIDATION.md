# GA4 & Lead Attribution Validation
**Generated:** 2026-12-29

## What is implemented
- `/assets/js/zoiris.js` pushes `click_to_call`, `click_to_text`, `whatsapp_click`, `email_click`, `quote_request`, `form_start`, `form_submit` to `window.dataLayer`, and to `gtag()` when GA4 is configured.
- Payload keys are whitelisted: `event, page_path, page_type, city_slug, service_slug, organic_landing_page, referrer_host` (+ `cta_location` / `form_id`). No form field values, names, phones or emails are read into events (QA check #33).
- First-touch landing page and referrer host stored in `sessionStorage` for organic attribution.
- LeadConnector form `m3o0woPsEENXRbsLsiGM` mounted once per page (143 duplicate legacy embeds removed).

## What could NOT be verified
- **Delivery to GA4: BLOCKED_EXTERNAL.** No GA4 Measurement ID was provided (`data/business.json -> analytics.ga4MeasurementId` is empty) and no GA4 property access exists. Events reaching `dataLayer` is not the same as GA4 receiving them; the gate records this as blocked, not passed.
- Lead outcomes (calls answered, bookings) require LeadConnector/GA4 reporting access.

## To finish
1. Owner supplies the GA4 Measurement ID (`G-...`) -> set it in `data/business.json` -> rebuild (gtag tag is injected automatically; QA check #32 then verifies it on every page).
2. In GA4: mark `quote_request`, `form_submit`, `click_to_call`, `click_to_text`, `whatsapp_click` as key events; verify in DebugView.
3. Optional: GA4 Data API service account so the private dashboard's Leads tab can show leads per landing page.
