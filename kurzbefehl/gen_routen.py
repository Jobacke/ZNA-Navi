"""Erzeugt die vier Siri-Kurzbefehle „Route mit …“ (unsigniert) – gleiche Logik für alle Navi-Apps.

Aufruf (im Repo-Ordner):  python3 kurzbefehl/gen_routen.py
Prüfen der Adress-Regeln: python3 kurzbefehl/test_routen.py   (echte ICU-Regex wie in Kurzbefehle)
Signieren am Mac:          bash kurzbefehl/signieren.sh            (alle)
                           bash kurzbefehl/signieren.sh "Route mit Waze"   (nur einer)

Ablauf:
  Siri fragt „Welches Ziel?“ → Name kleingeschrieben, Satzzeichen weg → zna.json → index[Name]
  - gefunden:   Koordinaten aus dem Waze-Link ziehen → Navi-App startet die Zielführung
  - unbekannt:  gesprochene Adresse bereinigen:
                · Buchstabieren: „buchstabiert Siegfried Österreich Ludwig Theodor Ludwig Straße 10“ → „SÖLTL Straße 10“
                  (jedes Wort zählt mit seinem Anfangsbuchstaben; ohne Signalwort ab 3 Funkalphabet-Wörtern)
                · „Kreuzstraße 7, b München“ / „7 Berta“ / „7 Be“ → „Kreuzstraße 7b, München“
                · „Hauptstraße drei Neubiberg“ → „Hauptstraße 3, Neubiberg“
                → ohne Ort: „, München“ anhängen → Nominatim (OpenStreetMap, nur Bayern) → Koordinaten mit Punkt
                → passt der Treffer nicht zum Gesagten (Straße, Ort, Hausnummer, Bayern – oder nichts gefunden)? → Ansage + „Bitte buchstabieren.“
                  → zweiter Versuch mit derselben Prüfung; passt auch der nicht → Ansage, keine Navigation
                → sonst Ziel ansagen und Navi-App starten
"""
import os, plistlib, uuid

HIER = os.path.dirname(os.path.abspath(__file__))
OBJ = "￼"
U = lambda: str(uuid.uuid4()).upper()

# Name → (Link mit LAT,LON als Platzhalter; Name des Ziels wird nur bei HERE gebraucht)
APPS = {
    "Route mit Waze":       ("waze://?ll={LL}&navigate=yes", 4282601983),
    "Route mit Google":     ("comgooglemaps://?daddr={LL}&directionsmode=driving", 4292093695),
    "Route mit Karte":      ("maps://?daddr={LL}&dirflg=d", 4271458815),
    "Route mit Here we go": ("here-route://mylocation/{LL},{NAME}?ref=zna-navi&m=d", 4282601983),
}

# Adress-Bereinigung (ICU-Regex wie in Kurzbefehle; gleiche Regeln wie cleanSpoken() in index.html)
# Geprüft mit der echten ICU-Engine: python3 kurzbefehl/test_routen.py
STRASSE = r"(?i:stra(?:ß|ss)e|str\.|weg|platz|allee|gasse|ring|damm|ufer|steig|anger|markt|park|brücke|bogen|zeile|leite|graben|hof)"
ENDUNG = r"(?i:stra(?:ß|ss)e|weg|platz|allee|gasse)"          # darf direkt an ein Wort angehängt sein („Ludwigstraße“)
TRENN = r"[\s,.;:–⁂-]"                                      # Trenner zwischen Buchstabierwörtern (⁂ = Start-Marke)
# Funkalphabet (klassisch + gängige Varianten) – „Eszett“ wird vorher zu „ß“
ALPHA = (r"(?i:Anton|Berta|Bertha|Cäsar|Caesar|Charlotte|Dora|Emil|Friedrich|Fritz|Gustav|Heinrich|Ida|Julius|Jakob"
         r"|Kaufmann|Konrad|Ludwig|Martha|Marta|Nordpol|Otto|Paula|Quelle|Richard|Siegfried|Samuel|Schule|Theodor"
         r"|Ulrich|Viktor|Wilhelm|Xanthippe|Ypsilon|Zacharias|Zeppelin|Ärger|Ökonom|Österreich|Übermut|Übel|ß)")
