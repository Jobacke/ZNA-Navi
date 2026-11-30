#!/bin/bash
# Signiert Kurzbefehle auf dem Mac, damit sie importiert werden können.
# Aufruf im Terminal:  cd ~/ZNA-Navi && bash kurzbefehl/signieren.sh                       (alle)
#                      cd ~/ZNA-Navi && bash kurzbefehl/signieren.sh "Route mit Here we go" (nur einer)
set -e
cd "$(dirname "$0")"
if [ -n "$1" ]; then namen=("$1"); else
  namen=(); for f in *.unsigned.shortcut; do namen+=("${f%.unsigned.shortcut}"); done
fi
for n in "${namen[@]}"; do
  rm -f "$n.shortcut"
  shortcuts sign --mode anyone --input "$n.unsigned.shortcut" --output "$n.shortcut"
  echo "✅ $n.shortcut signiert"
done
open -R "$n.shortcut"
echo "Im Finder doppelt auf die .shortcut-Datei klicken → „Kurzbefehl hinzufügen“."
