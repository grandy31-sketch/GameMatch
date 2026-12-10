import argparse
from pathlib import Path

import pandas as pd

import feature_engineering as fe
import preprocessing as prep
import reviews as rev
import user_recommend as ur
import user_store as us

# One place for every path; passed explicitly to each stage.
RAW_PATH = prep.RAW_PATH                      # data\steam_games.csv
GAMES_CLEAN = prep.OUT_PATH                   # data\processed\games_clean.csv
REVIEWS_PATH = r"data\processed\reviews.csv"
MODEL_PATH = fe.MODEL_PATH                    # model.joblib


def load_recommenders(games_path=GAMES_CLEAN, reviews_path=REVIEWS_PATH,
                      model_path=MODEL_PATH, db_path=us.DB_PATH):
    """Load the data and the saved model once and build both recommenders.
    Returns (df, recommend_game, recommend_user). Shared by main.py and app.py;
    it never cleans or scores data, so the CSVs must already exist."""
    df, reviews_df = fe.load_data(games_path, reviews_path)
    model = fe.get_model(df, model_path)
    recommend_game = fe.build_recommender(df, reviews_df, model=model)
    recommend_user = ur.build_user_recommender(df, reviews_df, model=model, db_path=db_path)
    return df, recommend_game, recommend_user


def run_pipeline(rebuild=False):
    """Run each stage only if its output is missing (or rebuild=True).
    Returns (recommend_game, recommend_user), the two ready-to-call recommenders."""
    if not Path(RAW_PATH).exists():
        raise FileNotFoundError(
            f"{RAW_PATH} not found. Run this from the project root."
        )

    # 1. Clean games data
    if rebuild or not Path(GAMES_CLEAN).exists():
        print("Cleaning games data...")
        Path(GAMES_CLEAN).parent.mkdir(parents=True, exist_ok=True)
        prep.preprocess_data(GAMES_CLEAN, RAW_PATH)

    # 2. Score reviews (reads the RAW file, not the cleaned one)
    if rebuild or not Path(REVIEWS_PATH).exists():
        print("Scoring reviews...")
        rev.build_reviews_dataset(RAW_PATH, REVIEWS_PATH)

    # 3. A forced rebuild also refits the model
    if rebuild and Path(MODEL_PATH).exists():
        Path(MODEL_PATH).unlink()

    # 4. Load cleaned data and the model, build both recommenders
    _, recommend_game, recommend_user = load_recommenders()
    return recommend_game, recommend_user


def create_user_cmd(username):
    try:
        user_id = us.create_user(username)
    except ValueError as e:                     # empty or already-taken name
        print(f"Error: {e}")
        return
    print(f"Created user {username!r} with id {user_id}.")


def set_game_cmd(user_id, app_id, weight):
    # The store doesn't know the catalogue, so check the app_id here.
    if Path(GAMES_CLEAN).exists():
        ids = pd.read_csv(GAMES_CLEAN, usecols=["app_id"])["app_id"]
        if not (ids == app_id).any():
            print(f"Error: app_id {app_id} isn't in the game catalogue.")
            return
    else:
        print("Warning: games_clean.csv not found, so app_id wasn't checked.")

    try:
        saved = us.set_game(user_id, app_id, weight)
    except ValueError as e:                     # bad weight
        print(f"Error: {e}")
        return
    if saved:
        print(f"Saved: user {user_id}, game {app_id}, weight {weight}.")
    else:
        print(f"Error: no user with id {user_id}.")


def main(game_name="Portal 2", n=10, rebuild=False, user_id=None):
    recommend_game, recommend_user = run_pipeline(rebuild)

    if user_id is not None:
        print(f"Recommendations for user {user_id}:")
        recs = recommend_user(user_id, n=n)       # no try/except for now
    else:
        print(f"Games similar to {game_name}:")
        recs = recommend_game(game_name, n=n)     # no try/except for now

    print(recs[["name", "similarity", "final_quality", "final_score"]].to_string())
    return recs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Steam game recommender")
    parser.add_argument("game", nargs="?", default="Portal 2", help="game name")
    parser.add_argument("-n", type=int, default=10, help="number of recommendations")
    parser.add_argument("--rebuild", action="store_true",
                        help="regenerate all CSVs and the cached model")
    parser.add_argument("--user-id", type=int,
                        help="recommend for this stored user (or the user for --set-game)")
    parser.add_argument("--create-user", metavar="NAME", help="create a user and exit")
    parser.add_argument("--set-game", type=int, metavar="APP_ID",
                        help="add or update a game for --user-id and exit")
    parser.add_argument("--weight", type=float, default=1.0,
                        help="weight for --set-game (a rating, or log of hours played)")
    args = parser.parse_args()

    if args.create_user:
        create_user_cmd(args.create_user)
    elif args.set_game is not None:
        if args.user_id is None:
            parser.error("--set-game needs --user-id")
        set_game_cmd(args.user_id, args.set_game, args.weight)
    else:
        main(args.game, args.n, args.rebuild, args.user_id)