"""Prüft die Adress-Regeln der Kurzbefehle „Route mit …“ mit der echten ICU-Regex-Engine
(dieselbe wie in Kurzbefehle). Läuft am Mac (libicucore) und unter Linux (libicui18n).

Aufruf im Repo-Ordner:  python3 kurzbefehl/test_routen.py
"""
import ctypes, glob, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_routen import REGELN, HAT_STRASSE, GLEICH, GLEICH_IRGENDWO, ENTSCHEIDUNG, ORT, LAND, HAUSNR, OHNE_ORT  # noqa: E402


def _lade():
    if sys.platform == 'darwin':
        return ctypes.CDLL('/usr/lib/libicucore.dylib'), ''
    for p in sorted(glob.glob('/usr/lib/*/libicui18n.so.*')) + sorted(glob.glob('/usr/lib/libicui18n.so.*')):
        v = p.rsplit('.so.', 1)[1].split('.')[0]
        return ctypes.CDLL(p), '_' + v
    sys.exit('ICU nicht gefunden')


LIB, V = _lade()
F = lambda n: getattr(LIB, n + V)
_open, _set, _rep, _find, _close = F('uregex_open'), F('uregex_setText'), F('uregex_replaceAll'), F('uregex_find'), F('uregex_close')
_open.restype = ctypes.c_void_p
_open.argtypes = [ctypes.c_void_p, ctypes.c_int32, ctypes.c_uint32, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
_set.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int32, ctypes.POINTER(ctypes.c_int)]
_rep.restype = ctypes.c_int32
_rep.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int32, ctypes.c_void_p, ctypes.c_int32, ctypes.POINTER(ctypes.c_int)]
_find.restype = ctypes.c_int8
_find.argtypes = [ctypes.c_void_p, ctypes.c_int32, ctypes.POINTER(ctypes.c_int)]
_close.argtypes = [ctypes.c_void_p]


def _u16(s):
    b = s.encode('utf-16-le')
    return ctypes.create_string_buffer(b, len(b) + 2), len(b) // 2


def _re(pattern, text):
    p, n = _u16(pattern)
    st = ctypes.c_int(0)
    r = _open(p, n, 0, ctypes.create_string_buffer(64), ctypes.byref(st))
    if st.value > 0:
        raise ValueError(f'ICU lehnt Muster ab (Fehler {st.value}): {pattern}')
    t, tn = _u16(text)
    st = ctypes.c_int(0)
    _set(r, t, tn, ctypes.byref(st))
    return r, (p, t, tn)


def ersetzen(text, pattern, repl):
    r, (p, t, tn) = _re(pattern, text)
    rp, rn = _u16(repl)
    cap = 4 * tn + 512
    out = ctypes.create_string_buffer(cap * 2)
    st = ctypes.c_int(0)
    ln = _rep(r, rp, rn, out, cap, ctypes.byref(st))
    _close(r)
    return out.raw[:ln * 2].decode('utf-16-le')


def passt(text, pattern):
    r, keep = _re(pattern, text)
    st = ctypes.c_int(0)
    ok = bool(_find(r, -1, ctypes.byref(st)))
    _close(r)
    return ok


def bereinigen(s):
    for find, repl in REGELN:
        s = ersetzen(s, find, repl)
    return s


def plausibel(eingabe, strasse, treffer=None, name=None):
    """Wie im Kurzbefehl: Straße genannt → „Eingabe|Straße“ muss gleich beginnen;
    sonst → die ersten 4 Buchstaben müssen irgendwo in „Name Straße Ort“ des Treffers vorkommen."""
    mit = passt(eingabe, HAT_STRASSE)
    if mit:
        t = (eingabe + '|' + strasse + '#' + (name or '')).lower()
        rest = r'[^\p{L}|#]'
    else:
        t = (eingabe + '|' + (treffer or strasse)).lower()
        rest = r'[^\p{L}|]'
    t = ersetzen(t, 'ß', 'ss')
    t = ersetzen(t, rest, '')
    return passt(t, GLEICH if mit else GLEICH_IRGENDWO)


