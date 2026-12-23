# Quebec

**Rating: GREEN with conditions. The most complete source in Canada.** Checked 2026-12-23.

## Access
| Item | Value |
|---|---|
| Endpoint | `https://diffusion.mern.gouv.qc.ca/Public/GESTIM/telechargements/Province_shape/` |
| Format, login | Shapefile ZIPs, no login. A 710 MB GeoPackage also exists. |
| CRS | EPSG:4269 |
| Refresh | At least weekly. Files changed on Monday 2026-12-21 and again on Tuesday 2026-12-22. |

The ZIP path in the build brief now returns 404.

| File | Records | Use |
|---|---:|---|
| `TITRES_ACTIFS_ACTIVE_TITLES.zip` | 237,256 shapes, 218,153 titles | `held` |
| `TERRAIN%20OUVERT_AVAILABLE%20LAND_ALL.zip` | 2,945,898 | `open` |
| `TITRES%20DEMANDE_TITLES%20PENDING_ALL.zip` | 6,854 applications on 1,829 parcels | `unknown` (pending) |
| `AUTRES.zip`, layer `CONTRAINTES_RESTRICTIONS` | 7,195 | `restricted` |

One title can have several shapes, so count distinct `TIT_NO`, not rows.

## Fields
| Need | Field |
|---|---|
| ID | `TIT_NO` |
| Holder and share | `DET_LIST` (all holders, ID and %), `DET_NOM`, `DET_POURC` |
| Status | `STI_CODE`: active 234,968; suspended 2,269; renewal pending 19 |
| Issue, due | `TIT_DAT_EM`, `TIT_DAT_EX` |
| Work | `TIT_CRE_CU` excess credit, `TIT_TR_REQ` required work, `TIT_DR_REQ` fees |

## Tenure and ground status
- The claim (`CDC`, obtained by map designation) was renamed **exclusive exploration right** by a law assented to 29 November 2024. The official page says it renews for two-year periods. Initial term: secondary sources say three years; statute not read.
- `TERR_PRIVE` flags private land inside the available-land file. The restrictions layer also lists "Parcel of land in the private domain" as **exploration prohibited** (code 9). Show it as `unknown` in the open-land table; the restriction overlay decides.
- Restrictions: temporary suspension 4,431; allowed with conditions 1,726; prohibited 1,022; others 16.

## Licence
The GESTIM user agreement (`entente.pdf`) and user guide, in the same download area, let users sell, lease or distribute "new representations, derived works and products", **not the data in unmodified form**. We must cite the source, include the agreement and notify new users of it.

| Store | Display | Names | Bulk redistribute | Commercial |
|---|---|---|---|---|
| yes | yes, as our own map | unconfirmed (agreement is silent) | derived data only; raw files no | yes |

**For the lawyer:** does a cleaned CSV export count as a derived product?

## Available land is not all open
Checked 2026-12-23: in a random sample of 13,802 parcels listed as available and not private, 3,611 (26%) had their centre inside an area where exploration is prohibited or temporarily suspended. Most are proposed protected areas, proposed parks and national parks. We mark those `restricted`.
