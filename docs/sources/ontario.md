# Ontario

**Rating: RED (licence). Data quality is excellent.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://ws.lioservices.lrc.gov.on.ca/arcgis2/rest/services/MLAS/mlas_op/MapServer` |
| Format, login | ArcGIS REST (JSON, GeoJSON, PBF), 2,000 records per request, no login |
| CRS | EPSG:3857 |
| Refresh | Latest issue date 2026-12-22. Official schedule unconfirmed. |
| Counts | 411,356 claims (layer 1); 5,216,498 grid cells (layer 0); 3,041 leases (3); 16,792 alienations (11) |
| Full grid pull | About 2,609 requests. No bulk file found. |

## Fields (layer 1)
| Need | Field |
|---|---|
| ID | `TENURE_NUMBER_ID` |
| Holder and share | `HOLDER`, text such as `(50) Name, (50) Name`. The number is the percentage. |
| Status | `TENURE_STATUS_DESC` (nine values, including holds) |
| Issue, due | `ISSUE_DATE`, `CLAIM_DUE_DATE`; also `ANNIVERSARY_DATE`, `EXTENSION_DATE` |
| Work filed | **Missing** |

## Tenure and ground status
Claims are registered online on a provincial grid: single-cell, multi-cell and boundary claims. A **boundary claim** shares a cell with older claims, so two holders can exist in one cell. Work requirement: C$400 per cell and C$200 per boundary claim a year (O. Reg. 65/18, from search results; e-Laws text not read directly).

The grid publishes availability directly:

| Code (status, reason) | Legend | Cells | Our state |
|---|---|---:|---|
| A,N | Available | 2,721,139 | `open` |
| A,C | Available | 186,828 | `unknown` until the reason letter is explained |
| A,M | Available | 10,971 | `unknown` until the reason letter is explained |
| U,R | Unavailable | 1,768,714 | `restricted` or `held`, by overlay |
| U,T | Unavailable | 509,074 | `restricted` or `held`, by overlay |
| U,M | Unavailable | 19,771 | `restricted` or `held`, by overlay |
| U,P | Pending | 1 | `unknown` |

**Trap:** `CELL_REOPENING_DATE` is filled on 343,145 cells but is in the future on only 398. Past dates also sit on unavailable cells. A reopening date never proves that ground is open.

**Unconfirmed:** the meaning of reason letters N, C, M, R, T. The ministry can settle it.

## Licence
- The [ministry terms](https://www.geologyontario.mndm.gov.on.ca/index.html) say "any commercial use of all or part of the Content is prohibited without the prior written permission of the ministry". They name "creation of value-added products".
- [Ontario copyright page](https://www.ontario.ca/page/copyright-information): "The materials may only be reproduced for commercial purposes under a licence from the King's Printer". Open Government Licence material is excepted, but data.ontario.ca lists mining claims under King's Printer.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| no | no | no | no | **no, without written permission** |

**Option:** send the request in [permission-requests.md](permission-requests.md). Do not build the connector before a reply.
