
import pandas as pd

matches = pd.read_csv("Match.csv")
players = pd.read_csv("Player.csv")
tournaments = pd.read_csv("Tournament.csv")

player_ids = set(players["PlayerID"])
tournament_ids = set(tournaments["TournamentID"].astype(str))

missing_winners = ~matches["WinnerID"].isin(player_ids)
missing_losers = ~matches["LoserID"].isin(player_ids)
missing_tournaments = ~matches["TournamentID"].astype(str).isin(tournament_ids)

print("Total matches:", len(matches))
print("Matches with missing winner references:", missing_winners.sum())
print("Matches with missing loser references:", missing_losers.sum())
print("Matches with missing tournament references:", missing_tournaments.sum())

print("\nMissing values in Match.csv:")
print(matches.isna().sum())