FAELLE = [
    ('buchstabiert Siegfried Österreich Ludwig Theodor Ludwig Straße 10', 'SÖLTL Straße 10'),
    ('Buchstabiert: Siegfried, Österreich, Ludwig, Theodor, Ludwig Straße 10.', 'SÖLTL Straße 10'),
    ('Buchstabiert Siegfried Österreich Ludwig Theodor Ludwigstraße 10', 'SÖLTLstraße 10'),
    ('Siegfried Österreich Ludwig Theodor Ludwig Straße 10', 'SÖLTL Straße 10'),
    ('Siegfried, Österreich, Ludwig, Theodor, Ludwigstraße 10', 'SÖLTLstraße 10'),
    ('Samuel Ökonom Ludwig Theodor Ludwig Straße 10 München', 'SÖLTL Straße 10, München'),
    ('Ich buchstabiere Kaufmann Richard Emil Ulrich Zeppelin Straße 7b München', 'KREUZ Straße 7b, München'),
    ('buchstabiert Schule Wilhelm Anton Berta Ida Nordpol Gustav Straße 3', 'SchWABING Straße 3'),
    ('buchstabiert Gustav Richard Österreich Eszett Heinrich Anton Dora Emil Richard Nordpol Straße 1', 'GRÖßHADERN Straße 1'),
    ('Gustav Richard Österreich Eszett Heinrich Anton Dora Emil Richard Nordpol Straße 1', 'GRÖßHADERN Straße 1'),
    ('buchstabiert Anton Berta Cäsar Mama Straße 1', 'ABCM Straße 1'),
    ('buchstabiert Siegfried Österreich Ludwig Theodor Ludwig in München', 'SÖLTL in München'),
    ('Buch stabiert Siegfried Österreich Ludwig Theodor Ludwig Straße 10', 'SÖLTL Straße 10'),
    ('Buchstaben Siegfried Österreich Ludwig Theodor Ludwig Straße 10', 'SÖLTL Straße 10'),
    ('buchstabiere Siegfried Österreich', 'SÖ'),
    ('buchstabiert Martha Anton Ida Siegfried Anton Cäsar Heinrich Weg 4', 'MAISACH Weg 4'),
    ('Ludwigstraße 5', 'Ludwigstraße 5'),
    ('Theodor-Heuss-Platz 2', 'Theodor-Heuss-Platz 2'),
    ('Anton Berta Straße 3', 'Anton Berta Straße 3'),
    ('Kreuzstraße 7, b München', 'Kreuzstraße 7b, München'),
    ('Kreuzstrasse 7, b München', 'Kreuzstrasse 7b, München'),
    ('Kreuzstraße 7b bei München', 'Kreuzstraße 7b, München'),
    ('Hauptstraße 3 in Neubiberg', 'Hauptstraße 3, Neubiberg'),
    ('Klinikum Großhadern', 'Klinikum Großhadern'),
    ('Tor 6 Rechts der Isar', 'Tor 6 Rechts der Isar'),
    ('A9 bei Garching', 'A9 bei Garching'),
    ('Söltlstraße 10', 'Söltlstraße 10'),
    # Hausnummer-Buchstabe als Wort (so schreibt Siri „b“)
    ('Kreuzstraße 7 Be München', 'Kreuzstraße 7b, München'),
    ('Kreuzstraße 7 Bee München', 'Kreuzstraße 7b, München'),
    ('Kreuzstraße 7 Berta München', 'Kreuzstraße 7b, München'),
    ('Kreuzstraße 7, Berta, München', 'Kreuzstraße 7b, München'),
    ('Kreuzstraße 7 Be', 'Kreuzstraße 7b'),
    ('Leopoldstraße 12 Anton', 'Leopoldstraße 12a'),
    ('Hauptstraße 3 Cäsar in Neubiberg', 'Hauptstraße 3c, Neubiberg'),
    ('buchstabiert Kaufmann Richard Emil Ulrich Zeppelin Straße 7 Berta München', 'KREUZ Straße 7b, München'),
    ('Konrad Richard Emil Ulrich Zeppelinstraße 7B München', 'KREUZstraße 7B, München'),
    ('Bahnhofstraße 5 Berg', 'Bahnhofstraße 5, Berg'),
    ('Hauptstraße 4 Emil', 'Hauptstraße 4e'),
    # Hausnummer als Wort (Siri schreibt kleine Zahlen oft aus)
    ('Hauptstraße drei Neubiberg', 'Hauptstraße 3, Neubiberg'),
    ('Hauptstraße drei', 'Hauptstraße 3'),
    ('Kreuzstraße sieben Berta München', 'Kreuzstraße 7b, München'),
    ('Kreuzstraße sieben b München', 'Kreuzstraße 7b, München'),
    ('Leopoldstraße zwölf', 'Leopoldstraße 12'),
    ('Am Ring elf, Neubiberg', 'Am Ring 11, Neubiberg'),
    ('Zweibrückenstraße zwo', 'Zweibrückenstraße 2'),
    ('Dreimühlenstraße drei', 'Dreimühlenstraße 3'),
    ('Hauptstraße Dreizehn', 'Hauptstraße 13'),
    ('Elfenweg acht in Ottobrunn', 'Elfenweg 8, Ottobrunn'),
    ('Rosenheimer Straße zwanzig München', 'Rosenheimer Straße 20, München'),
    ('Feuerwache vier', 'Feuerwache vier'),                       # kein Straßenwort → unverändert
    ('Seidlstraße achtundzwanzig', 'Seidlstraße achtundzwanzig'),  # zusammengesetzte Zahl nicht anfassen
    ('buchstabiert Siegfried Österreich Ludwig Theodor Ludwig Straße zehn', 'SÖLTL Straße 10'),
]
PRUEF = [  # (Eingabe nach Bereinigung, gefundene Straße, erwartet plausibel?)
    ('SÖLTL Straße 10', 'Söltlstraße', True),
    ('SÖLTLstraße 10', 'Söltlstraße', True),
    ('Söldlstraße 10', 'Schäftlarnstraße', False),
    ('Zöltlstraße 10', 'Schäftlarnstraße', False),
    ('Kreuzstraße 7b, München', 'Kreuzstraße', True),
    ('Am Wiesenweg 5', 'Am Wiesenweg', True),
    ('Grosshadernstraße 1', 'Großhaderner Straße', True),
    ('Söltlstraße 10', '', False),
]
PRUEF_NAME = [  # Straße genannt, Treffer ohne Straße aber mit Namen (z. B. Platz)
    ('Marienplatz 1', '', 'Marienplatz', True),
    ('Marienplatz 1', 'Rindermarkt', 'Kaufhaus', False),
]
PRUEF_OHNE = [  # ohne Straßenwort: (Eingabe, Treffer „Name Straße Ort“, erwartet)
    ('SÖ', 'Großmarkthalle München Schäftlarnstraße München', False),
    ('Klinikum Großhadern', 'Klinikum Großhadern Marchioninistraße München', True),
    ('Hauptbahnhof', 'München Hauptbahnhof Bayerstraße München', True),
    ('Garching', 'Garching b. München', True),
    ('SÖLTL in München', ' Söltlstraße München', True),
    ('Neubiberg', 'Neubiberg', True),
]
STRASSE_GENANNT = [('SÖLTL Straße 10', True), ('Marienplatz 1', True), ('Am Wiesenweg 5', True), ('Hauptbahnhof', False), ('Friedhof am Perlacher Forst', False),
                   ('Klinikum Großhadern', False), ('Tor 6 Rechts der Isar', False), ('Ringseisstraße 1', True)]

