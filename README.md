# Zoiris Cleaning Services LLC — Modular Static SEO Platform

Official source repository for **Zoiris Cleaning Services LLC** (`https://www.zoiriscleaningservices.com/`), serving residential, vacation rental, commercial, and post-construction clients across **Mobile County** and **Baldwin County, Alabama**.

## Architecture Overview

Generated HTML is intentionally kept **out of Git source history** (`/dist/` is gitignored and built deterministically during CI/CD deployment).

```text
├── .github/workflows/deploy.yml     # CI/CD: builds /dist, validates sitemaps & runs 25-point SEO QA gate
├── content/
│   ├── case-studies/                # Verified Google Review client walkthrough vignettes
│   └── resources/                   # Structured Gulf Coast cleaning guides & checklists
├── data/
│   ├── business.json                # Centralized verified business identity & guardrails
│   ├── pages.json                   # Core commercial, directory, county & policy pages
│   ├── redirects.json               # 204 verified 1-hop legacy URL equity-recovery redirects
│   ├── locations/                   # Structured city & neighborhood databases
│   ├── services/                    # 14 structured cleaning service definitions
│   └── serp/snapshots.json          # Per-location Organic & Local Pack intelligence dataset
├── public/                          # Optimized WebP images, self-hosted Woff2 fonts, CSS & progressive JS
├── scripts/
│   ├── build/build_site.py          # Zero-dependency Python 3 static site generator
│   ├── seo/generate_sitemaps.py     # Categorized XML sitemap & robots.txt generator
│   ├── seo/generate_serp_dashboard.py # Private Static SERP Command Center generator
│   └── validation/
│       ├── validate_sitemaps.py     # Automated XML sitemap bijection & canonical validator
│       └── seo_qa_gate.py           # 25-point SEO, schema, conversion & business-rule gate
├── seo/audit/                       # Complete 15-file SEO audit, inventory & SERP research deliverables
└── src/
    ├── components/                  # Reusable header, footer, service standards, LeadConnector quote & CTA bar
    └── templates/                   # Base, city hub, service-location, 404 & 1-hop redirect HTML templates
```

## Local Build & Quality Assurance

Requires Python 3.10+ (zero external pip packages required):

```bash
python scripts/build/build_site.py
python scripts/validation/validate_sitemaps.py
python scripts/validation/seo_qa_gate.py
```
