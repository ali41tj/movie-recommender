"""منطق پیشنهاد: مدل Random Forest نوت‌بوک + پروفایل کاربر جدید از روی فیلم‌های مورد علاقه."""
from pathlib import Path
import joblib, numpy as np, pandas as pd


class Recommender:
    def __init__(self, model_dir):
        d = Path(model_dir)
        self.pipeline = joblib.load(d / "rf_pipeline.joblib")
        a = joblib.load(d / "artifacts.joblib")
        self.global_mean = a["global_history_mean"]
        self.num, self.gc = a["numeric_features"], a["genre_features"]
        self.movies = a["movie_features"].reset_index(drop=True)
        self.G = self.movies[self.gc].to_numpy(float)          # ماتریس ژانر صفر و یک
        self.gn = self.G.sum(1)
        self.names = sorted(c.replace("genre_", "", 1) for c in self.gc)
        self.pos = list(self.pipeline.classes_).index(1)
        self.by_id = dict(zip(self.movies.movieId.astype(int), range(len(self.movies))))
        self.imdb = {}
        if (d / "links.csv").exists():                           # movieId -> ttXXXXXXX
            l = pd.read_csv(d / "links.csv").dropna(subset=["imdbId"])
            self.imdb = {int(m): f"tt{int(i):07d}" for m, i in zip(l.movieId, l.imdbId)}
        self._cache = {}

    def card(self, r, prob=None):
        m = self.movies.iloc[int(r)]
        return {"id": int(m.movieId), "title": m.title.strip(),
                "genres": m.genres.replace("|", ", ").title(),
                "rating": round(float(m.movie_mean_rating), 1) if m.movie_rating_count > 0 else None,
                "match": None if prob is None else round(float(prob) * 100)}

    def cards(self, df):
        return [self.card(r, p) for r, p in zip(df.row, df.prob)]

    def _score(self, fav):
        rows = [self.by_id[m] for m in fav if m in self.by_id]
        # کاربر جدید: فیلم‌های مورد علاقه = سابقه با نمره ۵؛ ژانر بدون سابقه = میانگین کلی History
        gvec = np.where(self.G[rows].sum(0) > 0, 5.0, self.global_mean)
        aff = np.where(self.gn > 0, (self.G @ gvec) / np.maximum(self.gn, 1), 5.0)
        mask = np.ones(len(self.movies), bool); mask[rows] = False
        idx = np.flatnonzero(mask)
        X = self.movies.iloc[idx][["movie_mean_rating", "movie_rating_count", "release_year"] + self.gc].copy()
        X["user_mean_rating"], X["user_rating_count"], X["user_genre_affinity"] = 5.0, len(rows), aff[idx]
        p = self.pipeline.predict_proba(X[self.num + self.gc])[:, self.pos]
        return pd.DataFrame({"row": idx, "prob": p}).sort_values("prob", ascending=False)

    def recommend(self, fav):
        key = tuple(sorted(fav))
        if key not in self._cache:
            self._cache[key] = self._score(fav)
        return self._cache[key]

    def search(self, q, n=12):
        q = q.strip().lower()
        if not q: return []
        m = self.movies[self.movies.title.str.lower().str.contains(q, regex=False)]
        return [self.card(i) for i in m.sort_values("movie_rating_count", ascending=False).head(n).index]

    def related(self, fav, mid, n=12, min_sim=0.5):
        if mid not in self.by_id: return []
        a = self.G[self.by_id[mid]]
        inter = self.G @ a
        union = self.gn + a.sum() - inter
        sim = np.divide(inter, union, out=np.zeros_like(inter), where=union > 0)   # شباهت Jaccard
        df = self.recommend(fav)
        df = df[(sim[df.row.to_numpy()] >= min_sim) & (self.movies.movieId.to_numpy()[df.row.to_numpy()] != mid)]
        return self.cards(df.head(n))

    def advanced(self, genres, lo, hi, n=24, min_count=5):
        ok = (self.movies.movie_mean_rating >= lo) & (self.movies.movie_mean_rating <= hi) \
             & (self.movies.movie_rating_count >= min_count)
        for g in genres:
            if "genre_" + g in self.gc:
                ok &= self.movies["genre_" + g] == 1
        m = self.movies[ok].sort_values(["movie_mean_rating", "movie_rating_count"], ascending=False)
        return [self.card(i) for i in m.head(n).index]

    def rows(self, fav):
        """ردیف‌های دسته‌بندی‌شده‌ی صفحه‌ی Home."""
        df = self.recommend(fav)
        r = df.row.to_numpy()
        fr = [self.by_id[m] for m in fav if m in self.by_id]
        out = []
        counts = self.G[fr].sum(0) if fr else np.zeros(len(self.gc))
        for gi in np.argsort(-counts)[:2]:                       # دو ژانر محبوب کاربر
            if counts[gi] > 0:
                name = self.gc[gi].replace("genre_", "", 1).title()
                out.append({"title": f"چون {name} دوست داری", "items": self.cards(df[self.G[r, gi] == 1].head(12))})
        m = self.movies
        free = ~m.movieId.isin(fav)
        top = m[free & (m.movie_rating_count >= 20)].sort_values("movie_mean_rating", ascending=False).head(12)
        if len(top): out.append({"title": "پرنمره‌ترین‌ها", "items": [self.card(i) for i in top.index]})
        old = df[m.release_year.to_numpy()[r] < 1990].head(12)
        if len(old): out.append({"title": "کلاسیک‌های ماندگار", "items": self.cards(old)})
        pop = m[free].sort_values("movie_rating_count", ascending=False).head(12)
        out.append({"title": "محبوب‌ترین‌ها", "items": [self.card(i) for i in pop.index]})
        return out
