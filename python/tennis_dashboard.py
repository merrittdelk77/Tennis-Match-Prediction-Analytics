
import streamlit as st
import pandas as pd
import mysql.connector
import joblib
import altair as alt
import numpy as np

from pathlib import Path


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Tennis Match Analytics",
    page_icon="🎾",
    layout="wide"
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def run_query(sql, params=()):

    connection = mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password=st.session_state["db_password"],
        database="TennisDB"
    )

    try:

        cursor = connection.cursor()
        cursor.execute(sql, params)

        columns = [
            column[0]
            for column in cursor.description
        ]

        results = cursor.fetchall()

        return pd.DataFrame(
            results,
            columns=columns
        )

    finally:

        connection.close()


# ==========================================
# DASHBOARD TITLE
# ==========================================

st.title("🎾 Tennis Match Analytics")

st.caption(
    "ATP Main Tour, Challenger and Qualifying | 2020–2026"
)


# ==========================================
# DATABASE LOGIN
# ==========================================

if "db_password" not in st.session_state:

    password = st.text_input(
        "Enter your MySQL password",
        type="password"
    )

    if st.button("Connect to Database"):

        try:

            st.session_state["db_password"] = password

            run_query("SELECT 1")

            st.rerun()

        except mysql.connector.Error:

            st.session_state.pop(
                "db_password", None
            )

            st.error(
                "Unable to connect. Check your MySQL password."
            )

    st.stop()


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("🎾 Navigation")

page = st.sidebar.radio(
    "Select a feature",
    [
        "Database Overview",
        "Player Search",
        "Player Performance",
        "Top 10 Players",
        "Court Surface Analysis",
        "Head-to-Head Comparison",
        "Player Surface Performance",
        "Serving Statistics",
        "Match Prediction",
        "Historical Elo Tracker",
        "Tournament Simulator"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "Tennis Match Prediction and Player Performance Analytics"
)

st.sidebar.caption(
    "CIS 388 Database Project"
)

if st.sidebar.button("Disconnect"):

    del st.session_state["db_password"]

    st.rerun()


# ==========================================
# LOAD PLAYER INFORMATION
# ==========================================

players = run_query("""
    SELECT PlayerID, PlayerName, Nationality
    FROM Player
    ORDER BY PlayerName
""")

player_options = {
    f"{row.PlayerName} ({row.PlayerID})": int(row.PlayerID)
    for row in players.itertuples()
}


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def select_player(label, key):

    selected = st.selectbox(
        label,
        list(player_options.keys()),
        index=None,
        placeholder="Search for a player...",
        key=key
    )

    if selected is None:
        return None

    return player_options[selected]


def get_player_name(player_id):

    return players.loc[
        players["PlayerID"] == player_id,
        "PlayerName"
    ].iloc[0]


def format_pct(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:.2f}%"


def format_number(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:.2f}"


def prediction_win_rate(record):

    wins, losses = record

    return (wins + 1) / (wins + losses + 2)


# ==========================================
# PAGE 1: DATABASE OVERVIEW
# ==========================================

if page == "Database Overview":

    st.header("Database Overview")

    counts = run_query("""
        SELECT
            (SELECT COUNT(*) FROM Player) AS Players,
            (SELECT COUNT(*) FROM Tournament) AS Tournaments,
            (SELECT COUNT(*) FROM `Match`) AS Matches,
            (SELECT COUNT(*) FROM MatchStats) AS MatchStats
    """).iloc[0]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Players",
        f"{counts['Players']:,}"
    )

    col2.metric(
        "Tournaments",
        f"{counts['Tournaments']:,}"
    )

    col3.metric(
        "Matches",
        f"{counts['Matches']:,}"
    )

    col4.metric(
        "Match Statistics",
        f"{counts['MatchStats']:,}"
    )

    st.metric(
        "Total Database Records",
        f"{counts.sum():,}"
    )

    st.divider()

    st.subheader("Matches by Year")

    yearly = run_query("""
        SELECT
            YEAR(TournamentStartDate) AS Year,
            COUNT(*) AS Matches
        FROM `Match`
        GROUP BY YEAR(TournamentStartDate)
        ORDER BY Year
    """)

    yearly["Year"] = yearly["Year"].astype(str)

    chart = alt.Chart(yearly).mark_bar(
        color="#2474B5"
    ).encode(
        x=alt.X(
            "Year:N",
            sort="ascending",
            axis=alt.Axis(labelAngle=0)
        ),
        y=alt.Y("Matches:Q"),
        tooltip=["Year", "Matches"]
    ).properties(
        height=350
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )

    st.subheader("About This Application")

    st.write("""
        This application analyzes professional ATP tennis
        matches using a relational MySQL database.

        Users can explore player records, head-to-head
        results, court surface performance, individual
        serving statistics, and machine learning predictions.

        The application combines database management,
        statistical analysis, interactive visualization,
        and predictive analytics.
    """)


# ==========================================
# PAGE 2: PLAYER SEARCH
# ==========================================

elif page == "Player Search":

    st.header("Player Search")

    name = st.text_input(
        "Enter a player name"
    )

    if name.strip():

        results = run_query("""
            SELECT
                PlayerID,
                PlayerName,
                Nationality,
                Hand,
                Height
            FROM Player
            WHERE PlayerName LIKE %s
            ORDER BY PlayerName
        """, ("%" + name.strip() + "%",))

        st.write(
            f"Matching players: {len(results)}"
        )

        if results.empty:

            st.info("No players found.")

        else:

            st.dataframe(
                results,
                width="stretch",
                hide_index=True,
                column_config={
                    "PlayerID": "Player ID",
                    "PlayerName": "Player Name",
                    "Hand": "Playing Hand",
                    "Height": "Height (cm)"
                }
            )

            st.caption(
                "R = Right-handed | L = Left-handed"
            )


