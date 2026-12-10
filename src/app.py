import difflib

from flask import Flask, abort, jsonify, request
from werkzeug.exceptions import HTTPException

import user_store as us
from main import GAMES_CLEAN, MODEL_PATH, REVIEWS_PATH, load_recommenders
from user_store import DB_PATH

def create_app(games_path=GAMES_CLEAN, reviews_path=REVIEWS_PATH, model_path=MODEL_PATH, db_path=DB_PATH):
    df, recommend_game, recommend_user = load_recommenders(games_path, reviews_path, model_path, db_path)
    app = Flask(__name__)
    names = {int(a): n for a, n in zip(df["app_id"], df["name"])}          # app_id -> name
    by_lower = {n.lower(): (a, n) for a, n in names.items()}               # for search
    lower_names = list(by_lower)

    def int_arg(name, default, lo=1, hi=50):
        raw = request.args.get(name, default)
        try:
            value = int(raw)
        except (TypeError, ValueError):
            abort(400, description=f"{name} must be an integer between {lo} and {hi}.")
        if not lo <= value <= hi:
            abort(400, description=f"{name} must be an integer between {lo} and {hi}.")
        return value
    def body():
        data =  request.get_json(silent=True)
        return data if isinstance(data, dict) else {}
    def get_user_or_404(user_id):
        user = us.get_user(user_id, db_path)
        if user is None:
            abort(404, f"No user with id {user_id}.")
        return user
    def records(recs):
        cols = ["app_id", "name", "similarity", "final_quality", "final_score"]
        return recs[cols].to_dict(orient="records")

    @app.get("/games/search")
    def search_games():
        q = request.args.get("q", "").lower()
        if not q:
            abort(400, "Missing query parameter q.")
        limit = int_arg("limit", 10, 1, 50)
        matches = [by_lower[n] for n in lower_names if q in n]
        if not matches:                          # no substring matches, try fuzzy
            close = difflib.get_close_matches(q, lower_names, n=limit)
            matches = [by_lower[n] for n in close]
        return jsonify([{"app_id": a, "name": n} for a, n in matches[:limit]])
    @app.get("/games/<int:app_id>/similar")
    def similar_games(app_id):
        n = int_arg("n", 10, 1, 50)
        if app_id not in names:
            abort(404, f"No game with app_id {app_id}.")
        try:
            recs = recommend_game(names[app_id], n=n)
        except ValueError as e:
            abort(409, str(e))
        return jsonify(records(recs))    
    @app.get("/users")
    def list_users():
        return jsonify(us.list_users(db_path))
    
    @app.post("/users")
    def create_user():
        username = body().get("username", "").strip()
        if not username:
            abort(400, "Missing or empty username.")
        try:
            user_id = us.create_user(username, db_path)
        except ValueError as e:
            abort(400, str(e))
        return jsonify({"user_id": user_id, "username": username}), 201
    
    @app.get("/users/<int:user_id>")
    def get_user(user_id):
        user = get_user_or_404(user_id)
        return jsonify(user)

    @app.delete("/users/<int:user_id>")
    def delete_user(user_id):
        deleted = us.delete_user(user_id, db_path)
        if not deleted:
            abort(404, f"No user with id {user_id}.")
        return "", 204

    @app.get("/users/<int:user_id>/games")
    def list_user_games(user_id):
        user = get_user_or_404(user_id)
        games= us.list_games(user_id, db_path)
        return jsonify([
            {"app_id": int(a), "name": names.get(int(a)), "weight": float(w)}
            for a, w in zip(games["app_id"], games["weight"])
        ])

    @app.put("/users/<int:user_id>/games/<int:app_id>")
    def set_user_game(user_id, app_id):
        user = get_user_or_404(user_id)
        if app_id not in names:
            abort(404, f"No game with app_id {app_id}.")
        weight = body().get("weight", 1.0)
        try:
            us.set_game(user_id, app_id, weight, db_path)
        except ValueError as e:
            abort(400, str(e))
        return jsonify({"app_id": app_id, "name": names[app_id], "weight": float(weight)})

    @app.delete("/users/<int:user_id>/games/<int:app_id>")
    def delete_user_game(user_id,app_id):
        user = get_user_or_404(user_id)
        deleted = us.remove_game(user_id, app_id, db_path)
        if not deleted:
            abort(404, f"User {user_id} doesn't have game {app_id}.")
        return "", 204

    @app.get("/users/<int:user_id>/recommendations")
    def recommend_for_user(user_id):
        n = int_arg("n", 10, 1, 50)
        user = get_user_or_404(user_id)
        try:
            recs = recommend_user(user_id, n=n)
        except ValueError as e:
            abort(409, str(e))
        return jsonify(records(recs))

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "games": len(df)})
    @app.errorhandler(HTTPException)
    def handle_exception(e):
        return jsonify({"error": e.description}), e.code

    
    return app


if __name__ == "__main__":
    from waitress import serve
    serve(create_app(), host="127.0.0.1", port=5000)