# Optional managed imports and approval-gated cleanup

This workflow is for content you are allowed to download and edit, using a permitted source. It does not bypass sign-in, cookies, age restrictions or paywalls. Do not fetch protected music from external sources. If a source includes protected music or the download permission is unclear, use a creator-provided authorized local file instead.

## Import
Use the unified entry point first:

```sh
python scripts/jobs.py prepare "https://youtu.be/VIDEO_ID"
```

It automatically reuses an explicitly registered local copy or a verified saved download grant. If it returns `needs_source_permission`, ask only for missing confirmation. After confirmed source permission, use `--authorized`; for a verified speech-only unprotected soundtrack add `--audio original-speech --speech-confirmed`. A direct HTTPS video file supplied by the owner is also supported:

```sh
python scripts/jobs.py prepare "https://example.org/owner-file.mp4" --authorized --audio original-speech --speech-confirmed
python scripts/jobs.py prepare "https://example.org/silent-file.mp4" --authorized --silent-confirmed
```

A direct link must identify the actual media file; not arbitrary watch pages or cookie-gated streams. For direct silent mode confirm the file itself is silent before downloading. Direct imports are bounded to 2 GiB, reject HTML/private network addresses and omit signed query parameters from records. A local path also works with `prepare`.
For a YouTube link, confirm the exact source is authorized for download and editing. The optional `yt-dlp` executable must already be installed (along with FFmpeg and ffprobe). The default mode downloads **video only** (silent clips). If dialogue is necessary but a safe audio mode is not available, stop and request an authorized original instead of silently pretending speech was reviewed. Imports are capped at 2 GB per selected download, and may fail when formats or access are unavailable. If and only if the user confirms the soundtrack is original speech/unprotected ambience and contains no protected music, select `--audio original-speech --speech-confirmed`. Do not infer that from a video title or public visibility. If permission is absent or the video format cannot be downloaded without bypasses, stop and ask for an authorized original.

```sh
python scripts/jobs.py fetch "https://youtu.be/VIDEO_ID" --authorized
# For confirmed original speech/no protected music:
python scripts/jobs.py fetch "https://youtu.be/VIDEO_ID" --authorized --audio original-speech --speech-confirmed
```

For an already authorized local source, `python scripts/jobs.py stage /path/to/video.mp4` creates a separate disposable working copy, leaving the user's original unchanged.

The JSON result provides a managed job ID, source_path and the dedicated permanent output path. Keep the ID for cleanup. Use that source_path for visual review, transcript analysis (when available), the highlight plan and renderer; carry over the provenance from the job and add verified creator attribution. The default final output root is Desktop/ReelVariants Exports. Do not place final outputs inside the temporary job directory.

## Review and finish
Present the exported MP4s to the user and ask whether they approve them. Only after affirmative approval of the completed files:
```sh
python scripts/jobs.py finish JOB_ID --approved --expected 3
```
The command checks the original working-copy hash, final report, clip count, filenames and video metadata. Only the managed source copy is sent to the OS Recycle Bin/Trash. Original files and final MP4s are not deleted. No permanent deletion or emptying Trash. On Windows the native Recycle Bin API is used; elsewhere the optional send2trash dependency is needed. If trashing fails, keep the original and report the failure. Trash still occupies disk space until the owner empties it. If the user rejects the clips or hasn’t approved them, do not run finish.
