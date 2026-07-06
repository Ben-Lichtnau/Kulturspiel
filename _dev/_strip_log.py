"""Einmal-Werkzeug: entfernt alle `self.log(...)`-Anweisungen aus gamestate.py
(totes Logbuch – draw_log wird nie aufgerufen). Setzt `pass`, wo ein Block sonst
leer würde. Mehrzeilige Aufrufe werden komplett entfernt."""
import ast, io, sys, os
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
path = os.path.join(ROOT, 'gamestate.py')
src = open(path, encoding='utf-8').read()
lines = src.split('\n')
tree = ast.parse(src)

def is_log(stmt):
    return (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
            and isinstance(stmt.value.func, ast.Attribute)
            and stmt.value.func.attr == 'log'
            and getattr(stmt.value.func.value, 'id', None) == 'self')

del_ranges = []          # (start,end) inkl., 1-basiert
pass_lines = {}          # lineno -> 'indent+pass'
n_logs = 0

for node in ast.walk(tree):
    for field in ('body', 'orelse', 'finalbody'):
        lst = getattr(node, field, None)
        if not isinstance(lst, list) or not lst:
            continue
        logs = [s for s in lst if is_log(s)]
        if not logs:
            continue
        n_logs += len(logs)
        for s in logs:
            del_ranges.append((s.lineno, s.end_lineno))
        if len(logs) == len(lst):           # ganzer Block bestand nur aus logs
            first = min(logs, key=lambda s: s.lineno)
            raw = lines[first.lineno - 1]
            indent = raw[:len(raw) - len(raw.lstrip())]
            pass_lines[first.lineno] = indent + 'pass'

to_delete = set()
for s, e in del_ranges:
    to_delete.update(range(s, e + 1))

out = []
for i, line in enumerate(lines, start=1):
    if i in pass_lines:
        out.append(pass_lines[i])      # erste Zeile des Nur-log-Blocks → pass
    elif i in to_delete:
        continue                       # weg
    else:
        out.append(line)

open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
print(f"{n_logs} self.log()-Anweisungen entfernt, {len(pass_lines)} pass eingesetzt.")