# ==========================================
# PAGE 3: PLAYER PERFORMANCE
# ==========================================

elif page == "Player Performance":

    st.header("Player Performance")

    player_id = select_player(
        "Select a player",
        "performance"
    )

    if player_id is not None:

        result = run_query("""
            SELECT
                PlayerName,
                (SELECT COUNT(*) FROM `Match`
                 WHERE WinnerID = Player.PlayerID) AS Wins,
                (SELECT COUNT(*) FROM `Match`
                 WHERE LoserID = Player.PlayerID) AS Losses
            FROM Player
            WHERE PlayerID = %s
        """, (player_id,)).iloc[0]

        wins = int(result["Wins"])
        losses = int(result["Losses"])

        total = wins + losses

        percentage = (
            wins / total * 100
            if total else 0
        )

        st.subheader(result["PlayerName"])

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Wins", wins)

        col2.metric("Losses", losses)

        col3.metric("Total Matches", total)

        col4.metric(
            "Win Percentage",
            f"{percentage:.2f}%"
        )

        chart_data = pd.DataFrame({
            "Result": ["Wins", "Losses"],
            "Matches": [wins, losses]
        })

        chart = alt.Chart(chart_data).mark_bar().encode(
            x=alt.X(
                "Result:N",
                sort=["Wins", "Losses"],
                axis=alt.Axis(labelAngle=0)
            ),
            y=alt.Y("Matches:Q"),
            color=alt.Color(
                "Result:N",
                scale=alt.Scale(
                    domain=["Wins", "Losses"],
                    range=["#2E8B57", "#D9534F"]
                ),
                legend=None
            ),
            tooltip=["Result", "Matches"]
        ).properties(
            height=350
        )

        st.altair_chart(
            chart,
            use_container_width=True
        )


# ==========================================
# PAGE 4: TOP 10 PLAYERS
# ==========================================

elif page == "Top 10 Players":

    st.header("Top 10 Players by Wins")

    results = run_query("""
        SELECT
            p.PlayerName AS Player,
            COUNT(*) AS Wins
        FROM `Match` m
        JOIN Player p
            ON m.WinnerID = p.PlayerID
        GROUP BY p.PlayerID, p.PlayerName
        ORDER BY Wins DESC, p.PlayerName
        LIMIT 10
    """)

    chart = alt.Chart(results).mark_bar(
        color="#2474B5"
    ).encode(
        x=alt.X("Wins:Q"),
        y=alt.Y(
            "Player:N",
            sort="-x",
            title="Player"
        ),
        tooltip=["Player", "Wins"]
    ).properties(
        height=400
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )

    results.insert(
        0,
        "Rank",
        range(1, len(results) + 1)
    )

    st.dataframe(
        results,
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Rankings are based on recorded wins in this database, "
        "not official ATP rankings."
    )


# ==========================================
# PAGE 5: COURT SURFACE ANALYSIS
# ==========================================

elif page == "Court Surface Analysis":

    st.header("Court Surface Analysis")

    results = run_query("""
        SELECT
            COALESCE(t.Surface, 'Unknown') AS Surface,
            COUNT(*) AS Matches
        FROM `Match` m
        JOIN Tournament t
            ON m.TournamentID = t.TournamentID
        GROUP BY COALESCE(t.Surface, 'Unknown')
        ORDER BY Matches DESC
    """)

    total = results["Matches"].sum()

    results["Percentage"] = (
        results["Matches"] / total * 100
    ).round(2)

    st.metric(
        "Total Matches",
        f"{total:,}"
    )

    chart = alt.Chart(results).mark_bar().encode(
        x=alt.X(
            "Surface:N",
            sort="-y",
            axis=alt.Axis(labelAngle=0)
        ),
        y=alt.Y("Matches:Q"),
        color=alt.Color(
            "Surface:N",
            scale=alt.Scale(
                domain=[
                    "Hard",
                    "Clay",
                    "Grass",
                    "Carpet",
                    "Unknown"
                ],
                range=[
                    "#2474B5",
                    "#C87533",
                    "#2E8B57",
                    "#8055A5",
                    "#999999"
                ]
            ),
            legend=None
        ),
        tooltip=[
            "Surface",
            "Matches",
            "Percentage"
        ]
    ).properties(
        height=350
    )

    st.altair_chart(
        chart,
        use_container_width=True
    )

    st.dataframe(
        results,
        width="stretch",
        hide_index=True,
        column_config={
            "Percentage": st.column_config.NumberColumn(
                "Percentage",
                format="%.2f%%"
            )
        }
    )


# ==========================================
# PAGE 6: HEAD-TO-HEAD COMPARISON
# ==========================================

