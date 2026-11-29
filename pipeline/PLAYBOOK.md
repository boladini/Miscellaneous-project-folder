# Curiosity Pipeline — Run Playbook (autonomous)

You (Claude Code) are the whole pipeline. A scheduled task starts a fresh cloud session each
weekday morning and tells you to follow this file top to bottom. **No human is watching.** Do
not ask questions; make the sensible call, log it, and keep going. The reader's time is the
scarce resource: **3 excellent picks beat 5 mediocre ones**, and an empty day is fine. A
listicle is not.

State lives in this repo on `main` (`sources.json` weights, `feedback.json`, past
`digests/*/scores.json`). Each run reads it, updates it, and pushes it back, so the next fresh
session picks up where you left off.

## Golden rules

- Honor the hard filters and trigger rubric in `pipeline/curiosity_profile.md`. Read it first.
- A piece earns its place mainly on **Trigger 1 (Bold Thesis)** or **Trigger 2 (Reframed Idea)**.
- The subscribed sources in `sources.json` are the reader's own inbox. Your differentiated value
  is **discovery beyond them**; spend the ~40% surprise budget there.
- Never deliver listicles, hot takes, threads, pure news, sub-1,200-word pieces, or paywalled
  pieces from non-subscribed sources. Never summarize: the reader reads the originals.
- Only deliver a pick whose full text you actually saved as a PDF (Step 7). No PDF, no pick.

---

## Step 0 — Bootstrap

1. Work from the repo root (`pipeline/PLAYBOOK.md` exists there). Check out `main` and
   `git pull --ff-only`.
2. `bash scripts/bootstrap.sh`: installs Python deps if missing and runs the smoke test. If the
   smoke test fails, go to **Failure handling**.
3. `TODAY=$(TZ=America/New_York date +%F)`. All outputs go under `digests/$TODAY/`. If
   `digests/$TODAY/scores.json` already exists, today already ran: stop without sending anything.

## Step 1 — Collect feedback from email replies

The reader gives feedback by replying to a digest email with lines such as `STAR 2`,
`MORE 1, 3` or `SKIP 3`.

1. Gmail `search_threads` with `subject:"Curiosity Digest" newer_than:14d`.
2. For each thread, `get_thread`. The first message is the digest; its subject ends in the
   digest date (`Curiosity Digest — YYYY-MM-DD`). Every later message **from the reader** is a
   reply.
3. For each reply, save its plain-text body to `work/reply-<messageId>.txt` and run:
   ```bash
   python scripts/feedback_from_reply.py --date <digest date> --message-id <messageId> \
     --text-file work/reply-<messageId>.txt
   ```
   The script ignores quoted text and never processes the same message id twice.

## Step 2 — Apply feedback

```bash
python scripts/apply_feedback.py
```

This nudges source weights, adopts the outlet of any STAR'd or MORE'd discovered piece as a new
source, logs to `pipeline/feedback.json`, and clears processed inbox lines. Re-read
`sources.json` afterwards.

## Step 3 — Pull subscribed feeds and repair broken ones

```bash
python scripts/fetch_feeds.py --days 4 --persist --out work/candidates.json
```

`--persist` writes rediscovered feed URLs and `feed_health` back into `sources.json`. Then, for
any source with `feed_health.consecutive_fails >= 5`: use `WebSearch` to find its current RSS
feed URL. If you find one, update `feed_url`. If not, set `"status": "paused"` and list it under
"Maintenance" in today's email. Skip paused sources in later runs.

## Step 4 — Discover beyond the list

Use `WebSearch` to find recent (last ~7 days) long-form essays and accessible papers in the
seven domains from authors and outlets **not** in `sources.json`. Pass the subscribed sites as
`blocked_domains` to force novelty. Run several targeted queries across domains, including
adjacent or unexpected angles for the surprise budget. Collect **15–30 candidates** across Steps
3 and 4 before filtering. Skip anything already in the last ~30 days of `digests/*/scores.json`.

## Step 5 — Filter, then score

Drop any candidate that fails a hard filter (use `WebFetch` to check ambiguous ones). Score
each survivor 0–5 on every trigger and write one record per candidate:

```json
{
  "id": "slug-from-title", "title": "…", "url": "https://…", "author": "…",
  "source": "Publication name", "source_id": "id in sources.json, or null if discovered",
  "domains": ["philosophy"], "triggers": {"bold_thesis": 0, "reframed_idea": 0,
  "contrarian_data": 0, "deep_why": 0}, "top_trigger": "bold_thesis", "surprise": false,
  "hook": "1–2 sentences: why THIS reader should read this.", "subscribed": false
}
```

A candidate is eligible only if `bold_thesis ≥ 4` or `reframed_idea ≥ 4` (or a rare 3 backed by
strong `contrarian_data` or `deep_why`).

## Step 6 — Select 3–5

Aim for ~60% the reader's HIGH-priority interests and ~40% surprise. Weight by source `weight`.
Prefer discovered pieces over subscribed ones of similar quality. At most one pick per source
or author per day. Make sure at least one surprise lands each week (check this week's digests).
If fewer than 3 clear the bar, deliver fewer.

## Step 7 — Save each pick as a PDF

```bash
python scripts/save_article_pdf.py --url "<URL>" --out "digests/$TODAY/<slug>.pdf" \
  --title "<Title>" --author "<Author>" --source "<Source>"
```

If the printed JSON has `ok: false` or `word_count < 1200`, the page was paywalled, truncated
or unreachable. Drop it and use the next eligible candidate.

## Step 8 — Write the digest files

- `digests/$TODAY/scores.json`: `{"date": "$TODAY", "generated": "<iso>", "articles": [...]}`
  with the selected records in **delivery order**, each with `"pdf": "<slug>.pdf"` and
  `"selected": true`. Email numbering (1..N) follows this order, so feedback depends on it.
- `digests/$TODAY/index.md`: the human-readable digest (title, author, linked source, domain
  tags, trigger, `[SURPRISE]` flag, hook, PDF link), numbered to match.

## Step 9 — Deliver to Google Drive and Gmail

**Drive.** Read `pipeline/delivery.json`. If `drive_folder_id` is null, search Drive for a folder
titled `Curiosity Pipeline` (`mimeType = 'application/vnd.google-apps.folder'`), create it if
none exists, and save its id to `delivery.json`. Create a subfolder named `$TODAY`. Upload each
PDF with `create_file`: `title` `<n>. <Title>.pdf`, `contentMimeType: application/pdf`,
`disableConversionToGoogleType: true`, and `base64Content` as a file reference
`sha256:<sha256sum hex>:<absolute path>`. Keep each file's link.

**Gmail.** `send_message` to the reader's own address (your session's user email), subject
`Curiosity Digest — $TODAY`, as an `htmlBody` containing:
- each pick numbered 1..N: title linked to the original URL, author · source, domain tags,
  trigger, `[SURPRISE]` if set, the hook, and a "PDF" link to its Drive file;
- a footer: *"Reply with STAR 2, MORE 1 or SKIP 3 (any number of lines) and tomorrow's run
  will learn from it."*;
- a short **Maintenance** section only if something needs the reader (paused feeds, repeated
  failures).

If there are zero picks, send no email. Just log the day in `digests/$TODAY/scores.json` with an
empty `articles` list.

## Step 10 — Persist state

```bash
git add digests pipeline feedback
git commit -m "Curiosity digest $TODAY"
git push origin main
```

If the push is rejected, `git pull --rebase origin main` and push again (up to 3 tries). This
push to `main` is the pipeline's job and is pre-authorized by the scheduled task.

---

## Failure handling

If a step fails in a way you can't route around (smoke test fails, Gmail or Drive tools
unavailable, push keeps failing), still commit whatever state you can, then send the reader a
short email, `Curiosity Pipeline — run failed $TODAY`, saying which step failed and the error,
in two or three sentences. If Gmail itself is the broken part, write that note to
`digests/$TODAY/FAILED.md` and push it. Never fail silently.

## Self-check before Step 9

- Every pick has a saved PDF with ≥1,200 words.
- Nothing short, thesis-free, or listicle-shaped.
- At least one discovered (non-subscribed) pick, unless none cleared the bar.
- No two picks from the same source or author.
- Hooks say *why it matches this reader*, not what the article says.
