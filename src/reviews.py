
import numpy as np
import pandas as pd
from pathlib import Path


def load_reviews(path=r"data/steam_games_clean.csv"):
    df = pd.read_csv(path)
    cols = ["app_id", "name", "negative", "positive",
            "average_playtime_forever", "metacritic_score"]
    return df[cols].copy()


def clean_reviews(reviews):
    reviews = (
        reviews.dropna(subset=["name"])
        .drop_duplicates("app_id")
        .copy()
    )
    reviews[["positive", "negative"]] = reviews[["positive", "negative"]].fillna(0)

    reviews["metacritic_score"] = reviews["metacritic_score"].replace(0, np.nan)

    reviews["total_reviews"] = reviews["positive"] + reviews["negative"]
    reviews["positive_ratio"] = (
        reviews["positive"] / reviews["total_reviews"].replace(0, np.nan)
    )
    return reviews


def calculate_review_score(reviews):

    C = reviews["positive"].sum() / reviews["total_reviews"].sum()
    m = reviews.loc[reviews["total_reviews"] > 0, "total_reviews"].median()

    reviews["review_score"] = (
        (reviews["positive"] + m * C) / (reviews["total_reviews"] + m)
    )
    return reviews


def calculate_popularity(reviews):
    pop = np.log1p(reviews["total_reviews"])
    reviews["popularity_score"] = pop / pop.max() if pop.max() > 0 else 0.0
    return reviews


def calculate_final_quality(reviews):
    mc = reviews["metacritic_score"] / 100
    reviews["metacritic_normalized"] = mc


    reviews["quality_score"] = np.where(
        mc.notna(),
        0.5 * reviews["review_score"] + 0.5 * mc,
        reviews["review_score"],
    )

    reviews["final_quality"] = (
        0.7 * reviews["quality_score"] + 0.3 * reviews["popularity_score"]
    )
    return reviews


def build_reviews_dataset(input_path=r"data/steam_games.csv", output_path=r"data\processed\reviews.csv"):
    reviews = load_reviews(input_path)
    reviews = clean_reviews(reviews)
    reviews = calculate_review_score(reviews)
    reviews = calculate_popularity(reviews)
    reviews = calculate_final_quality(reviews)
    reviews = reviews.sort_values("final_quality", ascending=False)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    reviews.to_csv(output_path, index=False)
    return reviews
