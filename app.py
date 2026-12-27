import html
import os
from urllib.parse import quote

import requests
import streamlit as st
from dotenv import load_dotenv

API_URL = "http://127.0.0.1:8000/recommend"
# read .env from the same folder as this file
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"), override=True)
OMDB_KEY = os.getenv("OMDB_API_KEY", "").strip()

st.set_page_config(page_title="CineMatch", page_icon="🎬", layout="wide")

# Netflix: black + red. Prime: navy + blue.
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Figtree:wght@400;600&display=swap');
.stApp {background: linear-gradient(180deg,#0f171e 0%,#000 60%); color:#fff; font-family:'Figtree',sans-serif;}
header[data-testid="stHeader"] {background:transparent;}
.logo {font-family:'Bebas Neue',sans-serif; font-size:44px; color:#e50914; letter-spacing:2px;}
.hero {padding:56px 36px; border-radius:8px; margin-bottom:16px;
  background:linear-gradient(90deg,#000 20%,rgba(0,0,0,.3)), linear-gradient(120deg,#e50914,#1a98ff);}
.hero h1 {font-family:'Bebas Neue',sans-serif; font-size:56px; color:#fff; margin:0; padding:0;}
.hero p {color:#c8d1d9; margin:8px 0 0;}
.row {display:flex; gap:12px; overflow-x:auto; padding:12px 4px 20px;}
.card {flex:0 0 170px; text-decoration:none !important; color:#fff !important; transition:transform .2s;}
.card:hover, .card:focus {transform:scale(1.07);}
.poster {height:255px; border-radius:6px; background:linear-gradient(160deg,#27394d,#3d0a0d); display:flex;
  align-items:flex-end; padding:12px; position:relative; overflow:hidden; font-family:'Bebas Neue',sans-serif; font-size:26px; line-height:1.05;}
.poster img {position:absolute; inset:0; width:100%; height:100%; object-fit:cover;}
.card:hover .poster {outline:2px solid #1a98ff;}
.name {font-size:14px; margin-top:6px; color:#c8d1d9;}
.stTextInput input {background:#1b2530; color:#fff;}
.stButton button, .stFormSubmitButton button {background:#e50914; color:#fff; border:0; font-weight:600;}
@media (prefers-reduced-motion: reduce) {.card {transition:none;}}
</style>""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False, ttl=600)
def recommend(title, n):
    r = requests.get(API_URL, params={"title": title, "n": n}, timeout=30)
    if r.status_code == 404:
        return []
    r.raise_for_status()
    return r.json()["recommendations"]


@st.cache_data(show_spinner=False, ttl=3600)
def omdb_lookup(title, key):
    r = requests.get("https://www.omdbapi.com/",
                     params={"apikey": key, "t": title}, timeout=10)
    data = r.json()
    error = data.get("Error", "")
    if error and error != "Movie not found!":
        raise ValueError(error)          # errors are not cached
    url = data.get("Poster", "")
    return url if url.startswith("http") else None


problems = set()


def poster(title):
    if not OMDB_KEY:
        problems.add("No key found. Add OMDB_API_KEY=your_key to the .env file next to app.py.")
        return None
    try:
        return omdb_lookup(str(title), OMDB_KEY)
    except (requests.RequestException, ValueError) as e:
        # hide the key if it appears in the error text
        problems.add(str(e).replace(OMDB_KEY, "***"))
        return None


def show_row(heading, titles):
    cards = ""
    for t in titles:
        name = html.escape(str(t))
        img = poster(t)
        inside = f'<img src="{html.escape(img)}" alt="{name}">' if img else name
        cards += (f'<a class="card" target="_self" href="?movie={quote(str(t))}">'
                  f'<div class="poster">{inside}</div>'
                  f'<div class="name">{name}</div></a>')
    st.subheader(heading)
    st.markdown(f'<div class="row">{cards}</div>', unsafe_allow_html=True)


st.markdown('<div class="logo">CINEMATCH</div>', unsafe_allow_html=True)

with st.form("search"):
    query = st.text_input("Movie title", value=st.query_params.get("movie", ""),
                          placeholder="Try Avatar")
    n = st.slider("How many recommendations", 5, 20, 10)
    if st.form_submit_button("Find similar movies") and query.strip():
        st.query_params["movie"] = query.strip()

movie = st.query_params.get("movie")

try:
    if movie:
        results = recommend(movie, n)
        if results:
            st.markdown(f'<div class="hero"><h1>{html.escape(movie)}</h1>'
                        '<p>Pick any card below to see movies like it.</p></div>',
                        unsafe_allow_html=True)
            show_row("More like this", results)
        else:
            st.warning("That title isn't in the dataset. Check the spelling and search again.")
    else:
        st.markdown('<div class="hero"><h1>What should you watch tonight?</h1>'
                    '<p>Search a movie you liked.</p></div>', unsafe_allow_html=True)
        for seed in ["Avatar", "The Dark Knight", "Toy Story"]:
            results = recommend(seed, 10)
            if results:
                show_row(f"Because you might like {seed}", results)
except requests.RequestException:
    st.error("Can't reach the API. Start it with: uvicorn main:app --reload")

for message in problems:
    st.warning(f"Posters: {message}")