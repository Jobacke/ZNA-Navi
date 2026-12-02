# ZNA-Navi

Ein Tipp – Waze navigiert zur Notaufnahme.

PWA für iPhone: Ziele (z. B. ZNA-Liste aus what3words inkl. Koordinaten) importieren und per Waze-Deeplink direkt die Navigation starten. Optional Sortierung nach Entfernung.

**Installation:** https://zna.vjbackhaus.de/ in Safari öffnen → Teilen → „Zum Home-Bildschirm“.

Die Zielliste steht in `zna.json` – ändern per Stift-Symbol auf GitHub, die Handys bieten das Update beim nächsten Öffnen an. Adresssuche über OpenStreetMap (Photon/Nominatim).

**Verkehr & Report:** Knopf „Verkehr“ zeigt Sperrungen, Staus, Unfälle und Baustellen im Umkreis (HERE live + Baustellen Stadt München). Darin erstellt „Report“ auf Knopfdruck einen Lagebericht – um einen Ort, über mehrere Ziele oder entlang einer Strecke – mit Filtern; Teilen als Text.

**Leitstellen:** Knopf „Leitstellen“ zeigt die am Standort zuständige ILS (nach Landkreis, AVBayRDG Anlage 1) und alle 25 ILS Bayerns nach Entfernung. Solange die App offen ist, meldet sie einen Leitstellenwechsel (abschaltbar in den Einstellungen). Daten und Funkgruppen stehen in `leitstellen.json` – ändern in der App (Leitstelle antippen → „Bearbeiten“, mit GitHub-Schlüssel automatisch auf den Server) oder per Stift-Symbol auf GitHub, kein Code nötig.

**Siri „Route mit …“:** vier Kurzbefehle (Waze, Google, Karte, Here we go) aus `python3 kurzbefehl/gen_routen.py` – Siri fragt „Welches Ziel?“, bekannte Ziele kommen aus `zna.json`, unbekannte Adressen werden bereinigt („Kreuzstraße 7, b München“ → „Kreuzstraße 7b, München“; Buchstabieren: „buchstabiert Siegfried Österreich Ludwig Theodor Ludwig Straße 10“ → Söltlstraße 10), über Nominatim (OpenStreetMap, nur Bayern; ohne Ortsangabe in München) gesucht, geprüft (Straße, Ort, Hausnummer, Bayern) und vor dem Start angesagt. Regeln testen: `python3 kurzbefehl/test_routen.py`. Am Mac signieren: `bash kurzbefehl/signieren.sh`, dann die `.shortcut`-Dateien doppelklicken.

**Siri „Aktuelle Leitstelle“:** Kurzbefehl in `kurzbefehl/` – sagt die zuständige ILS mit Landkreis und Kurzwahlen an. Am Mac signieren: `bash kurzbefehl/signieren.sh`, dann `Aktuelle Leitstelle.shortcut` doppelklicken. Ansage und Kurzwahlen stehen fertig in `leitstellen-index.json` (Landkreis → ILS); die App erneuert die Datei beim Hochladen jeder Leitstellen-Änderung. Wird `leitstellen.json` direkt auf GitHub geändert, danach `python3 kurzbefehl/gen_kurzbefehl.py` ausführen.

## Versionen

Die Version steht an drei Stellen und wird bei jeder Änderung gemeinsam hochgezählt:
- `index.html` → `APP_VERSION` / `APP_DATE`
- `version.json` → `version` (löst auf den Handys den Hinweis „Neue App-Version verfügbar“ aus)
- `sw.js` → `CACHE`