# Buchstabieren: nach „buchstabiert“ (bzw. ab der ⁂-Marke) wird jedes Wort zu seinem Anfangsbuchstaben („Sch…“ → Sch),
# bis zu einem Straßenwort, einer Zahl, „in“/„bei“ oder dem Ende. \G setzt direkt am vorigen Treffer fort.
BUCHSTABIEREN = (r"(?:(?i:(?:ich\s+)?buch\s?stab\p{L}*)|⁂|\G(?!^))" + TRENN + r"*"
                 r"(?!" + STRASSE + r"(?!\p{L})|\d|⁋|(?i:in|bei)(?!\p{L})|$)"
                 r"(?:(?i:(sch))|(\p{L}))\p{L}*?(?=" + ENDUNG + r"(?!\p{L})|[^\p{L}]|$)")
NACH_BUCHSTABE = r"(?=\s*(?:,|$|\s(?:in|bei)\s|\s\d{5}\b|\s[A-ZÄÖÜ]))"   # danach: Komma, Ende, Ort oder PLZ
ZAHLWORTE = [("eins", "1"), ("zwei|zwo", "2"), ("drei", "3"), ("vier", "4"), ("fünf", "5"), ("sechs", "6"),
             ("sieben", "7"), ("acht", "8"), ("neun", "9"), ("zehn", "10"), ("elf", "11"), ("zwölf", "12"),
             ("dreizehn", "13"), ("vierzehn", "14"), ("fünfzehn", "15"), ("sechzehn", "16"), ("siebzehn", "17"),
             ("achtzehn", "18"), ("neunzehn", "19"), ("zwanzig", "20")]
REGELN = [
    # Schlusspunkt/-zeichen weg
    (r"[.!?…]+\s*$", ""),
    # „Eszett“ → „ß“
    (r"(?i:\beszett\b)", "ß"),
    # mit Signalwort: „buchstabiert Siegfried Österreich Ludwig Theodor Ludwig Straße 10“ → „SÖLTL Straße 10“
    (BUCHSTABIEREN, "$1$2"),
    # ohne Signalwort: ab 3 Funkalphabet-Wörtern hintereinander markieren (⁂ … ⁋) …
    (r"(?<![\p{L}\d])(" + ALPHA + r"(?:" + TRENN + r"+" + ALPHA + r"){2,})(?=" + ENDUNG + r"(?!\p{L})|[^\p{L}]|$)", "⁂$1⁋"),
    # … und genauso umwandeln
    (BUCHSTABIEREN, "$1$2"),
    (r"\s*⁋", ""),
    (r"⁂", ""),
    # Hausnummer als Wort: „Hauptstraße drei Neubiberg“ → „Hauptstraße 3 Neubiberg“ (eins–zwanzig, nur direkt nach einem Straßenwort)
    *[(r"(?<=" + STRASSE + r"\s{0,3})(?i:" + w + r")(?!\p{L})", z) for w, z in ZAHLWORTE],
    # Hausnummer-Buchstabe als Wort: „Kreuzstraße 7 Be München“ / „7 Berta“ → „7b“ (Buchstaben a–h)
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Anton|Ah)\.?" + NACH_BUCHSTABE, "$1a"),
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Berta|Bertha|Bee|Beh|Be)\.?" + NACH_BUCHSTABE, "$1b"),
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Cäsar|Caesar|Charlotte|Zeh|Ce)\.?" + NACH_BUCHSTABE, "$1c"),
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Dora|Dee|Deh|De)\.?" + NACH_BUCHSTABE, "$1d"),
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Emil|Eh)\.?" + NACH_BUCHSTABE, "$1e"),
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Friedrich|Fritz|Eff|Ef)\.?" + NACH_BUCHSTABE, "$1f"),
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Gustav|Geh|Gee|Ge)\.?" + NACH_BUCHSTABE, "$1g"),
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*(?i:Heinrich|Hah|Ha)\.?" + NACH_BUCHSTABE, "$1h"),
    # „Kreuzstraße 7, b München“ / „7 B. München“ → „Kreuzstraße 7b München“ (nur direkt nach einem Straßenwort)
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*([a-hA-H])\.?" + NACH_BUCHSTABE, "$1$2"),
    # „7b bei München“ / „7b, in München“ → „7b, München“
    (r"\b(\d{1,4}[a-hA-H]?)\s*,?\s+(?:bei|in)\s+(?=[A-ZÄÖÜ])", "$1, "),
    # „7b München“ / „7b 80331 München“ → „7b, München“
    (r"\b(\d{1,4}[a-hA-H]?)\s+(?=(?:\d{5}\s)?[A-ZÄÖÜ][a-zäöüß-]+$)", "$1, "),
]
# Adresssuche: Nominatim (OpenStreetMap) – trifft Hausnummern und Orte deutlich genauer als Photon
# („Hauptstraße 3, Neubiberg“ → Hauptstraße 3 statt Rewe/Äußere Hauptstraße; „Kreuzstraße 7, München“ → München statt Kirchheim).
# Nur Treffer in Bayern; alle Wörter müssen passen. Ohne Ortsangabe wird in München gesucht.
NOMINATIM = ("https://nominatim.openstreetmap.org/search?q=",
             "&format=geojson&addressdetails=1&limit=1&countrycodes=de&accept-language=de&bounded=1&viewbox=9.8,50.6,13.9,47.2")
