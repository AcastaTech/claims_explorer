# Newfoundland and Labrador

**Rating: YELLOW (licence). Export is not allowed.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://dnrmaps.gov.nl.ca/arcgis/rest/services/GeoAtlas/Mineral_Lands/MapServer` |
| Format, login | ArcGIS REST, 1,000 per request, no login |
| CRS | Custom NAD27 Transverse Mercator; request EPSG:4326 |
| Refresh | Described as real time; latest stake date 2026-12-22 |
| Counts | Staked licences 4,755 (layer 0); historical 43,187 (2); cancelled, not reopened 354 (3); gazetted notices 0 (4); other tenure and parks 388 (5) |

## Fields
| Need | Field |
|---|---|
| ID | `LICENSE_NBR` |
| Holder | `CLIENT_NAME`; share **missing** |
| Status | `STATUS`: issued 4,590; recorded 127; others 38 |
| Dates | `STAKEDATE`, `ISSDATE`, `RPTDUE`, `EXPIRYDATE` |
| Work | `TOTAL_EXP`, dollars as text. **The only source with a direct work-spend figure.** |

## Tenure and ground status
One **licence** groups many claims (`NUMCLAIMS`), so count licences and claims separately. Cancelled land reopens after 9:00 a.m. on the 32nd clear day after its Gazette notice (CNLR 1143/96, s. 62). Layer 3 is therefore `unknown`, not `open`. Layer 5 gives parks and exempt land as `restricted`. This is one of the few places where `open` could be derived well.

## Licence
[GeoAtlas disclaimer](https://geoatlas.gov.nl.ca/custom/help/MineralLands_Help.html): "The user agrees not to provide a digital reproduction or copy of this product to a third party. Derivative products should acknowledge the source".

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| unconfirmed | unconfirmed: map tiles may be a "digital copy" | unconfirmed | **no** | unconfirmed |

**Option:** send the draft in [permission-requests.md](permission-requests.md).
