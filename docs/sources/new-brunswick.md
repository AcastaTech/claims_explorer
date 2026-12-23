# New Brunswick

**Rating: YELLOW, weak. Boundaries only, and the live service is down.** Checked 2026-12-23.

## Access
| Item | Live service | Open data portal copy |
|---|---|---|
| Endpoint | `https://gis-erd-der.gnb.ca/server/rest/services/OpenData/Mineral_Claims/MapServer/0` | `https://gnb.socrata.com/datasets/4m9f-xs5a` |
| Count | 1,379 | 911 in the ZIP |
| Currency | Worked once, then returned "Could not access any server machines" on every retry | **April 2020** |
| CRS | EPSG:2953 | EPSG:4326 |

The NB e-CLAIMS registry site returned 403 to our client. We did not try to get around it.

## Fields
Only `TENURE_NUMBER_ID`, `TENURE_TYPE_CODE`, timestamps and shape. **Holder, share, status, due date and work are all missing.** This source can show "held", and nothing about expiry or likelihood to sell.

## Tenure and ground status
Claims are registered online in e-CLAIMS as map units. The Minister can withdraw and reopen land. A new Mineral Resources Act (Bill 45) may be replacing the Mining Act; whether it is in force is **unconfirmed**. Ground without a claim is `unknown`.

## Licence
The portal lists the dataset under the Open Government Licence - New Brunswick, which allows commercial use. The live service's own metadata says "**Distribution: not to distribute**". These conflict.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes (2020 copy); unconfirmed (live) | same | not published | same | same |

**Option:** ask the department to confirm the licence and share due date and status. Draft in [permission-requests.md](permission-requests.md).
