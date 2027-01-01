# Permission checks: one time per suitable channel

Run `python scripts/rights.py check URL` before importing a YouTube link. It checks the public video and channel ID and only reports a recognized license. If the user has configured `YOUTUBE_API_KEY`, it uses the official YouTube Data API; otherwise it tries installed yt-dlp in metadata-only mode, with no media downloaded. Missing license is unknown, not evidence of a permission. Standard YouTube license is not an automatic editing grant. CC BY indicates reuse rights subject to its terms (attribute the creator and check for third-party material); it is not proof that extracting video files by a particular method is authorized. See [YouTube license types](https://support.google.com/youtube/answer/2797468) and [YouTube videos metadata](https://developers.google.com/youtube/v3/docs/videos).

If a channel has a standing public permission notice from the rights holder, review the exact notice and ask the user to confirm the relevant scope once. Record the *verified* notice URL, never a guessed permission or an assertion from unrelated comments. Store only permissions applying to the channel's own original public uploads. Confirm download (including the service's allowed method), editing and commercial use separately; do not assume a grant for one video applies to all videos. Do not count an editor's permission as rights to underlying third-party footage or music. Apply attribution and any restrictions, and do not fetch protected music externally.

```sh
python scripts/rights.py remember URL --evidence NOTICE_URL --confirmed --edit
# Only if both download and editing are explicitly permitted, and the service allows the download:
python scripts/rights.py remember URL --evidence NOTICE_URL --confirmed --edit --download
```

The second command allows a future managed import for that exact channel ID without asking the same permissions question again. Use `--expires YYYY-MM-DD` if time-limited and `--commercial` only if commercial use was expressly allowed. Grants are stored locally at `~/.reelvariants/permissions.json`, outside the repository, with the evidence URL and date. Edit the registry to revoke a grant. If a specific video's terms contradict the saved grant, stop and review.

For public videos that really fall within the verified standing grant:
```sh
python scripts/jobs.py fetch URL --use-saved-permissions
```
This rechecks the current public video/channel identity and any expiration. It does not accept private, unlisted, restricted or unverified availability in this automatic mode. The default fetch remains visual-only. To use authorized original speech, follow the separate audio confirmation in jobs.md.

If there is no applicable standing grant, do not manufacture one. Use an authorized source file or confirm the specific permission through the explicit import workflow. No API key or tool provides universal download or reuse authorization.
