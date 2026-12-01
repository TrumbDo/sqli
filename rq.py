
import requests

base_url = "https://docln.sbs"

with open("apii.txt", "r") as f:
    for line in f:
        endpoint = line.strip()

        if not endpoint:
            continue

        url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"

        try:
            response = requests.get(url, timeout=10)

            print(f"{url} : {response.status_code}")

        except requests.RequestException as e:
            print(f"{url} : Error - {e}")
