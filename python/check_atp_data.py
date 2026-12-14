import pandas as pd
import mysql.connector
from getpass import getpass
from pathlib import Path

folder = Path(__file__).resolve().parent

df = pd.read_csv(
    folder / "ATP_Main_Tour" / "ATP_Main_Tour_Combined.csv"
)

connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB"
)

cursor = connection.cursor()

# Check existing players
cursor.execute("SELECT PlayerID FROM Player")
existing_players = {row[0] for row in cursor.fetchall()}

atp_players = set(
    pd.concat([df["winner_id"], df["loser_id"]])
    .dropna().astype(int)
)

# Check existing tournaments
cursor.execute("SELECT TournamentID FROM Tournament")
existing_tournaments = {row[0] for row in cursor.fetchall()}

atp_tournaments = set(df["tourney_id"].dropna().astype(str))

print("\n========== PLAYER SUMMARY ==========")
print("Unique ATP players:", len(atp_players))
print("Already in database:", len(atp_players & existing_players))
print("New players:", len(atp_players - existing_players))

print("\n========== TOURNAMENT SUMMARY ==========")
print("Unique ATP tournaments:", len(atp_tournaments))
print("Already in database:",
      len(atp_tournaments & existing_tournaments))
print("New tournaments:",
      len(atp_tournaments - existing_tournaments))

# Check for overlapping matches
cursor.execute("""
    SELECT TournamentID, WinnerID, LoserID, Round
    FROM `Match`
""")

existing_matches = set(cursor.fetchall())

overlap = 0

for _, row in df.iterrows():
    key = (
        str(row["tourney_id"]),
        int(row["winner_id"]),
        int(row["loser_id"]),
        None if pd.isna(row["round"]) else row["round"]
    )

    if key in existing_matches:
        overlap += 1

print("\n========== MATCH SUMMARY ==========")
print("ATP matches:", len(df))
print("Potential overlapping matches:", overlap)

print("\n========== DATA QUALITY ==========")

for column in [
    "tourney_id", "tourney_name", "tourney_date",
    "winner_id", "loser_id",
    "winner_name", "loser_name", "surface"
]:
    print(f"Missing {column}: {df[column].isna().sum()}")

cursor.close()
connection.close()

print("\nData inspection complete!")