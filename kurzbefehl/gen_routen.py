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
                · „Kreuzstraße 7, b München“ → „Kreuzstraße 7b, München“
                → Photon (OpenStreetMap, Raum München bevorzugt) → Koordinaten mit Punkt (nicht Dezimalkomma)
                → passt der Treffer nicht zum Gesagten (oder nichts gefunden)? → Ansage + „Bitte buchstabieren.“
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
    # „Kreuzstraße 7, b München“ / „7 B. München“ → „Kreuzstraße 7b München“ (nur direkt nach einem Straßenwort)
    (r"(" + STRASSE + r"\s*\d{1,4})\s*,?\s*([a-hA-H])\.?(?=\s*(?:,|$|\s(?:in|bei)\s|\s\d{5}\b|\s[A-ZÄÖÜ]))", "$1$2"),
    # „7b bei München“ / „7b, in München“ → „7b, München“
    (r"\b(\d{1,4}[a-hA-H]?)\s*,?\s+(?:bei|in)\s+(?=[A-ZÄÖÜ])", "$1, "),
    # „7b München“ / „7b 80331 München“ → „7b, München“
    (r"\b(\d{1,4}[a-hA-H]?)\s+(?=(?:\d{5}\s)?[A-ZÄÖÜ][a-zäöüß-]+$)", "$1, "),
]
# Adresssuche nur in Bayern (sonst landen verunglückte Eingaben in Hannover oder Berlin)
PHOTON = "&lang=de&limit=1&lat=48.137&lon=11.575&bbox=8.97,47.27,13.84,50.57"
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


# Entscheidung aus „Straße genannt§Prüfung Straße§Prüfung ohne Straße“:
# mit Straße muss die Straßenprüfung passen, ohne Straße die allgemeine Prüfung
ENTSCHEIDUNG = r"(?s)^(?:[^§]+§[^§]+§.*|§[^§]*§.+)$"