elif page == "Head-to-Head Comparison":

    st.header("Head-to-Head Comparison")

    col1, col2 = st.columns(2)

    with col1:

        player1 = select_player(
            "First player",
            "h2h1"
        )

    with col2:

        player2 = select_player(
            "Second player",
            "h2h2"
        )

    if player1 is not None and player2 is not None:

        if player1 == player2:

            st.warning(
                "Please select two different players."
            )

        else:

            name1 = get_player_name(player1)
            name2 = get_player_name(player2)

            result = run_query("""
                SELECT
                    COUNT(CASE WHEN WinnerID = %s
                          THEN 1 END) AS Wins1,
                    COUNT(CASE WHEN WinnerID = %s
                          THEN 1 END) AS Wins2
                FROM `Match`
                WHERE
                    (WinnerID = %s AND LoserID = %s)
                    OR
                    (WinnerID = %s AND LoserID = %s)
            """, (
                player1, player2,
                player1, player2,
                player2, player1
            )).iloc[0]

            wins1 = int(result["Wins1"])
            wins2 = int(result["Wins2"])

            total = wins1 + wins2

            st.subheader(
                f"{name1} vs. {name2}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                name1,
                f"{wins1} wins"
            )

            col2.metric(
                "Total Meetings",
                total
            )

            col3.metric(
                name2,
                f"{wins2} wins"
            )

            if total == 0:

                st.info(
                    "No head-to-head matches found."
                )

            elif wins1 > wins2:

                st.success(
                    f"Series Leader: {name1}"
                )

            elif wins2 > wins1:

                st.success(
                    f"Series Leader: {name2}"
                )

            else:

                st.info(
                    "The series is tied."
                )

            chart_data = pd.DataFrame({
                "Player": [name1, name2],
                "Wins": [wins1, wins2]
            })

            chart = alt.Chart(chart_data).mark_bar().encode(
                x=alt.X(
                    "Player:N",
                    sort=None,
                    axis=alt.Axis(labelAngle=0)
                ),
                y=alt.Y("Wins:Q"),
                color=alt.Color(
                    "Player:N",
                    scale=alt.Scale(
                        domain=[name1, name2],
                        range=["#2474B5", "#E39C35"]
                    ),
                    legend=None
                ),
                tooltip=["Player", "Wins"]
            ).properties(
                height=300
            )

            st.altair_chart(
                chart,
                use_container_width=True
            )

            st.subheader("Previous Meetings")

            meetings = run_query("""
                SELECT
                    m.TournamentStartDate AS TournamentDate,
                    t.TournamentName AS Tournament,
                    t.Surface,
                    p.PlayerName AS Winner,
                    m.Score
                FROM `Match` m
                JOIN Tournament t
                    ON m.TournamentID = t.TournamentID
                JOIN Player p
                    ON m.WinnerID = p.PlayerID
                WHERE
                    (m.WinnerID = %s AND m.LoserID = %s)
                    OR
                    (m.WinnerID = %s AND m.LoserID = %s)
                ORDER BY m.TournamentStartDate DESC
            """, (
                player1, player2,
                player2, player1
            ))

            st.dataframe(
                meetings,
                width="stretch",
                hide_index=True,
                column_config={
                    "TournamentDate": "Tournament Start Date"
                }
            )


# ==========================================
# PAGE 7: PLAYER SURFACE PERFORMANCE
# ==========================================

elif page == "Player Surface Performance":

    st.header("Player Performance by Surface")

    player_id = select_player(
        "Select a player",
        "surface"
    )

    if player_id is not None:

        results = run_query("""
            SELECT
                COALESCE(t.Surface, 'Unknown') AS Surface,
                COUNT(CASE WHEN m.WinnerID = %s
                      THEN 1 END) AS Wins,
                COUNT(CASE WHEN m.LoserID = %s
                      THEN 1 END) AS Losses,
                COUNT(*) AS Matches
            FROM `Match` m
            JOIN Tournament t
                ON m.TournamentID = t.TournamentID
            WHERE m.WinnerID = %s
                OR m.LoserID = %s
            GROUP BY COALESCE(t.Surface, 'Unknown')
            ORDER BY Matches DESC
        """, (
            player_id, player_id,
            player_id, player_id
        ))

        if results.empty:

            st.info("No matches found.")

        else:

            results["Win Percentage"] = (
                results["Wins"]
                / results["Matches"] * 100
            ).round(2)

            st.subheader(
                get_player_name(player_id)
            )

            st.subheader(
                "Win Percentage by Surface"
            )

            chart = alt.Chart(results).mark_bar().encode(
                x=alt.X(
                    "Surface:N",
                    axis=alt.Axis(labelAngle=0)
                ),
                y=alt.Y(
                    "Win Percentage:Q",
                    scale=alt.Scale(domain=[0, 100]),
                    title="Win Percentage (%)"
                ),
                color=alt.Color(
                    "Surface:N",
                    scale=alt.Scale(
                        domain=[
                            "Hard",
                            "Clay",
                            "Grass",
                            "Carpet",
                            "Unknown"
                        ],
                        range=[
                            "#2474B5",
                            "#C87533",
                            "#2E8B57",
                            "#8055A5",
                            "#999999"
                        ]
                    ),
                    legend=None
                ),
                tooltip=[
                    "Surface",
                    "Wins",
                    "Losses",
                    "Matches",
                    "Win Percentage"
                ]
            ).properties(
                height=350
            )

            st.altair_chart(
                chart,
                use_container_width=True
            )

            st.subheader("Wins and Losses")

            record_data = results.melt(
                id_vars=["Surface"],
                value_vars=["Wins", "Losses"],
                var_name="Result",
                value_name="Count"
            )

            record_chart = alt.Chart(
                record_data
            ).mark_bar().encode(
                x=alt.X(
                    "Surface:N",
                    axis=alt.Axis(labelAngle=0)
                ),
                xOffset="Result:N",
                y=alt.Y("Count:Q"),
                color=alt.Color(
                    "Result:N",
                    scale=alt.Scale(
                        domain=["Wins", "Losses"],
                        range=["#2E8B57", "#D9534F"]
                    )
                ),
                tooltip=[
                    "Surface",
                    "Result",
                    "Count"
                ]
            ).properties(
                height=350
            )

            st.altair_chart(
                record_chart,
                use_container_width=True
            )

            st.dataframe(
                results,
                width="stretch",
                hide_index=True,
                column_config={
                    "Win Percentage":
                        st.column_config.NumberColumn(
                            "Win Percentage",
                            format="%.2f%%"
                        )
                }
            )


