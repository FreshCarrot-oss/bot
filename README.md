# Telegram Scheduled Messages Planner

Production-ready Python service for uploading JSON posts via Telegram bot and creating **Telegram scheduled messages** through Telethon user session.

## Features
- JSON upload via bot interface.
- Validation and persistence of uploads/posts in SQLite.
- Human-like scheduling with random delays, long pauses, day limits, and night pause.
- Primary mode: `send_message(..., schedule=...)` / `send_file(..., schedule=...)`.
- Fallback mode: APScheduler if target doesn't support scheduled messages.
- Retry logic, flood-wait handling, logging, graceful shutdown.

## Quick Start
1. Create and activate Python 3.12+ virtualenv.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy env:
   ```bash
   cp .env.example .env
   ```
4. Fill `.env` values.
5. Run:
   ```bash
   python main.py
   ```

## JSON Format
```json
{
  "settings": {
    "min_delay_minutes": 5,
    "max_delay_minutes": 17,
    "max_posts_per_day": 20,
    "night_pause": true
  },
  "posts": [
    {"text": "Первый пост"},
    {"text": "Второй пост", "media": "photo1.jpg"}
  ]
}
```

## Notes
- Media files are expected in `data/uploads/` and referenced by filename in JSON.
- Telethon session is stored in `data/sessions/`.
- Bot API is used **only** for receiving the JSON file.
