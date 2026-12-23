# Nova Scotia

**Rating: YELLOW (stale file).** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://novascotia.ca/natr/meb/data/exe/dp493v1gd.ZIP` |
| Format, login | File geodatabase inside a self-extracting EXE inside a ZIP; no login. We read the EXE as an archive and never run it. |
| CRS | EPSG:2961 |
| Count | 2,239 |
| Refresh | Meant to be nightly, but **the data inside was extracted 2026-10-15** and the latest issue date is 2026-10-13 |

**Trap:** the web server reports today's modified date. Freshness must come from `EXTRCT_DT` inside the data.

## Fields
| Need | Field |
|---|---|
| ID | `TENURE_NUM` |
| Holder | `HOLDR_NAME` (97% filled) |
| Share | **Missing** |
| Status | `STATUS_DS`: good standing 2,073; renewal application 96; new application 57; others 13 |
| Dates | `ISSUE_DATE`, `ANNV_DATE`, `EXPRY_DAT`, `TRMNTN_DT` |
| Work filed | **Missing** |

## Tenure and ground status
The main right is an **exploration licence**, not a "claim". Expired land can't be applied for before 10 a.m. the next day (s. 20), and late renewal is possible for up to 90 days (s. 22). Pending applications are published, but no-staking areas still need a source. Ground without a licence is `unknown`.

## Licence
The provincial portal lists it under the Open Government Licence - Nova Scotia (commercial use allowed, personal information exempt). The older bundled DP ME 493 licence also allows redistribution with attribution, but the department can terminate it at any time.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes | yes | unconfirmed for individuals | yes, without personal information | yes |

**To reach green:** the department confirms when the nightly extract will resume.
