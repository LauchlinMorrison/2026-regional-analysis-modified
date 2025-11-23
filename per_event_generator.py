import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

eventcode = "2026onwin"

# === CONFIGURATION ===
DATA_PATH = "2026onwin_team_data.csv"   # path to your dataset
TOP_N = 20                           # number of top teams per event
BUBBLE_SIZE_SCALE = 10               # bubble size multiplier
OUTPUT_DIR = "."                     # folder for saving images

# Reference line configuration
REFERENCE_LINES = {
    "70%": 90,
    "60%": 90 * 0.6 / 0.7,  # ≈77.14
    "50%": 90 * 0.5 / 0.7   # ≈64.29
}


# === LOAD AND PREPARE DATA ===
df = pd.read_csv(DATA_PATH)
df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

# Convert relevant columns to numeric
for col in ["epa_auto_points", "epa_teleop_points", "epa_endgame_points", "epa_total_points", "opr_first_event"]:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Sort and get top N teams
sub = df.sort_values("epa_total_points", ascending=False)
top = sub.head(TOP_N).copy()

# --- Bubble Plot: Auto vs Teleop ---
plt.figure(figsize=(8, 6))
scatter = plt.scatter(
    sub["epa_teleop_points"],
    sub["epa_auto_points"],
    s=sub["epa_endgame_points"] * BUBBLE_SIZE_SCALE + 20,
    c=sub["epa_total_points"],
    cmap="plasma",
    alpha=0.7,
    edgecolors="black"
)

# Label top teams (by number)
for _, row in top.iterrows():
    plt.text(
        row["epa_teleop_points"],
        row["epa_auto_points"] + 0.5,  # Offset text slightly above the bubble
        str(int(row["team_number"])),
        fontsize=8, ha="center", va="center",
        fontweight="bold", color="black"
    )

plt.colorbar(scatter, label="Respective Event EPA")
plt.title(f"{eventcode}: Auto vs Teleop EPA (bubble = Endgame EPA)")
plt.xlabel("Teleop EPA")
plt.ylabel("Auto EPA")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/bubble_{eventcode}.png", dpi=160)
plt.close()

# --- Grouped Bar Chart: EPA vs OPR ---
x = np.arange(len(top))
width = 0.35
plt.figure(figsize=(10,5))
plt.bar(x - width/2, top["epa_total_points"], width, label="Respective Event EPA")
plt.bar(x + width/2, top["opr_first_event"], width, label="Respective Event OPR")

# Reference lines
for label, value in REFERENCE_LINES.items():
    plt.axhline(y=value, color="gray", linestyle="--", linewidth=1)
    plt.text(len(x) - 0.4, value + 1, label, color="gray", fontsize=8, va="bottom")

plt.xticks(x, [int(t) for t in top["team_number"]], rotation=45)
plt.xlabel("Team Number")
plt.ylabel("Performance Metric")
plt.title(f"Top {TOP_N} Teams — {eventcode}")
plt.legend()
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/bar_top{TOP_N}_{eventcode}.png", dpi=160)
plt.close()

print("✅ Plots generated for all events (with 50/60/70% reference lines)!")