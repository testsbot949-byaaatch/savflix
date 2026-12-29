# Savflix

Premium movie resolver, scraper, streamer & downloader.

**Just deploy — TMDB key is already hardcoded.**

## Deploy instantly

### Railway (recommended)
1. New Project → Deploy from GitHub → select `savflix`
2. Deploy. No env vars needed.
3. Open the URL → full premium UI is live.

### Heroku
```bash
heroku create
git push heroku main
```

### Docker / VPS
```bash
docker compose up --build
```

### Termux
```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## What you get

- Dark cinematic Netflix-style UI
- Search movies & TV
- Trending section
- Full details modal
- **Play Best** → opens best magnet
- **Download** → one-click magnet
- List of all available streams/magnets
- Fully self-contained

## API still available

- `/docs` — Swagger
- `/search`, `/movie/{id}`, `/streams/{id}`, `/download/{id}`, etc.

Hardcoded TMDB key is inside `app/config.py`. Override with env `TMDB_API_KEY` if you want.

Enjoy.
