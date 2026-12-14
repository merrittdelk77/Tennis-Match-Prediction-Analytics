
import mysql.connector
import pandas as pd
import numpy as np
import joblib

from getpass import getpass
from collections import defaultdict, deque
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    log_loss,
    roc_auc_score
)


# ==========================================
# 1. CONNECT TO MYSQL
# ==========================================

print("\nTennis Match Prediction Model")
print("=" * 45)

connection = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=getpass("Enter MySQL password: "),
    database="TennisDB"
)

cursor = connection.cursor()

print("\nConnected to MySQL successfully.")


# ==========================================
# 2. RETRIEVE HISTORICAL MATCH DATA
# ==========================================

cursor.execute("""
    SELECT
        m.MatchID,
        m.TournamentStartDate,
        m.WinnerID,
        m.LoserID,
        t.Surface
    FROM `Match` m
    JOIN Tournament t
        ON m.TournamentID = t.TournamentID
    WHERE m.TournamentStartDate IS NOT NULL
        AND t.Surface IN (
            'Hard', 'Clay', 'Grass', 'Carpet'
        )
    ORDER BY m.TournamentStartDate, m.MatchID
""")

matches = pd.DataFrame(
    cursor.fetchall(),
    columns=[
        "MatchID",
        "Date",
        "WinnerID",
        "LoserID",
        "Surface"
    ]
)

cursor.close()
connection.close()

matches["Date"] = pd.to_datetime(matches["Date"])

print(f"Matches retrieved: {len(matches):,}")


# ==========================================
# 3. INITIALIZE PLAYER HISTORY
# ==========================================

overall = defaultdict(lambda: [0, 0])
surface_records = defaultdict(lambda: [0, 0])
recent_form = defaultdict(lambda: deque(maxlen=10))
head_to_head = defaultdict(lambda: [0, 0])
elo = defaultdict(lambda: 1500.0)

rng = np.random.default_rng(42)

training_rows = []


# Smoothed win percentage
def win_rate(record):

    wins, losses = record

    return (wins + 1) / (wins + losses + 2)


# Recent form
def form_rate(player):

    results = recent_form[player]

    if len(results) == 0:
        return 0.5

    return (sum(results) + 1) / (len(results) + 2)


# Head-to-head percentage
def h2h_rate(player1, player2):

    key = tuple(sorted([player1, player2]))

    record = head_to_head[key]

    if player1 == key[0]:
        return win_rate(record)

    return 1 - win_rate(record)


# Calculate predictive features
def get_features(player1, player2, surface):

    overall_diff = (
        win_rate(overall[player1])
        - win_rate(overall[player2])
    )

    surface_diff = (
        win_rate(surface_records[(player1, surface)])
        - win_rate(surface_records[(player2, surface)])
    )

    recent_diff = (
        form_rate(player1)
        - form_rate(player2)
    )

    h2h_diff = (
        2 * h2h_rate(player1, player2) - 1
    )

    elo_diff = elo[player1] - elo[player2]

    return [
        overall_diff,
        surface_diff,
        recent_diff,
        h2h_diff,
        elo_diff
    ]


# ==========================================
# 4. GENERATE HISTORICAL FEATURES
# ==========================================

print("\nCalculating historical player statistics...")

processed = 0

for date, group in matches.groupby("Date", sort=True):

    # Calculate features before updating results
    for row in group.itertuples(index=False):

        winner = int(row.WinnerID)
        loser = int(row.LoserID)
        surface = row.Surface

        # Randomize player order to prevent outcome bias
        if rng.random() < 0.5:

            player1 = winner
            player2 = loser
            outcome = 1

        else:

            player1 = loser
            player2 = winner
            outcome = 0

        features = get_features(
            player1,
            player2,
            surface
        )

        training_rows.append(
            [date] + features + [outcome]
        )

    # Update history only after features are calculated
    elo_changes = defaultdict(float)

    for row in group.itertuples(index=False):

        winner = int(row.WinnerID)
        loser = int(row.LoserID)
        surface = row.Surface

        # Overall records
        overall[winner][0] += 1
        overall[loser][1] += 1

        # Surface records
        surface_records[(winner, surface)][0] += 1
        surface_records[(loser, surface)][1] += 1

        # Recent form
        recent_form[winner].append(1)
        recent_form[loser].append(0)

        # Head-to-head records
        key = tuple(sorted([winner, loser]))

        if winner == key[0]:
            head_to_head[key][0] += 1
        else:
            head_to_head[key][1] += 1

        # Elo rating update
        expected = 1 / (
            1 + 10 ** ((elo[loser] - elo[winner]) / 400)
        )

        change = 32 * (1 - expected)

        elo_changes[winner] += change
        elo_changes[loser] -= change

    for player, change in elo_changes.items():
        elo[player] += change

    processed += len(group)

    if processed % 5000 < len(group):
        print(f"Processed {processed:,} matches")


