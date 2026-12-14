import mysql.connector
from getpass import getpass

# Connect to MySQL
connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB",
    autocommit=True
)

cursor = connection.cursor()


# Helper function to find a player
def get_player():
    name = input("Enter player name: ").strip()

    if not name:
        print("Please enter a player name.")
        return None

    cursor.execute("""
        SELECT PlayerID, PlayerName, Nationality
        FROM Player
        WHERE PlayerName LIKE %s
        ORDER BY PlayerName
        LIMIT 20
    """, ("%" + name + "%",))

    results = cursor.fetchall()

    if not results:
        print("No players found.")
        return None

    if len(results) == 1:
        return results[0]

    print("\nMatching players:")

    for i, player in enumerate(results, start=1):
        print(f"{i}. {player[1]} ({player[2]})")

    selection = input("Select a player number: ")

    if selection.isdigit():
        selection = int(selection)

        if 1 <= selection <= len(results):
            return results[selection - 1]

    print("Invalid selection.")
    return None


print("\nWelcome to Tennis Match Analytics!")
print("ATP Main Tour, Challenger and Qualifying Data")
print("2020-2026")


while True:
    print("\n========== MAIN MENU ==========")
    print("1. Search for a player")
    print("2. View player wins and losses")
    print("3. Top 10 players by wins")
    print("4. Matches by court surface")
    print("5. Head-to-head player comparison")
    print("6. Player win percentage by surface")
    print("7. Player serving statistics")
    print("8. Exit")

    choice = input("\nEnter your choice (1-8): ").strip()

    if choice == "8":
        print("Goodbye!")
        break

    # Reconnect if MySQL disconnected due to inactivity
    connection.ping(reconnect=True, attempts=3, delay=1)

    # OPTION 1: Search for a player
    if choice == "1":

        player = get_player()

        if player:
            print("\nPlayer Information:")
            print("Player ID:", player[0])
            print("Player Name:", player[1])
            print("Nationality:", player[2])

    # OPTION 2: Player wins and losses
    elif choice == "2":

        player = get_player()

        if not player:
            continue

        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM `Match`
                 WHERE WinnerID = %s),
                (SELECT COUNT(*) FROM `Match`
                 WHERE LoserID = %s)
        """, (player[0], player[0]))

        wins, losses = cursor.fetchone()

        total = wins + losses
        win_pct = wins / total * 100 if total else 0

        print("\n========== PLAYER RECORD ==========")
        print("Player:", player[1])
        print("Wins:", wins)
        print("Losses:", losses)
        print("Total Matches:", total)
        print(f"Win Percentage: {win_pct:.2f}%")

    # OPTION 3: Top 10 players by wins
    elif choice == "3":

        cursor.execute("""
            SELECT p.PlayerName, COUNT(*) AS Wins
            FROM `Match` m
            JOIN Player p
                ON m.WinnerID = p.PlayerID
            GROUP BY p.PlayerID, p.PlayerName
            ORDER BY Wins DESC, p.PlayerName
            LIMIT 10
        """)

        print("\n========== TOP 10 PLAYERS ==========")

        for i, (name, wins) in enumerate(
            cursor.fetchall(), start=1
        ):
            print(f"{i}. {name}: {wins} wins")

    # OPTION 4: Matches by court surface
    elif choice == "4":

        cursor.execute("""
            SELECT COALESCE(t.Surface, 'Unknown'),
                   COUNT(*) AS TotalMatches
            FROM `Match` m
            JOIN Tournament t
                ON m.TournamentID = t.TournamentID
            GROUP BY COALESCE(t.Surface, 'Unknown')
            ORDER BY TotalMatches DESC
        """)

        results = cursor.fetchall()
        total_matches = sum(row[1] for row in results)

        print("\n========== COURT SURFACES ==========")

        for surface, total in results:
            percentage = total / total_matches * 100
            print(
                f"{surface}: {total:,} matches "
                f"({percentage:.2f}%)"
            )

        print(f"\nTotal Matches: {total_matches:,}")

    # OPTION 5: Head-to-head comparison
    elif choice == "5":

        print("\nSelect the first player:")
        player1 = get_player()

        if not player1:
            continue

        print("\nSelect the second player:")
        player2 = get_player()

        if not player2:
            continue

        if player1[0] == player2[0]:
            print("Please select two different players.")
            continue

        cursor.execute("""
            SELECT
                COUNT(CASE WHEN WinnerID = %s THEN 1 END),
                COUNT(CASE WHEN WinnerID = %s THEN 1 END)
            FROM `Match`
            WHERE
                (WinnerID = %s AND LoserID = %s)
                OR
                (WinnerID = %s AND LoserID = %s)
        """, (
            player1[0], player2[0],
            player1[0], player2[0],
            player2[0], player1[0]
        ))

        wins1, wins2 = cursor.fetchone()
        total = wins1 + wins2

        print("\n========== HEAD-TO-HEAD ==========")
        print(f"{player1[1]} vs. {player2[1]}")
        print("Total Meetings:", total)
        print(f"{player1[1]}: {wins1} wins")
        print(f"{player2[1]}: {wins2} wins")

        if total == 0:
            print("No head-to-head matches found.")
        elif wins1 > wins2:
            print(f"Series Leader: {player1[1]}")
        elif wins2 > wins1:
            print(f"Series Leader: {player2[1]}")
        else:
            print("Head-to-head series is tied.")

    # OPTION 6: Win percentage by surface
    elif choice == "6":

        player = get_player()

        if not player:
            continue

        cursor.execute("""
            SELECT
                COALESCE(t.Surface, 'Unknown'),
                COUNT(CASE WHEN m.WinnerID = %s THEN 1 END),
                COUNT(CASE WHEN m.LoserID = %s THEN 1 END),
                COUNT(*)
            FROM `Match` m
            JOIN Tournament t
                ON m.TournamentID = t.TournamentID
            WHERE m.WinnerID = %s
                OR m.LoserID = %s
            GROUP BY COALESCE(t.Surface, 'Unknown')
            ORDER BY COUNT(*) DESC
        """, (
            player[0], player[0],
            player[0], player[0]
        ))

        results = cursor.fetchall()

        print("\n========== SURFACE PERFORMANCE ==========")
        print("Player:", player[1])

        if not results:
            print("No matches found.")

        for surface, wins, losses, total in results:

            win_pct = wins / total * 100

            print(f"\nSurface: {surface}")
            print(f"Wins: {wins}")
            print(f"Losses: {losses}")
            print(f"Total Matches: {total}")
            print(f"Win Percentage: {win_pct:.2f}%")

    # OPTION 7: Player serving statistics
    elif choice == "7":

        player = get_player()

        if not player:
            continue

        cursor.execute("""
            SELECT
                COUNT(*),
                COUNT(Aces),
                AVG(Aces),
                AVG(DoubleFaults),

                100.0 *
                SUM(CASE
                    WHEN FirstServesIn IS NOT NULL
                    THEN FirstServesIn
                END)
                / NULLIF(SUM(CASE
                    WHEN FirstServesIn IS NOT NULL
                    THEN ServePoints
                END), 0),

                100.0 *
                SUM(CASE
                    WHEN FirstServePointsWon IS NOT NULL
                    THEN FirstServePointsWon
                END)
                / NULLIF(SUM(CASE
                    WHEN FirstServePointsWon IS NOT NULL
                    THEN FirstServesIn
                END), 0),

                100.0 *
                SUM(CASE
                    WHEN SecondServePointsWon IS NOT NULL
                    THEN SecondServePointsWon
                END)
                / NULLIF(SUM(CASE
                    WHEN SecondServePointsWon IS NOT NULL
                    THEN ServePoints - FirstServesIn
                END), 0),

                100.0 *
                SUM(CASE
                    WHEN BreakPointsSaved IS NOT NULL
                    THEN BreakPointsSaved
                END)
                / NULLIF(SUM(CASE
                    WHEN BreakPointsSaved IS NOT NULL
                    THEN BreakPointsFaced
                END), 0)

            FROM MatchStats
            WHERE PlayerID = %s
        """, (player[0],))

        result = cursor.fetchone()

        print("\n========== SERVING STATISTICS ==========")
        print("Player:", player[1])
        print("Match Records:", result[0])
        print("Matches with Ace Data:", result[1])

        labels = [
            "Average Aces per Match",
            "Average Double Faults per Match",
            "First Serve Percentage",
            "First Serve Points Won",
            "Second Serve Points Won",
            "Break Points Saved"
        ]

        for i, label in enumerate(labels):
            value = result[i + 2]

            if value is None:
                print(f"{label}: Not available")
            elif i < 2:
                print(f"{label}: {value:.2f}")
            else:
                print(f"{label}: {value:.2f}%")

    else:
        print("Invalid choice. Please try again.")


cursor.close()
connection.close()