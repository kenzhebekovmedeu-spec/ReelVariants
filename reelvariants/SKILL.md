---
name: reelvariants
description: Plan and render genuinely different short-form edits from a user's own longer video, with different narrative hooks, selected excerpts, and endings. Use when someone wants multiple Reels, Shorts, TikToks or A/B creative drafts from one source.
---

# ReelVariants

1. Read the user's brief. Locate the specifically requested source video. Ask for its intended audience and goal only if unclear.
2. For a YouTube link use references/youtube.md to inspect metadata, review candidates and rank non-overlapping highlights. If the user asks for automated import and confirms download/edit rights, follow references/jobs.md for a managed temporary copy, including audio restrictions. Use the returned permanent output path. Never fetch protected music; use a user-provided authorized copy if needed. Otherwise review the actual footage (with available video inspection or transcript tools). Mark candidate excerpts using seconds from the beginning of the source. Do not fabricate dialogue or claim to have seen footage you did not inspect.
3. Plan 2–3 meaningfully different stories. Each has a distinct opening, a coherent body and a satisfying payoff. Explain the hypothesis being tested. Source material, translations and edits must be authorized; do not disguise identical copies or promise algorithmic reach.
4. Write a JSON plan in a dedicated project folder, following the format in `references/plan.md`. Use exact local timestamps. Keep user footage out of the skill installation/repository.
5. Unless the user explicitly chooses a different destination, put **every completed MP4**, including local-file jobs, in a uniquely named subfolder of the visible Desktop/ReelVariants Exports directory. Do not leave final deliverables only in Documents, a temporary cache, or the repository. Resolve the actual desktop folder on the current computer; if unavailable, ask for a visible destination. Keep drafts separate and verify the final file paths before replying.
6. Run the bundled `scripts/reelvariants.py` with the plan and a new output folder, using `--dry-run` first. It checks the source, timestamps, and duplicate sequences. Python 3.10+, ffmpeg and ffprobe must be on PATH.
7. Render the agreed variants; the script saves separate MP4s and a report with the edit plan. Inspect the results visually and verify narrative continuity and sound before delivery. The script verifies duration/dimensions; it does not judge creative quality.
8. Show the results with the hypothesis for each. If the user explicitly approves the completed MP4s, use the managed job finish step (references/jobs.md) to send only the temporary working copy to the system Trash. If approval is ambiguous, ask. Never permanently delete source files or empty Trash. Never automatically upload social content, buy credits, strip provenance, or modify the source.
