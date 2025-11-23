from json import load
import requests
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import statbotics
sb = statbotics.Statbotics()

# NOTICE: No error checking in this script. If it fails, it fails.

# === CONFIGURATION ===
EVENTCODE = "2026onnob"
TOP_N = 20                           # number of top teams per event
BUBBLE_SIZE_SCALE = 10               # bubble size multiplier
OUTPUT_DIR = "artifacts"             # folder for saving images

# Reference line configuration
REFERENCE_LINES = {
    "70%": 90,
    "60%": 90 * 0.6 / 0.7,  # ≈77.14
    "50%": 90 * 0.5 / 0.7   # ≈64.29
}

# Blue Alliance API
TBA_BASE_URL = "https://www.thebluealliance.com/api/v3"
with open("keys.json") as f:
    keys = load(f)
    TBA_API_KEY = keys.get("tba_key")
headers = {"X-TBA-Auth-Key": TBA_API_KEY}

# Populate year.
response = requests.get(f"{TBA_BASE_URL}/event/{EVENTCODE}", headers=headers)
event = response.json()
YEAR = event.get("year")

# Fetch list of teams and create a dataframe.
print(f"Fetching team list for event code {EVENTCODE}...", end=" ")
response = requests.get(f"{TBA_BASE_URL}/event/{EVENTCODE}/teams", headers=headers)
team_keys, team_numbers, nicknames = ([] for i in range(3))
team_data = response.json()
for team in team_data:
    team_keys.append(team.get('key', 'Unknown'))
    team_numbers.append(team.get('team_number', 'Unknown'))
    nicknames.append(team.get('nickname', 'Unknown'))
teams_df = pd.DataFrame({"team_key": team_keys, "team_number": team_numbers, "nickname": nicknames})
print(f"returned {len(teams_df)} teams.")

# Determine if this is a first or second event for a team this year.
print("Placing this event for teams. (Is it their first or second of the year?)...", end=" ")
eventnumber = []
for _, row in teams_df.iterrows():
    team_key = row["team_key"]
    response = requests.get(f"{TBA_BASE_URL}/team/{team_key}/events/{YEAR}/simple", headers=headers)
    team_event_data = response.json()
    key, start = ([] for i in range(2))
    for event in team_event_data:
        key.append(event.get('key', 'Unknown'))
        start.append(event.get('start_date', 'Unknown'))
    event_df = pd.DataFrame({"key": key, "start": start})
    sorted_event_df = event_df.sort_values("start")
    for iter, e_row in sorted_event_df.iterrows():
        if(e_row["key"] == EVENTCODE): eventnumber.append(iter+1)
teams_df["event_number"] = eventnumber
print("Completed.")

# Get previous year's stats respective to which event this is for the team.
print("Fetching stats for teams...", end=" ")
epa_total_points, epa_auto_points, epa_teleop_points, epa_endgame_points, opr_ordered_event = ([] for i in range(5))
for _, row in teams_df.iterrows():
    team_key = row["team_key"]
    event_number = row["event_number"]
    events_url = f"{TBA_BASE_URL}/team/{team_key}/events/{YEAR-1}"
    response = requests.get(events_url, headers=headers)
    team_event_data = response.json()
    if len(team_event_data) == 0:
        opr_ordered_event.append(float('nan'))
        epa_total_points.append(float('nan'))
        epa_auto_points.append(float('nan'))
        epa_teleop_points.append(float('nan'))
        epa_endgame_points.append(float('nan'))
    else:
        # Sort events by start date and get the corresponding event
        ordered_event = sorted(team_event_data, key=lambda e: e.get('start_date', ''))[event_number-1]
        event_key = ordered_event['key']
        opr_url = f"{TBA_BASE_URL}/event/{event_key}/oprs"
        opr_response = requests.get(opr_url, headers=headers)
        opr_data = opr_response.json()
        opr_ordered_event.append(round(opr_data.get('oprs', {}).get(f"{team_key}", float('nan')), 2))

        # Get data from statbotics.
        team_number = row["team_number"]
        epa_data = sb.get_team_event(team_number, event_key)
        epa_breakdown = epa_data.get('epa', {}).get('breakdown', {})
        epa_total_points.append(epa_breakdown.get('total_points', float('nan')))
        epa_auto_points.append(epa_breakdown.get('auto_points', float('nan')))
        epa_teleop_points.append(epa_breakdown.get('teleop_points', float('nan')))
        epa_endgame_points.append(epa_breakdown.get('endgame_points', float('nan')))

teams_df['opr_first_event'] = opr_ordered_event
teams_df['epa_total_points'] = epa_total_points
teams_df['epa_auto_points'] = epa_auto_points
teams_df['epa_teleop_points'] = epa_teleop_points
teams_df['epa_endgame_points'] = epa_endgame_points
print("Completed.")

teams_df.to_csv(f"{OUTPUT_DIR}/{EVENTCODE}_team_data.csv", index=False)
print(teams_df)

# === LOAD AND PREPARE DATA ===
df = teams_df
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
plt.title(f"{EVENTCODE}: Auto vs Teleop EPA (bubble = Endgame EPA)")
plt.xlabel("Teleop EPA")
plt.ylabel("Auto EPA")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/bubble_{EVENTCODE}.png", dpi=160)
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
plt.title(f"Top {TOP_N} Teams — {EVENTCODE}")
plt.legend()
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/bar_top{TOP_N}_{EVENTCODE}.png", dpi=160)
plt.close()

print("✅ Plots generated for all events (with 50/60/70% reference lines)!")

