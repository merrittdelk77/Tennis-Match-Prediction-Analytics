
import pandas as pd
import mysql.connector
from getpass import getpass

# Read tournament data
tournaments = pd.read_csv("Tournament.csv")

# Connect to MySQL
connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB"
)

cursor = connection.cursor()

# Insert tournaments into the existing table
sql = """
INSERT INTO Tournament
(TournamentID, TournamentName, Surface, TournamentLevel, StartDate)
VALUES (%s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
TournamentName = VALUES(TournamentName),
Surface = VALUES(Surface),
TournamentLevel = VALUES(TournamentLevel),
StartDate = VALUES(StartDate)
"""

for _, row in tournaments.iterrows():
    cursor.execute(sql, (
        str(row["TournamentID"]),
        row["TournamentName"],
        row["Surface"],
        row["TournamentLevel"],
        str(row["StartDate"])
    ))

connection.commit()

# Verify imported records
cursor.execute("SELECT COUNT(*) FROM Tournament")
print("Tournaments in MySQL:", cursor.fetchone()[0])

cursor.close()
connection.close()
