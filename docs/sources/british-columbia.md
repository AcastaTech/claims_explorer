# British Columbia

**Rating: GREEN.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://openmaps.gov.bc.ca/geo/pub/WHSE_MINERAL_TENURE.MTA_ACQUIRED_TENURE_SVW/ows` (WFS) |
| Format, login | GeoJSON and others, 10,000 records per page, no login |
| CRS | Served on request in EPSG:4326 |
| Refresh | Daily per the catalogue; latest issue date 2026-12-22 |
| Count | 42,641 tenures |
| No-staking reserves | WFS `WHSE_MINERAL_TENURE.MTA_SITE_SP`, 2,383 |

## Fields
| Need | Field |
|---|---|
| ID | `TENURE_NUMBER_ID` |
| Holder | `OWNER_NAME`; people appear as "Last, First" |
| Share | `PERCENT_OWNERSHIP`, `NUMBER_OF_OWNERS`. **Only the primary owner is listed** when there are several. |
| Type | `TITLE_TYPE_DESCRIPTION` (17 values) |
| Issue, due | `ISSUE_DATE`, `GOOD_TO_DATE` |
| Work filed | `STATEMENT_OF_WORK_EVENT_COUNT`, `CASH_IN_LIEU_EVENT_COUNT`. These are counts, not dollars. |

`1900-01-01` appears as a placeholder date. Treat it as missing.

## Tenure and ground status
- **Cell claims** are chosen on an online grid. **Legacy claims** (two-post, four-post) came from physical stakes and don't follow the grid.
- A claim forfeits at midnight on its good-to date if no work or cash payment is registered. A forfeited cell opens at 10:00:01 the next morning; ground under a legacy claim opens at once ([Claims FAQ](https://www2.gov.bc.ca/gov/content/industry/mineral-exploration-mining/mineral-titles/frequently-asked-questions/claims-faq)).
- Since 26 March 2025, a claim needs First Nations consultation **before** registration. Cells are tied up meanwhile. **Correction:** the separate application datasets are "Access Only", but the open tenure layer does include applications in process: 1,493 rows with `TENURE_SUB_TYPE_DESCRIPTION = APPLICATION` (985 mineral, 467 placer, 41 coal), close to the 1,521 on the program page.

So BC ground with no tenure, application or reserve is a good **candidate** for open. The registry does not say "open" itself, so keep it `unknown` with that reason until we decide otherwise.

## Licence
[Open Government Licence - British Columbia](https://www2.gov.bc.ca/gov/content/data/open-data/open-government-licence-bc) allows commercial use with attribution, and exempts Personal Information.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes | yes | unconfirmed for individuals | yes, without personal information | yes |

The full co-owner table is open-licensed but only comes through the warehouse's custom download form. MINFILE occurrences and ARIS reports are **Access Only**; see [context-layers.md](context-layers.md).
