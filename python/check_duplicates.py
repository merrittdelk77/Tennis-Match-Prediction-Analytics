import pandas as pd
from pathlib import Path

folder = Path(__file__).resolve().parent

df = pd.read_csv(
    folder / "ATP_Main_Tour" / "ATP_Main_Tour_Combined.csv"
)

duplicates = df[df.duplicated(
    subset=["tourney_id", "winner_id", "loser_id", "round"],
    keep=False
)]

columns = [
    "tourney_id",
    "tourney_name",
    "tourney_date",
    "match_num",
    "winner_name",
    "loser_name",
    "round",
    "score",
    "minutes"
]

print("\n========== POTENTIAL DUPLICATES ==========")
print(duplicates[columns].to_string(index=False))