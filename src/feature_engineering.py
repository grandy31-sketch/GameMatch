import ast
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from collections import Counter
from scipy.sparse import csr_matrix, diags, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MultiLabelBinarizer, normalize


MODEL_PATH = "model.joblib"


def load_data(games_path=r"data\processed\games_clean.csv", reviews_path=r"data\processed\reviews.csv"):
    df = pd.read_csv(games_path).reset_index(drop=True)
    reviews_df = (
        pd.read_csv(reviews_path)
        .drop_duplicates("app_id")[["app_id", "final_quality"]]
    )
    for col in ["genres", "categories", "tags"]:
        df[col] = df[col].apply(ast.literal_eval)
    df["detailed_description"] = df["detailed_description"].fillna("")
    return df, reviews_df


def build_multi_features(df):
    
    df["all_features"] = (df["tags"] + df["genres"]).apply(lambda x: sorted(set(x)))
    mlb = MultiLabelBinarizer(sparse_output=True)
    X_multi = mlb.fit_transform(df["all_features"])

   
    doc_freq = Counter(f for feats in df["all_features"] for f in feats)
    n = len(df)
    idf = np.array([np.log((n + 1) / (doc_freq[f] + 1)) + 1 for f in mlb.classes_])

    X_weighted = X_multi @ diags(idf)
    return csr_matrix(X_weighted), mlb, idf


def build_text_features(df):
    tfidf = TfidfVectorizer(stop_words="english", max_features=10000)
    X_tfidf = tfidf.fit_transform(df["detailed_description"])
    return X_tfidf, tfidf


def combine_features(X_multi, X_tfidf, w_multi=0.75, w_text=0.25):
    
    return hstack([
        np.sqrt(w_multi) * normalize(X_multi),
        np.sqrt(w_text) * normalize(X_tfidf),
    ]).tocsr()


def build_model(df, w_multi=0.75, w_text=0.25):
    """Fit everything and bundle it into one dict."""
    X_multi, mlb, idf = build_multi_features(df)
    X_tfidf, tfidf = build_text_features(df)
    X = combine_features(X_multi, X_tfidf, w_multi, w_text)
    return {
        "X": X,
        "mlb": mlb,
        "tfidf": tfidf,
        "idf": idf,
        "app_ids": df["app_id"].to_numpy(),  
        "weights": (w_multi, w_text),
    }


def save_model(model, path=MODEL_PATH):
    joblib.dump(model, path, compress=3)


def load_model(path, df):
    """Return the cached model, or None if it's missing or stale."""
    if not Path(path).exists():
        return None
    model = joblib.load(path)

    app_ids = model.get("app_ids")
    if app_ids is None or not np.array_equal(app_ids, df["app_id"].to_numpy()):
        print("Cached model doesn't match the current data; rebuilding.")
        return None
    return model


def get_model(df, path=MODEL_PATH):
    """Load from disk if possible, otherwise build and save."""
    model = load_model(path, df)
    if model is None:
        model = build_model(df)
        save_model(model, path)
    return model


def recommend_game(game_name, X, df, reviews_df, n=10,
                   w_sim=0.9, w_quality=0.1, candidate_pool=200):
    matches = df.index[df["name"] == game_name]
    if len(matches) == 0:
        raise ValueError(f"Game not found: {game_name!r}")
    idx = matches[0]

    sims = cosine_similarity(X[idx], X).ravel()
    return rank_by_similarity(sims, [idx], df, reviews_df,
                              n, w_sim, w_quality, candidate_pool)
def build_recommender(df, reviews_df, *, model=None, w_sim=0.9, w_quality=0.1):
    """Set everything up once and return recommend(game_name, n=10)."""
    w_sim, w_quality = float(w_sim), float(w_quality)
    if model is None:
        model = get_model(df, MODEL_PATH)
    X = model["X"]
    return lambda game_name, n=10: recommend_game(
        game_name, X, df, reviews_df, n=n,
        w_sim=w_sim, w_quality=w_quality
    )
def rank_by_similarity(sims, exclude, df, reviews_df, n=10,
                       w_sim=0.9, w_quality=0.1, candidate_pool=200):
    """Top n games by similarity blended with review quality.

    sims:    similarity of every game in df to the query (aligned with df's rows)
    exclude: row positions to leave out (the query game, or the user's own games)
    """
    order = np.argsort(sims)[::-1]
    cand = order[~np.isin(order, exclude)][:max(candidate_pool, n)]

    quality = reviews_df.drop_duplicates("app_id").set_index("app_id")["final_quality"]
    q = df["app_id"].iloc[cand].map(quality).fillna(quality.mean()).to_numpy()

    score = w_sim * sims[cand] + w_quality * q
    top = np.argsort(score)[::-1][:n]
    return pd.DataFrame({
        "app_id": df["app_id"].to_numpy()[cand][top],
        "name": df["name"].to_numpy()[cand][top],
        "similarity": sims[cand][top],
        "final_quality": q[top],
        "final_score": score[top],
    })