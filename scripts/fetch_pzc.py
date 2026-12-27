#!/usr/bin/env python3
"""
Lädt den offiziellen IVENA-Bayern PZC-Katalog direkt von bayern.ivena-web.de
und aktualisiert pzc-catalog.js (nur bei inhaltlicher Änderung).
"""
import json
import os
import re
import time
import urllib.request

IVENA_URL = "https://bayern.ivena-web.de/leitstellenansicht.php"
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT_DIR, "pzc-catalog.js")

EXTRA_ALIASES = {
    "211": "Polytrauma Schwerverletzt",
    "212": "Polytrauma Schwerverletzt",
    "213": "Polytrauma",
    "321": "Allergie allergische Reaktion Schock Quincke",
    "332": "Herzinfarkt ACS Koronarsyndrom",
    "333": "Herzinfarkt ACS Angina Pectoris",
    "421": "Stroke Apoplex TIA Hemiparese",
    "411": "Krampfanfall Status epilepticus",
    "412": "Krampfanfall",
    "312": "Atemnot Dyspnoe Bronchospasmus",
    "281": "Brandverletzung",
    "393": "Unterzucker Zucker Diabetes",
    "392": "Überzucker Ketoazidose Diabetes",
    "713": "Blase Urin",
    "731": "HNO Blutung",
}


def map_specs(code_str):
    c = int(code_str)
    if c in (131, 132): return ["innere", "herz"]
    if c == 133: return ["schockraum"]
    if c == 134: return ["ecmo", "schockraum"]
    if 140 <= c <= 145: return ["ecmo"]
    if c == 211: return ["schockraum", "neurochirurgie"]
    if c in (212, 213, 214): return ["schockraum"]
    if c == 215: return ["schockraum", "augen"]
    if c == 219: return ["chirurgie"]
    if c in (221, 222): return ["neurochirurgie"]
    if c == 223: return ["mkg"]
    if c == 224: return ["chirurgie"]
    if c == 225: return ["augen"]
    if 231 <= c <= 233: return ["schockraum"]
    if c in (241, 242): return ["schockraum"]
    if c == 243: return ["chirurgie", "innere"]
    if c in (251, 253, 255): return ["neurochirurgie"]
    if c in (252, 254): return ["chirurgie"]
    if c in (261, 262): return ["schockraum"]
    if c == 263: return ["urologie"]
    if c in (271, 272, 273, 279): return ["chirurgie"]
    if c == 274: return ["chirurgie", "gefaess"]
    if 275 <= c <= 277: return ["hand"]
    if c in (281, 283): return ["verbrennung"]
    if c == 282: return ["chirurgie"]
    if 284 <= c <= 288: return ["innere"]
    if 291 <= c <= 299: return ["gefaess"]
    if 311 <= c <= 329: return ["innere"]
    if 331 <= c <= 349: return ["herz"]
    if 351 <= c <= 359: return ["innere"]
    if 360 <= c <= 365: return ["innere"]
    if 366 <= c <= 370: return ["tox"]
    if 371 <= c <= 393: return ["innere"]
    if 411 <= c <= 425: return ["stroke"]
    if 431 <= c <= 435: return ["psychiatrie"]
    if 511 <= c <= 519: return ["kinder"]
    if 521 <= c <= 559: return ["gyn"]
    if c == 603: return ["herz"]
    if 601 <= c <= 605: return ["innere"]
    if c == 701: return ["innere"]
    if 711 <= c <= 719: return ["urologie"]
    if c in (721, 729): return ["augen"]
    if 731 <= c <= 739: return ["hno"]
    if c == 749: return ["mkg"]
    return ["innere"]


def main():
    req = urllib.request.Request(
        IVENA_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
            "Accept-Language": "de-DE,de;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read().decode("iso-8859-1", errors="replace")
    except Exception as exc:
        print(f"Hinweis: IVENA Bayern von diesem Runner nicht erreichbar ({exc}) – bestehender PZC-Katalog bleibt unverändert.")
        return

    m = re.search(r"pzc_data_array\s*=\s*(\[.*?\]);", html, re.S)
    if not m:
        print("Hinweis: pzc_data_array nicht in IVENA-Antwort gefunden – bestehender PZC-Katalog bleibt unverändert.")
        return

    items = re.findall(r"code:\s*'(\d+)',\s*pzc_name:\s*'([^']+)'", m.group(1))
    if len(items) < 100:
        print(f"Hinweis: Unerwartet wenige PZC-Einträge ({len(items)}) – bestehender PZC-Katalog bleibt unverändert.")
        return

    catalog = []
    for code, name in items:
        entry = {"code": code, "name": name.strip(), "specs": map_specs(code)}
        if code in EXTRA_ALIASES:
            entry["alias"] = EXTRA_ALIASES[code]
        catalog.append(entry)

    new_json = json.dumps(catalog, ensure_ascii=False, indent=2)

    # Nur neu schreiben, wenn sich der Katalog-Inhalt wirklich geändert hat
    if os.path.exists(OUT_PATH):
        old_text = open(OUT_PATH, "r", encoding="utf-8").read()
        old_m = re.search(r"window\.PZC_CATALOG\s*=\s*(\[.*\]);", old_text, re.S)
        if old_m and old_m.group(1).strip() == new_json.strip() and "window.PZC_UPDATED" in old_text:
            print(f"Keine PZC-Änderungen ({len(catalog)} Codes aktuell)")
            return

    updated_date = time.strftime("%Y-%m-%d", time.gmtime())
    content = (
        "// Offizieller IVENA-Bayern PZC-Katalog (automatisch abgleichbar via scripts/fetch_pzc.py)\n"
        f'window.PZC_UPDATED = "{updated_date}";\n'
        f"window.PZC_CATALOG = {new_json};\n"
    )
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Aktualisiert: {OUT_PATH} ({len(catalog)} Codes, Stand {updated_date})")


if __name__ == "__main__":
    main()