ENTSCHEIDUNGEN = [  # „Straße genannt§Prüfung Straße§Prüfung ohne Straße§Ort§Land§Hausnummer“ → losfahren?
    ('Straße§söltlstrassemünchen|sölt§söltl|sölt§, münchen|münchen§Bayern§x', True),
    ('Straße§§seidlstrasse|seid§x§Bayern§x', False),       # Straße passt nicht
    ('§§klinikumgrosshadern|klinikum§klinikum|§Bayern§x', True),  # keine Straße, allgemeine Prüfung passt
    ('§§§x§Bayern§x', False),                               # nichts passt
    ('Straße\nweg§kreuzstrasse|kreu§§x§Bayern§x', True),  # mehrere Treffer (Zeilenumbruch)
    ('Straße§kreuzstrasse|kreu§§§Bayern§x', False),         # Ort passt nicht (Kirchheim statt München)
    ('Straße§kreuzstrasse|kreu§§x§§x', False),              # nicht in Bayern
    ('Straße§hauptstrasse|haup§§x§Bayern§', False),         # Hausnummer passt nicht (Neubiberger Hof, Nr. 2 statt 3)
]
HAUSNUMMERN = [  # „bereinigte Eingabe|gefundene Hausnummer“ → passt?
    ('Hauptstraße 3, Neubiberg|2', False), ('Hauptstraße 3, Neubiberg|3', True), ('Hauptstraße 3, Neubiberg|', False),
    ('Seidlstraße 40, München|', False),  # nur die Straße gefunden (Siri hörte „Seidl“ statt „Söltl“)
    ('Kreuzstraße 7b, München|7', True), ('Kreuzstraße 7, München|7b', True), ('Kreuzstraße 7b, München|7b', True),
    ('Kreuzstraße 7, München|17', False), ('Kreuzstraße 17, München|7', False), ('Leopoldstraße 120|12', False),
    ('Leopoldstraße 12|120', False), ('Klinikum Großhadern|', True), ('Feuerwache 4|12', True),
    ('Marienplatz 1, München|1', True), ('Marienplatz 1, München|8', False), ('Hauptstraße, 85579 Neubiberg|5', True),
    ('SÖLTL Straße 10|10', True), ('Hauptstraße 2|2-4', True), ('Hauptstraße 4|2-4', False),
]
ORTE = [  # (Eingabe wie gesucht, gefundene Orte „city#town#village“, Name, erwartet)
    ('Kreuzstraße 7b, München', 'München##', '', True),
    ('Kreuzstraße 7b, München', '#Kirchheim bei München#', '', False),
    ('Kreuzstraße 7, München', '#Garching bei München#', '', False),
    ('Rosenheimer Straße 20, München', '#Grafing bei München#Unterelkofen', '', False),
    ('Hauptstraße 3, München', '#Neubiberg#', '', False),     # ohne Ort gesprochen → München angehängt → Neubiberg passt nicht
    ('Kreuzstraße 7b', 'Otterfing##', '', True),               # kein Komma → keine Ortsprüfung
    ('Hauptstraße 3, Neubiberg', '#Neubiberg#', '', True),
    ('Kreuzstraße 7b, 80331 München', 'München##', '', True),
    ('Klinikum Großhadern, München', 'München##', 'Klinikum Großhadern', True),
    ('Hauptstraße 3, Garching', '#Garching b.München#', '', True),
    ('Dorfstraße 1, Unterelkofen', '#Grafing bei München#Unterelkofen', '', True),   # Ortsteil
    ('Marienplatz 1, München', '##', 'München', True),         # Ort nur im Namen
]
OHNE_ORT_FAELLE = [('Kreuzstraße 7b', 'Kreuzstraße 7b, München'), ('Klinikum Großhadern', 'Klinikum Großhadern, München'),
                   ('Hauptstraße 3, Neubiberg', 'Hauptstraße 3, Neubiberg'), ('', '')]
