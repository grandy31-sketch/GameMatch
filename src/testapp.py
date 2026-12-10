import numpy as np
import pandas as pd
import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    rng = np.random.default_rng(0)
    tags = ["Action", "Puzzle", "RPG", "Indie", "Co-op", "Strategy", "Horror", "Racing"]
    n = 40
    pd.DataFrame({
        "app_id": range(100, 100 + n),
        "name": [f"Game {i}" for i in range(n)],
        "genres": [str(["Action"] if i % 2 else ["Indie"]) for i in range(n)],
        "categories": [str(["Single-player"])] * n,
        "tags": [str([str(t) for t in rng.choice(tags, 3, replace=False)]) for _ in range(n)],
        "detailed_description": [f"a game about {rng.choice(tags)}" for _ in range(n)],
    }).to_csv(tmp_path / "games_clean.csv", index=False)
    pd.DataFrame({
        "app_id": range(100, 100 + n), "final_quality": rng.random(n),
    }).to_csv(tmp_path / "reviews.csv", index=False)

    app = create_app(str(tmp_path / "games_clean.csv"), str(tmp_path / "reviews.csv"),
                     str(tmp_path / "model.joblib"), str(tmp_path / "users.db"))
    app.config["TESTING"] = True
    return app.test_client()


def make_user(client, name="alice"):
    return client.post("/users", json={"username": name}).get_json()["user_id"]


# ---- games ----

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.get_json() == {"status": "ok", "games": 40}


def test_search_substring_shortest_first(client):
    r = client.get("/games/search?q=game 1")
    names = [g["name"] for g in r.get_json()]
    assert r.status_code == 200 and names[0] == "Game 1"
    assert all("game 1" in n.lower() for n in names)


def test_search_limit_and_typo_fallback(client):
    assert len(client.get("/games/search?q=game&limit=3").get_json()) == 3
    typo = client.get("/games/search?q=gam 5").get_json()      # no substring match
    assert typo and typo[0]["name"] == "Game 5"


def test_search_validation(client):
    assert client.get("/games/search").status_code == 400
    assert client.get("/games/search?q=game&limit=0").status_code == 400


def test_similar(client):
    r = client.get("/games/105/similar?n=4")
    recs = r.get_json()
    assert r.status_code == 200 and len(recs) == 4
    assert 105 not in [x["app_id"] for x in recs]
    assert set(recs[0]) == {"app_id", "name", "similarity", "final_quality", "final_score"}


def test_similar_errors(client):
    assert client.get("/games/999999/similar").status_code == 404
    assert client.get("/games/105/similar?n=0").status_code == 400
    assert client.get("/games/105/similar?n=abc").status_code == 400
    assert client.get("/games/105/similar?n=51").status_code == 400


# ---- users ----

def test_create_get_delete_user(client):
    r = client.post("/users", json={"username": "alice"})
    assert r.status_code == 201 and r.get_json() == {"user_id": 1, "username": "alice"}
    assert client.get("/users/1").get_json()["username"] == "alice"
    assert client.delete("/users/1").status_code == 204
    assert client.get("/users/1").status_code == 404
    assert client.delete("/users/1").status_code == 404


def test_create_user_errors(client):
    make_user(client)
    assert client.post("/users", json={"username": "alice"}).status_code == 400
    assert client.post("/users", json={"username": "  "}).status_code == 400
    assert client.post("/users").status_code == 400                 # no body at all


# ---- a user's games ----

def test_put_list_update_delete_game(client):
    uid = make_user(client)
    r = client.put(f"/users/{uid}/games/103", json={"weight": 5})
    assert r.status_code == 200 and r.get_json()["weight"] == 5.0
    client.put(f"/users/{uid}/games/103", json={"weight": 2})        # update, not a second row
    client.put(f"/users/{uid}/games/110")                            # default weight
    games = client.get(f"/users/{uid}/games").get_json()
    assert games == [
        {"app_id": 103, "name": "Game 3", "weight": 2.0},
        {"app_id": 110, "name": "Game 10", "weight": 1.0},
    ]
    assert client.delete(f"/users/{uid}/games/103").status_code == 204
    assert client.delete(f"/users/{uid}/games/103").status_code == 404


def test_put_game_errors(client):
    uid = make_user(client)
    assert client.put("/users/42/games/103", json={"weight": 1}).status_code == 404
    assert client.put(f"/users/{uid}/games/999999", json={"weight": 1}).status_code == 404
    for bad in (-1, "abc", None):
        assert client.put(f"/users/{uid}/games/103", json={"weight": bad}).status_code == 400


def test_user_games_unknown_user(client):
    assert client.get("/users/42/games").status_code == 404


# ---- recommendations ----

def test_user_recommendations(client):
    uid = make_user(client)
    for app_id, w in [(103, 5), (110, 3), (125, 4)]:
        client.put(f"/users/{uid}/games/{app_id}", json={"weight": w})
    r = client.get(f"/users/{uid}/recommendations?n=5")
    recs = r.get_json()
    assert r.status_code == 200 and len(recs) == 5
    assert not {103, 110, 125} & {x["app_id"] for x in recs}
    scores = [x["final_score"] for x in recs]
    assert scores == sorted(scores, reverse=True)


def test_user_recommendations_errors(client):
    uid = make_user(client)
    assert client.get("/users/42/recommendations").status_code == 404
    r = client.get(f"/users/{uid}/recommendations")                  # user exists, no games
    assert r.status_code == 409 and "no games" in r.get_json()["error"]


def test_unknown_route_is_json(client):
    r = client.get("/nope")
    assert r.status_code == 404 and "error" in r.get_json()
def test_list_users(client):
    assert client.get("/users").get_json() == []
    make_user(client, "bob")
    make_user(client, "alice")
    users = client.get("/users").get_json()
    assert [u["username"] for u in users] == ["alice", "bob"]
    assert set(users[0]) == {"user_id", "username"}