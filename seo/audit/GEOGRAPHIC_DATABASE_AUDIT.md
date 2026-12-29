# Geographic Database Audit
**Generated:** 2026-12-29 · **Builder:** `scripts/geo/import_census_geography.py` · **Files:** `data/geo/`

## Contents (all 50 states + DC)
| Layer | Records | Source | Notes |
| :--- | ---: | :--- | :--- |
| States + DC | 51 | Census Gazetteer 2024 + Vintage 2024 estimates | DC flagged `federal_district` |
| Counties / equivalents | 3,144 | Census Gazetteer 2024, Vintage 2024 county estimates | FIPS GEOIDs, centroid coordinates, CBSA link |
| Metro / micro areas (CBSA) | 925 | OMB July 2023 delineation + Census CBSA Gazetteer | county -> CBSA relationships |
| Census places | 32,041 | Census Gazetteer 2024 + 2020 place codes | 19,467 incorporated; CDPs flagged; county links from population-estimate place parts / 2020 codes |
| Places with population estimate | 19,479 | Census Vintage 2024 sub-county estimates | Census publishes no estimates for CDPs - left blank, never imputed |
| ZCTAs | 33,642 | Census ZCTA Gazetteer 2024 + 2020 ZCTA-county relationship file | primary county = largest land-area part; **not** treated as cities |
| Alabama GNIS populated places | 6,434 | USGS GNIS Domestic Names | point locations only; **no boundaries implied**; 5,891 are not Census places |

## Source registry (`data/geo/sources.csv`)
- **CENSUS_GAZ_2024_PLACE** — US Census Bureau 2024 Gazetteer - Places — https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip (retrieved 2026-12-29)
- **CENSUS_GAZ_2024_COUNTY** — US Census Bureau 2024 Gazetteer - Counties — https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_counties_national.zip (retrieved 2026-12-29)
- **CENSUS_GAZ_2024_ZCTA** — US Census Bureau 2024 Gazetteer - ZCTA5 — https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_zcta_national.zip (retrieved 2026-12-29)
- **CENSUS_GAZ_2024_CBSA** — US Census Bureau 2024 Gazetteer - CBSA — https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_cbsa_national.zip (retrieved 2026-12-29)
- **CENSUS_CODES_2020_PLACE** — US Census Bureau 2020 FIPS Place Codes (with county names) — https://www2.census.gov/geo/docs/reference/codes2020/national_place2020.txt (retrieved 2026-12-29)
- **CENSUS_CODES_2020_COUNTY** — US Census Bureau 2020 FIPS County Codes — https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt (retrieved 2026-12-29)
- **CENSUS_POPEST_V2024_SUB** — US Census Bureau Vintage 2024 Subcounty Population Estimates — https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024.csv (retrieved 2026-12-29)
- **CENSUS_POPEST_V2024_CO** — US Census Bureau Vintage 2024 County Population Estimates — https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv (retrieved 2026-12-29)
- **OMB_CBSA_DELINEATION_2023** — OMB/Census July 2023 CBSA Delineation (List 1) — https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx (retrieved 2026-12-29)
- **CENSUS_REL_2020_ZCTA_COUNTY** — US Census Bureau 2020 ZCTA5-to-County Relationship File — https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt (retrieved 2026-12-29)
- **USGS_GNIS_AL** — USGS GNIS Domestic Names - Alabama — https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_AL_Text.zip (retrieved 2026-12-29)

## Integrity rules enforced
- Every record carries `source_ids` and `retrieved` date; IDs are stable (`US-<ST>`, `C-<countyFIPS>`, `P-<placeGEOID>`, `Z-<zcta>`, `M-<cbsa>`, `G-<gnisId>`, `N-AL-...` informal districts).
- No neighborhood boundaries exist in the DB. Informal Mobile districts (Downtown / Midtown / West Mobile) are recorded only as coverage rows with `geographic_limitations` explaining that no official boundary exists.
- Findings: **Montrose and Fort Morgan are not Census places** (GNIS populated places only); Theodore, Grand Bay and Point Clear are CDPs (unincorporated) - their coverage rows say so.
- The national database is **research only**; it grants no service claims (see coverage database).

## Per-state summary
See `seo/audit/GEOGRAPHIC_DATABASE_BY_STATE.csv`.
