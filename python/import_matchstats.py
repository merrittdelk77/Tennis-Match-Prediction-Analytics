
import pandas as pd
import mysql.connector
from getpass import getpass

# Read the statistics CSV
stats = pd.read_csv("MatchStats.csv")

# Convert missing values to MySQL NULL
stats = stats.astype(object).where(pd.notna(stats), None)

connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB"
)

cursor = connection.cursor()

columns = [
    "MatchStatsID", "MatchID", "PlayerID", "Aces",
    "DoubleFaults", "ServePoints", "FirstServesIn",
    "FirstServePointsWon", "SecondServePointsWon",
    "BreakPointsSaved", "BreakPointsFaced"
]

sql = """
INSERT INTO MatchStats (
    MatchStatsID, MatchID, PlayerID, Aces,
    DoubleFaults, ServePoints, FirstServesIn,
    FirstServePointsWon, SecondServePointsWon,
    BreakPointsSaved, BreakPointsFaced
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    MatchStatsID = MatchStatsID
"""

try:
    batch_size = 1000

    for start in range(0, len(stats), batch_size):
        batch = stats.iloc[start:start + batch_size]

        records = [
            tuple(
                int(value) if value is not None else None
                for value in row
            )
            for row in batch[columns].itertuples(index=False, name=None)
        ]

        cursor.executemany(sql, records)
        connection.commit()

        print(f"Processed {min(start + batch_size, len(stats))} records")

    cursor.execute("SELECT COUNT(*) FROM MatchStats")
    print("Total statistics records in MySQL:", cursor.fetchone()[0])

except mysql.connector.Error as error:
    connection.rollback()
    print("Import error:", error)

finally:
    cursor.close()
    connection.close()
