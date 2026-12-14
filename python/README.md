# Tennis Python Application and Data Pipeline

Original CIS 388 project scripts. The final dashboard includes eleven features, including historical Elo and a Monte Carlo tournament simulator. Source code is preserved; duplicate backup versions are omitted.

## Setup

Use Python 3 and MySQL 8 or compatible. From this folder, install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create the TennisDB schema using `../sql/tennis_database_schema.sql`. The original scripts connect to local MySQL at 127.0.0.1:3306 as root and prompt for the password. For local coursework only; use a restricted database account for deployment.

## Data import

Place the original processed Player.csv, Tournament.csv, Match.csv and MatchStats.csv in this folder locally. From this folder, run the following against a fresh empty database, in order:

```bash
python import_players.py
python import_tournaments.py
python import_matches.py
python import_matchstats.py
```

These scripts write to the database. Do not rerun the match import against an already populated database. Some imports commit in batches. The original processed CSVs are not included here pending redistribution review.

The separate main-tour expansion workflow uses `ATP_Main_Tour/atp_matches_2020.csv` through `atp_matches_2026.csv`, `prepare_atp_data.py`, `check_duplicates.py`, `check_atp_data.py` and `import_atp_data.py`. This is an alternative historical workflow for adding main-tour records to the initial dataset, not an additional required step after importing a complete final database. Review the input data and existing records before running it.

## Model and dashboard

After loading the database, run from this folder:

```bash
python tennis_prediction.py
python tennis_elo_history.py
python -m streamlit run tennis_dashboard.py
```

The first script generates tennis_model.joblib and prediction_training_data.csv. The second generates tennis_elo_history.csv and checks its ratings against the model. The dashboard loads these generated artifacts from the same directory. Only load trusted joblib files. The optional command-line interface is `python tennis_app.py`.

## Validation

`check_matches.py` and `check_matchstats.py` inspect local CSVs. All included Python scripts passed syntax compilation; database imports, training and the live dashboard have not been rerun for this packaging step. Exact original dependency versions are unknown. The original statistical methods have not been modified.