def suche(src, link, versuch):
    """Bereinigen → Photon (nur Bayern) → Prüfen → passt: Ziel ansagen + Navi-App starten.
    Passt nicht (oder nichts gefunden): im 1. Versuch ansagen und „Bitte buchstabieren.“ fragen → 2. Versuch;
    im 2. Versuch nur ansagen, nicht losfahren."""
    (u_enc, u_geo, u_feat, u_first, u_coord, u_lon, u_lat, u_lat2, u_lon2, u_url,
     u_nm, u_st, u_hn, u_ct, u_say, u_say2,
     u_has, u_cmp, u_cmpl, u_cmps, u_cmpb, u_ok,
     u_cmp2, u_cmpl2, u_cmps2, u_cmpb2, u_ok2,
     u_dec, u_dec2, u_msg, u_msg2, u_ask2) = (U() for _ in range(32))
    G = U()
    u_adr = [U() for _ in REGELN]
    acts = []
    for uid, (find, repl) in zip(u_adr, REGELN):
        acts.append(replace(uid, src, find, repl))
        src = out(uid, "Updated Text")
    adresse = src
    acts += [
        act("urlencode", UUID=u_enc, WFEncodeMode="Encode", WFInput=tok(adresse)),
        act("downloadurl", UUID=u_geo, WFHTTPMethod="GET",
            WFURL=tok("https://photon.komoot.io/api/?q=", out(u_enc, "URL Encoded Text"), PHOTON)),
        act("getvalueforkey", UUID=u_feat, WFInput=att(u_geo, "Contents of URL"), WFGetDictionaryValueType="Value",
            WFDictionaryKey="features"),
        act("getitemfromlist", UUID=u_first, WFInput=att(u_feat, "Dictionary Value"), WFItemSpecifier="First Item"),
        act("getvalueforkey", UUID=u_coord, WFInput=att(u_first, "Item from List"), WFGetDictionaryValueType="Value",
            WFDictionaryKey="geometry.coordinates"),
        act("getitemfromlist", UUID=u_lon, WFInput=att(u_coord, "Dictionary Value"), WFItemSpecifier="First Item"),
        act("getitemfromlist", UUID=u_lat, WFInput=att(u_coord, "Dictionary Value"), WFItemSpecifier="Last Item"),
        # Kurzbefehle schreibt Zahlen mit deutschem Dezimalkomma („48,1354“) – für die Links Punkt erzwingen
        replace(u_lat2, out(u_lat, "Item from List"), ",", ".", False),
        replace(u_lon2, out(u_lon, "Item from List"), ",", ".", False),
        nav_url(u_url, link, [out(u_lat2, "Updated Text"), ",", out(u_lon2, "Updated Text")], out(u_enc, "URL Encoded Text")),
    ]
    for uid, key in ((u_nm, "name"), (u_st, "street"), (u_hn, "housenumber"), (u_ct, "city")):
        acts.append(act("getvalueforkey", UUID=uid, WFInput=att(u_first, "Item from List"),
                        WFGetDictionaryValueType="Value", WFDictionaryKey="properties." + key))
    acts += [
        # gefundenes Ziel als Ansagetext
        act("gettext", UUID=u_say, WFTextActionText=tok(out(u_nm, "Dictionary Value"), " ", out(u_st, "Dictionary Value"), " ",
                                                         out(u_hn, "Dictionary Value"), ", ", out(u_ct, "Dictionary Value"))),
        replace(u_say2, out(u_say, "Text"), r"\s+(?=,)|^[\s,]+|[\s,]+$|(?<=\s)\s+", ""),
        # Prüfung 1: Straße genannt → Straße oder Name des Treffers beginnt mit denselben 4 Buchstaben
        act("text.match", UUID=u_has, WFMatchTextPattern=HAT_STRASSE, WFMatchTextCaseSensitive=True, text=tok(adresse)),
        act("gettext", UUID=u_cmp, WFTextActionText=tok(adresse, "|", out(u_st, "Dictionary Value"), "#", out(u_nm, "Dictionary Value"))),
        act("text.changecase", UUID=u_cmpl, WFCaseType="lowercase", text=tok(out(u_cmp, "Text"))),
        replace(u_cmps, out(u_cmpl, "Updated Text"), "ß", "ss"),
        replace(u_cmpb, out(u_cmps, "Updated Text"), r"[^\p{L}|#]", ""),
        act("text.match", UUID=u_ok, WFMatchTextPattern=GLEICH, WFMatchTextCaseSensitive=True, text=tok(out(u_cmpb, "Updated Text"))),
        # Prüfung 2: ohne Straße → die ersten 4 Buchstaben kommen irgendwo im Treffer vor
        act("gettext", UUID=u_cmp2, WFTextActionText=tok(adresse, "|", out(u_nm, "Dictionary Value"), " ",
                                                          out(u_st, "Dictionary Value"), " ", out(u_ct, "Dictionary Value"))),
        act("text.changecase", UUID=u_cmpl2, WFCaseType="lowercase", text=tok(out(u_cmp2, "Text"))),
        replace(u_cmps2, out(u_cmpl2, "Updated Text"), "ß", "ss"),
        replace(u_cmpb2, out(u_cmps2, "Updated Text"), r"[^\p{L}|]", ""),
        act("text.match", UUID=u_ok2, WFMatchTextPattern=GLEICH_IRGENDWO, WFMatchTextCaseSensitive=True, text=tok(out(u_cmpb2, "Updated Text"))),
        # Entscheidung (eine Stelle, damit es nur einen Erfolgs- und einen Fehlerweg gibt)
        act("gettext", UUID=u_dec, WFTextActionText=tok(out(u_has, "Matches"), "§", out(u_ok, "Matches"), "§", out(u_ok2, "Matches"))),
        act("text.match", UUID=u_dec2, WFMatchTextPattern=ENTSCHEIDUNG, WFMatchTextCaseSensitive=True, text=tok(out(u_dec, "Text"))),
        if_has_value(G, u_dec2, "Matches"),
        act("speaktext", UUID=U(), WFText=tok("Ziel: ", out(u_say2, "Updated Text"))),
        act("openurl", UUID=U(), WFInput=att(u_url, "URL")),
        act("conditional", UUID=U(), GroupingIdentifier=G, WFControlFlowMode=1),
        # passt nicht / nichts gefunden
        act("gettext", UUID=u_msg, WFTextActionText=tok("Unsicher. Gefunden wurde ", out(u_say2, "Updated Text"), ".")),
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
    (u_ask, u_enc, u_geo, u_feat, u_first, u_nm, u_st, u_hn, u_ct, u_say, u_say2,
     u_has, u_cmp, u_cmpl, u_cmps, u_cmpb, u_ok, u_rep,
     u_cmp2, u_cmpl2, u_cmps2, u_cmpb2, u_ok2) = (U() for _ in range(23))
    u_adr = [U() for _ in REGELN]
    acts = [act("ask", UUID=u_ask, WFAskActionPrompt="Welches Ziel?", WFInputType="Text")]
    src = out(u_ask, "Provided Input")
    for uid, (find, repl) in zip(u_adr, REGELN):
        acts.append(replace(uid, src, find, repl))
        src = out(uid, "Updated Text")
    adresse = src
    acts += [
        act("urlencode", UUID=u_enc, WFEncodeMode="Encode", WFInput=tok(adresse)),
        act("downloadurl", UUID=u_geo, WFHTTPMethod="GET",
            WFURL=tok("https://photon.komoot.io/api/?q=", out(u_enc, "URL Encoded Text"), PHOTON)),
        act("getvalueforkey", UUID=u_feat, WFInput=att(u_geo, "Contents of URL"), WFGetDictionaryValueType="Value",
            WFDictionaryKey="features"),
        act("getitemfromlist", UUID=u_first, WFInput=att(u_feat, "Dictionary Value"), WFItemSpecifier="First Item"),
    ]
    for uid, key in ((u_nm, "name"), (u_st, "street"), (u_hn, "housenumber"), (u_ct, "city")):
        acts.append(act("getvalueforkey", UUID=uid, WFInput=att(u_first, "Item from List"),
                        WFGetDictionaryValueType="Value", WFDictionaryKey="properties." + key))
    acts += [
        act("gettext", UUID=u_say, WFTextActionText=tok(out(u_nm, "Dictionary Value"), " ", out(u_st, "Dictionary Value"), " ",
                                                         out(u_hn, "Dictionary Value"), ", ", out(u_ct, "Dictionary Value"))),
        replace(u_say2, out(u_say, "Text"), r"\s+(?=,)|^[\s,]+|[\s,]+$|(?<=\s)\s+", ""),
        act("text.match", UUID=u_has, WFMatchTextPattern=HAT_STRASSE, WFMatchTextCaseSensitive=True, text=tok(adresse)),
        act("gettext", UUID=u_cmp, WFTextActionText=tok(adresse, "|", out(u_st, "Dictionary Value"), "#", out(u_nm, "Dictionary Value"))),
        act("text.changecase", UUID=u_cmpl, WFCaseType="lowercase", text=tok(out(u_cmp, "Text"))),
        replace(u_cmps, out(u_cmpl, "Updated Text"), "ß", "ss"),
        replace(u_cmpb, out(u_cmps, "Updated Text"), r"[^\p{L}|#]", ""),
        act("text.match", UUID=u_ok, WFMatchTextPattern=GLEICH, WFMatchTextCaseSensitive=True, text=tok(out(u_cmpb, "Updated Text"))),
        act("gettext", UUID=u_cmp2, WFTextActionText=tok(adresse, "|", out(u_nm, "Dictionary Value"), " ",
                                                          out(u_st, "Dictionary Value"), " ", out(u_ct, "Dictionary Value"))),
        act("text.changecase", UUID=u_cmpl2, WFCaseType="lowercase", text=tok(out(u_cmp2, "Text"))),
        replace(u_cmps2, out(u_cmpl2, "Updated Text"), "ß", "ss"),
        replace(u_cmpb2, out(u_cmps2, "Updated Text"), r"[^\p{L}|]", ""),
        act("text.match", UUID=u_ok2, WFMatchTextPattern=GLEICH_IRGENDWO, WFMatchTextCaseSensitive=True, text=tok(out(u_cmpb2, "Updated Text"))),
        act("gettext", UUID=u_rep, WFTextActionText=tok(
            "Gehört: ", out(u_ask, "Provided Input"),
            "\nBereinigt: ", adresse,
            "\nGefunden: ", out(u_say2, "Updated Text"),
            "\nStraße genannt: ", out(u_has, "Matches"),
            "\nPrüfung Straße (leer = passt nicht): ", out(u_ok, "Matches"),
            "\nPrüfung ohne Straße (leer = passt nicht): ", out(u_ok2, "Matches"))),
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
