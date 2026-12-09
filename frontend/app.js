const API = '';
const form = document.querySelector('#search-form');
const input = document.querySelector('#movie-search');
const suggestions = document.querySelector('#suggestions');
const toast = document.querySelector('#toast');
let searchTimer;
let selectedMovie = null;
let toastTimer;

function escapeHtml(value = '') {
  return String(value).replace(/[&<>"']/g, (character) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
}

function yearOf(date) { return date ? String(date).slice(0, 4) : '—'; }

function card(movie, index = 0) {
  const title = escapeHtml(movie.title || 'Untitled');
  const poster = movie.poster ? escapeHtml(movie.poster) : '';
  const rating = movie.rating ? `★ ${Number(movie.rating).toFixed(1)}` : '';
  return `<article class="movie-card" data-id="${Number(movie.id)}" style="animation-delay:${Math.min(index * 45, 350)}ms" tabindex="0" role="button" aria-label="Get recommendations like ${title}">
    <div class="poster-wrap">${poster ? `<img src="${poster}" alt="${title} poster" loading="lazy" />` : '<div class="poster-placeholder"></div>'}<div class="poster-overlay"><span class="quick-pick">Find similar films ↗</span></div></div>
    <div class="movie-info"><div class="movie-title" title="${title}">${title}</div><div class="movie-meta"><span>${yearOf(movie.release_date)}</span><span class="rating">${rating}</span></div></div>
  </article>`;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 4200);
}

async function getJson(url) {
  const response = await fetch(`${API}${url}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || 'Something went wrong. Please try again.');
  return data;
}

async function loadFeatured() {
  const target = document.querySelector('#popular-movies');
  const hero = document.querySelector('#hero-posters');
  try {
    const movies = await getJson('/api/featured?limit=18');
    if (!movies.length) throw new Error('TMDB returned no movies.');
    target.innerHTML = movies.slice(0, 18).map(card).join('');
    const posters = movies.filter((movie) => movie.poster).slice(0, 2);
    if (posters[0]) hero.innerHTML = `<img class="poster-front" src="${escapeHtml(posters[0].poster)}" alt="" />${posters[1] ? `<img class="poster-back" src="${escapeHtml(posters[1].poster)}" alt="" />` : ''}`;
  } catch (error) {
    target.innerHTML = `<p class="empty-state">${escapeHtml(error.message)}</p>`;
    showToast(error.message);
  }
}

async function searchMovies(query) {
  if (query.trim().length < 2) { suggestions.hidden = true; return; }
  try {
    const movies = await getJson(`/api/search?q=${encodeURIComponent(query.trim())}`);
    suggestions.innerHTML = movies.map((movie) => `<button class="suggestion" type="button" role="option" data-id="${Number(movie.id)}" data-title="${escapeHtml(movie.title)}" data-date="${escapeHtml(movie.release_date || '')}" data-poster="${escapeHtml(movie.poster || '')}">${movie.poster ? `<img src="${escapeHtml(movie.poster)}" alt="" />` : '<span class="suggestion-no-poster"></span>'}<span><strong>${escapeHtml(movie.title)}</strong><small>${yearOf(movie.release_date)}${movie.overview ? ` · ${escapeHtml(movie.overview.slice(0, 64))}…` : ''}</small></span></button>`).join('') || '<div class="suggestion"><span>No matching movies found.</span></div>';
    suggestions.hidden = false;
  } catch (error) { showToast(error.message); }
}

input.addEventListener('input', () => {
  clearTimeout(searchTimer);
  selectedMovie = null;
  searchTimer = setTimeout(() => searchMovies(input.value), 260);
});

suggestions.addEventListener('click', (event) => {
  const button = event.target.closest('.suggestion[data-id]');
  if (!button) return;
  selectedMovie = { id: Number(button.dataset.id), title: button.dataset.title, release_date: button.dataset.date, poster: button.dataset.poster };
  input.value = `${selectedMovie.title} (${yearOf(selectedMovie.release_date)})`;
  suggestions.hidden = true;
});

document.addEventListener('click', (event) => {
  if (!event.target.closest('.search-form')) suggestions.hidden = true;
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!selectedMovie) {
    await searchMovies(input.value);
    if (!suggestions.hidden) showToast('Choose a movie from the search suggestions first.');
    else showToast('Search for a movie title to get started.');
    return;
  }
  const section = document.querySelector('#recommendation-section');
  const output = document.querySelector('#recommendations');
  section.hidden = false;
  document.querySelector('#source-title').textContent = selectedMovie.title;
  output.innerHTML = Array.from({ length: 6 }, () => '<div class="skeleton-card"></div>').join('');
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });
  try {
    const data = await getJson(`/api/recommendations/${selectedMovie.id}?limit=12`);
    document.querySelector('#source-title').textContent = data.source.title;
    output.innerHTML = data.recommendations.map(card).join('') || '<p class="empty-state">No similar films found in the current catalog.</p>';
  } catch (error) {
    output.innerHTML = '';
    showToast(error.message);
  }
});

document.querySelector('#clear-results').addEventListener('click', () => {
  document.querySelector('#recommendation-section').hidden = true;
  selectedMovie = null;
  input.value = '';
  document.querySelector('#discover').scrollIntoView({ behavior: 'smooth' });
});

document.addEventListener('click', (event) => {
  const movie = event.target.closest('.movie-card[data-id]');
  if (!movie) return;
  const sourceCard = movie;
  const title = sourceCard.querySelector('.movie-title')?.textContent || '';
  const date = sourceCard.querySelector('.movie-meta span')?.textContent || '';
  selectedMovie = { id: Number(sourceCard.dataset.id), title, release_date: date };
  input.value = title;
  form.requestSubmit();
});

document.addEventListener('keydown', (event) => {
  if ((event.key === 'Enter' || event.key === ' ') && event.target.matches('.movie-card')) {
    event.preventDefault();
    event.target.click();
  }
});

loadFeatured();

