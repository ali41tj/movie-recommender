# Movie Recommender (MovieLens + Flask)

A movie recommendation system built on the MovieLens dataset, together with a Flask web app that serves the recommendations.

The project has two parts:

1. **Machine learning notebook:** data cleaning, exploratory analysis, feature engineering, a Random Forest model, user clustering (K-Means + PCA) and a movie recommender.
2. **Web app:** a Flask site where users sign up, choose favorite movies, browse recommendations, search movies and keep a personal list.

## Preview

![Home page](docs/home.png)

## How the model works

- The problem is framed as **binary classification**: will a user like a movie or not?
  - Ratings 4 to 5 are labeled *liked*, ratings 0.5 to 2 are *not liked*, and neutral ratings (2.5 to 3.5) are dropped.
- Each user's ratings are split **by time** into a *history* part (older half) and a *future* part (newer half). Features come only from history and labels only from the future, which prevents data leakage.
- Features per (user, movie) pair:
  - user's average rating and number of ratings
  - user's affinity for the movie's genres
  - movie's average rating and popularity
  - release year and one-hot encoded genres
- A scikit-learn **Pipeline** (imputation + Random Forest) is tuned with `GridSearchCV` and evaluated with accuracy, precision, recall, F1, cross-validation and a majority-class baseline.
- Users are also clustered with **K-Means** (K chosen by silhouette score) and visualized with **PCA**.
- Recommendations are the unseen movies with the highest predicted probability of being liked.

## Web app features

- Sign up and log in
- Choose favorite movies
- Home page with a rotating banner and category rows
- Search with live suggestions
- Advanced search by genre and average rating range
- Movie details popup with posters (via the OMDb API)
- Personal "My List" page

## Project structure

```
.
├── Movie_Recommendation_System.ipynb   # main notebook
├── clean.ipynb                         # data cleaning notebook
├── movies_clean.csv, ratings_clean.csv, links.csv, tags.csv
├── web_export/                         # model files exported by the notebook
│   ├── rf_pipeline.joblib
│   └── artifacts.joblib
└── site/                               # Flask web app
    ├── app.py
    ├── recommender.py
    ├── extras.py
    ├── model/
    ├── static/
    ├── templates/
    └── requirements.txt
```

## Getting started

### 1. Install dependencies

```bash
cd site
pip install -r requirements.txt
```

The model files were saved with a specific scikit-learn version. Use the version listed in `requirements.txt`, otherwise loading the model may fail or show warnings.

### 2. Add your OMDb API key

Posters are fetched from [OMDb](https://www.omdbapi.com/). A free key is available on their website.

Create a file named `.env` inside the `site` folder:

```
OMDB_API_KEY=your_key_here
```

You can copy `.env.example` as a starting point. The `.env` file is ignored by Git and must never be committed.

### 3. Run the app

```bash
python app.py
```

Then open the address shown in the terminal (usually `http://127.0.0.1:5000`).

## Notes

- User accounts are stored in a local CSV file that is not part of this repository.
- Dataset: [MovieLens](https://grouplens.org/datasets/movielens/) by GroupLens. Check their terms before redistributing the data.
- To retrain the model, run the notebook from the top. The last cell exports the files used by the web app.

## Tech stack

Python, pandas, NumPy, scikit-learn, Matplotlib, WordCloud, Flask, joblib, HTML/CSS/JavaScript.
