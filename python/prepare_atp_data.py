import pandas as pd
from pathlib import Path

folder = Path(__file__).resolve().parent / "ATP_Main_Tour"

all_matches = []

for year in range(2020, 2027):
    file = folder / f"atp_matches_{year}.csv"

    df = pd.read_csv(file)
    all_matches.append(df)

    print(f"{year}: {len(df):,} matches")

# Combine all seven datasets
combined = pd.concat(all_matches, ignore_index=True)

print("\n========== DATA SUMMARY ==========")

print(f"Total matches: {len(combined):,}")
print(f"Total columns: {len(combined.columns)}")
print(f"Duplicate rows: {combined.duplicated().sum()}")

print("\nColumn names:")
print(combined.columns.tolist())

print("\nTournament levels:")
print(combined["tourney_level"].value_counts())

print("\nCourt surfaces:")
print(combined["surface"].value_counts())

# Save combined dataset separately
output = folder / "ATP_Main_Tour_Combined.csv"
combined.to_csv(output, index=False)

print("\nCombined CSV saved successfully!")