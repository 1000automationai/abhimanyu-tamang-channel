# Abhimanyu Tamang — automated AI & tech channel

Every day this repository writes, checks, voices, edits and uploads one long video plus 5 reels for
YouTube channel [@AbhimanyuTamangAI](https://www.youtube.com/@AbhimanyuTamangAI).

| Step | What happens | Where |
|---|---|---|
| 1 | Fresh AI news from free RSS feeds | `pipeline/research.py` |
| 2 | Topic + full script (Gemini, free tier) | `pipeline/script_writer.py` |
| 3 | Safety check: rule scanner + AI review | `pipeline/safety.py` |
| 4 | Real screenshots of the tools shown | `pipeline/screens.py` |
| 5 | Voice per scene with word timings | `pipeline/tts.py` |
| 6 | Motion graphics, captions, progress bar, presenter card | `video/` (Remotion) |
| 7 | Thumbnail + 5 vertical reels | `pipeline/run.py` |
| 8 | Upload with YouTube's AI-content label | `pipeline/youtube.py` |

Rules every script must follow: [SCRIPT-RULEBOOK.md](SCRIPT-RULEBOOK.md). Real owner facts: [INSIGHTS.md](INSIGHTS.md).

Private items (face video, voice sample, API keys) are never stored here: keys live in GitHub Secrets,
face and voice files in private Modal storage.

Run a test: Actions → "Daily video" → Run workflow (default: 2-minute test, 1 reel, no upload).
The daily schedule switches on when the repository variable `ENABLE_DAILY` is set to `true`.
