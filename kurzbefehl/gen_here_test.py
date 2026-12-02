"""Erzeugt den Test-Kurzbefehl „HERE CarPlay Test“ mit 7 verschiedenen HERE-WeGo-Linkformaten.

Aufruf:    python3 kurzbefehl/gen_here_test.py
Signieren: bash kurzbefehl/signieren.sh "HERE CarPlay Test"
"""
import os, plistlib, uuid

HIER = os.path.dirname(os.path.abspath(__file__))
U = lambda: str(uuid.uuid4()).upper()

# Testziel: Klinikum Harlaching (aus zna.json)
LAT, LON, NAME = "48.086446", "11.556827", "Harlaching"

VARIANTEN = [
    ("1: share.here.com/r/mylocation/ (Name)",
     f"https://share.here.com/r/mylocation/{LAT},{LON},{NAME}?m=d"),
    ("2: share.here.com/r/mylocation/ (Koord.)",
     f"https://share.here.com/r/mylocation/{LAT},{LON}?m=d"),
    ("3: share.here.com/r/ (ohne mylocation)",
     f"https://share.here.com/r/{LAT},{LON},{NAME}?m=d"),
    ("4: wego.here.com/g/ (Universal-Link)",
     f"https://wego.here.com/g/mylocation/{LAT},{LON},{NAME}?m=d"),
    ("5: wego.here.com/directions/drive/",
     f"https://wego.here.com/directions/drive/mylocation/{NAME}:{LAT},{LON}"),
    ("6: wego://route/ (v4 App-Schema)",
     f"wego://route/mylocation/{LAT},{LON},{NAME}?m=d"),
    ("7: here-route:// (minimal, ohne Name)",
     f"here-route://mylocation/{LAT},{LON}?m=d"),
]


def act(i, **p):
    return {"WFWorkflowActionIdentifier": "is.workflow.actions." + i, "WFWorkflowActionParameters": p}


def build():
    grp = U()
    acts = [
        act("comment", WFCommentActionText=(
            "HERE CarPlay Test (ZNA-Navi)\n"
            "Prüft 7 verschiedene Link-Formate für HERE WeGo mit Ziel Harlaching (48.086446, 11.556827).\n"
            "Bei verbundenem CarPlay (Chigee AIO-6 Max) testen, ob eine Variante die Route bzw. „Los“ direkt auf dem CarPlay-Display öffnet."
        )),
        act("choosefrommenu",
            GroupingIdentifier=grp,
            WFControlFlowMode=0,
            WFMenuPrompt="HERE WeGo CarPlay-Test (Ziel: Harlaching) – Variante wählen:",
            WFMenuItems=[label for label, _ in VARIANTEN]),
    ]
    for label, url in VARIANTEN:
        u_url = U()
        acts += [
            act("choosefrommenu", GroupingIdentifier=grp, WFControlFlowMode=1, WFMenuItemTitle=label),
            act("url", UUID=u_url, WFURLActionURL=url),
            act("openurl", UUID=U(), WFInput={
                "Value": {"OutputName": "URL", "OutputUUID": u_url, "Type": "ActionOutput"},
                "WFSerializationType": "WFTextTokenAttachment",
            }),
        ]
    acts.append(act("choosefrommenu", GroupingIdentifier=grp, WFControlFlowMode=2))
    return acts


def workflow(acts):
    return {
        "WFWorkflowClientVersion": "2607.0.2",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {"WFWorkflowIconStartColor": 4282601983, "WFWorkflowIconGlyphNumber": 59511},
        "WFWorkflowImportQuestions": [],
        "WFWorkflowTypes": [],
        "WFQuickActionSurfaces": [],
        "WFWorkflowHasShortcutInputVariables": False,
        "WFWorkflowHasOutputFallback": False,
        "WFWorkflowInputContentItemClasses": ["WFStringContentItem", "WFURLContentItem"],
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowActions": acts,
    }


if __name__ == "__main__":
    out_path = os.path.join(HIER, "HERE CarPlay Test.unsigned.shortcut")
    with open(out_path, "wb") as f:
        plistlib.dump(workflow(build()), f, fmt=plistlib.FMT_BINARY)
    back = plistlib.load(open(out_path, "rb"))
    print("ok: HERE CarPlay Test –", len(back["WFWorkflowActions"]), "Aktionen,", len(VARIANTEN), "Varianten")
