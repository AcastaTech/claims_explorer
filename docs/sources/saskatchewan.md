# Saskatchewan

**Rating: GREEN for tenures.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://gis.saskatchewan.ca/arcgis/rest/services/Economy/Mineral_Tenure_Crown_Dispositions/MapServer` |
| Format, login | ArcGIS REST, 2,000 per request, no login |
| CRS | EPSG:2957 |
| Refresh | Latest effective date 2026-12-21. Schedule unconfirmed. |
| Counts | Dispositions 7,395 (layer 0); **re-opening lands 38 (2)**; lapsed 324 (3) |

The service text mentions a "Test Data Warehouse" although its data is current. Ask the ministry whether this is the production service.

## Fields
| Need | Field |
|---|---|
| ID | `DISPOSIT_1` |
| Holder and share | `OWNERS`, text such as `Name: 50.000%;  Name: 50.000%` |
| Status | `DISPOSIT_3` (only "Active"; lapsed ground is in layer 3) |
| Dates | `EFFECTIVED`, `GOODSTANDI` (due) |
| Work filed | **Missing.** `WORKWAITIN` is Yes/No; its meaning is unconfirmed. |

## Tenure and ground status
A **disposition** is any Crown mineral right: permit, claim or lease. From regulation C-50.2 Reg 27:
- A claim runs one year and continues yearly while work is met: C$15/ha in years 2 to 10, then C$25/ha.
- It lapses without notice if work isn't met (s. 87).
- Lapsed land stays closed until at least 10 business days after a reopening notice (s. 88).

So **lapsed is not open**. Layer 3 is `unknown`, and layer 2 gives the official opening time (now 5 January 2027, 10:00). Ground with no disposition stays `unknown` because no province-wide no-staking layer was found.

## Licence
[Standard Unrestricted Use Data Licence 2.0](https://gisappl.saskatchewan.ca/Html5Ext/Resources/GOS_Standard_Unrestricted_Use_Data_Licence_v2.0.pdf): commercial use allowed with attribution; Personal Information exempt.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes | yes | unconfirmed for individuals | yes, without personal information | yes |