KENNUNG = "ZNA-Navi-Kurzbefehl (https://zna.vjbackhaus.de)"   # Nominatim verlangt eine erkennbare Kennung
OHNE_ORT = (r"^([^,]+)$", "$1, München")
# Plausibilität: Wurde eine Straße genannt, müssen die ersten 4 Buchstaben zur gefundenen Straße passen
HAT_STRASSE = r"(?i:stra(?:ß|ss)e|str\.|weg|platz|allee|gasse|ring|damm|ufer|steig|anger|bogen|zeile|leite|graben)(?!\p{L})"
GLEICH = r"^(\p{L}{4})[^|]*\|(?:\1|[^#]*#\1)"      # Text „Eingabe|Straße#Name“: Straße oder Name beginnt gleich
# ohne Straßenwort (Klinik, Ort, Buchstabiertes ohne „Straße“): die ersten 4 Buchstaben müssen irgendwo im Treffer vorkommen
GLEICH_IRGENDWO = r"^(\p{L}{4})[^|]*\|.*\1"


def out(uid, name):
    return {"Type": "ActionOutput", "OutputUUID": uid, "OutputName": name}


def att(uid, name):
    return {"Value": out(uid, name), "WFSerializationType": "WFTextTokenAttachment"}


def tok(*parts):
    """Text aus Stücken: str = fester Text, dict = Variable (ActionOutput)."""
    s, atts = "", {}
    for p in parts:
        if isinstance(p, str):
            s += p
        else:
            atts[f"{{{len(s.encode('utf-16-le')) // 2}, 1}}"] = p
            s += OBJ
    v = {"string": s}
    if atts:
        v["attachmentsByRange"] = atts
    return {"Value": v, "WFSerializationType": "WFTextTokenString"}


def act(i, **p):
    return {"WFWorkflowActionIdentifier": "is.workflow.actions." + i, "WFWorkflowActionParameters": p}


def if_has_value(group, uid, name):
    return act("conditional", UUID=U(), GroupingIdentifier=group, WFControlFlowMode=0, WFCondition=100,
               WFInput={"Type": "Variable", "Variable": att(uid, name)})


