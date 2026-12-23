# Alberta

**Rating: RED for now (no reachable data). The licence is good.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Dataset | "Metallic and Industrial Minerals Agreements"; also "Mineral Restrictions" |
| Listed endpoints | WMS on `gis.energy.gov.ab.ca` (`SREM_Metallic`, `SREM_Restrictions`), and the GeoView download page |
| Result | **Every address on `gis.energy.gov.ab.ca` returned 404 from our machine** |
| CRS | EPSG:3400, from metadata |
| Count | 938 in 2017 metadata. Current count unknown. |
| Fields | Unknown until a file can be opened |

A WMS only serves pictures, so we need the GeoView shapefile either way.

## Tenure and ground status
Alberta doesn't have staked claims. Companies apply for **agreements** (permits, licences, leases) over legal land descriptions. Returned land is unavailable for 30 days. Current terms are unconfirmed.

## Licence
Open Government Licence - Alberta: commercial use allowed, personal information exempt.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes | yes | unconfirmed | yes, without personal information | yes |

**Hand check:** open <https://www.alberta.ca/interactive-energy-maps> in your browser and try the metallic minerals GeoView download. If it works, this could move to yellow or green. If not, ask Alberta Energy for the file.
