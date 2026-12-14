
import mysql.connector
import pandas as pd
import joblib

from collections import defaultdict
from getpass import getpass
from pathlib import Path

# ==========================================
# 1. CONNECT TO MYSQL
# ==========================================

print("=" * 50)
print("HISTORICAL TENNIS ELO RATINGS")
print("=" * 50)

connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB"
)

cursor = connection.cursor()

print("\nConnected to MySQL successfully.")

# ==========================================
# 2. RETRIEVE HISTORICAL MATCH DATA
# ==========================================

cursor.execute("""
    SELECT
        m.MatchID,
        m.TournamentStartDate,
        m.WinnerID,
        m.LoserID,
        t.Surface
    FROM `Match` m
    JOIN Tournament t
        ON m.TournamentID = t.TournamentID
    WHERE m.TournamentStartDate IS NOT NULL
        AND t.Surface IN (
            'Hard', 'Clay', 'Grass', 'Carpet'
        )
    ORDER BY m.TournamentStartDate, m.MatchID
""")

matches = pd.DataFrame(
    cursor.fetchall(),
    columns=[
        "MatchID",
        "Date",
        "WinnerID",
        "LoserID",
        "Surface"
    ]
)

cursor.execute("""
    SELECT PlayerID, PlayerName
    FROM Player
""")

players = pd.DataFrame(
    cursor.fetchall(),
    columns=["PlayerID", "PlayerName"]
)

cursor.close()
connection.close()

matches["Date"] = pd.to_datetime(matches["Date"])

print(f"Matches retrieved: {len(matches):,}")

# ==========================================
# 3. INITIALIZE ELO RATINGS
# ==========================================

STARTING_ELO = 1500.0
K_FACTOR = 32

elo = defaultdict(lambda: STARTING_ELO)

history = []
match_counts = defaultdict(int)

# ==========================================
# 4. CALCULATE HISTORICAL ELO RATINGS
# ==========================================

print("\nCalculating historical Elo ratings...")

for date, group in matches.groupby("Date", sort=True):

    elo_changes = defaultdict(float)

    for row in group.itertuples(index=False):

        winner = int(row.WinnerID)
        loser = int(row.LoserID)

        expected = 1 / (
            1 + 10 ** (
                (elo[loser] - elo[winner]) / 400
            )
        )

        change = K_FACTOR * (1 - expected)

        elo_changes[winner] += change
        elo_changes[loser] -= change

        match_counts[winner] += 1
        match_counts[loser] += 1

    # Apply changes after processing the date group

    for player_id, change in elo_changes.items():

        elo[player_id] += change

        history.append({
            "Date": date,
            "PlayerID": player_id,
            "EloRating": elo[player_id],
            "MatchesPlayed": match_counts[player_id]
        })

# ==========================================
# 5. CREATE HISTORICAL ELO DATASET
# ==========================================

elo_history = pd.DataFrame(history)

elo_history = elo_history.merge(
    players,
    on="PlayerID",
    how="left"
)

elo_history = elo_history[
    [
        "Date",
        "PlayerID",
        "PlayerName",
        "EloRating",
        "MatchesPlayed"
    ]
]

elo_history = elo_history.sort_values(
    ["Date", "PlayerID"]
)

# ==========================================
# 6. VERIFY AGAINST EXISTING MODEL
# ==========================================

output_folder = Path(__file__).resolve().parent

model_path = output_folder / "tennis_model.joblib"

if not model_path.exists():
    raise FileNotFoundError(
        "Existing prediction model was not found."
    )

model_data = joblib.load(model_path)

saved_elo = model_data["elo"]

differences = []

for player_id in set(elo) | set(saved_elo):

    calculated = elo.get(player_id, STARTING_ELO)
    original = saved_elo.get(player_id, STARTING_ELO)

    differences.append(abs(calculated - original))

max_difference = max(differences, default=0)

print("\n========== MODEL VERIFICATION ==========")

print(f"Maximum Elo difference: {max_difference:.8f}")

if set(elo) != set(saved_elo) or max_difference >= 0.000001:
    raise ValueError(
        "Elo ratings do not match the existing model."
    )

print("SUCCESS: Elo ratings match the existing model!")

# ==========================================
# 7. DISPLAY TOP 10 PLAYERS BY ELO
# ==========================================

latest_ratings = (
    elo_history
    .groupby("PlayerID")
    .tail(1)
    .sort_values("EloRating", ascending=False)
)

print("\n========== TOP 10 ELO RATINGS ==========")

print(
    latest_ratings[
        ["PlayerName", "EloRating", "MatchesPlayed"]
    ]
    .head(10)
    .round(2)
    .to_string(index=False)
)

# ==========================================
# 8. SAVE HISTORICAL ELO DATA
# ==========================================

output_path = output_folder / "tennis_elo_history.csv"

elo_history.to_csv(
    output_path,
    index=False
)

print("\n========== ELO HISTORY SUMMARY ==========")

print(f"Matches processed: {len(matches):,}")
print(f"Players rated: {len(elo):,}")
print(f"Historical rating records: {len(elo_history):,}")

print(f"First date: {elo_history['Date'].min().date()}")
print(f"Latest date: {elo_history['Date'].max().date()}")

print(f"\nFile saved: {output_path.name}")

print("\nHistorical Elo calculation completed successfully!")