def replace(uid, src, find, repl, case_sensitive=True):
    return act("text.replace", UUID=uid, WFInput=tok(src), WFReplaceTextRegularExpression=True,
               WFReplaceTextCaseSensitive=case_sensitive, WFReplaceTextFind=find, WFReplaceTextReplace=repl)


def nav_url(uid, link, ll_parts, name_tok):
    """Link-Vorlage → URL-Aktion; {LL} = Koordinaten-Teile, {NAME} = codierter Zielname."""
    vor, rest = link.split("{LL}")
    parts = [vor, *ll_parts]
    if "{NAME}" in rest:
        a, b = rest.split("{NAME}")
        parts += [a, name_tok, b]
    else:
        parts.append(rest)
    return act("url", UUID=uid, WFURLActionURL=tok(*parts))


# Ort: Text „eingabe|city#town#village#name“ (klein, ß→ss). Ohne Komma in der Eingabe passt es immer,
# sonst muss einer der gefundenen Orte (oder der Name) mit den ersten 4 Buchstaben des genannten Orts beginnen
# („münc“ passt nicht zu „kirchheim bei münchen“ oder „grafing bei münchen“)
ORT = r"^[^,|]*\||,\s*(?:\d{5}\s+)?(\p{L}{4})[^,|]*\|(?:[^#]*#)*\1"
LAND = r"(?i)^(?:bayern|bavaria)$"
# Entscheidung aus „Straße genannt§Prüfung Straße§Prüfung ohne Straße§Ort§Land“:
# mit Straße muss die Straßenprüfung passen, ohne Straße die allgemeine; Ort und Land müssen immer passen
ENTSCHEIDUNG = r"(?s)^(?:[^§]+§[^§]+§[^§]*|§[^§]*§[^§]+)§[^§]+§[^§]+§[^§]+$"
# Hausnummer: Text „eingabe|gefundene Hausnummer“. Passt, wenn keine Hausnummer genannt wurde oder die Zahl gleich ist
# (Buchstabe egal: 7b ~ 7). „Hauptstraße 3“ → Neubiberger Hof, Hauptstraße 2 → passt nicht;
# Treffer ohne Hausnummer (nur die Straße, z. B. „Seidlstraße“ statt „Söltlstraße 40“) → passt nicht
HAUSNR = (r"^(?:(?![^|]*" + STRASSE + r"\s*\d)[^|]*\||[^|]*?" + STRASSE
          + r"\s*(\d{1,4})(?!\d)[^|]*\|\1(?!\d))")