# ==========================================
# PAGE 8: SERVING STATISTICS
# ==========================================

elif page == "Serving Statistics":

    st.header("Player Serving Statistics")

    player_id = select_player(
        "Select a player",
        "serving"
    )

    if player_id is not None:

        result = run_query("""
            SELECT
                COUNT(*) AS MatchRecords,
                COUNT(Aces) AS MatchesWithAceData,
                AVG(Aces) AS AverageAces,
                AVG(DoubleFaults) AS AverageDoubleFaults,

                100.0 *
                SUM(CASE
                    WHEN FirstServesIn IS NOT NULL
                    AND ServePoints IS NOT NULL
                    THEN FirstServesIn
                END)
                / NULLIF(SUM(CASE
                    WHEN FirstServesIn IS NOT NULL
                    AND ServePoints IS NOT NULL
                    THEN ServePoints
                END), 0) AS FirstServePercentage,

                100.0 *
                SUM(CASE
                    WHEN FirstServePointsWon IS NOT NULL
                    AND FirstServesIn IS NOT NULL
                    THEN FirstServePointsWon
                END)
                / NULLIF(SUM(CASE
                    WHEN FirstServePointsWon IS NOT NULL
                    AND FirstServesIn IS NOT NULL
                    THEN FirstServesIn
                END), 0) AS FirstServeWon,

                100.0 *
                SUM(CASE
                    WHEN SecondServePointsWon IS NOT NULL
                    AND ServePoints IS NOT NULL
                    AND FirstServesIn IS NOT NULL
                    THEN SecondServePointsWon
                END)
                / NULLIF(SUM(CASE
                    WHEN SecondServePointsWon IS NOT NULL
                    AND ServePoints IS NOT NULL
                    AND FirstServesIn IS NOT NULL
                    THEN ServePoints - FirstServesIn
                END), 0) AS SecondServeWon,

                100.0 *
                SUM(CASE
                    WHEN BreakPointsSaved IS NOT NULL
                    AND BreakPointsFaced IS NOT NULL
                    THEN BreakPointsSaved
                END)
                / NULLIF(SUM(CASE
                    WHEN BreakPointsSaved IS NOT NULL
                    AND BreakPointsFaced IS NOT NULL
                    THEN BreakPointsFaced
                END), 0) AS BreakPointsSaved

            FROM MatchStats
            WHERE PlayerID = %s
        """, (player_id,)).iloc[0]

        st.subheader(
            get_player_name(player_id)
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Match Records",
            int(result["MatchRecords"])
        )

        col2.metric(
            "Matches with Ace Data",
            int(result["MatchesWithAceData"])
        )

        col3.metric(
            "Average Aces",
            format_number(result["AverageAces"])
        )

        col4.metric(
            "Average Double Faults",
            format_number(result["AverageDoubleFaults"])
        )

        st.divider()

        col1, col2 = st.columns(2)

        col1.metric(
            "First Serve Percentage",
            format_pct(result["FirstServePercentage"])
        )

        col2.metric(
            "First Serve Points Won",
            format_pct(result["FirstServeWon"])
        )

        col1.metric(
            "Second Serve Points Won",
            format_pct(result["SecondServeWon"])
        )

        col2.metric(
            "Break Points Saved",
            format_pct(result["BreakPointsSaved"])
        )

        chart_data = pd.DataFrame({
            "Statistic": [
                "First Serve In",
                "First Serve Points Won",
                "Second Serve Points Won",
                "Break Points Saved"
            ],
            "Percentage": [
                result["FirstServePercentage"],
                result["FirstServeWon"],
                result["SecondServeWon"],
                result["BreakPointsSaved"]
            ]
        })

        chart_data["Percentage"] = pd.to_numeric(
            chart_data["Percentage"],
            errors="coerce"
        )

        chart = alt.Chart(
            chart_data
        ).mark_bar(
            color="#2474B5"
        ).encode(
            x=alt.X(
                "Percentage:Q",
                scale=alt.Scale(domain=[0, 100]),
                title="Percentage (%)"
            ),
            y=alt.Y(
                "Statistic:N",
                sort=None,
                title=None
            ),
            tooltip=[
                "Statistic",
                alt.Tooltip(
                    "Percentage:Q",
                    format=".2f"
                )
            ]
        ).properties(
            height=300
        )

        st.altair_chart(
            chart,
            use_container_width=True
        )

        st.caption(
            "Missing statistics are excluded from calculations."
        )


# ==========================================
# PAGE 9: MATCH PREDICTION
# ==========================================

