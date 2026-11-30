"""Erzeugt den Siri-Kurzbefehl „Route mit Here we go“ (unsigniert).

Aufruf (im Repo-Ordner):  python3 kurzbefehl/gen_route_here.py
Signieren am Mac:          bash kurzbefehl/signieren.sh "Route mit Here we go"

Ablauf – wie „Meine Route“, nur mit HERE WeGo statt Waze:
  Siri fragt „Welches Ziel?“ → Name kleingeschrieben, Satzzeichen weg → zna.json → index[Name]
  - gefunden:   Koordinaten aus dem Waze-Link ziehen → here-route://mylocation/LAT,LON,Ziel → HERE WeGo startet die Zielführung
  - unbekannt:  Adresse über Photon (OpenStreetMap, Raum München bevorzugt) suchen → here-route://… ; nichts gefunden → Ansage
"""
import os, plistlib, uuid

HIER = os.path.dirname(os.path.abspath(__file__))
NAME = "Route mit Here we go"
OBJ = "￼"
U = lambda: str(uuid.uuid4()).upper()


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


(u_ask, u_case, u_clean, u_enc, u_get, u_idx, u_val, u_ll, u_url,
 u_geo, u_feat, u_first, u_coord, u_lon, u_lat, u_url2) = (U() for _ in range(16))
G1, G2 = U(), U()
TAIL = "?ref=zna-navi&m=d"

actions = [
    act("ask", UUID=u_ask, WFAskActionPrompt="Welches Ziel?", WFInputType="Text"),
    act("text.changecase", UUID=u_case, WFCaseType="lowercase", text=tok(out(u_ask, "Provided Input"))),
    act("text.replace", UUID=u_clean, WFInput=tok(out(u_case, "Updated Text")),
        WFReplaceTextRegularExpression=True, WFReplaceTextCaseSensitive=False,
        WFReplaceTextFind=r"[.!?,]|^\s+|\s+$", WFReplaceTextReplace=""),
    act("urlencode", UUID=u_enc, WFEncodeMode="Encode", WFInput=tok(out(u_ask, "Provided Input"))),
    act("downloadurl", UUID=u_get, WFURL="https://zna.vjbackhaus.de/zna.json", WFHTTPMethod="GET"),
    act("getvalueforkey", UUID=u_idx, WFInput=att(u_get, "Contents of URL"), WFGetDictionaryValueType="Value",
        WFDictionaryKey="index"),
    act("getvalueforkey", UUID=u_val, WFInput=att(u_idx, "Dictionary Value"), WFGetDictionaryValueType="Value",
        WFDictionaryKey=tok(out(u_clean, "Updated Text"))),
    if_has_value(G1, u_val, "Dictionary Value"),
    # bekanntes Ziel: "waze://?ll=LAT,LON&navigate=yes" → "LAT,LON"
    act("text.replace", UUID=u_ll, WFInput=tok(out(u_val, "Dictionary Value")),
        WFReplaceTextRegularExpression=True, WFReplaceTextCaseSensitive=False,
        WFReplaceTextFind=r"^.*ll=([^&]+).*$", WFReplaceTextReplace="$1"),
    act("url", UUID=u_url, WFURLActionURL=tok("here-route://mylocation/", out(u_ll, "Updated Text"), ",",
                                              out(u_enc, "URL Encoded Text"), TAIL)),
    act("openurl", UUID=U(), WFInput=att(u_url, "URL")),
    act("conditional", UUID=U(), GroupingIdentifier=G1, WFControlFlowMode=1),
    # unbekanntes Ziel: Adresse suchen
    act("speaktext", UUID=U(), WFText=tok("Neues Ziel, ich suche die Adresse")),
    act("downloadurl", UUID=u_geo, WFHTTPMethod="GET",
        WFURL=tok("https://photon.komoot.io/api/?q=", out(u_enc, "URL Encoded Text"),
                  "&lang=de&limit=1&lat=48.137&lon=11.575")),
    act("getvalueforkey", UUID=u_feat, WFInput=att(u_geo, "Contents of URL"), WFGetDictionaryValueType="Value",
        WFDictionaryKey="features"),
    act("getitemfromlist", UUID=u_first, WFInput=att(u_feat, "Dictionary Value"), WFItemSpecifier="First Item"),
    act("getvalueforkey", UUID=u_coord, WFInput=att(u_first, "Item from List"), WFGetDictionaryValueType="Value",
        WFDictionaryKey="geometry.coordinates"),
    if_has_value(G2, u_coord, "Dictionary Value"),
    act("getitemfromlist", UUID=u_lon, WFInput=att(u_coord, "Dictionary Value"), WFItemSpecifier="First Item"),
    act("getitemfromlist", UUID=u_lat, WFInput=att(u_coord, "Dictionary Value"), WFItemSpecifier="Last Item"),
    act("url", UUID=u_url2, WFURLActionURL=tok("here-route://mylocation/", out(u_lat, "Item from List"), ",",
                                               out(u_lon, "Item from List"), ",", out(u_enc, "URL Encoded Text"), TAIL)),
    act("openurl", UUID=U(), WFInput=att(u_url2, "URL")),
    act("conditional", UUID=U(), GroupingIdentifier=G2, WFControlFlowMode=1),
    act("speaktext", UUID=U(), WFText=tok("Adresse nicht gefunden")),
    act("conditional", UUID=U(), GroupingIdentifier=G2, WFControlFlowMode=2),
    act("conditional", UUID=U(), GroupingIdentifier=G1, WFControlFlowMode=2),
]

wf = {
    "WFWorkflowClientVersion": "2607.0.2",
    "WFWorkflowMinimumClientVersion": 900,
    "WFWorkflowMinimumClientVersionString": "900",
    "WFWorkflowIcon": {"WFWorkflowIconStartColor": 4282601983, "WFWorkflowIconGlyphNumber": 59511},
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
    "WFWorkflowActions": actions,
}

if __name__ == "__main__":
    path = os.path.join(HIER, NAME + ".unsigned.shortcut")
    with open(path, "wb") as f:
        plistlib.dump(wf, f, fmt=plistlib.FMT_BINARY)
    back = plistlib.load(open(path, "rb"))
    print("ok:", path, "–", len(back["WFWorkflowActions"]), "Aktionen")
