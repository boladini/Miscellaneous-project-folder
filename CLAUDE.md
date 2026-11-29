# CLAUDE.md — Curiosity Pipeline

Project context for Claude Code sessions working in this repo.

## What this is

An autonomous curation pipeline that delivers 3–5 high-signal long-form articles per week,
matched to the owner's curiosity profile across seven knowledge domains, as **readable
full-text PDFs in Google Drive** plus a **digest email**. Built per `CuriosityPipelinePRD`.

## How a run works

A Claude Code **scheduled task** starts a fresh cloud session each weekday (~6:45 AM ET) in the
"Curiosity Pipeline" environment, with the Gmail and Google Drive connectors. That session
follows **`pipeline/PLAYBOOK.md`** end to end, with no human watching, and pushes its state back
to `main`. To run it manually:

> "Run the Curiosity Pipeline per pipeline/PLAYBOOK.md for today."

## Key files

| Path | Role |
|------|------|
| `pipeline/PLAYBOOK.md`          | The run instructions (the "prompt"). |
| `pipeline/curiosity_profile.md` | Scoring rubric: domains, triggers, filters, format. |
| `pipeline/sources.json`         | Subscriptions + adopted outlets, `weight`s, `feed_health`. |
| `pipeline/feedback.json`        | Applied feedback log + processed email-reply ids. |
| `pipeline/delivery.json`        | Google Drive folder id for deliveries. |
| `scripts/fetch_feeds.py`        | RSS/Atom → `work/candidates.json`; `--persist` repairs feed URLs. |
| `scripts/save_article_pdf.py`   | URL → clean readable PDF (trafilatura + fpdf2/DejaVu). |
| `scripts/feedback_from_reply.py`| Digest email reply ("STAR 2") → `feedback/inbox.md` lines. |
| `scripts/apply_feedback.py`     | Inbox → source weights; adopts liked discovered outlets. |
| `scripts/bootstrap.sh`          | Deps (if missing) + smoke test; run at the start of every session. |
| `scripts/tests/test_smoke.py`   | Network-free smoke test for all plumbing. |
| `digests/<date>/`               | Output: `index.md`, `scores.json`, per-article `*.pdf`. |

## Division of labor

- **Deterministic scripts** do I/O-heavy plumbing (feeds, PDFs, weight math, reply parsing).
- **Claude** does the judgment: discovery, filtering, trigger scoring, selection, hooks, delivery.

## Conventions

- Python 3.11, stdlib-first. Deps in `scripts/requirements.txt`. Install with `python3 -m pip`,
  not `pip` (on some images `pip` targets a different Python). No `feedparser`.
- Run scripts as files (`python scripts/foo.py`); paths come from `__file__`.
- `work/` is scratch (git-ignored). `digests/`, `pipeline/` and `feedback/` are state: commit them.
- Run `bash scripts/bootstrap.sh` after touching any script.
- The order of `articles` in `scores.json` is the email numbering. Feedback depends on it.

## Environment notes

- Scheduled runs use the **"Curiosity Pipeline"** cloud environment, which needs open network
  access so discovery can reach arbitrary article sites. In the Default environment most sites
  return `403 Host not in allowlist`, so PDFs fail there.
- DejaVu fonts must be present for PDFs (they are on the standard image; `CURIOSITY_FONT_DIR`
  overrides).