def pruefen(adresse, nm, st, hn, ort_pruef, ort_say, land):
    """Plausibilitätsprüfung als Aktionen (Bausteine = Variablen aus der Suche).
    Liefert (Aktionen, UUID der Entscheidung, Teilergebnisse für die Anzeige)."""
    (u_has, u_cmp, u_cmpl, u_cmps, u_cmpb, u_ok, u_cmp2, u_cmpl2, u_cmps2, u_cmpb2, u_ok2,
     u_ort, u_ortl, u_orts, u_ortok, u_landok, u_hnt, u_hnok, u_dec, u_dec2) = (U() for _ in range(20))
    acts = [
        # Straße genannt → Straße oder Name des Treffers beginnt mit denselben 4 Buchstaben
        act("text.match", UUID=u_has, WFMatchTextPattern=HAT_STRASSE, WFMatchTextCaseSensitive=True, text=tok(adresse)),
        act("gettext", UUID=u_cmp, WFTextActionText=tok(adresse, "|", st, "#", nm)),
        act("text.changecase", UUID=u_cmpl, WFCaseType="lowercase", text=tok(out(u_cmp, "Text"))),
        replace(u_cmps, out(u_cmpl, "Updated Text"), "ß", "ss"),
        replace(u_cmpb, out(u_cmps, "Updated Text"), r"[^\p{L}|#]", ""),
        act("text.match", UUID=u_ok, WFMatchTextPattern=GLEICH, WFMatchTextCaseSensitive=True, text=tok(out(u_cmpb, "Updated Text"))),
        # ohne Straße → die ersten 4 Buchstaben kommen irgendwo im Treffer vor
        act("gettext", UUID=u_cmp2, WFTextActionText=tok(adresse, "|", nm, " ", st, " ", ort_say)),
        act("text.changecase", UUID=u_cmpl2, WFCaseType="lowercase", text=tok(out(u_cmp2, "Text"))),
        replace(u_cmps2, out(u_cmpl2, "Updated Text"), "ß", "ss"),
        replace(u_cmpb2, out(u_cmps2, "Updated Text"), r"[^\p{L}|]", ""),
        act("text.match", UUID=u_ok2, WFMatchTextPattern=GLEICH_IRGENDWO, WFMatchTextCaseSensitive=True, text=tok(out(u_cmpb2, "Updated Text"))),
        # genannter Ort passt zu einem der gefundenen Orte
        act("gettext", UUID=u_ort, WFTextActionText=tok(adresse, "|", ort_pruef, "#", nm)),
        act("text.changecase", UUID=u_ortl, WFCaseType="lowercase", text=tok(out(u_ort, "Text"))),
        replace(u_orts, out(u_ortl, "Updated Text"), "ß", "ss"),
        act("text.match", UUID=u_ortok, WFMatchTextPattern=ORT, WFMatchTextCaseSensitive=True, text=tok(out(u_orts, "Updated Text"))),
        # Treffer liegt in Bayern
        act("text.match", UUID=u_landok, WFMatchTextPattern=LAND, WFMatchTextCaseSensitive=True, text=tok(land)),
        # genannte Hausnummer passt zur gefundenen
        act("gettext", UUID=u_hnt, WFTextActionText=tok(adresse, "|", hn)),
        act("text.match", UUID=u_hnok, WFMatchTextPattern=HAUSNR, WFMatchTextCaseSensitive=True, text=tok(out(u_hnt, "Text"))),
        # Entscheidung (eine Stelle → ein Erfolgs- und ein Fehlerweg)
        act("gettext", UUID=u_dec, WFTextActionText=tok(out(u_has, "Matches"), "§", out(u_ok, "Matches"), "§", out(u_ok2, "Matches"),
                                                         "§", out(u_ortok, "Matches"), "§", out(u_landok, "Matches"),
                                                         "§", out(u_hnok, "Matches"))),
        act("text.match", UUID=u_dec2, WFMatchTextPattern=ENTSCHEIDUNG, WFMatchTextCaseSensitive=True, text=tok(out(u_dec, "Text"))),
    ]
    teile = {"has": u_has, "ok": u_ok, "ok2": u_ok2, "ort": u_ortok, "land": u_landok, "hn": u_hnok, "dec": u_dec2}
    return acts, u_dec2, teile