| Version | Datum | Änderungen |
|---|---|---|
| 2.5.1 | 2026-12-02 | Ordnerleiste: mehrere Ordner wieder gleichzeitig kombinierbar (z. B. `ZNA` + `JUH / Dienst` oder `ZNA` + `Sanitätsdienste`); farbige Ordner-Badges erscheinen automatisch, sobald mehrere Ordner gemischt oder „Alle“ gewählt sind |
| 2.5.0 | 2026-12-02 | **Echte Ordner statt Rubrik „Gruppe“:** Ordnerleiste oben schaltet mit 1 Tipp in den gewählten Ordner (die 6 bestehenden Gruppen aus `zna.json` werden 1:1 als Ordner genutzt); Kacheln im geöffneten Ordner ohne redundantes Gruppen-Etikett; `+ Ziel` landet direkt im offenen Ordner, beim Bearbeiten optionales „Verschieben“; Import mit moderner Ordner-Auswahl (+ „Neuer Ordner“) statt starrem ZNA-Textfeld; neue **Ordner-Verwaltung** (`Ordner`-Knopf in der Leiste) zum Anlegen (inkl. leerer Ordner), Umbenennen, Sortieren, Direkt-Importieren und sicheren Löschen/Verschieben inkl. Server-Sync |
| 2.4.8 | 2026-12-02 | Einstellungen: Abschnitt „Siri: Meine Route“ ersetzt durch **„Siri: Route mit …“** – beschreibt die vier Kurzbefehle (Waze, Google, Karte, Here we go), gespeicherte Ziele vs. Adresssuche mit Zielansage, Rückfrage „Bitte buchstabieren.“ und den Test-Kurzbefehl |
| 2.4.7 | 2026-12-02 | iPhone: kein automatisches Hineinzoomen mehr beim Tippen ins Suchfeld (die App war danach rechts abgeschnitten – Zahnrad, „km“, Gruppen) |
| 2.4.6 | 2026-12-02 | Mikrofon im Modus Spokenly: kein Hinweistext mehr beim Antippen – die Tastatur öffnet sich direkt (Bedienung steht in den Einstellungen) |
| 2.4.5 | 2026-12-02 | Hausnummer als Wort: „Hauptstraße **drei** Neubiberg“ → „Hauptstraße 3, Neubiberg“ (eins–zwanzig, App und Kurzbefehle). Kurzbefehle suchen jetzt über **Nominatim** statt Photon (trifft Hausnummer und Ort genau – kein Neubiberger Hof, kein Rewe „Äußere Hauptstraße“, kein Kirchheim mehr); ohne Ortsangabe wird in München gesucht; neue **Hausnummer-Prüfung** (genannte Nummer muss gefunden werden, sonst „Unsicher …“ und Buchstabieren) |
| 2.4.4 | 2026-12-02 | Hausnummer-Buchstabe als Wort (App und Kurzbefehle): „Kreuzstraße 7 **Berta** München“, aber auch Siris „7 Be“ / „7 Bee“ werden zu „7b“ (a–h: Anton, Berta, Cäsar, Dora, Emil, Friedrich, Gustav, Heinrich). Kurzbefehle prüfen zusätzlich den **Ort** (genannter Ort muss zum Treffer passen – z. B. kein Kirchheim statt München) und das Land Bayern; Suche stärker auf München gewichtet |
| 2.4.3 | 2026-12-02 | Kurzbefehle „Route mit …“: passt der Treffer nicht oder wird nichts gefunden, fragt Siri sofort **„Bitte buchstabieren.“** – zweiter Versuch mit derselben Prüfung; passt auch der nicht, keine Navigation („Bitte die Adresse in der App eingeben.“). Test-Kurzbefehl heißt „Route mit Test“ |
| 2.4.3 | 2026-12-02 | Kurzbefehle: Adresssuche nur noch in **Bayern** (keine Treffer mehr in Hannover/Berlin); Prüfung auch ohne Straßenwort (die ersten 4 Buchstaben müssen im Treffer vorkommen – abgeschnittenes Buchstabieren führt zu „Unsicher …“ statt zu einem falschen Ziel); Signalwort toleranter („Buch stabiert“, „Buchstaben“); neuer Test-Kurzbefehl **„Route mit Test“** zeigt Gehörtes, Bereinigtes, Treffer und Prüfung an (ohne Navigation, Text in der Zwischenablage) |
| 2.4.2 | 2026-12-02 | **Buchstabieren** schwieriger Straßennamen – in der App (Mikrofon, Diktat) und in allen vier Kurzbefehlen „Route mit …“: „buchstabiert Siegfried Österreich Ludwig Theodor Ludwig Straße 10“ → Söltlstraße 10 (Anfangsbuchstaben beliebiger Wörter; ohne Signalwort ab 3 Funkalphabet-Wörtern). Kurzbefehle: Koordinaten mit Punkt statt Dezimalkomma (Ursache der Fehlziele bei neuen Adressen), Zielansage, **Plausibilitätsprüfung** (genannte Straße ≠ gefundene Straße → „Unsicher …“, keine Navigation). Regeln geprüft mit echter ICU-Regex: `python3 kurzbefehl/test_routen.py` |
| 2.4.1 | 2026-12-01 | Kurzbefehle: neuer Generator `kurzbefehl/gen_routen.py` für **alle vier** „Route mit Waze/Google/Karte/Here we go“ (ersetzt `gen_route_here.py`): gesprochene Adresse wird vor der Suche bereinigt (Siri-Fehler „7, b München“ landete in Kirchheim b. München), gefundenes Ziel wird vor dem Start angesagt |
| 2.4.1 | 2026-12-01 | Mikrofon-Knopf: neuer Modus **Spokenly-Tastatur** (Parakeet V3 lokal auf dem iPhone, empfohlen) mit Anleitung in den Einstellungen; diktierter Text im Suchfeld wird wie gesprochene Adressen bereinigt („7, b München“ → „7b, München“), egal ob Spokenly- oder iPhone-Diktat. Groq bleibt als Alternative mit Auto-Stopp wählbar |
| 2.4.0 | 2026-12-01 | Neu: **Spracheingabe über Groq** (Whisper large-v3): Mikrofon antippen → sprechen → Auto-Stopp nach ~1,3 s Pause (erneutes Tippen beendet sofort, max. 15 s) → Text ins Suchfeld. Zielnamen gehen als Hilfe an Whisper mit; Nachbearbeitung von Adressen („Kreuzstraße 7, b München“ → „Kreuzstraße 7b, München“), auch für `?q=` vom Siri-Kurzbefehl. Groq-Schlüssel in den Einstellungen (lokal + Board-Tresor), „Schlüssel testen“ stellt den Mikrofon-Knopf auf Groq um |
| 2.3.3 | 2026-12-01 | HERE-Zähler: jedes Handy zählt für sich gegen die vollen Gratis-Kontingente (Verkehr 5.000, Routing 30.000, Straßennamen 30.000 pro Monat; gratis ist die Summe aller Handys); Auswahl „Handys mit diesem Schlüssel“ entfällt, Warnung ab 85 % von 5.000 |
| 2.3.2 | 2026-12-01 | Report: Standard-Auswahl nur **Sperrungen + Unfälle** (Staus/Baustellen bei Bedarf zuschalten); Meldungen mit **Umleitung** (HERE-Text bzw. Münchner Baustellendaten) erhalten das Kennzeichen „↪ Umleitung“, zählen als erheblich, erscheinen im „Achtung“-Block (bis zu 5 Einträge) und werden standardmäßig immer gezeigt (abschaltbar); Kennzeichen auch in der Verkehrsansicht |
| 2.3.1 | 2026-12-01 | Verkehr & Report: fehlende Straßennamen bei HERE-Meldungen werden über die Koordinate ergänzt (HERE Reverse Geocoding, max. 40 je Abruf, dauerhaft gemerkt, eigener Zähler); Beschreibungen, die nur den Titel wiederholen („Gesperrt“), entfallen; „Schlüssel testen“ prüft auch Straßennamen |
| 2.3.0 | 2026-12-01 | Neu: **Verkehrs-Report** (Knopf „Report“ im Verkehr-Fenster): Lagebericht um einen Ort, über mehrere Ziele (z. B. alle ZNAs – ein gemeinsamer HERE-Abfragekreis bis 50 km, 2 Abfragen) oder entlang einer Strecke (HERE-Routing + Korridor, „nach X km“, Fahrzeit mit Verkehr). Filter: Meldungsarten (mehrfach), Zeitraum bis 4 Wochen, Mindestschwere, Stau-Zeitverlust, Quellen, Straße/Stichwort; Gliederung nach Art, Entfernung, Straße, Ziel oder Fahrtreihenfolge; „Achtung“-Block; Teilen/Kopieren als Text. Board-Aufruf `?ansicht=report`. Routing-Zähler (30.000/Monat frei), „Schlüssel testen“ prüft Routing mit |
| 2.2.0 | 2026-11-30 | Siri-Kurzbefehl **„Route mit Here we go“** (`kurzbefehl/gen_route_here.py`): wie „Meine Route“, startet HERE WeGo; unbekannte Ziele per Adresssuche (Photon). `signieren.sh` signiert jetzt alle oder einen benannten Kurzbefehl |
| 2.2.0 | 2026-11-30 | Neu: **HERE WeGo** als vierte Navi-App (here-route:// bzw. wego.here.com/g/… startet direkt die Zielführung); Navi-Auswahl zeigt bis 440 px Kurznamen |
| 2.1.2 | 2026-11-30 | Verkehrslage: Zähler der HERE-Abfragen pro Monat (Einstellungen + Verkehrsansicht), Warnung ab 85 % des Anteils am Gratis-Kontingent (5.000/Monat, geteilt durch Anzahl Handys) |
| 2.1.1 | 2026-11-30 | Verkehrslage: Live-Daten jetzt von **HERE** statt TomTom (Meldungen + Staus aus dem Verkehrsfluss, API-Key in den Einstellungen) |
| 2.1.0 | 2026-11-30 | Neu: **Verkehr** – Sperrungen, Staus, Unfälle und Baustellen im Umkreis (1–20 km) um Standort, Ziel oder Adresse; live von TomTom (Schlüssel in den Einstellungen) plus Baustellen der Stadt München inkl. geplanter (Open Data, ohne Schlüssel) |
| 1.16.5 | 2026-11-19 | Siri-Ansage: `RD_Sonderbetten_…` als „Sonder-Betten“ (saubere Aussprache statt „Sonderbeten“, ohne Doppelung) |
| 1.16.2 | 2026-11-16 | Siri-Ansage: Kurzwahl-Ziffern als Wörter mit Pausen wie im Funk („zwo, fünf, eins, drei“) – letzte Ziffer klang vorher wie eine Aufzählung |
| 1.16.1 | 2026-11-16 | Siri-Kurzbefehl 1.2: Ansage mit Kurzwahlen steht fertig in `leitstellen-index.json` (ohne Schleife/Textvergleich – Kurzwahlen kamen vorher nicht an); App erzeugt den Index im neuen Format |
| 1.16.0 | 2026-11-16 | Leitstellen in der App bearbeiten (Name, Sitz, Ort, Funkgruppen, Landkreise): gilt sofort auf dem Handy, mit GitHub-Schlüssel Hochladen von `leitstellen.json` + `leitstellen-index.json` (Siri); RD_Betten_M Kurzwahl 2511 |
| 1.15.0 | 2026-11-16 | Siri-Kurzbefehl „Aktuelle Leitstelle“ (Ansage ILS, Landkreis, Kurzwahlen Rettungsdienst/Bettenkanal) mit `leitstellen-index.json` und Generator in `kurzbefehl/`; Anleitung in den Einstellungen unter „Leitstellen“ |
| 1.14.0 | 2026-11-16 | Neue Rubrik „Leitstellen“ (aus Wissen RD 1.11.0): zuständige ILS am Standort per Landkreis (Nominatim), alle 25 ILS Bayerns nach Luftlinie, Detail mit Sitz/Landkreisen/Funkgruppen, Meldung bei Leitstellenwechsel (Einstellung, Standard an); Daten in `leitstellen.json` |
| 1.13.0 | 2026-11-15 | Mehrere Gruppen gleichzeitig auswählen: Gruppen-Knöpfe schalten an/aus, „Alle“ setzt zurück |
| 1.12.0 | 2026-11-15 | Gruppen-Knöpfe umsortieren: lange drücken, dann nach links/rechts schieben; Reihenfolge wird über den Server auf alle Handys verteilt |
| 1.11.1 | 2026-11-15 | Knopf für Farbschema oben (Auto → Hell → Dunkel), Zahnrad-Symbol für Einstellungen |
| 1.11.0 | 2026-11-15 | Farbschema Hell / Dunkel / Automatisch; Rastersymbol vor der 3-Wort-Adresse |
| 1.10.1 | 2026-11-15 | Kachel-Feinschliff: kleiner Pfeil, what3words bündig darunter, Gruppe bündig unter km |
| 1.10.0 | 2026-11-15 | Einheitliche Kacheln (feste Höhe; Name max. 2 Zeilen, Entfernung rechts oben, Gruppe + Adresse unten) |
| 1.9.2 | 2026-11-15 | Gruppen-Etikett in jeder Zielkachel |
| 1.9.1 | 2026-11-15 | Gruppen-Reiter unter „Fahrt beenden“, „Alle“ vorne, seitlich wischbar mit Verlauf als Hinweis |
| 1.9.0 | 2026-11-15 | Gruppe im Editor als Auswahlliste, „Neue Gruppe“ mit Prüfung auf gleiche/ähnliche Namen |
| 1.8.1 | 2026-11-15 | Knopf „Fahrt beenden“ oben im Kopfbereich, standardmäßig an |
| 1.8.0 | 2026-11-15 | zna.json enthält zusätzlich `index` (Name/eindeutige Wortanfänge → Waze-Link) für den Kurzbefehl „Meine Route“ |
| 1.7.3 | 2026-11-15 | Siri-Kurzbefehl heißt „Meine Route“ |
| 1.7.2 | 2026-11-15 | Siri-Kurzbefehl heißt jetzt „Route“, Frage „Welches Ziel?“ (Anleitung in der App angepasst) |
| 1.7.1 | 2026-11-12 | Mikrofon-Modus Siri-Kurzbefehl; Home-Bildschirm-App überspringt die (von Apple gesperrte) Spracherkennung |
| 1.7.0 | 2026-11-12 | Mikrofon: Live-Text im Suchfeld, Auto-Stopp nach Sprechpause, automatischer Wechsel zum Tastatur-Diktat |
| 1.6.5 | 2026-11-12 | „Extra Abstand“ vergrößert (unter den iOS-Statusleisten-Schleier) |
| 1.6.4 | 2026-11-12 | Kopfbereich und Statusleiste einheitlich schwarz (kein Rand oben) |
| 1.6.3 | 2026-11-12 | Responsive für schmale Displays/Display-Zoom, kein seitliches Überstehen |
| 1.6.2 | 2026-11-12 | Einstellung „Abstand oben“: Automatisch / Extra |
| 1.6.1 | 2026-11-12 | Layout: Kopf steht fest, nur die Liste scrollt (keine Überlappung); Statusleiste deckend; Standort bei jedem Start/Rückkehr |
| 1.6.0 | 2026-11-12 | Knopf „Fahrt beenden“ (Kurzbefehl „Blitzer Ruhe“ → Ruhemodus) |
| 1.5.2 | 2026-11-12 | Navi-Umschalter mit Doppelfunktion: gewählte App erneut antippen öffnet sie |
| 1.5.1 | 2026-11-12 | Blitzer.de-Autostart einstellbar (jedes Öffnen / 30 Min. / 3 Std.), Rückkehr aus Navi-Apps zählt nicht |
| 1.5.0 | 2026-11-12 | Option: Blitzer.de PRO beim ersten Öffnen (nach 3 h Pause) per Kurzbefehl „Warnmodus starten“ |
| 1.4.2 | 2026-11-12 | Icon-Dateien umbenannt (iOS-Cache umgehen) |
| 1.4.1 | 2026-11-12 | Neues App-Icon „Neon-Puls“ |
| 1.4.0 | 2026-11-12 | Umschalter Waze / Google Maps / Apple Karten; Hochladen in die Serverliste per GitHub-Schlüssel mit Abgleich ohne Datenverlust |
| 1.3.1 | 2026-11-12 | Kopfzeile bleibt beim Scrollen fest oben (auch unter Uhrzeit/Dynamic Island) |
| 1.3.0 | 2026-11-12 | „Zurück zur Liste“ bei Adresssuche; nach Speichern und nach Rückkehr aus Waze automatisch zur Liste; gespeicherte Adressen landen in Gruppe „Eigene“ |
| 1.2.1 | 2026-11-12 | Updates kommen sofort an (Cache-Prüfung im Service Worker) |
| 1.2.0 | 2026-11-12 | Versionsnummer in der App, Update-Hinweis bei neuer Version |
| 1.1.0 | 2026-11-12 | Serverliste `zna.json`, Adresssuche mit Sprache, Siri-Parameter `?q=` |
| 1.0.0 | 2026-11-12 | Erste Version: Ziele, Import aus what3words, Waze-Start, Entfernung |
