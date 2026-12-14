
import pandas as pd
import mysql.connector
from getpass import getpass
from pathlib import Path

folder = Path(__file__).resolve().parent

df = pd.read_csv(
    folder / "ATP_Main_Tour" / "ATP_Main_Tour_Combined.csv"
)

def clean(value):
    if pd.isna(value):
        return None
    return value

def integer(value):
    if pd.isna(value):
        return None
    return int(value)

def date_value(value):
    return pd.to_datetime(
        str(int(value)), format="%Y%m%d"
    ).date()

connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB",
    autocommit=False
)

cursor = connection.cursor()

try:
    connection.start_transaction()

    # Verify transactional storage engines
    cursor.execute("""
        SELECT TABLE_NAME, ENGINE
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA = 'TennisDB'
        AND TABLE_NAME IN
        ('Player', 'Tournament', 'Match', 'MatchStats')
    """)

    engines = cursor.fetchall()

    if len(engines) != 4 or any(
        engine != "InnoDB" for _, engine in engines
    ):
        raise ValueError("Expected four InnoDB tables.")

    # Get existing players
    cursor.execute("SELECT PlayerID FROM Player")
    existing_players = {row[0] for row in cursor.fetchall()}

    # Get existing tournaments
    cursor.execute("SELECT TournamentID FROM Tournament")
    existing_tournaments = {row[0] for row in cursor.fetchall()}

    # Get existing matches
    cursor.execute("""
        SELECT TournamentID, WinnerID, LoserID, Round
        FROM `Match`
    """)
    existing_matches = set(cursor.fetchall())

    # Get highest IDs
    cursor.execute("SELECT MAX(MatchID) FROM `Match`")
    match_id = cursor.fetchone()[0] or 0

    cursor.execute("SELECT MAX(MatchStatsID) FROM MatchStats")
    stats_id = cursor.fetchone()[0] or 0

    players = []
    tournaments = []
    matches = []
    stats = []

    skipped = 0

    for _, row in df.iterrows():

        tournament_id = str(row["tourney_id"])
        winner_id = int(row["winner_id"])
        loser_id = int(row["loser_id"])

        match_key = (
            tournament_id,
            winner_id,
            loser_id,
            clean(row["round"])
        )

        if match_key in existing_matches:
            skipped += 1
            continue

        # Prepare new players
        for side in ["winner", "loser"]:

            player_id = int(row[f"{side}_id"])

            if player_id not in existing_players:

                players.append((
                    player_id,
                    row[f"{side}_name"],
                    clean(row[f"{side}_hand"]),
                    clean(row[f"{side}_ht"]),
                    clean(row[f"{side}_ioc"])
                ))

                existing_players.add(player_id)

        # Prepare new tournaments
        if tournament_id not in existing_tournaments:

            tournaments.append((
                tournament_id,
                row["tourney_name"],
                clean(row["surface"]),
                clean(row["tourney_level"]),
                date_value(row["tourney_date"])
            ))

            existing_tournaments.add(tournament_id)

        # Prepare new match
        match_id += 1

        matches.append((
            match_id,
            tournament_id,
            winner_id,
            loser_id,
            date_value(row["tourney_date"]),
            clean(row["round"]),
            clean(row["score"]),
            integer(row["best_of"]),
            integer(row["minutes"])
        ))

        existing_matches.add(match_key)

        # Prepare statistics for both players
        for prefix, player_id in [
            ("w", winner_id),
            ("l", loser_id)
        ]:

            stats_id += 1

            stats.append((
                stats_id,
                match_id,
                player_id,
                integer(row[f"{prefix}_ace"]),
                integer(row[f"{prefix}_df"]),
                integer(row[f"{prefix}_svpt"]),
                integer(row[f"{prefix}_1stIn"]),
                integer(row[f"{prefix}_1stWon"]),
                integer(row[f"{prefix}_2ndWon"]),
                integer(row[f"{prefix}_bpSaved"]),
                integer(row[f"{prefix}_bpFaced"])
            ))

    print("\n========== IMPORT PLAN ==========")
    print("New players:", len(players))
    print("New tournaments:", len(tournaments))
    print("New matches:", len(matches))
    print("New statistics:", len(stats))
    print("Potential duplicate matches skipped:", skipped)

    confirmation = input(
        "\nProceed with import? (yes/no): "
    )

    if confirmation.lower().strip() != "yes":
        connection.rollback()
        print("Import cancelled. No changes made.")

    else:

        def insert_batches(query, records):
            for i in range(0, len(records), 1000):
                cursor.executemany(
                    query, records[i:i + 1000]
                )

        # Insert players
        insert_batches("""
            INSERT INTO Player
            (PlayerID, PlayerName, Hand, Height, Nationality)
            VALUES (%s, %s, %s, %s, %s)
        """, players)

        print("Players imported successfully.")

        # Insert tournaments
        insert_batches("""
            INSERT INTO Tournament
            (TournamentID, TournamentName, Surface,
             TournamentLevel, StartDate)
            VALUES (%s, %s, %s, %s, %s)
        """, tournaments)

        print("Tournaments imported successfully.")

        # Insert matches
        insert_batches("""
            INSERT INTO `Match`
            (MatchID, TournamentID, WinnerID, LoserID,
             TournamentStartDate, Round, Score,
             BestOf, Minutes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, matches)

        print("Matches imported successfully.")

        # Insert match statistics
        insert_batches("""
            INSERT INTO MatchStats
            (MatchStatsID, MatchID, PlayerID,
             Aces, DoubleFaults, ServePoints,
             FirstServesIn, FirstServePointsWon,
             SecondServePointsWon, BreakPointsSaved,
             BreakPointsFaced)
            VALUES (%s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s)
        """, stats)

        print("Match statistics imported successfully.")

        connection.commit()

        print("\n========== IMPORT COMPLETE ==========")
        print("All changes saved successfully!")

except Exception as error:
    connection.rollback()
    print("\nIMPORT FAILED:", error)
    print("Transaction rolled back.")

finally:
    cursor.close()
    connection.close()
