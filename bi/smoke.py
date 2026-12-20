"""Check the local Superset API without exposing credentials on the command line."""

import json
from pathlib import Path
from urllib.request import Request, urlopen

API = "http://127.0.0.1:8088/api/v1"


def request(path, token=None, payload=None):
    headers = {"Content-Type": "application/json"} if payload else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(payload).encode() if payload else None
    with urlopen(
        Request(API + path, data=body, headers=headers), timeout=30
    ) as response:
        return json.load(response)


def main():
    password = Path.home() / ".local/share/nyc-green-taxi/admin_password"
    token = request(
        "/security/login",
        payload={
            "username": "admin",
            "password": password.read_text().strip(),
            "provider": "db",
        },
    )["access_token"]
    charts = request("/dashboard/nyc-green-taxi/charts", token)["result"]
    if not charts:
        raise RuntimeError("Empty dashboard")
    for chart in charts:
        result = request(f"/chart/{chart['id']}/data/", token)["result"][0]
        if result.get("error") or not result.get("data"):
            raise RuntimeError(f"Chart {chart['id']} returned no usable data")
        print(chart["slice_name"], len(result["data"]), "rows", result["data"][0])


if __name__ == "__main__":
    main()
