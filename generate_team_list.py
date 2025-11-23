import requests
from json import load

# Blue Alliance API
TBA_BASE_URL = "https://www.thebluealliance.com/api/v3"
with open("keys.json") as f:
    keys = load(f)
    TBA_API_KEY = keys.get("tba_key")


eventcodes = ["2026onwat", "2026onwin"]

teamnumber = []
eventcode = []

headers = {"X-TBA-Auth-Key": TBA_API_KEY}
for event in eventcodes:
    response = requests.get(f"{TBA_BASE_URL}/event/{event}/teams", headers=headers)

    if response.status_code == 200:
        team_data = response.json()
        for team in team_data:
            teamnumber.append(team.get('team_number', 'Unknown'))
            eventcode.append(event)

import pandas as pd
data = {"team_nr": teamnumber, "event_code": eventcode}
df = pd.DataFrame(data)
sorted_df = df.sort_values(by=['event_code', 'team_nr'])
print(sorted_df)
sorted_df.to_csv("list_of_teams.csv", index=False)