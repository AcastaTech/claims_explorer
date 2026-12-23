# Canada mineral claims

Canada-wide mineral tenure database, change history and public map. **Current phase: 0 (source audit), awaiting review.** Stop at the end of every phase for approval.

## Commands
```bash
uv sync                                        # install
uv run pytest                                  # fixture checks
uv run python scripts/fetch_sample.py          # refresh all samples (makes live requests)
uv run python scripts/fetch_sample.py bc sk    # refresh some
```
After a refresh, run the tests before committing. New Brunswick's live service fails while its server is down.

## Where things are
| Path | Content |
|---|---|
| `docs/sources/README.md` | Comparison, ratings, order. Start here. |
| `docs/sources/<jurisdiction>.md` | Endpoint, fields, rules, licence |
| `docs/sources/context-layers.md` | Parks, occurrences, geology, work reports |
| `docs/sources/permission-requests.md` | Drafts for the owner to send |
| `scripts/fetch_sample.py` | Sampler and pseudonymiser |
| `tests/fixtures/` | Committed samples with `provenance.json` |
| `samples_restricted/`, `data/` | Git-ignored. Never commit. |

## Rules
- Never merge the three meanings of "available": open to stake, expiring soon, likely to sell.
- Ground is `open`, `restricted`, `held` or `unknown`. Use `unknown` when the data can't support a firm answer. Unclaimed is not open.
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
| 2026-12-23 | Proposed, not approved: Quebec replaces Ontario as the pilot |
