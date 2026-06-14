# 04 · Resume Guardrails & Safe Email Discovery

## What it is
Two safety systems: (1) constrained resume tailoring that can't fabricate experience, and
(2) HR-email discovery that never guesses addresses.

## Resume tailoring — `app/resume_tailor.py`
- `pick_best_resume(dir, title, desc)` — keyword-overlap scoring picks the closest resume from
  `resumes/` (HTML or PDF). Returns `None` if the folder is empty (node then sends with no
  attachment instead of crashing).
- `tailor_resume(base, title, desc, llm)` — the LLM rewrites **only the summary sentence**
  (first `<p>`). It is told: "Do NOT invent experience, jobs, or dates." Guards:
  - rejects an over-long summary (>400 chars),
  - writes a `*_tailored.html` copy, never mutating the original,
  - calls `validate_one_page(...)` and **falls back to the untouched base** if it overflows,
  - any exception → returns base. PDFs are sent as-is (not editable).
- `validate_one_page(path)` — heuristic: stripped-text length under `ONE_PAGE_CHAR_LIMIT` (4200).

## Email discovery — `app/toolkit/email_finder.py`
- `extract_email_from_text(text)` — regex pulls a real email out of the job post text.
- `_hunter_lookup(domain)` — optional, only if `HUNTER_API_KEY` is set.
- `find_email(...)` — post-text first, then Hunter.io. **No `hr@company.com` pattern guessing** —
  the project learned guessed addresses get ~0% replies and high bounce rates.
- In `app/nodes/find_email.py`, a lead with no verified email is marked `skipped` and the loop
  advances past it.

## Why this matters
The whole point is to be *useful without being dishonest or spammy*: never claim experience the
candidate doesn't have, never email an address we invented.

## One-sentence explanation
"The AI may only re-emphasize the summary line — never add experience — and we validate it still
fits one page, falling back to the original if not; emails are only used when found in a real
source."

## Likely questions
- **Q: How do you stop the AI fabricating experience?** The prompt forbids it, only the summary
  slot is editable, and the base file is never overwritten — worst case we send the original.
- **Q: What if tailoring breaks the 1-page rule?** `validate_one_page` catches it and we fall back.
- **Q: Why not guess `hr@company.com`?** ~0% reply rate + bounces hurt sender reputation; we only
  use verified-source emails.
