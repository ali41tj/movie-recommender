import os
from dotenv import load_dotenv
import json, os, threading
from functools import wraps
from pathlib import Path
import pandas as pd, requests
from flask import Flask, jsonify, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from recommender import Recommender

BASE = Path(__file__).parent
load_dotenv()
OMDB_KEY = os.getenv("OMDB_API_KEY")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret")
rec = Recommender(BASE / "model")
USERS, POSTERS, lock = BASE / "users.csv", BASE / "posters.json", threading.Lock()
posters = json.loads(POSTERS.read_text()) if POSTERS.exists() else {}


def load_users():                       # تنها فایل CSV: ستون‌های id, pass, favorites
    if not USERS.exists():
        pd.DataFrame(columns=["id", "pass", "favorites"]).to_csv(USERS, index=False)
    return pd.read_csv(USERS, dtype=str).fillna("")


def favs_of(uid):
    r = load_users().query("id == @uid")
    return [int(x) for x in r.iloc[0]["favorites"].split("|") if x] if len(r) else []


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        return f(*a, **k) if "uid" in session else redirect("/login")
    return w


@app.route("/")
def index():
    if "uid" not in session: return redirect("/login")
    return redirect("/home" if favs_of(session["uid"]) else "/favorites")


@app.route("/login", methods=["GET", "POST"])
def login():
    err, mode = None, request.form.get("mode", "signin")
    if request.method == "POST":
        uid, pw, df = request.form["id"].strip(), request.form["password"], load_users()
        if mode == "signup":
            if len(uid) < 3 or len(pw) < 4: err = "شناسه حداقل ۳ و رمز حداقل ۴ کاراکتر باشد."
            elif (df.id == uid).any(): err = "این شناسه قبلاً گرفته شده است."
            else:
                row = {"id": uid, "pass": generate_password_hash(pw), "favorites": ""}   # رمز به‌صورت hash
                pd.concat([df, pd.DataFrame([row])]).to_csv(USERS, index=False)
                session["uid"] = uid
                return redirect("/favorites")
        else:
            r = df[df.id == uid]
            if len(r) and check_password_hash(r.iloc[0]["pass"], pw):
                session["uid"] = uid
                return redirect("/")
            err = "شناسه یا رمز اشتباه است."
    return render_template("login.html", err=err, mode=mode)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/favorites", methods=["GET", "POST"])
@login_required
def favorites():
    uid = session["uid"]
    if request.method == "POST":
        ids = [i for i in map(int, request.get_json()["ids"]) if i in rec.by_id]
        if len(ids) < 5: return jsonify(error="حداقل ۵ فیلم انتخاب کنید."), 400
        df = load_users(); df.loc[df.id == uid, "favorites"] = "|".join(map(str, ids))
        df.to_csv(USERS, index=False)
        return jsonify(ok=True)
    return render_template("favorites.html", uid=uid, selected=[rec.card(rec.by_id[i]) for i in favs_of(uid)])


@app.route("/home")
@login_required
def home():
    f = favs_of(session["uid"])
    if not f: return redirect("/favorites")
    return render_template("home.html", uid=session["uid"], genres=rec.names,
                           recs=rec.cards(rec.recommend(f).head(20)))


@app.route("/api/search")
@login_required
def api_search():
    return jsonify(rec.search(request.args.get("q", "")))


@app.route("/api/related")
@login_required
def api_related():
    return jsonify(rec.related(favs_of(session["uid"]), int(request.args["id"])))


@app.route("/api/advanced")
@login_required
def api_advanced():
    g = [x for x in request.args.get("genres", "").split(",") if x]
    return jsonify(rec.advanced(g, float(request.args.get("lo", 0)), float(request.args.get("hi", 5))))


@app.route("/api/poster/<int:mid>")
@login_required
def api_poster(mid):
    k = str(mid)
    if k not in posters:
        url, imdb = "", rec.imdb.get(mid)
        if imdb:
            try:
                p = requests.get("http://www.omdbapi.com/", params={"i": imdb, "apikey": OMDB_KEY}, timeout=6).json().get("Poster", "")
                url = p if p.startswith("http") else ""
            except Exception:
                return jsonify(url="")           # خطای شبکه: ذخیره نمی‌کنیم تا بعداً دوباره امتحان شود
        with lock:
            posters[k] = url
            POSTERS.write_text(json.dumps(posters))
    return jsonify(url=posters[k])

DETAILS = BASE / "details.json"
details = json.loads(DETAILS.read_text()) if DETAILS.exists() else {}


@app.route("/api/details/<int:mid>")
@login_required
def api_details(mid):
    k = str(mid)
    if k not in details:
        imdb = rec.imdb.get(mid)
        if not imdb:
            return jsonify({})
        try:
            d = requests.get("http://www.omdbapi.com/", params={"i": imdb, "apikey": OMDB_KEY, "plot": "short"}, timeout=6).json()
        except Exception:
            return jsonify({})
        if d.get("Response") != "True":
            return jsonify({})
        with lock:
            details[k] = {x: d.get(x, "") for x in ["Title", "Year", "Runtime", "Director", "Actors", "Plot", "Poster", "imdbRating"]}
            DETAILS.write_text(json.dumps(details))
    return jsonify(details[k])


@app.route("/api/favorite", methods=["POST"])
@login_required
def api_favorite():
    mid, uid = int(request.get_json()["id"]), session["uid"]
    f = favs_of(uid)
    if mid in rec.by_id and mid not in f:
        f.append(mid)
    df = load_users(); df.loc[df.id == uid, "favorites"] = "|".join(map(str, f))
    df.to_csv(USERS, index=False)
    return jsonify(ok=True, count=len(f))

import extras
extras.register(app, rec, favs_of, load_users, login_required, USERS)

if __name__ == "__main__":
    app.run(debug=True)
