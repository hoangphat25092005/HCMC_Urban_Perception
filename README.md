# Urban Perception Voting App

A pairwise image voting app for collecting human perception judgements on urban street-view images. Voters upload two images and score them across six perception criteria. All votes are stored in Supabase and aggregated on a live stats dashboard. The result of this project is mainly support for my research on Ho Chi Minh City Urban Perception.

## Overview

| | |
|---|---|
| **Backend** | Flask + Gunicorn |
| **Database** | Supabase (PostgreSQL) |
| **Deploy** | Docker / Docker Compose |
| **Port** | `5001` |

### Perception criteria

| Key | Label | Question |
|---|---|---|
| `safe` | Safety | Which place looks safer? |
| `lively` | Lively | Which place looks more lively? |
| `depressing` | Depressing | Which place looks more depressing? |
| `wealthy` | Wealthy | Which place looks wealthier? |
| `boring` | Boring | Which place looks more boring? |
| `happy` | Happy | Which place looks happier? |

### User flow

```
/ (home)  →  upload two images  →  /vote/<session>  →  score all 6 criteria  →  /done
                                                                                     ↓
                                                                              /stats (dashboard)
```

---

## Prerequisites

- Python 3.11+ **or** Docker + Docker Compose
- A [Supabase](https://supabase.com) project with a `votes` table (see schema below)

### Supabase table schema

Run this once in the Supabase SQL editor:

```sql
create table votes (
  id          bigint generated always as identity primary key,
  created_at  timestamptz default now(),
  criterion   text not null,
  left_img    text not null,
  right_img   text not null,
  winner      text not null,
  city        text,
  continent   text
);
```

---

## Environment variables

Create a `.env` file in this directory (never commit it):

```
SUPABASE_URL=https://<your-project-ref>.supabase.co
SUPABASE_KEY=<your-anon-or-service-role-key>
```

---

## Quick start — local Python

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your .env (see above)

# 4. Run the dev server
python app.py --host 0.0.0.0 --port 5001
```

Open `http://localhost:5001` in your browser.

---

## Quick start — Docker Compose

```bash
# 1. Add your .env (see above)

# 2. Build and start
docker compose up --build

# 3. Stop
docker compose down
```

The app is served by Gunicorn with 3 workers on port `5001`.

To change the number of workers at runtime without rebuilding:

```bash
docker compose run --rm -e WEB_CONCURRENCY=5 web
```

---

## Project structure

```
voting_app/
├── app.py                  # Flask application & all routes
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env                    # Local secrets (not committed)
├── static/
│   └── uploads/            # Temporary image storage (cleared after each vote)
└── templates/
    ├── base.html
    ├── index.html          # Home — image upload form
    ├── vote_session.html   # Pairwise voting UI
    ├── done.html           # Thank-you page with running totals
    └── stats.html          # Aggregated vote dashboard
```

---

## Routes

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Home page — upload form |
| `POST` | `/upload` | Receive two images, create voting session |
| `GET` | `/vote/<session_id>` | Pairwise voting page |
| `POST` | `/submit_session` | Record votes, clean up uploaded files |
| `GET` | `/done` | Confirmation page |
| `GET` | `/stats` | Live vote counts and recent vote log |

---

## Configuration

Edit the constants at the top of `app.py` to match your deployment:

```python
CITY      = "HoChiMinhCity"   # label written to every vote row
CONTINENT = "Asia"
```

Max upload size is set to **40 MB** (`app.config["MAX_CONTENT_LENGTH"]`). Accepted formats: `.jpg`, `.jpeg`, `.png`, `.webp`.
