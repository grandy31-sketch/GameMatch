import numpy as np
from scipy.sparse import csr_matrix
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize

from feature_engineering import MODEL_PATH, get_model, rank_by_similarity
from user_store import DB_PATH, list_games, get_user


def match_user_games(user_id, df, db_path=DB_PATH):
    """Weight for every game in df (0 if the user doesn't have it), in df's row order,
    plus a boolean mask of the games the user owns."""
    games = list_games(user_id, db_path)                    # app_id, name, weight
    weights = df["app_id"].map(games.set_index("app_id")["weight"])
    owned = weights.notna().to_numpy()
    return weights.fillna(0.0).to_numpy(), owned


def build_user_recommender(df, reviews_df, *, model=None,
                           w_sim=0.9, w_quality=0.1, candidate_pool=200,
                           db_path=DB_PATH):

    w_sim, w_quality = float(w_sim), float(w_quality)

    if model is None:
        model = get_model(df, MODEL_PATH)       # loads the saved model, or builds and saves it
    X = model["X"]
    if X.shape[0] != len(df):                   # checked once at startup, not per request
        raise RuntimeError(
            f"Model has {X.shape[0]} rows but df has {len(df)}: stale model, rerun with --rebuild."
        )

    def recommend(user_id, n=10):
        weights, owned = match_user_games(user_id, df, db_path)
        if get_user(user_id, db_path) is None:
            raise ValueError(f"No user with id {user_id}.")
        if not owned.any():
            raise ValueError(f"User {user_id} has no games in the catalogue.")
        if weights.sum() <= 0:
            raise ValueError(f"User {user_id}'s games all have weight 0.")

        # Taste profile: weighted sum of the user's game vectors (zero weights add nothing)
        profile = normalize(csr_matrix(weights) @ X)
        sims = cosine_similarity(profile, X).ravel()
        return rank_by_similarity(sims, np.flatnonzero(owned), df, reviews_df,
                                  n=n, w_sim=w_sim, w_quality=w_quality,
                                  candidate_pool=candidate_pool)

    return recommend