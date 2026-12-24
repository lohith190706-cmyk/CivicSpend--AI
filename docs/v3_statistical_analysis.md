# V3.0 Statistical Methodology & Results — CivicSpend AI

Generated from `data/processed/statistical_summary.json` via `scripts/generate_statistics.py`.

## 1. Descriptive Statistics

### `deadline_duration_days` (Valid Non-Negative, `n = 1,999`)
- **Mean**: `4.8984` days (95% CI: `[4.3881, 5.4088]`)
- **Median**: `0.0` days | **Mode**: `0.0` days
- **Std Dev**: `11.6423` | **Variance**: `135.5427`
- **Min / Max**: `0.0` / `83.0` days
- **Q1 / Q3 / IQR**: `0.0` / `0.0` / `0.0`

### `publication_calendar_year` & `publication_fiscal_year` (`n = 2,000`)
- All `2,000` notices in this recent window fall in calendar year `2026` (World Bank fiscal year `2027`), resulting in **zero variance** (`std_dev = 0.0`). Consequently, correlation with `publication_calendar_year` is not computed.

## 2. Hypothesis Tests

### Test 1: Chi-Square Test of Independence (`region_clean` vs `notice_type_clean`)
- **Hypothesis ($H_0$)**: Notice type distribution is independent of World Bank region.
- **Sample Size**: `1,782` (excluding `Unspecified` region)
- **Result**: $\chi^2 = 109.7580$, `df = 24`, `p = 6.22e-13`, Cramér's $V = 0.1241$ (significant at $\alpha = 0.05$).
- **Limitations**: `40.0%` of expected cell counts are `< 5` due to rare notice types (`General Procurement Notice`, `Invitation for Prequalification`), exceeding Cochran's 20% guideline. Indicates statistical association only, not causation.

### Test 2: Chi-Square Test of Independence (`procurement_category_clean` vs `procurement_method_clean`)
- **Hypothesis ($H_0$)**: Procurement method selection is independent of procurement category.
- **Sample Size**: `1,964` (top 4 categories $\times$ top 6 methods)
- **Result**: $\chi^2 = 1823.5844$, `df = 15`, `p < 1e-16`, Cramér's $V = 0.5563$ (strong association; `0.0%` of expected cells `< 5`).
- **Limitations**: Reflects World Bank procurement rules linking Goods/Works to RFB/RFQ and Consultant Services to CQS/QCBS/ICS; association does not imply causation.

### Test 3: Kruskal-Wallis H-Test (`deadline_duration_days` across `notice_type_clean`)
- **Hypothesis ($H_0$)**: Valid publication-to-deadline duration distributions are identical across notice types (`Contract Award`, `Invitation for Bids`, `Request for Expression of Interest`).
- **Result**: $H = 1536.5978$, `p < 1e-16` (significant at $\alpha = 0.05$).
- **Limitations**: Non-parametric test suited to right-skewed, zero-inflated durations; `Contract Award` notices typically set `deadline_date == publication_date` (0 days), whereas IFBs and REOIs provide multi-week bidding windows.
