"""FastAPI application for the movie recommender."""

from __future__ import annotations

import random

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import recommender, tmdb

app = FastAPI(title="Reelwise Movie Recommender", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(recommender.ROOT / "frontend")), name="static")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(recommender.ROOT / "frontend" / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/featured")
def featured(limit: int = Query(default=24, ge=1, le=40)) -> list[dict]:
    try:
        movies = [tmdb.movie_card(movie) for movie in tmdb.popular_movies(1)]
        random.shuffle(movies)
        return movies[:limit]
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/search")
def search(q: str = Query(min_length=2, max_length=80)) -> list[dict]:
    try:
        return [tmdb.movie_card(movie) for movie in tmdb.search_movies(q)[:8]]
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/recommendations/{movie_id}")
def recommendations(
    movie_id: int,
    limit: int = Query(default=12, ge=1, le=24),
) -> dict:
    try:
        source = tmdb.movie_card(tmdb.movie_details(movie_id))
        matches = recommender.recommend(movie_id, limit=limit)
        return {"source": source, "recommendations": matches}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

