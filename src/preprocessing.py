import ast

import pandas as pd
from pathlib import Path
from bs4 import BeautifulSoup

RAW_PATH = r"data\steam_games.csv"
OUT_PATH = r"data\processed\games_clean.csv"

LIST_COLUMNS = ["genres", "categories", "tags", "developers"]

SUFFIXED_COLUMNS = ["categories"]

# canonical English name -> alternative spellings/translations found in the data
MAPPING = {
    "Adventure": ["Aventura", "Aventure"],
    "Strategy": ["Stratégie", "Strategie"],
    "Indie": ["インディー", "Indépendant"],
    "Casual": ["Occasionnel"],
    "Simulation": ["Simuladores"],
    "Early Access": ["早期アクセス"],
    "Camera Comfort": ["Caméra et confort de vue", "Comodidad de la cámara"],
    "Custom Volume Controls": [
        "Controles de volumen personalizados",
        "Contrôle du volume différencié",
    ],
    "Multi-player": ["Multijugador", "Mai mulți jucători", "マルチプレイヤー"],
    "Online PvP": ["PvP online"],
    "Online Co-op": [
        "オンライン協力プレイ",
        "Cooperativos en línea",
        "Cooperativ online",
    ],
    "Co-op": ["協力プレイ", "Cooperativos", "Cooperativ"],
    "Single-player": ["Solo", "Un jucător", "Un jugador", "シングルプレイヤー"],
    "Keyboard Only Option": ["Option clavier uniquement"],
    "Mouse Only Option": ["Option souris uniquement"],
    "Touch Only Option": ["Option tactile uniquement"],
    "Playable without Timed Input": [
        "Jouable sans saisie en temps imparti",
        "jugar sin eventos de acción rápida",
    ],
    "Stereo Sound": ["Sonido estéreo"],
    "Steam Achievements": ["Succès Steam", "Logros de Steam"],
    "Adjustable Difficulty": ["Difficulté ajustable"],
    "Family Sharing": ["Partage familial", "Préstamo familiar", "ファミリーシェアリング"],
    "Free": ["Gratuit"],
    "In-app Purchases": ["Achiziții în aplicație"],
    "Full controller support": ["Compat. contrôleurs complète"],
}

REPLACEMENT_MAP = {
    alt: canonical
    for canonical, alts in MAPPING.items()
    for alt in alts
}


def load_data(path=RAW_PATH, require_metacritic=True):
    cols = [
        "app_id", "name", "genres", "categories", "tags",
        "developers", "detailed_description", "metacritic_score",
    ]
    df = pd.read_csv(path)[cols].copy()

    df = df[df["name"].notna()]
    if require_metacritic:
        # NaN and 0.0 both mean "no score" in Steam data
        df = df[df["metacritic_score"].notna() & (df["metacritic_score"] != 0.0)]
    return df.reset_index(drop=True)


def clean_features(x):
    """Parse a stringified list of strings/dicts into a list of stripped strings."""
    if pd.isna(x):
        return []
    try:
        data = ast.literal_eval(x)
    except (ValueError, SyntaxError):
        return []
    if not isinstance(data, (list, tuple)):
        return []

    cleaned = []
    for item in data:
        if isinstance(item, str):
            text = item.strip()
        elif isinstance(item, dict):
            text = (item.get("description") or "").strip()
        else:
            continue
        if text:
            cleaned.append(text)
    return cleaned


def normalize_features(features, suffix=None):
    """Map translations to canonical names, drop duplicates, optionally add a suffix."""
    mapped = [REPLACEMENT_MAP.get(f, f) for f in features]
    unique = list(dict.fromkeys(mapped))  # dedupe, keep order
    if suffix:
        unique = [f"{f}_{suffix}" for f in unique]
    return unique


def clean_columns(df):
    for col in LIST_COLUMNS:
        df[col] = df[col].apply(clean_features)
    for col in LIST_COLUMNS:
        suffix = col if col in SUFFIXED_COLUMNS else None
        df[col] = df[col].apply(lambda feats, s=suffix: normalize_features(feats, s))
    return df


def clean_desc(text):
    if pd.isna(text):
        return ""
    return BeautifulSoup(text, "html.parser").get_text(" ", strip=True)


def clean_descriptions(df):
    df["detailed_description"] = df["detailed_description"].apply(clean_desc)
    return df


def preprocess_data(out_path=OUT_PATH, raw_path=RAW_PATH):
    df = load_data(raw_path)
    df = clean_columns(df)
    df = clean_descriptions(df)
    df = df.drop_duplicates(subset="name").reset_index(drop=True)
    df.to_csv(out_path, index=False)
    return df