def geosuche(src):
    """Bereinigen → (ohne Ort: „, München“) → Nominatim → erster Treffer, seine Teile und der Ansagetext.
    Liefert (Aktionen, Bausteine)."""
    (u_def, u_enc, u_geo, u_feat, u_first, u_nm, u_st, u_hn, u_ci, u_to, u_vi, u_land,
     u_orte, u_ort1, u_ort2, u_say, u_say1, u_say2) = (U() for _ in range(18))
    acts = []
    for find, repl in REGELN:
        uid = U()
        acts.append(replace(uid, src, find, repl))
        src = out(uid, "Updated Text")
    acts.append(replace(u_def, src, *OHNE_ORT))
    adresse = out(u_def, "Updated Text")
    acts += [
        act("urlencode", UUID=u_enc, WFEncodeMode="Encode", WFInput=tok(adresse)),
        act("downloadurl", UUID=u_geo, WFHTTPMethod="GET", ShowHeaders=True,
            WFURL=tok(NOMINATIM[0], out(u_enc, "URL Encoded Text"), NOMINATIM[1]),
            WFHTTPHeaders={"Value": {"WFDictionaryFieldValueItems": [
                {"WFItemType": 0, "WFKey": tok("User-Agent"), "WFValue": tok(KENNUNG)}]},
                "WFSerializationType": "WFDictionaryFieldValue"}),
        act("getvalueforkey", UUID=u_feat, WFInput=att(u_geo, "Contents of URL"), WFGetDictionaryValueType="Value",
            WFDictionaryKey="features"),
        act("getitemfromlist", UUID=u_first, WFInput=att(u_feat, "Dictionary Value"), WFItemSpecifier="First Item"),
    ]
    for uid, key in ((u_nm, "name"), (u_st, "address.road"), (u_hn, "address.house_number"), (u_ci, "address.city"),
                     (u_to, "address.town"), (u_vi, "address.village"), (u_land, "address.state")):
        acts.append(act("getvalueforkey", UUID=uid, WFInput=att(u_first, "Item from List"),
                        WFGetDictionaryValueType="Value", WFDictionaryKey="properties." + key))
    dv = lambda u: out(u, "Dictionary Value")
    acts += [
        # Orte „city#town#village“ (zum Prüfen) und lesbar „Neubiberg“ / „Grafing bei München, Unterelkofen“ (zum Ansagen)
        act("gettext", UUID=u_orte, WFTextActionText=tok(dv(u_ci), "#", dv(u_to), "#", dv(u_vi))),
        replace(u_ort1, out(u_orte, "Text"), r"^#+|#+$", ""),
        replace(u_ort2, out(u_ort1, "Updated Text"), r"#+", ", "),
        # gefundenes Ziel als Ansagetext
        act("gettext", UUID=u_say, WFTextActionText=tok(dv(u_nm), " ", dv(u_st), " ", dv(u_hn), ", ", out(u_ort2, "Updated Text"))),
        replace(u_say1, out(u_say, "Text"), r"\s+(?=,)|^[\s,]+|[\s,]+$|(?<=\s)\s+", ""),
        # Name = Straße (reiner Straßentreffer): „Seidlstraße Seidlstraße, München“ → „Seidlstraße, München“
        replace(u_say2, out(u_say1, "Updated Text"), r"^([^,]+?) \1(?=[ ,]|$)", "$1"),
    ]
    teile = {"adresse": adresse, "enc": out(u_enc, "URL Encoded Text"), "first": u_first, "nm": dv(u_nm), "st": dv(u_st),
             "hn": dv(u_hn), "ort_pruef": out(u_orte, "Text"), "ort_say": out(u_ort2, "Updated Text"), "land": dv(u_land),
             "say": out(u_say2, "Updated Text")}
    return acts, teile


