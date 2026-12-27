#!/usr/bin/env python3
"""
Lädt tagesaktuelle DIVI-Intensivregister-Daten für München (AGS 09162)
und schreibt sie als statisches JSON nach data/divi-live.json für GitHub Pages.
"""
import json
import os
import time
import urllib.request

DIVI_URL = "https://www.intensivregister.de/api/public/intensivregister?bundesland=BAYERN"
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT_DIR, "data", "divi-live.json")


def main():
    req = urllib.request.Request(
        DIVI_URL,
        headers={"User-Agent": "NotfallRadarMuenchen/1.1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = json.loads(resp.read().decode("utf-8"))

    munich = [
        item
        for item in raw.get("data", [])
        if str(item.get("krankenhausStandort", {}).get("gemeindeschluessel", "")).startswith("09162")
    ]

    payload = {
        "source": "github-pages-auto",
        "fetchedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "count": len(munich),
        "data": munich,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Gespeichert: {OUT_PATH} ({len(munich)} Münchner Standorte)")


if __name__ == "__main__":
    main()