# ==========================================
# 5. CREATE MACHINE LEARNING DATASET
# ==========================================

feature_names = [
    "OverallWinRateDifference",
    "SurfaceWinRateDifference",
    "RecentFormDifference",
    "HeadToHeadDifference",
    "EloDifference"
]

dataset = pd.DataFrame(
    training_rows,
    columns=["Date"] + feature_names + ["Outcome"]
)

print(f"\nTotal model observations: {len(dataset):,}")


# ==========================================
# 6. CHRONOLOGICAL TRAIN/TEST SPLIT
# ==========================================

train = dataset[
    dataset["Date"] < "2025-01-01"
]

test = dataset[
    dataset["Date"] >= "2025-01-01"
]

X_train = train[feature_names]
y_train = train["Outcome"]

X_test = test[feature_names]
y_test = test["Outcome"]

print("\nTraining and Testing Data")
print("=" * 45)

print(f"Training matches: {len(train):,}")
print(f"Testing matches: {len(test):,}")

print("Training period: 2020-2024")
print("Testing period: 2025-2026")


# ==========================================
# 7. TRAIN LOGISTIC REGRESSION MODEL
# ==========================================

print("\nTraining logistic regression model...")

model = Pipeline([
    ("scaler", StandardScaler()),
    ("classifier", LogisticRegression(
        max_iter=1000,
        fit_intercept=False,
        random_state=42
    ))
])

model.fit(X_train, y_train)

print("Model training complete.")


# ==========================================
# 8. EVALUATE MODEL PERFORMANCE
# ==========================================

predictions = model.predict(X_test)

probabilities = model.predict_proba(X_test)[:, 1]

accuracy = accuracy_score(y_test, predictions)

loss = log_loss(y_test, probabilities)

auc = roc_auc_score(y_test, probabilities)

baseline = max(
    y_test.mean(),
    1 - y_test.mean()
)

print("\n========== MODEL RESULTS ==========")

print(f"Prediction Accuracy: {accuracy:.2%}")
print(f"Majority-Class Baseline: {baseline:.2%}")
print(f"Log Loss: {loss:.4f}")
print(f"ROC AUC: {auc:.4f}")

print("\nConfusion Matrix:")

print(confusion_matrix(
    y_test,
    predictions
))

print("\nClassification Report:")

print(classification_report(
    y_test,
    predictions,
    target_names=[
        "Player 2 Wins",
        "Player 1 Wins"
    ]
))


# ==========================================
# 9. DISPLAY MODEL COEFFICIENTS
# ==========================================

coefficients = pd.DataFrame({
    "Feature": feature_names,
    "Coefficient": model.named_steps[
        "classifier"
    ].coef_[0]
})

print("\n========== MODEL COEFFICIENTS ==========")

print(coefficients.to_string(index=False))


# ==========================================
# 10. REFIT MODEL USING ALL AVAILABLE DATA
# ==========================================

print("\nTraining final model on all available matches...")

model.fit(
    dataset[feature_names],
    dataset["Outcome"]
)


# ==========================================
# 11. SAVE MODEL AND PLAYER HISTORY
# ==========================================

model_data = {
    "model": model,
    "feature_names": feature_names,
    "overall": dict(overall),
    "surface_records": dict(surface_records),
    "recent_form": {
        player: list(results)
        for player, results in recent_form.items()
    },
    "head_to_head": dict(head_to_head),
    "elo": dict(elo),
    "accuracy": accuracy,
    "baseline": baseline,
    "log_loss": loss,
    "roc_auc": auc,
    "training_matches": len(train),
    "testing_matches": len(test),
    "total_matches": len(dataset),
    "latest_date": str(matches["Date"].max().date())
}

output_folder = Path(__file__).resolve().parent

model_path = output_folder / "tennis_model.joblib"

joblib.dump(model_data, model_path)

dataset.to_csv(
    output_folder / "prediction_training_data.csv",
    index=False
)

print("\n========== FILES SAVED ==========")

print("tennis_model.joblib")
print("prediction_training_data.csv")

print("\nPrediction model completed successfully!")
