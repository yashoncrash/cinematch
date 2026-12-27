import importlib
import pickle

try:
    fastapi = importlib.import_module("fastapi")
except ModuleNotFoundError as exc:
    raise RuntimeError("FastAPI is required. Install it with 'pip install fastapi'.") from exc

FastAPI = fastapi.FastAPI
HTTPException = fastapi.HTTPException

try:
    sklearn_metrics = importlib.import_module("sklearn.metrics.pairwise")
except ModuleNotFoundError as exc:
    raise RuntimeError("scikit-learn is required. Install it with 'pip install scikit-learn'.") from exc

cosine_similarity = sklearn_metrics.cosine_similarity

app = FastAPI()

def load(path):
    with open(path, 'rb') as f:
        return pickle.load(f)

df = load('df.pkl')
indices = load('indices.pkl')
tfidf_matrix = load('tfidf_matrix.pkl')   # change to your file name

# lowercase title -> row number (first match only)
lookup = {}
for title, i in indices.items():
    lookup.setdefault(str(title).lower(), int(i))

@app.get("/recommend")
def recommend(title: str, n: int = 5):
    idx = lookup.get(title.strip().lower())
    if idx is None:
        raise HTTPException(status_code=404, detail="Movie not found")

    # compare this one movie with all movies
    scores = cosine_similarity(tfidf_matrix[idx], tfidf_matrix).flatten()
    top = [i for i in scores.argsort()[::-1] if i != idx][:n]

    return {"movie": title, "recommendations": df['title'].iloc[top].tolist()}