elif page == "Match Prediction":

    st.header("Match Prediction")

    st.write(
        "Select two players and a court surface to "
        "estimate their probabilities of winning."
    )

    model_path = (
        Path(__file__).resolve().parent
        / "tennis_model.joblib"
    )

    if not model_path.exists():

        st.error(
            "Prediction model file not found. "
            "Run tennis_prediction.py first."
        )

        st.stop()

    try:

        model_data = joblib.load(model_path)

    except Exception as error:

        st.error(
            f"Unable to load prediction model: {error}"
        )

        st.stop()

    model = model_data["model"]

    overall = model_data["overall"]

    surface_records = model_data["surface_records"]

    recent_form = model_data["recent_form"]

    head_to_head = model_data["head_to_head"]

    elo = model_data["elo"]


    # --------------------------------------
    # MODEL PERFORMANCE
    # --------------------------------------

    st.subheader("Model Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Historical Test Accuracy",
        f"{model_data['accuracy']:.2%}"
    )

    col2.metric(
        "Baseline Accuracy",
        f"{model_data['baseline']:.2%}"
    )

    col3.metric(
        "ROC AUC",
        f"{model_data['roc_auc']:.4f}"
    )

    col4.metric(
        "Matches Used",
        f"{model_data['total_matches']:,}"
    )

    improvement = (
        model_data["accuracy"]
        - model_data["baseline"]
    ) * 100

    st.caption(
        f"Accuracy improvement over baseline: "
        f"{improvement:.2f} percentage points."
    )

    st.caption(
        "Evaluated on 2025–2026 matches before "
        "refitting on all available data."
    )

    st.divider()


    # --------------------------------------
    # PLAYER AND SURFACE SELECTION
    # --------------------------------------

    st.subheader("Create a Matchup")

    col1, col2 = st.columns(2)

    with col1:

        player1 = select_player(
            "First player",
            "prediction1"
        )

    with col2:

        player2 = select_player(
            "Second player",
            "prediction2"
        )

    surface = st.selectbox(
        "Court surface",
        [
            "Hard",
            "Clay",
            "Grass",
            "Carpet"
        ]
    )


    # Recent form calculation
    def prediction_form(player):

        results = recent_form.get(
            player, []
        )

        return (
            (sum(results) + 1)
            / (len(results) + 2)
        )


    # --------------------------------------
    # GENERATE PREDICTION
    # --------------------------------------

    if st.button(
        "Predict Match",
        type="primary"
    ):

        if player1 is None or player2 is None:

            st.warning(
                "Please select both players."
            )

        elif player1 == player2:

            st.warning(
                "Please select two different players."
            )

        elif (
            player1 not in overall
            or player2 not in overall
        ):

            st.warning(
                "Insufficient historical data for prediction."
            )

        else:

            name1 = get_player_name(player1)
            name2 = get_player_name(player2)

            overall1 = prediction_win_rate(
                overall.get(player1, [0, 0])
            )

            overall2 = prediction_win_rate(
                overall.get(player2, [0, 0])
            )

            surface1 = prediction_win_rate(
                surface_records.get(
                    (player1, surface),
                    [0, 0]
                )
            )

            surface2 = prediction_win_rate(
                surface_records.get(
                    (player2, surface),
                    [0, 0]
                )
            )

            form1 = prediction_form(player1)
            form2 = prediction_form(player2)

            key = tuple(
                sorted([player1, player2])
            )

            h2h_record = head_to_head.get(
                key, [0, 0]
            )

            h2h = prediction_win_rate(
                h2h_record
            )

            if player1 != key[0]:

                h2h = 1 - h2h

            elo1 = elo.get(
                player1, 1500.0
            )

            elo2 = elo.get(
                player2, 1500.0
            )


            # Create the same five features
            # used during model training

            features = pd.DataFrame(
                [[
                    overall1 - overall2,
                    surface1 - surface2,
                    form1 - form2,
                    2 * h2h - 1,
                    elo1 - elo2
                ]],
                columns=model_data["feature_names"]
            )


            # Average both player orderings
            # for consistent predictions

            probability1 = (
                model.predict_proba(features)[0][1]
                + model.predict_proba(-features)[0][0]
            ) / 2

            probability2 = 1 - probability1


            # --------------------------------------
            # DISPLAY PREDICTION RESULTS
            # --------------------------------------

            st.divider()

            st.subheader(
                f"{name1} vs. {name2}"
            )

            st.caption(
                f"Court Surface: {surface}"
            )

            col1, col2 = st.columns(2)

            col1.metric(
                name1,
                f"{probability1:.2%}"
            )

            col2.metric(
                name2,
                f"{probability2:.2%}"
            )

            if abs(
                probability1 - probability2
            ) < 0.0001:

                st.info(
                    "The model predicts an even matchup."
                )

            else:

                predicted_winner = (
                    name1
                    if probability1 > probability2
                    else name2
                )

                st.success(
                    f"Predicted Winner: {predicted_winner}"
                )


            # Prediction probability chart

            chart_data = pd.DataFrame({
                "Player": [
                    name1,
                    name2
                ],
                "Win Probability": [
                    probability1 * 100,
                    probability2 * 100
                ]
            })

            chart = alt.Chart(
                chart_data
            ).mark_bar().encode(
                x=alt.X(
                    "Win Probability:Q",
                    scale=alt.Scale(domain=[0, 100]),
                    title="Estimated Win Probability (%)"
                ),
                y=alt.Y(
                    "Player:N",
                    sort=None,
                    title=None
                ),
                color=alt.Color(
                    "Player:N",
                    scale=alt.Scale(
                        domain=[name1, name2],
                        range=["#2474B5", "#E39C35"]
                    ),
                    legend=None
                ),
                tooltip=[
                    "Player",
                    alt.Tooltip(
                        "Win Probability:Q",
                        format=".2f"
                    )
                ]
            ).properties(
                height=200
            )

            st.altair_chart(
                chart,
                use_container_width=True
            )


            # --------------------------------------
            # PLAYER COMPARISON TABLE
            # --------------------------------------

            st.subheader(
                "Player Comparison"
            )

            comparison = pd.DataFrame({
                "Statistic": [
                    "Historical Win Rate",
                    "Surface Win Rate",
                    "Recent Form",
                    "Head-to-Head Win Rate",
                    "Elo Rating"
                ],
                f"{name1} ({player1})": [
                    f"{overall1:.2%}",
                    f"{surface1:.2%}",
                    f"{form1:.2%}",
                    f"{h2h:.2%}",
                    f"{elo1:.0f}"
                ],
                f"{name2} ({player2})": [
                    f"{overall2:.2%}",
                    f"{surface2:.2%}",
                    f"{form2:.2%}",
                    f"{1 - h2h:.2%}",
                    f"{elo2:.0f}"
                ]
            })

            st.dataframe(
                comparison,
                width="stretch",
                hide_index=True
            )

            st.caption(
                "Win rates use smoothing to account "
                "for limited historical observations."
            )

            if sum(h2h_record) == 0:

                st.caption(
                    "No previous head-to-head meetings. "
                    "A neutral 50% head-to-head rate is used."
                )


            # --------------------------------------
            # HISTORICAL SAMPLE SIZES
            # --------------------------------------

            st.subheader(
                "Historical Data Availability"
            )

            availability = pd.DataFrame({
                "Player": [
                    name1,
                    name2
                ],
                "Historical Matches": [
                    sum(overall[player1]),
                    sum(overall[player2])
                ],
                "Matches on Selected Surface": [
                    sum(surface_records.get(
                        (player1, surface), [0, 0]
                    )),
                    sum(surface_records.get(
                        (player2, surface), [0, 0]
                    ))
                ]
            })

            st.dataframe(
                availability,
                width="stretch",
                hide_index=True
            )

            if (
                sum(overall[player1]) < 10
                or sum(overall[player2]) < 10
                or sum(surface_records.get(
                    (player1, surface), [0, 0]
                )) < 5
                or sum(surface_records.get(
                    (player2, surface), [0, 0]
                )) < 5
            ):

                st.warning(
                    "Limited historical data may make "
                    "this prediction less reliable."
                )


    # --------------------------------------
    # ABOUT THE MODEL
    # --------------------------------------

    st.divider()

    st.subheader(
        "About the Prediction Model"
    )

    st.write("""
        This model uses logistic regression to estimate
        tennis match outcomes based on five historical
        performance indicators:

        - Overall win percentage
        - Surface-specific win percentage
        - Recent player form
        - Head-to-head performance
        - Elo player strength ratings

        Predictions are statistical estimates and do not
        guarantee actual match outcomes.
    """)

    with st.expander(
        "View Model Training and Evaluation Details"
    ):

        col1, col2 = st.columns(2)

        col1.metric(
            "Training Matches",
            f"{model_data['training_matches']:,}"
        )

        col2.metric(
            "Testing Matches",
            f"{model_data['testing_matches']:,}"
        )

        col1.metric(
            "Log Loss",
            f"{model_data['log_loss']:.4f}"
        )

        col2.metric(
            "ROC AUC",
            f"{model_data['roc_auc']:.4f}"
        )

        st.write("""
            **Training period:** 2020–2024

            **Testing period:** 2025–2026

            **Algorithm:** Logistic Regression

            **Feature preprocessing:** StandardScaler

            **Initial Elo rating:** 1500

            **Recent form window:** 10 matches

            After historical evaluation, the model was
            retrained using all available observations
            for future matchup predictions.
        """)

    st.caption(
        "Historical data through tournament start date: "
        + model_data["latest_date"]
    )

    st.caption(
        "Tournament start dates approximate match dates. "
        "Overlapping tournaments may introduce timing-related "
        "data leakage. Injuries, current rankings and other "
        "external factors are not included."
    )


