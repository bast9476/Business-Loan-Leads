import requests

r = requests.get(
    "https://data.ct.gov/resource/n7gp-d28j.json",
    params={"$where": "id='001t000000WnLMnAAN'", "$limit": 1},
    timeout=60,
)
print(r.json())
