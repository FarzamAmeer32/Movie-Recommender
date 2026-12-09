"""Catalog building and content-based movie recommendations."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from . import tmdb

ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = Path(os.getenv("MOVIE_CATALOG_PATH", "data/movies.csv"))
if not CATALOG_PATH.is_absolute():
    CATALOG_PATH = ROOT / CATALOG_PATH


def _feature_text(movie: dict[str, Any]) -> str:
    genres = [g.get("name", "") for g in movie.get("genres", [])]
    keywords = movie.get("keywords", {}).get("keywords", [])
    cast = movie.get("credits", {}).get("cast", [])[:8]
    crew = movie.get("credits", {}).get("crew", [])
    directors = [p.get("name", "") for p in crew if p.get("job") == "Director"][:2]
    pieces = [
        movie.get("title", ""),
        movie.get("overview", ""),
        " ".join(genres),
        " ".join(k.get("name", "") for k in keywords),
        " ".join(p.get("name", "") for p in cast),
        " ".join(directors),
    ]
    return " ".join(str(piece) for piece in pieces if piece).strip()


def _row(movie: dict[str, Any]) -> dict[str, Any]:
    card = tmdb.movie_card(movie)
    return {
        **card,
        "feature_text": _feature_text(movie),
        "popularity": movie.get("popularity") or 0,
        "vote_count": movie.get("vote_count") or 0,
    }


def collect_catalog(pages: int = 3, detail_limit: int = 60) -> pd.DataFrame:
    """Fetch a manageable TMDB sample and enrich it with credits and keywords."""
    ids: list[int] = []
    for page in range(1, max(1, pages) + 1):
        ids.extend(int(item["id"]) for item in tmdb.popular_movies(page) if item.get("id"))
    ids = list(dict.fromkeys(ids))[: max(1, detail_limit)]
    rows: list[dict[str, Any]] = []
    for movie_id in ids:
        try:
            rows.append(_row(tmdb.movie_details(movie_id)))
        except Exception as exc:  # keep a partial catalog if one title is unavailable
            print(f"Skipping TMDB movie {movie_id}: {exc}")
    if not rows:
        raise tmdb.TMDBError("TMDB returned no usable movies for the recommendation catalog.")
    frame = pd.DataFrame(rows).drop_duplicates("id").reset_index(drop=True)
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(CATALOG_PATH, index=False)
    return frame


def load_catalog(refresh: bool = False) -> pd.DataFrame:
    if refresh or not CATALOG_PATH.exists():
        pages = int(os.getenv("CATALOG_PAGES", "3"))
        detail_limit = int(os.getenv("DETAIL_LIMIT", "60"))
        return collect_catalog(pages=pages, detail_limit=detail_limit)
    frame = pd.read_csv(CATALOG_PATH)
    if frame.empty or "feature_text" not in frame.columns:
        return collect_catalog()
    return frame


def recommend(movie_id: int, limit: int = 12) -> list[dict[str, Any]]:
    """Fit TF-IDF and rank the catalog against the selected movie on demand."""
    frame = load_catalog()
    target = frame[frame["id"] == movie_id]
    if target.empty:
        target_movie = _row(tmdb.movie_details(movie_id))
        frame = pd.concat([frame, pd.DataFrame([target_movie])], ignore_index=True)
    documents = frame["feature_text"].fillna("").astype(str).tolist()
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=50000)
    matrix = vectorizer.fit_transform(documents)
    target_index = int(frame.index[frame["id"] == movie_id][0])
    scores = cosine_similarity(matrix[target_index], matrix).ravel()
    frame = frame.copy()
    frame["similarity"] = scores
    frame = frame[frame["id"] != movie_id]
    frame = frame.sort_values(["similarity", "vote_count", "popularity"], ascending=False).head(limit)
    output = frame.fillna("").to_dict(orient="records")
    for item in output:
        item["id"] = int(item["id"])
        item["rating"] = float(item["rating"]) if item["rating"] != "" else None
        item["similarity"] = round(float(item["similarity"]), 4)
        item["genres"] = item["genres"].split(",") if isinstance(item["genres"], str) else item["genres"]
    return output

