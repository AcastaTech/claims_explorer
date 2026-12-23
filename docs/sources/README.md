# Source comparison

Phase 0 audit, checked 2026-12-23. Every licence is judged for **commercial** use. These are readings by an engineer, not legal advice.

| Jurisdiction | Rating | Main records | Freshness | Holder / share | Due date | Work filed | Open ground published? | Main problem |
|---|---|---:|---|---|---|---|---|---|
| [Quebec](quebec.md) | 🟢 | 218,153 titles | Weekly | yes / yes | yes | yes | **Open, pending and restricted** | Raw files can't be redistributed |
| [BC](british-columbia.md) | 🟢 | 42,641 | Daily | yes / primary owner | yes | counts | Pending and restricted | Doesn't state "open" directly |
| [Saskatchewan](saskatchewan.md) | 🟢 | 7,395 | 2 days old | yes / yes | yes | no | Reopening and lapsed only | No no-staking layer |
| [Yukon](yukon.md) | 🟢 | 205,181 claims | 6 days old | yes / yes | yes | no | Restricted only | Physical staking |
| [Nunavut](nunavut.md) | 🟢 | 34,606 (3,792 active) | "Continual" | yes / yes | yes | no | no | No restriction layer |
| [NWT](northwest-territories.md) | 🟡 | 34,520 (1,099 active) | 1 day old | yes / yes | yes | no | Reopening dates and restricted | Licence text unread |
| [Nova Scotia](nova-scotia.md) | 🟡 | 2,239 | **10 weeks old** | yes / no | yes | no | Pending only | Stale extract |
| [Manitoba](manitoba.md) | 🟡 | 6,526 | Oct 2026 | yes / no | yes | partial | Restricted only | Licence scope |
| [Newfoundland and Labrador](newfoundland-and-labrador.md) | 🟡 | 4,755 licences | Real time | yes / no | yes | dollars | Cancelled and restricted | No copies to third parties |
| [New Brunswick](new-brunswick.md) | 🟡 | 1,380 | Back online after an outage | no / no | **no** | no | no | Boundaries only; licence conflict |
| [Ontario](ontario.md) | 🔴 | 411,356 | 1 day old | yes / yes | yes | no | **Open, pending and unavailable** | **Commercial use prohibited** |
| [Alberta](alberta.md) | 🔴 | unknown | unknown | unknown | unknown | unknown | unknown | Server returns 404 |
| [PEI](prince-edward-island.md) | 🔴 | none | none | none | none | none | none | Paper registry only |

🟢 bulk source with ID, shape, status and date, and confirmed terms. 🟡 usable, with one open problem. 🔴 no usable source, or terms forbid our use.

## Permissions

| Jurisdiction | Store | Display | Company names | Individuals' names | Bulk export | Commercial |
|---|---|---|---|---|---|---|
| BC, SK, YT, NU | yes | yes | likely yes | unconfirmed | yes, no personal info | yes |
| QC | yes | yes | unconfirmed | unconfirmed | derived only | yes |
| NS | yes | yes | likely yes | unconfirmed | yes, no personal info | yes |
| NWT, MB | likely | likely | likely | unconfirmed | likely | likely |
| AB | yes | yes | unconfirmed | unconfirmed | yes, no personal info | yes |
| NB | conflict | conflict | not published | not published | conflict | conflict |
| NL | unconfirmed | unconfirmed | unconfirmed | unconfirmed | **no** | unconfirmed |
| ON | **no** | **no** | **no** | **no** | **no** | **no** |

"Likely" still means **off** until confirmed.

## Recommended order

1. **Quebec** (pilot instead of Ontario): the only cleared source that supports all three meanings of "available".
2. **BC**: daily refresh gives the best early test of change tracking.
3. **Saskatchewan, Yukon, Nunavut**: cleared; same ArcGIS access pattern.
4. **NWT, Nova Scotia, Manitoba**: after one small confirmation each.
5. **Ontario, Newfoundland and Labrador**: as soon as permission arrives. Ontario moves to the front if granted.
6. **New Brunswick, Alberta**: when the data is reachable. **PEI**: documented only.

## Rules learned for later phases
- A due date, lapse or cancellation never means open. SK, NL, BC, NS and Ontario all have a separate reopening step or time.
- Judge freshness by dates inside the data, not HTTP headers (Nova Scotia).
- Validate dates: Nunavut has a 2121 issue date and BC uses 1900-01-01 as a blank.
- Count distinct titles, not shapes (Quebec), and use the most complete file (NWT).
- Placer and hard-rock rights can overlap, so ground status depends on the mineral type.
