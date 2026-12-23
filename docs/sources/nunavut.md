# Nunavut

**Rating: GREEN for tenures.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://geo.sac-isc.gc.ca/geomatics/rest/services/Donnees_Ouvertes-Open_Data/` |
| Services | `Claim_minier_NU_Mineral_Claim` 34,606; `Bail_minier_NU_Mining_Lease` 893; `Permis_exploration_NU_Prospecting_Permit` 2,600 |
| Format, login | ArcGIS REST; SHP, FGDB and CSV downloads; no login |
| CRS | EPSG:4617 |
| Refresh | Listed as "continual"; latest valid issue date 2026-11-30 |

## Fields
| Need | Field |
|---|---|
| ID | `CLAIM_NUM` |
| Holder and share | `OWNERS`, text such as `Name (60%), Name (40%)` |
| Status | `CLAIM_STAT`: active 3,792; cancelled 27,673; converted 2,106; leased 453; others 582 |
| Dates | `ISSUE_DATE`, `ANNIV_DT`, `CANCEL_DT` |
| Work filed | **Missing** |

Only about 11% of rows are active claims. History is included, which helps change tracking. One issue date is in the year **2121**, so validate dates.

## Tenure and ground status
- Claims have been selected online on a grid since 30 January 2021. A **prospecting permit** is an earlier, larger exploration right.
- The older (2014) regulation reopened cancelled ground at noon on the day after the first business day following cancellation. The current rule is **unconfirmed**; section 56 of SOR/2014-69 settles it.
- `open` also needs Inuit Owned Lands and withdrawn areas. That source is not yet found, so ground without a claim is `unknown`.

## Licence
[Open Government Licence - Canada](https://open.canada.ca/en/open-government-licence-canada): commercial use allowed with attribution; Personal Information exempt.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes | yes | unconfirmed for individuals | yes, without personal information | yes |
