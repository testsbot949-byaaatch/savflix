# Savflix

From-scratch movie metadata resolver + torrent scraper backend.

Fully hostable on **Heroku • Railway • any VPS • Termux**.

Returns magnets ready for **streaming** (WebTorrent / Stremio-style clients) and **one-click downloading**.

---

## Features

- TMDB search + full movie/TV details
- Optional OMDB enrichment (ratings, awards, cast)
- Concurrent torrent scraping (PirateBay + 1337x) – toggleable via env
- `/streams/{id}` → player-ready stream objects (magnets + nice labels)
- `/download/{id}` → redirects to best magnet (one-click download)
- Configurable min seeders, timeouts, quality preference
- Docker + native Python + Termux ready

---

## Quick Start (any platform)

```bash
git clone https://github.com/testsbot949-byaaatch/savflix.git
cd savflix
cp .env.example .env
# edit .env → put your TMDB_API_KEY
```

### Local / VPS
```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Docker
```bash
docker compose up --build
```

---

## Deploy

### Railway (easiest)
1. New project → Deploy from GitHub → select this repo
2. Add variables from `.env.example` (at least `TMDB_API_KEY`)
3. Deploy. Done.

### Heroku
```bash
heroku create your-app-name
heroku config:set TMDB_API_KEY=your_key
git push heroku main
```
(Procfile + runtime.txt already included)

### Any VPS
```bash
docker compose up -d --build
# or run with systemd + uvicorn
```

### Termux (Android)
```bash
pkg update && pkg install python git
git clone https://github.com/testsbot949-byaaatch/savflix.git
cd savflix
pip install -r requirements.txt
cp .env.example .env
# edit .env with nano
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
(Use a tunnel like `cloudflared` or `ngrok` if you want external access)

---

## Important Env Vars

| Variable | Required | Description |
|----------|----------|-------------|
| `TMDB_API_KEY` | Yes | Get free at themoviedb.org |
| `OMDB_API_KEY` | No | Extra ratings / cast |
| `BASE_URL` | No | Public URL of your deploy (optional) |
| `ENABLE_PIRATEBAY` | No | `true` / `false` (default true) |
| `ENABLE_1337X` | No | `true` / `false` (default true) |
| `MIN_SEEDERS` | No | Drop results below this (default 1) |
| `SCRAPER_TIMEOUT` | No | Seconds per source (default 12) |
| `MAX_RESULTS_PER_SOURCE` | No | Default 20 |

---

## API Endpoints

| Method | Path | What it does |
|--------|------|--------------|
| GET | `/` | Health + config overview |
| GET | `/search?q=dune&type=movie` | Search |
| GET | `/movie/{tmdb_id}` | Full movie details |
| GET | `/tv/{tmdb_id}` | Full TV details |
| GET | `/trending` | Trending this week |
| GET | `/popular` | Popular titles |
| GET | `/resolve/{tmdb_id}` | Raw torrent list |
| GET | `/streams/{tmdb_id}` | **Player-ready streams** (magnets + labels) |
| GET | `/download/{tmdb_id}` | **One-click** → best magnet redirect |
| GET | `/download/{tmdb_id}?quality=1080p` | Prefer a quality |
| GET | `/magnet/{info_hash}` | Hash → magnet redirect |

Interactive docs: `https://your-host/docs`

---

## Streaming & Downloading

- **`/streams/{id}`** returns objects like:
  ```json
  {
    "name": "1080p • 2.1 GB • 340 seeds • piratebay",
    "url": "magnet:?xt=urn:btih:...",
    "infoHash": "...",
    "quality": "1080p",
    "seeders": 340
  }
  ```
  Any frontend / Stremio-style addon / WebTorrent player can use these directly for **streaming** or **download**.

- **`/download/{id}`** does a 302 redirect to the best magnet → opens in your torrent client instantly.

---

## Adjusting Scrapers

Everything is controlled by environment variables (see `.env.example`).

Want only 1337x?
```env
ENABLE_PIRATEBAY=false
ENABLE_1337X=true
```

Want stricter results?
```env
MIN_SEEDERS=5
MAX_RESULTS_PER_SOURCE=10
```

Adding a new scraper is just:
1. Create `app/services/scrapers/mysource.py` inheriting `BaseScraper`
2. Register it in `aggregator.py`
3. Add an `ENABLE_MYSOURCE` flag in config if you want

---

## Notes

- Scrapers hit public mirrors. They can break when sites change – just update the scraper files.
- This is for personal / educational use. You are responsible for compliance with local laws and site ToS.
- No paid debrid services included (you can add Real-Debrid / AllDebrid later if you want cached streams).

---

Do whatever you want with the code. No license file needed.
