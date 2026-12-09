"""Small TMDB API client used by the FastAPI service."""

from __future__ import annotations

import os
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TMDB_API_KEY", "").strip()
BASE_URL = os.getenv("TMDB_BASE_URL", "https://api.themoviedb.org/3").rstrip("/")
IMAGE_BASE_URL = os.getenv("TMDB_IMAGE_BASE_URL", "https://image.tmdb.org/t/p").rstrip("/")


class TMDBError(RuntimeError):
    """Raised when TMDB cannot provide the requested movie data."""


def require_api_key() -> str:
    if not API_KEY or API_KEY == "add_your_tmdb_api_key_here":
        raise TMDBError("Add your TMDB_API_KEY to the .env file, then restart the app.")
    return API_KEY


def request(path: str, **params: Any) -> dict[str, Any]:
    query = {"api_key": require_api_key(), **params}
    response = requests.get(f"{BASE_URL}/{path.lstrip('/')}", params=query, timeout=20)
    if response.status_code == 401:
        raise TMDBError("TMDB rejected the API key. Check TMDB_API_KEY in .env.")
    if response.status_code == 429:
        raise TMDBError("TMDB rate limit reached. Please try again shortly.")
    response.raise_for_status()
    return response.json()


def image_url(path: str | None, size: str = "w500") -> str | None:
    return f"{IMAGE_BASE_URL}/{size}{path}" if path else None


def movie_card(movie: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": movie.get("id"),
        "title": movie.get("title") or movie.get("name"),
        "overview": movie.get("overview") or "",
        "release_date": movie.get("release_date") or "",
        "rating": movie.get("vote_average"),
        "poster": image_url(movie.get("poster_path")),
        "backdrop": image_url(movie.get("backdrop_path"), "w1280"),
        "genres": [genre.get("name") for genre in movie.get("genres", []) if genre.get("name")],
    }


def popular_movies(page: int = 1) -> list[dict[str, Any]]:
    return request("movie/popular", page=page).get("results", [])


def search_movies(query: str) -> list[dict[str, Any]]:
    return request("search/movie", query=query, include_adult="false").get("results", [])


def movie_details(movie_id: int) -> dict[str, Any]:
    return request(f"movie/{movie_id}", append_to_response="credits,keywords")

