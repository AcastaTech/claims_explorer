# Context layers

Checked 2026-12-23. "OGL" means that government's open licence: commercial use with attribution. **Bold** marks a problem.

| Jurisdiction | No-staking areas | Mineral occurrences | Bedrock geology | Past work reports |
|---|---|---|---|---|
| ON | MLAS alienations, 16,792: **King's Printer**. Parks, 347, and conservation reserves, 306: OGL | **King's Printer / ministry terms** | **Ministry terms** | **King's Printer** |
| BC | Reserves, 2,383: OGL | MINFILE, 16,261: **Access Only** | 2,668: OGL | ARIS: **Access Only** |
| QC | Restrictions, 7,195: GESTIM agreement | SIGEOM: CC-BY 4.0 | SIGEOM, 616 MB: CC-BY 4.0 | SIGEOM Examine: CC-BY 4.0 |
| YT | Withdrawn, 1,646: OGL | 3,223: OGL | 28,565: OGL | Footprints, 10,834: OGL |
| NU | **Not found** beyond national layers | **Not found** | National raster | **Not found** |
| SK | **Province-wide layer not found** | 6,070: provincial open licence | 9,596 at 1:250,000: provincial open licence | Ground surveys, 8,540: licence unconfirmed |
| NS | **Not found** beyond national layers | Occurrence database: OGL | Provincial map: OGL | **Not found** |
| NB | **Not found** beyond national layers | Portal dataset, updated 2026-12-22: OGL | **Not checked** | "Reports of Work": OGL |
| NL | Mineral tenure layer 5, 388: **no third-party copies** | 7,814: **same terms** | GeoAtlas: **same terms** | **Not found** |
| NT | Withdrawals 31, interim 22, protected 96: licence unconfirmed | **Not found** | National raster | **Not found** |
| MB | Restricted, 2,085: licence unconfirmed | 2,620: licence unconfirmed | 2,355: licence unconfirmed | 8,900: licence unconfirmed |
| AB | "Mineral Restrictions": OGL, **unreachable** | Alberta Geological Survey datasets: OGL | Alberta Geological Survey: licence per dataset to confirm | **Not found** |
| PEI | National layers only | **Not found** | National raster | **Not found** |

## National sources

| Layer | Source | Records | Licence |
|---|---|---:|---|
| Protected areas (CPCAD) | `https://maps-cartes.ec.gc.ca/arcgis/rest/services/CWS_SCF/CPCAD/MapServer/0` | 22,438 | OGL Canada, yearly |
| Indigenous lands | `https://proxyinternet.nrcan.gc.ca/arcgis/rest/services/CLSS-SATC/CLSS_Administrative_Boundaries/MapServer/0` | 3,377 | OGL Canada |
| National parks | Same service, layer 1 | 46 | OGL Canada |
| Geology | `https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/cdn_geol_compil_en/MapServer` | raster | OGL Canada |

## What this means
- **A protected area is not always closed to staking**, and closed ground is not always a protected area. Use a mining registry's own restriction layer first. CPCAD alone supports "protected area overlap", not `restricted`.
- National geology is a **raster picture**. It works as a map backdrop but not for "claims on volcanic rock" queries.
- In BC, occurrences and work reports can be linked to but not copied. The province could grant permission.
