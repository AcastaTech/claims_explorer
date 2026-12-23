# Manitoba

**Rating: YELLOW (does the open licence cover this service?).** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://rdmaps.gov.mb.ca/arcgis/rest/services/MapGallery/Mineral_Dispositions/MapServer` |
| Richer alternative | `https://rdmaps.gov.mb.ca/arcgis/rest/services/iMaQs/imaqsMining/MapServer` |
| Format, login | ArcGIS REST, 1,000 per request, no login |
| CRS | EPSG:26914 |
| Refresh | Latest recorded date 2026-10-08. Schedule unconfirmed. |
| Counts | Claims 6,526 (layer 1); mineral leases 3,830 (2); exploration licences 170 (3); mining restricted 2,085 (21) |

## Fields
| Need | Field |
|---|---|
| ID | `CNUMBER` |
| Holder | `HOLDER`; share **missing** |
| Status | Only in the iMaQs service |
| Dates | `STAKED`, `RECORDED`, `EXPIRES`, as **text** `YYYY/MM/DD` |
| Work | `CASH_IN_LIEU_COUNT` in iMaQs only |

## Tenure and ground status
Claims in unsurveyed territory are staked with posts, and holders have 30 days to record them. Staked but unrecorded ground exists, so don't show a firm `open`. The restricted layer includes First Nations land selections, some still pending.

## Licence
Manitoba's [copyright page](https://www.gov.mb.ca/legal/copyright.html) says the OpenMB licence covers most public government information. The licence allows use "including for commercial purposes" and exempts Personal Information. Nothing on the map service names a licence.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| unconfirmed, likely yes | same | unconfirmed for individuals | same | same |

**To reach green:** one written line from the department. Draft in [permission-requests.md](permission-requests.md).
