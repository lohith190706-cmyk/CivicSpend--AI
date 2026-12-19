# Authentic Dataset Sources — CivicSpend AI (V2.0)

## Evaluated Public Procurement Sources

| Source | Portal / Catalog URL | Coverage & Format | Access Method | Selection Decision |
| :--- | :--- | :--- | :--- | :--- |
| **World Bank Procurement Notices (`DS00979`)** | https://financesone.worldbank.org/procurement-notice/DS00979 | Global (430,209+ records, Sep 2005 – Dec 2026); JSON / CSV | Unauthenticated REST API (`datacatalogapi.worldbank.org`) & Portal download | **Selected (Primary V2.0 Dataset)** |
| **Open Contracting Data Registry** | https://data.open-contracting.org/ | 100+ country/sub-national OCDS publishers; JSON / CSV / Excel | Per-publisher bulk downloads | Deferred (heterogeneous publisher schemas) |
| **Global Public Procurement Database (GPPD, `0038958`)** | https://datacatalog.worldbank.org/search/dataset/0038958/global-public-procurement-database | National-level procurement governance indicators (2017–2019); Excel | Portal download / Data 360 API | Deferred (country-level governance metrics rather than notice/contract records) |

## Selected Primary Dataset: World Bank Procurement Notices (`DS00979`)

- **Dataset ID / Resource ID**: `DS00979` / `RS00909`
- **Publisher**: The World Bank Group (Finances One / Data Catalog)
- **Original Source URL**: https://financesone.worldbank.org/procurement-notice/DS00979
- **Programmatic API Endpoint**:
  `https://datacatalogapi.worldbank.org/dexapps/fone/api/apiservice?datasetId=DS00979&resourceId=RS00909&top=500&skip=0&type=json`
- **Total Remote Records Observed**: 430,209 (as of 2026-12-19)
- **V2.0 Local Acquisition Window**: Most recent 2,000 records (`skip=428209` to `430209`)
- **Update Frequency**: Continuous / ongoing as World Bank-financed procurement notices are published
- **License**: Creative Commons Attribution 4.0 International (CC BY 4.0) — https://datacatalog.worldbank.org/public-licenses

## Download Instructions

```powershell
python scripts/download_data.py --limit 2000 --batch-size 500
```

Pass `--limit 0` to fetch all available records from the API. Original raw files are preserved unmodified in `data/raw/`.

## Selection Rationale

1. **Authenticity & Traceability**: Every record includes a unique numeric `id` and a direct World Bank detail URL (`https://projects.worldbank.org/en/projects-operations/procurement-detail/OP...`).
2. **Programmatic Reliability**: Supports paginated JSON retrieval without API key barriers.
3. **Analytical Dimensions**: Includes `project_id`, `project_name`, `bid_description`, `country_code`, `country_name`, `region`, `sector`, `notice_type`, `procurement_category`, `procurement_method`, `publication_date`, and `deadline_date`.
4. **Known Scope Boundary**: `DS00979` tracks procurement notices (bids, expressions of interest, contract award notices) and **does not** contain monetary contract award amounts.
