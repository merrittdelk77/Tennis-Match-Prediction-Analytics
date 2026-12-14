
import pandas as pd

stats = pd.read_csv("MatchStats.csv")

print("Total statistics records:", len(stats))

print("\nColumn names:")
print(stats.columns.tolist())

print("\nMissing values:")
print(stats.isna().sum())

print("\nFirst five records:")
print(stats.head().to_string())
