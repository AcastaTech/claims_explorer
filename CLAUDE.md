# Canada mineral claims

Canada-wide mineral tenure database, change history and public map. Informational and educational: **no payments of any kind**. Some parts are visible only to users the owner approves.

## Commands
```bash
uv sync                                        # install
uv run pytest                                  # fixture checks
uv run python scripts/fetch_sample.py          # refresh all samples (makes live requests)
uv run python scripts/fetch_sample.py bc sk    # refresh some
```
After a refresh, run the tests before committing.

### Loading the database (Google Cloud project `acasta-claims`, Montréal)
```bash
infra/setup.sh      # create cloud resources; safe to re-run
infra/deploy.sh     # build the loader and update the job
gcloud run jobs execute load --project=acasta-claims --region=northamerica-northeast1 --args=load,bc      # one jurisdiction or dataset
gcloud run jobs execute load --project=acasta-claims --region=northamerica-northeast1 --args=publish,bc   # re-run the mapping only
```
After changing `loader/schema.sql` or `loader/sources.py`, deploy, then run with `--args=init` while no load is running.
Quebec order: load `qc_restrictions`, run `--args=refresh`, then publish `qc_available_land`. Its "available" file ignores the restrictions.
Always pass `--project=acasta-claims`; the machine's default project is a different product. Load data in Cloud Run, not on the laptop.

### Explorer website (private)
```bash
infra/deploy_explorer.sh                             # build and deploy; only your gcloud account gets access
VIEWERS=a@example.com,b@example.com infra/deploy_explorer.sh   # also give these people access
```
`https://explorer-213092944030.northamerica-northeast1.run.app`, behind Google login (IAP). It shows owner names and uncleared jurisdictions, so never allow public access to it. To run it locally, start the Cloud SQL proxy, set `DB_HOST`, `DB_PORT` and `DB_PASSWORD` (secret `claims-explorer-password`), then `uv run uvicorn explorer.app:app`.

## Where things are
| Path | Content |
|---|---|
| `docs/sources/README.md` | Comparison, ratings, order. Start here. |
| `docs/sources/<jurisdiction>.md` | Endpoint, fields, rules, licence |
| `docs/sources/context-layers.md` | Parks, occurrences, geology, work reports |
| `docs/sources/permission-requests.md` | Drafts for the owner to send |
| `scripts/fetch_sample.py` | Sampler and pseudonymiser |
| `tests/fixtures/` | Committed samples with `provenance.json` |
| `loader/sources.py` | Every dataset and each jurisdiction's publish permission |
| `loader/mapping.py` | How each source table maps to the common tables |
| `loader/schema.sql` | Common tables, commented |
| `explorer/` | Private website: `app.py` is the backend, `static/` the page |
| `docs/schema.md` | Diagram and field availability |
| `samples_restricted/`, `data/` | Git-ignored. Never commit. |

## Rules
- Never merge the three meanings of "available": open to stake, expiring soon, likely to sell.
- Ground is `open`, `restricted`, `held` or `unknown`. Use `unknown` when the data can't support a firm answer. Unclaimed is not open.
- On anything other people can see, never show or export a jurisdiction whose `core.jurisdictions.cleared_to_publish` is false. Enforce this on the server.
- `looks_like_company = false` may be a person. Treat the name as personal information.
- An unclear licence means not permitted. Judge licences for commercial use.
- Never store or commit holder phone numbers, emails or addresses. Fixtures use fake holder names.
- Never merge holders on a fuzzy name match.
- Never invent an endpoint, field meaning or legal rule. Write "unconfirmed" and what would settle it.
- One request at a time per host, with pauses and a generic client name. Don't bypass logins, CAPTCHAs, blocks or TLS checks.
- Ask before billable resources, public deploys, DNS changes, sign-ups or email to anyone but the owner.
- Separate from every other Acasta repo, project and database.

## Decisions
| Date | Decision |
|---|---|
| 2026-12-23 | Python with uv; pyogrio, because its wheels include GDAL |
| 2026-12-23 | No connector framework until Phase 2 |
| 2026-12-23 | Owner: no payments; a single "approved by owner" flag gates walled features |
| 2026-12-23 | Owner: load every jurisdiction now, including Ontario and Newfoundland and Labrador, while seeking permission. They stay `cleared_to_publish = false`. |
| 2026-12-23 | Cloud SQL in Montréal, about US$37/month on `db-g1-small`; larger only during big loads |
| 2026-12-23 | The explorer connects as the database user `explorer`, which can only read. That is what makes its SQL box safe. |
| 2026-12-23 | A Quebec parcel is `open` only if its centre is outside prohibited and suspended areas (about 26% of a sample was inside) |
| 2026-12-23 | One `src` table per dataset feeds the `core` tables. An unknown status stops the publish. |
