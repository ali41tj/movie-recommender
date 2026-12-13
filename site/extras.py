"""مسیرهای اضافه: ردیف‌های Home، لیست من، افزودن/حذف علاقه."""
from flask import jsonify, render_template, request, session


def register(app, rec, favs_of, load_users, login_required, USERS):
    def save(uid, f):
        df = load_users(); df.loc[df.id == uid, "favorites"] = "|".join(map(str, f))
        df.to_csv(USERS, index=False)

    @app.route("/api/rows")
    @login_required
    def api_rows():
        return jsonify(rec.rows(favs_of(session["uid"])))

    @app.route("/api/myfavs")
    @login_required
    def api_myfavs():
        return jsonify(favs_of(session["uid"]))

    @app.route("/api/fav/toggle", methods=["POST"])
    @login_required
    def api_toggle():
        mid, uid = int(request.get_json()["id"]), session["uid"]
        f = favs_of(uid)
        if mid in f: f.remove(mid)
        elif mid in rec.by_id: f.append(mid)
        save(uid, f)
        return jsonify(on=mid in f, count=len(f))

    @app.route("/mylist")
    @login_required
    def mylist():
        items = [rec.card(rec.by_id[i]) for i in favs_of(session["uid"]) if i in rec.by_id]
        return render_template("mylist.html", uid=session["uid"], items=items)
