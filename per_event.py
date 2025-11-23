import requests
from json import load

# Blue Alliance API
TBA_BASE_URL = "https://www.thebluealliance.com/api/v3"
with open("keys.json") as f:
    keys = load(f)
    TBA_API_KEY = keys.get("tba_key")

teamnumber = []

event = "2026onwat"
headers = {"X-TBA-Auth-Key": TBA_API_KEY}
response = requests.get(f"{TBA_BASE_URL}/event/{event}/teams", headers=headers)
if response.status_code == 200:
    team_data = response.json()
    for team in team_data:
        teamnumber.append(team.get('team_number', 'Unknown'))
