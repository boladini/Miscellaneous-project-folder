# Curiosity Pipeline

An autonomous reading curator. Every weekday morning it finds long-form essays, newsletters and
accessible papers across seven knowledge domains, scores each against four "curiosity
triggers", and delivers the best 3–5 per week as clean **full-text PDFs in Google Drive**, with a
**digest in your Gmail**. Reply to the email with `STAR 2` or `SKIP 3` and it learns.

Built from `CuriosityPipelinePRD`. It runs entirely **inside Claude Code** as a scheduled task:
no servers, no GitHub Actions, no API keys.

## How it works

```
weekday 6:45 AM ET ─► scheduled task starts a fresh Claude Code cloud session
                       │
                       ├─ reads your email replies → feedback → re-weights sources
                       ├─ pulls your subscribed feeds (and repairs broken feed URLs)
                       ├─ searches the web for strong pieces BEYOND your subscriptions
                       ├─ filters + scores against pipeline/curiosity_profile.md
                       ├─ saves each pick as a readable full-text PDF
                       ├─ uploads PDFs to Drive: Curiosity Pipeline/<date>/
                       ├─ emails you the digest (numbered picks, hooks, Drive links)
                       └─ commits state (weights, scores, feedback) back to main
```

The session follows [`pipeline/PLAYBOOK.md`](pipeline/PLAYBOOK.md). Claude does the judgment
(discovery, scoring, selection, hooks); small Python scripts do the plumbing (RSS parsing, PDF
rendering, weight math, reply parsing).

## Your involvement

**Day to day:** read the email and the PDFs. Optionally reply with feedback:

```
STAR 2        excellent, more like this      (+0.20 weight; adopts a new outlet you liked)
MORE 1, 3     go deeper on these             (+0.30 weight)
SKIP 3        not interesting                (−0.20 weight)
```

**Occasionally:** if a feed stays dead even after auto-repair, the digest email gets a short
*Maintenance* note. If a run fails outright, you get a one-line failure email instead of silence.

## Pieces

| Path | Role |
|------|------|
| `pipeline/PLAYBOOK.md` | Step-by-step instructions each run follows |
| `pipeline/curiosity_profile.md` | Domains, triggers, filters, format: the rubric |
| `pipeline/sources.json` | Subscriptions + adopted outlets, weights, feed health |
| `pipeline/feedback.json` | Log of applied feedback and processed email replies |
| `pipeline/delivery.json` | The Drive folder id (filled in by the first run) |
| `scripts/fetch_feeds.py` | RSS/Atom → candidates; `--persist` repairs feed URLs |
| `scripts/save_article_pdf.py` | URL → clean readable PDF |
| `scripts/feedback_from_reply.py` | Email reply → feedback lines |
| `scripts/apply_feedback.py` | Feedback → source weights (+ adopts liked discovered outlets) |
| `scripts/bootstrap.sh` | Per-run setup: deps + smoke test |
| `digests/<date>/` | `index.md`, `scores.json`, and the PDFs for each day |

## Running it by hand

Open a Claude Code session on this repo and say:
> "Run the Curiosity Pipeline per pipeline/PLAYBOOK.md for today."

Develop locally with `bash scripts/bootstrap.sh` (installs deps, runs the network-free smoke test).

## v1 scope (per PRD)

No auto-summarization, no read-later integrations, no podcast/video or social content.