LAENDER = [('Bayern', True), ('Bavaria', True), ('Salzburg', False), ('Baden-Württemberg', False), ('', False)]
MELDUNGEN = [('Unsicher. Gefunden wurde .', 'Adresse nicht gefunden.'),
             ('Unsicher. Gefunden wurde Gabriel-von-Seidl-Straße 40, Grünwald.', 'Unsicher. Gefunden wurde Gabriel-von-Seidl-Straße 40, Grünwald.')]

if __name__ == '__main__':
    fehler = 0
    for ein, soll in FAELLE:
        ist = bereinigen(ein)
        ok = ist == soll
        fehler += not ok
        print(('✅' if ok else '❌'), repr(ein), '→', repr(ist), '' if ok else f'(erwartet {soll!r})')
    for ein, st, soll in PRUEF:
        ist = plausibel(ein, st)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'plausibel', repr(ein), 'vs', repr(st), '→', ist)
    for ein, st, nm, soll in PRUEF_NAME:
        ist = plausibel(ein, st, None, nm)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'plausibel mit Namen', repr(ein), 'vs', repr(st), repr(nm), '→', ist)
    for ein, tr, soll in PRUEF_OHNE:
        ist = plausibel(ein, '', tr)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'plausibel ohne Straße', repr(ein), 'vs', repr(tr), '→', ist)
    for ein, soll in STRASSE_GENANNT:
        ist = passt(ein, HAT_STRASSE)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'Straße genannt', repr(ein), '→', ist)
    for txt, soll in ENTSCHEIDUNGEN:
        ist = passt(txt, ENTSCHEIDUNG)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'losfahren', repr(txt), '→', ist)
    for txt, soll in HAUSNUMMERN:
        ist = passt(txt, HAUSNR)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'Hausnummer', repr(txt), '→', ist)
    for ein, ort, name, soll in ORTE:
        t = ersetzen((ein + '|' + ort + '#' + name).lower(), 'ß', 'ss')
        ist = passt(t, ORT)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'Ort', repr(ein), 'vs', repr(ort), '→', ist)
    for ein, soll in OHNE_ORT_FAELLE:
        ist = ersetzen(ein, *OHNE_ORT) if ein else ''
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'ohne Ort', repr(ein), '→', repr(ist))
    for land, soll in LAENDER:
        ist = passt(land, LAND)
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'Land', repr(land), '→', ist)
    for txt, soll in MELDUNGEN:
        ist = ersetzen(txt, r"^Unsicher\. Gefunden wurde \.$", "Adresse nicht gefunden.")
        fehler += ist != soll
        print(('✅' if ist == soll else '❌'), 'Ansage', repr(ist))
    print('\nAlles in Ordnung.' if not fehler else f'\n{fehler} Fehler!')
    sys.exit(1 if fehler else 0)