def suche(src, link, versuch):
    """Bereinigen → Nominatim (nur Bayern) → Prüfen → passt: Ziel ansagen + Navi-App starten.
    Passt nicht (oder nichts gefunden): im 1. Versuch ansagen und „Bitte buchstabieren.“ fragen → 2. Versuch;
    im 2. Versuch nur ansagen, nicht losfahren."""
    (u_coord, u_lon, u_lat, u_lat2, u_lon2, u_url, u_msg, u_msg2, u_ask2) = (U() for _ in range(9))
    G = U()
    acts, t = geosuche(src)
    acts += [
        act("getvalueforkey", UUID=u_coord, WFInput=att(t["first"], "Item from List"), WFGetDictionaryValueType="Value",
            WFDictionaryKey="geometry.coordinates"),
        act("getitemfromlist", UUID=u_lon, WFInput=att(u_coord, "Dictionary Value"), WFItemSpecifier="First Item"),
        act("getitemfromlist", UUID=u_lat, WFInput=att(u_coord, "Dictionary Value"), WFItemSpecifier="Last Item"),
        # Kurzbefehle schreibt Zahlen mit deutschem Dezimalkomma („48,1354“) – für die Links Punkt erzwingen
        replace(u_lat2, out(u_lat, "Item from List"), ",", ".", False),
        replace(u_lon2, out(u_lon, "Item from List"), ",", ".", False),
        nav_url(u_url, link, [out(u_lat2, "Updated Text"), ",", out(u_lon2, "Updated Text")], t["enc"]),
    ]
    pruef, u_dec2, _ = pruefen(t["adresse"], t["nm"], t["st"], t["hn"], t["ort_pruef"], t["ort_say"], t["land"])
    acts += [
        *pruef,
        if_has_value(G, u_dec2, "Matches"),
        act("speaktext", UUID=U(), WFText=tok("Ziel: ", t["say"])),
        act("openurl", UUID=U(), WFInput=att(u_url, "URL")),
        act("conditional", UUID=U(), GroupingIdentifier=G, WFControlFlowMode=1),
        # passt nicht / nichts gefunden
        act("gettext", UUID=u_msg, WFTextActionText=tok("Unsicher. Gefunden wurde ", t["say"], ".")),
        replace(u_msg2, out(u_msg, "Text"), r"^Unsicher\. Gefunden wurde \.$", "Adresse nicht gefunden."),
    ]
    if versuch == 1:
        acts += [
            act("speaktext", UUID=U(), WFText=tok(out(u_msg2, "Updated Text"))),
            act("ask", UUID=u_ask2, WFAskActionPrompt="Bitte buchstabieren.", WFInputType="Text"),
            *suche(out(u_ask2, "Provided Input"), link, 2),
        ]
    else:
        acts.append(act("speaktext", UUID=U(), WFText=tok(out(u_msg2, "Updated Text"), " Bitte die Adresse in der App eingeben.")))
    acts.append(act("conditional", UUID=U(), GroupingIdentifier=G, WFControlFlowMode=2))
    return acts


def build(link):
    (u_ask, u_case, u_clean, u_get, u_idx, u_val, u_ll, u_enc, u_url) = (U() for _ in range(9))
    G1 = U()
    return [
        act("ask", UUID=u_ask, WFAskActionPrompt="Welches Ziel?", WFInputType="Text"),
        # Schlüssel für die Zielliste: klein, ohne Satzzeichen
        act("text.changecase", UUID=u_case, WFCaseType="lowercase", text=tok(out(u_ask, "Provided Input"))),
        replace(u_clean, out(u_case, "Updated Text"), r"[.!?,]|^\s+|\s+$", "", False),
        act("downloadurl", UUID=u_get, WFURL="https://zna.vjbackhaus.de/zna.json", WFHTTPMethod="GET"),
        act("getvalueforkey", UUID=u_idx, WFInput=att(u_get, "Contents of URL"), WFGetDictionaryValueType="Value",
            WFDictionaryKey="index"),
        act("getvalueforkey", UUID=u_val, WFInput=att(u_idx, "Dictionary Value"), WFGetDictionaryValueType="Value",
            WFDictionaryKey=tok(out(u_clean, "Updated Text"))),
        if_has_value(G1, u_val, "Dictionary Value"),
        # bekanntes Ziel: "waze://?ll=LAT,LON&navigate=yes" → "LAT,LON"
        replace(u_ll, out(u_val, "Dictionary Value"), r"^.*ll=([^&]+).*$", "$1", False),
        act("urlencode", UUID=u_enc, WFEncodeMode="Encode", WFInput=tok(out(u_ask, "Provided Input"))),
        nav_url(u_url, link, [out(u_ll, "Updated Text")], out(u_enc, "URL Encoded Text")),
        act("openurl", UUID=U(), WFInput=att(u_url, "URL")),
        act("conditional", UUID=U(), GroupingIdentifier=G1, WFControlFlowMode=1),
        # unbekanntes Ziel: Adresse suchen, prüfen, ggf. einmal buchstabieren lassen
        *suche(out(u_ask, "Provided Input"), link, 1),
        act("conditional", UUID=U(), GroupingIdentifier=G1, WFControlFlowMode=2),
    ]


