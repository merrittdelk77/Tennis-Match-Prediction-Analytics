
import pandas as pd
import mysql.connector
from getpass import getpass

# Read CSV
players = pd.read_csv("Player.csv")

# Connect to MySQL
connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB"
)

cursor = connection.cursor()

# Find players already in MySQL
cursor.execute("SELECT PlayerID FROM Player")
existing_ids = {row[0] for row in cursor.fetchall()}

# Only import missing players
missing_players = players[
    ~players["PlayerID"].isin(existing_ids)
]

print("Missing players to import:", len(missing_players))

# Insert missing players
query = """
INSERT INTO Player
(PlayerID, PlayerName, Hand, Height, Nationality)
VALUES (%s, %s, %s, %s, %s)
"""

data = []

for _, row in missing_players.iterrows():
    data.append((
        int(row["PlayerID"]),
        row["PlayerName"],
        row["Hand"],
        None if pd.isna(row["Height"]) else float(row["Height"]),
        None if pd.isna(row["Nationality"]) else row["Nationality"]
    ))

cursor.executemany(query, data)
connection.commit()

# Verify final count
cursor.execute("SELECT COUNT(*) FROM Player")
print("Total players in MySQL:", cursor.fetchone()[0])

cursor.close()
connection.close()