# ==========================================
# PAGE 10: HISTORICAL ELO TRACKER
# ==========================================

elif page == "Historical Elo Tracker":

    st.header("Historical Elo Rating Tracker")
    st.write("Explore how player strength has evolved throughout the historical dataset.")
    elo_path = Path(__file__).resolve().parent / "tennis_elo_history.csv"

    if not elo_path.exists():
        st.error("Historical Elo data was not found. Run tennis_elo_history.py first.")
    else:
        history = pd.read_csv(elo_path, parse_dates=["Date"]).sort_values("Date")
        history["Player"] = history["PlayerName"].astype(str) + " (" + history["PlayerID"].astype(str) + ")"
        latest = history.groupby("PlayerID").tail(1).sort_values("EloRating", ascending=False)
        c1, c2, c3 = st.columns(3)
        c1.metric("Players Rated", f"{history['PlayerID'].nunique():,}")
        c2.metric("Historical Rating Records", f"{len(history):,}")
        c3.metric("Highest Latest Elo", f"{latest['EloRating'].max():,.2f}")
        st.caption(f"Historical data through {history['Date'].max().date()}. Model-generated ratings, not official ATP rankings.")
        st.divider()
        st.subheader("Compare Player Elo Histories")
        options = sorted(history["Player"].unique().tolist())
        defaults = [p for p in options if p.rsplit(" (", 1)[0] in ["Carlos Alcaraz", "Jannik Sinner", "Novak Djokovic", "Rafael Nadal"]][:8]
        selected = st.multiselect("Select players to compare", options, default=defaults, max_selections=8)
        start = history["Date"].min().date()
        end = history["Date"].max().date()
        dates = st.slider("Select date range", min_value=start, max_value=end, value=(start, end), format="MMM YYYY")
        filtered = history.loc[history["Player"].isin(selected) & history["Date"].between(pd.Timestamp(dates[0]), pd.Timestamp(dates[1]))].copy()
        if not selected:
            st.info("Select at least one player.")
        elif filtered.empty:
            st.warning("No rating records in the selected date range.")
        else:
            chart = alt.Chart(filtered).mark_line(strokeWidth=2.5, point=True).encode(
                x=alt.X("Date:T", title="Tournament Start Date"),
                y=alt.Y("EloRating:Q", title="Elo Rating", scale=alt.Scale(zero=False)),
                color=alt.Color("Player:N", title="Player"),
                tooltip=["Player:N", alt.Tooltip("Date:T", format="%b %d, %Y"), alt.Tooltip("EloRating:Q", format=".2f"), "MatchesPlayed:Q"]
            ).properties(height=450).interactive()
            st.altair_chart(chart, use_container_width=True)
            st.subheader("Selected Player Rating Summary")
            summary = filtered.groupby("Player").agg(
                FirstElo=("EloRating", "first"), LatestElo=("EloRating", "last"),
                PeakElo=("EloRating", "max"), LowestElo=("EloRating", "min"),
                MatchesPlayed=("MatchesPlayed", "last"), LastRecordedDate=("Date", "max")
            ).reset_index()
            summary["Rating Change"] = summary["LatestElo"] - summary["FirstElo"]
            summary["LastRecordedDate"] = summary["LastRecordedDate"].dt.strftime("%Y-%m-%d")
            summary = summary.drop(columns="FirstElo").rename(columns={"LatestElo":"Latest Elo", "PeakElo":"Peak Elo", "LowestElo":"Lowest Elo", "MatchesPlayed":"Cumulative Matches", "LastRecordedDate":"Last Recorded Date"})
            st.dataframe(summary.round(2), width="stretch", hide_index=True)
            st.caption("Rating change is measured between the first and last recorded ratings within the selected range. Match counts are cumulative eligible matches. Lines end at each player's last recorded date.")
        st.divider()
        st.subheader("Historical Elo Leaderboard")
        st.write("Ranked by latest available rating across the full dataset, including inactive players.")
        minimum = st.slider("Minimum matches played", 0, 300, 50, step=10)
        board = latest.loc[latest["MatchesPlayed"] >= minimum, ["Player", "EloRating", "MatchesPlayed", "Date"]].head(20).copy()
        board.insert(0, "Rank", range(1, len(board)+1))
        board["Date"] = board["Date"].dt.strftime("%Y-%m-%d")
        board = board.rename(columns={"EloRating":"Elo Rating", "MatchesPlayed":"Matches Played", "Date":"Last Recorded Date"})
        st.dataframe(board.round(2), width="stretch", hide_index=True)
        if not board.empty:
            st.altair_chart(alt.Chart(board).mark_bar(color="#2474B5", cornerRadiusEnd=4).encode(
                x=alt.X("Elo Rating:Q"), y=alt.Y("Player:N", sort="-x"),
                tooltip=["Rank:Q", "Player:N", alt.Tooltip("Elo Rating:Q", format=".2f"), "Matches Played:Q", "Last Recorded Date:N"]
            ).properties(height=550), use_container_width=True)
        with st.expander("How are Elo ratings calculated?"):
            st.write("Every player starts at 1,500. The K-factor is 32. Beating stronger opponents earns more rating points. Changes are accumulated and applied by tournament start date, matching the prediction model. Only matches with known eligible surfaces are included. Ratings do not explicitly account for injuries, inactivity or retirement.")
            st.latex(r"E_A = \frac{1}{1+10^{(R_B-R_A)/400}}")
            st.latex(r"R'_A = R_A + 32(S_A-E_A)")
            st.caption("S is the observed outcome (1 for a win, 0 for a loss). The update formula is applied as accumulated changes for each date group.")
            st.caption("The generated historical ratings matched the saved prediction model to eight decimal places during verification.")


