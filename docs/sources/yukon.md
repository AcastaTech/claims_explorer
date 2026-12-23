# Yukon

**Rating: GREEN for tenures. "Open to stake" can't be firm.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://mapservices.gov.yk.ca/arcgis/rest/services/GeoYukon/GY_Mining/MapServer` |
| Format, login | ArcGIS REST, 2,500 per request, no login |
| CRS | EPSG:3578 |
| Refresh | Latest recorded date 2026-12-17. Official schedule unconfirmed. |
| Counts | Quartz claims 170,031 (layer 36); placer claims 35,150 (11); quartz leases 1,992 (37); withdrawn areas 1,646 (54) |

## Fields
| Need | Field |
|---|---|
| ID | `GRANT_NUMBER` |
| Holder and share | `OWNER_NAME`, text such as `Name - 100%` |
| Status | `TENURE_STATUS`: Active, Expired, Pending |
| Dates | `STAKING_DATE`, `RECORDED_DATE`, `EXPIRY_DATE` |
| Work filed | **Missing** |

## Tenure and ground status
- **Quartz** claims cover hard-rock minerals; **placer** claims cover loose gravel, mainly gold. Both can cover the same ground, so check availability separately for each.
- Claims are physically staked with posts and then recorded. Ground can be staked before any map shows it, so never show a firm `open`.
- Withdrawn areas have separate quartz, placer and coal flags. Most (1,549) are First Nation Category B settlement land.
- Unconfirmed: whether these layers include every unsurveyed claim, and when lapsed ground reopens. A mining recorder can settle both.

## Licence
Listed under the Open Government Licence - Yukon on open.canada.ca. Search results show version 2.0 allows use "including for commercial purposes" and excludes personal information. The [licence page](https://open.yukon.ca/node/15612) blocks automated reading, so **please read it once in a browser**.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes | yes | unconfirmed for individuals | yes, without personal information | yes |
