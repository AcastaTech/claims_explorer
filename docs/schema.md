# Database schema

```
registry ──► raw file (Cloud Storage, unchanged) ──► src.<dataset> (as published) ──► core.* (common)
```

- `src` has one table per dataset, 44 in all, replaced on each load.
- `core` keeps history. Nothing is overwritten: an old version gets a `valid_to` time.
- Staff login columns are not loaded. The raw files keep them and are private.

```mermaid
erDiagram
  jurisdictions ||--o{ datasets : has
  datasets ||--o{ ingestion_runs : "loaded by"
  datasets ||--o{ tenures : lists
  datasets ||--o{ ground_status : lists
  tenures ||--o{ tenure_versions : "changes over time"
  tenures ||--o{ changes : logs
  tenure_versions ||--o{ ownership : "owned through"
  holders ||--o{ ownership : owns
```

| Table | One row is |
|---|---|
| `core.tenures` | One official claim, lease, licence or permit, with our stable ID |
| `core.tenure_versions` | What the registry said about it over a period |
| `core.holders`, `core.ownership` | Owners as written, and their share |
| `core.ground_status` | A parcel or area: `open`, `restricted`, `held` or `unknown`, with the reason |
| `core.changes` | New, renewed, transferred, moved, status changed, no longer listed |
| `core.ingestion_runs` | One load: time, row counts, raw file, checksum, source date |
| `core.tenure_index` | A slim copy of current tenures for fast filtering; refreshed after each load |
| `core.geometry_repairs` | A shape we had to fix, and why |

Use `core.current_tenures` and `core.current_ground` for today's picture.

## Traps
- `status = 'unknown'` means the registry publishes no status. `core.datasets.not_published` lists missing fields.
- `work_dollars` differs by registry: unused credit in Quebec, total spending in Newfoundland and Labrador. Never compare them. BC gives a count in `work_filings`.
- Nunavut and NWT include old records. Filter on `status`.
- One Newfoundland licence covers many claims, so compare jurisdictions by **area**, not count.
- Quebec and Ontario overlays test the **centre** of a parcel. An `open` parcel can still be partly restricted at its edges.
- `reopens_at` never proves that ground is open.
- Areas can overlap (restrictions over claims, placer over hard rock). Don't add them up without an overlay.
- The first load is a baseline. Changes are logged from the second load on.
