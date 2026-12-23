# Northwest Territories

**Rating: YELLOW, one browser check from green.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Best endpoint | `https://www.geomatics.gov.nt.ca/Downloads/Vector/Mineral_Tenure/MineralTenureAll.zip` (6.6 MB shapefiles, no login) |
| Also | `https://www.apps.geomatics.gov.nt.ca/arcgis/rest/services/GNWT/Economy_LCC/MapServer` |
| CRS | ZIP EPSG:4269; service 102002 |
| Refresh | ZIP files dated 2026-12-22 |
| Counts | Claims 34,520 (active 1,099); leases 1,850 (active 898); permits 1,271 (active 69) |

**Use the ZIP.** The service layers leave out 668 claims with status `LEASED`.

## Fields
| Need | Field |
|---|---|
| ID | `CLAIM_NUM` |
| Holder and share | `OWNERS`, text such as `Name (100%)` |
| Status | `CLAIM_STAT` |
| Dates | `ISSUE_DT`, `ANNIV_DT`, `CANCEL_DT`, `GROUND_OPEN_DATE` (`GROUND_OPE` in the ZIP) |
| Work filed | **Missing** |

Some leases have future issue dates (to 2027-02-18). Keep them, but flag them.

## Tenure and ground status
`GROUND_OPEN_DATE` is the registry's own reopening date, which is valuable. Claims are still **physically staked**; online staking is planned. Ground may be staked but unrecorded, so don't show a firm `open`. Withdrawal, protected and settled-claim areas are published in `GNWT/PlanningCadastre_LCC`.

## Licence
open.canada.ca lists "Mineral Tenure All" under the Open Government Licence - Northwest Territories. The licence page timed out or redirected, so **its text is unread**.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| likely yes; text unread | likely yes | unconfirmed for individuals | likely yes | likely yes |

**To reach green:** read the licence in a browser and confirm the commercial-use line.
