# Reelwise — Content Based Movie Recommender

A movie discovery app with a FastAPI backend, an interactive dark cinematic frontend, and a step by step Jupyter notebook for building a content based recommendation catalog.

## What it does

- Shows a shuffled selection of popular movie posters when the app opens.
- Lets a viewer search TMDB for a movie they like.
- Runs a TF-IDF content similarity model when recommendations are requested, using story overview, genres, keywords, cast, and director.
- Uses TMDB for movie metadata and poster images.
- Keeps the API key in `.env`; secrets and generated movie data are excluded from Git.

## Setup

1. Install Python 3.10 or newer.
2. Copy `.env.example` to `.env` and add your TMDB API key as `TMDB_API_KEY`.
3. Install the backend packages and start the app:

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   # macOS/Linux: source .venv/bin/activate
   pip install -r backend/requirements.txt
   uvicorn backend.app.main:app --reload
   ```

4. Open [http://127.0.0.1:8000](http://127.0.0.1:8000). API docs are at `/docs`.

The first recommendation request downloads and caches a catalog of popular TMDB movies, then fits the content model. To control the sample size, set `CATALOG_PAGES` and `DETAIL_LIMIT` in `.env`. The `data/movies.csv` cache is generated locally and is not committed.

## Run with Docker Compose

1. Copy `.env.example` to `.env` and add your TMDB API key.
2. From the repository root, build and start the app:

   ```bash
   docker compose up --build
   ```

3. Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Stop it with `Ctrl+C`; use `docker compose down` to remove the container while keeping the named movie catalog volume.

Compose passes the key as a container environment variable, keeps the generated catalog in a Docker volume, and exposes the app on port 8000 by default. Set `PORT` in `.env` to choose another host port. The image runs the service as a non-root user.

## Notebook pipeline

Open [`notebooks/movie_recommender_pipeline.ipynb`](notebooks/movie_recommender_pipeline.ipynb) and run its cells in order. It covers API setup, catalog collection, metadata enrichment, feature engineering, TF-IDF similarity, a recommendation example, and exporting `data/movies.csv` for FastAPI.

## API endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health` | Check that the service is running |
| `GET /api/featured?limit=24` | Get popular films for the randomized home display |
| `GET /api/search?q=...` | Search TMDB titles |
| `GET /api/recommendations/{movie_id}?limit=12` | Run content based recommendations for a selected title |

## TMDB attribution

This product uses the TMDB API but is not endorsed or certified by TMDB. Movie data and images are supplied by [The Movie Database](https://www.themoviedb.org/).