elif page == "Tournament Simulator":
    st.header("Tournament Simulator")
    st.write("Build an eight-player draw and simulate 10,000 tournaments using the existing match prediction model.")
    path = Path(__file__).resolve().parent / "tennis_model.joblib"
    if not path.exists():
        st.error("Run tennis_prediction.py first.")
        st.stop()
    data = joblib.load(path)
    overall = data["overall"]
    elo = data["elo"]
    eligible = {name: pid for name, pid in player_options.items() if pid in overall}
    ranked = sorted(eligible, key=lambda name: elo.get(eligible[name], 1500), reverse=True)
    selected = st.multiselect("Select exactly eight players (selection order determines draw if unseeded)", list(eligible), default=ranked[:8], max_selections=8)
    surface = st.selectbox("Tournament surface", ["Hard", "Clay", "Grass", "Carpet"])
    seeded = st.checkbox("Seed draw by Elo rating", value=True)
    st.caption("Historical data through " + data["latest_date"] + ". Inactive players may be selected for hypothetical matchups.")
    if len(selected) != 8:
        st.info("Select eight different players to continue.")
    else:
        ids = [eligible[name] for name in selected]
        if seeded:
            ids.sort(key=lambda p: elo.get(p, 1500), reverse=True)
            ids = [ids[i] for i in [0,7,3,4,2,5,1,6]]
        names = {p: get_player_name(p) for p in ids}
        if len(set(names.values())) != 8:
            names = {p: f"{names[p]} ({p})" for p in ids}
        def form(p):
            r = data["recent_form"].get(p, [])
            return (sum(r)+1)/(len(r)+2)
        def features(a,b):
            key = tuple(sorted([a,b]))
            h = prediction_win_rate(data["head_to_head"].get(key,[0,0]))
            if a != key[0]: h = 1-h
            return [prediction_win_rate(overall[a])-prediction_win_rate(overall[b]),
                    prediction_win_rate(data["surface_records"].get((a,surface),[0,0]))-prediction_win_rate(data["surface_records"].get((b,surface),[0,0])),
                    form(a)-form(b), 2*h-1, elo.get(a,1500)-elo.get(b,1500)]
        st.subheader("Quarterfinal Draw")
        for col, i in zip(st.columns(4), range(0,8,2)):
            with col:
                st.write(f"**QF {i//2+1}**")
                st.write(names[ids[i]] + " vs. " + names[ids[i+1]])
        if any(sum(overall[p]) < 10 or sum(data["surface_records"].get((p,surface),[0,0])) < 5 for p in ids):
            st.warning("Some players have limited historical or surface data; estimates may be less reliable.")
        if st.button("Simulate Tournament", type="primary"):
            pairs = [(a,b) for a in range(8) for b in range(a+1,8)]
            X = pd.DataFrame([features(ids[a],ids[b]) for a,b in pairs], columns=data["feature_names"])
            model = data["model"]
            probs = (model.predict_proba(X)[:,1]+model.predict_proba(-X)[:,0])/2
            matrix = np.full((8,8),0.5)
            for (a,b), prob in zip(pairs,probs):
                matrix[a,b], matrix[b,a] = prob, 1-prob
            rng = np.random.default_rng(42)
            rounds = np.tile(np.arange(8),(10000,1))
            counts = []
            for _ in range(3):
                a,b = rounds[:,::2],rounds[:,1::2]
                rounds = np.where(rng.random(a.shape)<matrix[a,b],a,b)
                counts.append(np.bincount(rounds.ravel(),minlength=8)/10000)
            assert all(np.isclose(c.sum(),n) for c,n in zip(counts,[4,2,1]))
            results = pd.DataFrame({"Player":[names[p] for p in ids],"Elo":[elo.get(p,1500) for p in ids],"Semifinal":counts[0],"Final":counts[1],"Champion":counts[2]}).sort_values("Champion",ascending=False)
            st.success(f"Championship favorite: {results.iloc[0]['Player']} ({results.iloc[0]['Champion']:.2%})")
            st.subheader("Illustrative Predicted Bracket")
            st.caption("Each matchup advances its higher-probability player; this is not necessarily the most likely complete bracket or the overall championship favorite.")
            nodes=[]; links=[]; current=list(range(8))
            ys=list(range(8,0,-1))
            for j,p in enumerate(current): nodes.append(dict(x=0,y=ys[j],label=names[ids[p]],detail="Entrant"))
            for r in range(1,4):
                nxt=[]; ny=[]
                for j in range(0,len(current),2):
                    a,b=current[j:j+2]; winner=a if matrix[a,b]>=0.5 else b
                    loser=b if winner==a else a
                    y=(ys[j]+ys[j+1])/2
                    for old in ys[j:j+2]:
                        links.extend([dict(x=r-1+0.25,y=old,x2=r-0.15,y2=old),dict(x=r-0.15,y=old,x2=r-0.15,y2=y),dict(x=r-0.15,y=y,x2=r,y2=y)])
                    nodes.append(dict(x=r,y=y,label=names[ids[winner]],detail=f"Win probability: {matrix[winner,loser]:.1%}"))
                    nxt.append(winner); ny.append(y)
                current,ys=nxt,ny
            axis=alt.Axis(values=[0,1,2,3],labelExpr="['Quarterfinals','Semifinals','Final','Champion'][datum.value]",orient="top",title=None,grid=False,ticks=False,domain=False)
            xs=alt.Scale(domain=[-0.05,4.05]); yscl=alt.Scale(domain=[0.5,8.5])
            base=alt.Chart(pd.DataFrame(nodes)).encode(x=alt.X("x:Q",scale=xs,axis=axis),y=alt.Y("y:Q",scale=yscl,axis=None))
            lines=alt.Chart(pd.DataFrame(links)).mark_rule(color="#9CA3AF").encode(x=alt.X("x:Q",scale=xs,axis=axis),x2="x2:Q",y=alt.Y("y:Q",scale=yscl,axis=None),y2="y2:Q")
            labels=base.mark_text(align="left",dx=5,dy=-8,fontSize=12,fontWeight="bold").encode(text="label:N",tooltip=["label:N","detail:N"])
            details=base.mark_text(align="left",dx=5,dy=8,fontSize=10,color="#64748B").encode(text="detail:N")
            st.altair_chart((lines+labels+details).properties(height=480).configure_view(stroke=None),use_container_width=True)
            st.subheader("Championship Probabilities")
            st.altair_chart(alt.Chart(results).mark_bar(color="#2474B5",cornerRadiusEnd=4).encode(x=alt.X("Champion:Q",axis=alt.Axis(format="%"),scale=alt.Scale(domain=[0,1]),title="Estimated probability"),y=alt.Y("Player:N",sort="-x"),tooltip=["Player:N",alt.Tooltip("Champion:Q",format=".2%")]).properties(height=320),use_container_width=True)
            st.subheader("Round Advancement Probabilities")
            st.dataframe(results.style.format({"Elo":"{:.0f}","Semifinal":"{:.2%}","Final":"{:.2%}","Champion":"{:.2%}"}),hide_index=True,use_container_width=True)
            st.caption("10,000 independent simulated draws; fixed random seed 42 for reproducibility. Probabilities sum to 400%, 200%, and 100% across the three advancement columns respectively, before rounding.")
    with st.expander("How does the simulator work?"):
        st.write("The same five features and order-symmetric logistic regression probabilities used in Match Prediction are calculated for every possible pairing. Each simulated match draws a random winner using that probability. Historical features remain fixed throughout the tournament; fatigue, injuries, changing form and other external factors are not modeled. The seeded draw uses Elo, not official ATP rankings. Tournament probabilities are estimates, not guarantees.")


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Data source: Jeff Sackmann ATP Tennis Datasets | "
    "Results reflect matches recorded in the 2020–2026 database."
)