def build_test():
    """„Route mit Test“: gleiche Bereinigung, Suche und Prüfung wie „Route mit …“, startet aber keine Navigation,
    sondern zeigt Gehörtes, Bereinigtes, Treffer und Prüfung an (und legt den Text in die Zwischenablage)."""
    u_ask, u_rep = U(), U()
    acts = [act("ask", UUID=u_ask, WFAskActionPrompt="Welches Ziel?", WFInputType="Text")]
    such, t = geosuche(out(u_ask, "Provided Input"))
    pruef, u_dec2, p = pruefen(t["adresse"], t["nm"], t["st"], t["hn"], t["ort_pruef"], t["ort_say"], t["land"])
    acts += [
        *such,
        *pruef,
        act("gettext", UUID=u_rep, WFTextActionText=tok(
            "Gehört: ", out(u_ask, "Provided Input"),
            "\nGesucht: ", t["adresse"],
            "\nGefunden: ", t["say"], " (", t["land"], ")",
            "\nStraße genannt: ", out(p["has"], "Matches"),
            "\nPrüfung Straße: ", out(p["ok"], "Matches"),
            "\nPrüfung ohne Straße: ", out(p["ok2"], "Matches"),
            "\nPrüfung Ort: ", out(p["ort"], "Matches"),
            "\nPrüfung Land: ", out(p["land"], "Matches"),
            "\nPrüfung Hausnummer: ", out(p["hn"], "Matches"),
            "\nERGEBNIS (leer = Rückfrage): ", out(p["dec"], "Matches"))),
        act("setclipboard", UUID=U(), WFInput=att(u_rep, "Text")),
        act("showresult", UUID=U(), Text=tok(out(u_rep, "Text"))),
    ]
    return acts


def workflow(acts, color):
    return {
        "WFWorkflowClientVersion": "2607.0.2",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {"WFWorkflowIconStartColor": color, "WFWorkflowIconGlyphNumber": 59511},
        "WFWorkflowImportQuestions": [],
        "WFWorkflowTypes": [],
        "WFQuickActionSurfaces": [],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowHasOutputFallback": False,
        "WFWorkflowInputContentItemClasses": [
            "WFAppContentItem", "WFAppStoreAppContentItem", "WFArticleContentItem", "WFContactContentItem",
            "WFDateContentItem", "WFEmailAddressContentItem", "WFFolderContentItem", "WFGenericFileContentItem",
            "WFImageContentItem", "WFiTunesProductContentItem", "WFLocationContentItem", "WFDCMapsLinkContentItem",
            "WFAVAssetContentItem", "WFPDFContentItem", "WFPhoneNumberContentItem", "WFRichTextContentItem",
            "WFSafariWebPageContentItem", "WFStringContentItem", "WFURLContentItem"],
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowActions": acts,
    }


if __name__ == "__main__":
    for name, (link, color) in APPS.items():
        path = os.path.join(HIER, name + ".unsigned.shortcut")
        with open(path, "wb") as f:
            plistlib.dump(workflow(build(link), color), f, fmt=plistlib.FMT_BINARY)
        back = plistlib.load(open(path, "rb"))
        print("ok:", name, "–", len(back["WFWorkflowActions"]), "Aktionen")
    path = os.path.join(HIER, "Route mit Test.unsigned.shortcut")
    with open(path, "wb") as f:
        plistlib.dump(workflow(build_test(), 4294951175), f, fmt=plistlib.FMT_BINARY)
    print("ok: Route mit Test –", len(plistlib.load(open(path, "rb"))["WFWorkflowActions"]), "Aktionen (nur zum Prüfen)")
