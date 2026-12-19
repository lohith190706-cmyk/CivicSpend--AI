# Data Dictionary — World Bank Procurement Notices (`DS00979`)

Profiled against `data/raw/world_bank_procurement_notices_ds00979.json` (**2,000 records**, **16 columns**).

| Column Name | Raw Type | Missing % | Example (Actual Record) | Business Meaning & Validation Rules |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `int64` | 0.00% | `484789` | Unique World Bank procurement notice identifier. **Required**; must be a positive integer; duplicates rejected. |
| `project_id` | `str` | 0.00% | `P173487` | World Bank project identifier linking the notice to a financed project. **Required**; non-empty string. |
| `project_name` | `str` | 0.00% | `Agriculture Value Chain Development Project (ICARE)` | Official title of the World Bank-financed project. Optional string. |
| `bid_description` | `str` | 0.20% | `Matching Grant (fertilizer)` | Description of the goods, works, or services being procured. Optional string. |
| `country_code` | `str` | 24.85% | `ID` | ISO-like 2-letter country code of the borrower/project. Nullable (missing in regional/unmapped notices). |
| `country_name` | `str` | 10.90% | `Indonesia` | Country name associated with the notice. Nullable. |
| `region` | `str` | 10.90% | `East Asia And Pacific` | World Bank geographic region classification. Nullable. |
| `sector` | `str` | 29.85% | `Agricultural markets, commercialization and agri-business;...` | Semicolon-delimited World Bank sector tags. Nullable. |
| `notice_type` | `str` | 0.00% | `Contract Award` | Stage/type of procurement notice (e.g., `Contract Award`, `Invitation for Bids`). **Required**; non-empty string. |
| `procurement_category` | `str` | 0.20% | `Goods` | High-level procurement category (`Goods`, `Works`, `Consultant Services`, `Non-consulting Services`). Nullable. |
| `procurement_method` | `str` | 0.20% | `Request for Quotations` | Selection/bidding method used for the notice. Nullable. |
| `publication_date` | `str` | 0.00% | `30-Nov-2026` | Date the notice was published (`DD-Mon-YYYY` in raw JSON, normalized to ISO `YYYY-MM-DD`). **Required**; must parse as valid date. |
| `deadline_date` | `str` | 0.00% | `30-Nov-2026` | Submission or notice deadline date (`DD-Mon-YYYY` in raw JSON, normalized to ISO `YYYY-MM-DD`). Optional; if present, must parse as valid date. |
| `publication___fiscal_year` | `int64` | 0.00% | `2027` | World Bank fiscal year of publication. Optional integer (validated in range 1990–2035). |
| `publication___calendar_year` | `int64` | 0.00% | `2026` | Calendar year of publication. Optional integer (validated in range 1990–2035). |
| `url` | `str` | 0.00% | `https://projects.worldbank.org/en/projects-operations/procurement-detail/OP00484789` | Direct URL to the authoritative World Bank notice page. **Required** column for provenance. |

> **Note on Monetary Fields**: The World Bank `DS00979` Procurement Notices dataset does not include contract award monetary values or currency columns.
