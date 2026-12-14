
import pandas as pd
import mysql.connector
from getpass import getpass

# Read match data
matches = pd.read_csv("Match.csv")

# Replace missing values with None for MySQL NULL
matches = matches.astype(object).where(pd.notna(matches), None)

# Connect to MySQL
connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB"
)

cursor = connection.cursor()

sql = """
INSERT INTO `Match`
(MatchID, TournamentID, WinnerID, LoserID,
 TournamentStartDate, Round, Score, BestOf, Minutes)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

try:
    # Import matches in batches
    batch_size = 1000

    for start in range(0, len(matches), batch_size):
        batch = matches.iloc[start:start + batch_size]

        records = [
            (
                int(row["MatchID"]),
                str(row["TournamentID"]),
                int(row["WinnerID"]),
                int(row["LoserID"]),
                str(row["TournamentStartDate"]),
                row["Round"],
                row["Score"],
                int(row["BestOf"]),
                int(row["Minutes"]) if row["Minutes"] is not None else None
            )
            for _, row in batch.iterrows()
        ]

        cursor.executemany(sql, records)
        connection.commit()

        print(f"Imported {min(start + batch_size, len(matches))} matches")

    cursor.execute("SELECT COUNT(*) FROM `Match`")
    print("Total matches in MySQL:", cursor.fetchone()[0])

except mysql.connector.Error as error:
    connection.rollback()
    print("Import error:", error)

finally:
    cursor.close()
    connection.close()
