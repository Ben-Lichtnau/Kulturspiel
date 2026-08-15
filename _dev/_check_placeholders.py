"""Prüft, ob EN/ES dieselben {platzhalter} tragen wie das deutsche Original.

Ein fehlender oder verschriebener Platzhalter fällt sonst erst als KeyError zur
Laufzeit auf – und nur in der betroffenen Sprache.

    python _dev/_check_placeholders.py
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import lang  # noqa: E402

PH = re.compile(r'\{[a-zA-Z_][a-zA-Z_0-9]*\}')

fehler = 0
for key, entry in lang._STRINGS.items():
    de = set(PH.findall(entry.get('DE', '')))
    for sprache in ('EN', 'ES'):
        wert = entry.get(sprache, '')
        if wert == 'xxx':
            continue
        ist = set(PH.findall(wert))
        if ist != de:
            fehler += 1
            print(f'{key} [{sprache}]: DE={sorted(de)}  {sprache}={sorted(ist)}')

print(f'--- {len(lang._STRINGS)} Schlüssel geprüft, {fehler} Abweichungen ---')
raise SystemExit(1 if fehler else 0)
