"""Kategorie-3-Linter: findet deutsche Anzeige-Literale, die NICHT in T() oder
TCard() gewickelt sind und daher im EN/ES-Modus auf Deutsch erscheinen.

Hintergrund: Das schlüsselbasierte Audit (_check_translations.py) prüft nur, ob
ein deutscher Text im Glossar existiert. Es erkennt NICHT, wenn ein Render-Pfad
TCard()/T() schlicht umgeht (z.B. ct_choice-Titel, Beschlagnahmungs-Freitext).
Dieser Linter scannt per AST jede String-Konstante in den UI-Modulen und meldet
display-artige deutsche Strings, deren direkter Elternknoten KEIN T()/TCard()-Call
ist. Manuelle Sichtung nötig – nicht jeder Treffer ist ein Bug, aber jeder echte
Bug ist ein Treffer.
"""
import ast, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')

FILES = ['renderer.py', 'kulturspiel.py', 'gamestate.py', 'tutorial.py', 'cards.py']
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# „display-artig": enthält Buchstaben + Leerzeichen ODER einen Umlaut; und mind.
# zwei aufeinanderfolgende Buchstaben (schließt 'x{n}', '/', '✓', Keys wie
# 'liegt_oben' grenzwertig aus). Reine Format-/Symbol-Strings fallen weg.
WORD = re.compile(r'[A-Za-zÄÖÜäöüß]{2,}')
def display_like(s: str) -> bool:
    if not s or len(s) < 4:
        return False
    if '_' in s and ' ' not in s:          # snake_case-Keys ('liegt_oben')
        return False
    words = WORD.findall(s)
    if len(words) < 2:                      # mind. zwei Wörter → echter Satz/Label
        # Ausnahme: Einzelwort mit Umlaut ist oft Anzeigetext ('Schließer')
        return bool(words) and any(c in s for c in 'ÄÖÜäöüß')
    return True

class Finder(ast.NodeVisitor):
    def __init__(self, src):
        self.src = src
        self.wrapped = set()    # id() von Const-Knoten, die in T()/TCard() stecken
        self.skip = set()       # Docstrings/statement-level Strings (nie gerendert)
        self.hits = []          # (lineno, text)

    def visit_Expr(self, node):
        # Statement-level String = Docstring/„Kommentar" → nie gerendert.
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            self.skip.add(id(node.value))
        self.generic_visit(node)

    def visit_Call(self, node):
        fn = node.func
        name = getattr(fn, 'id', None) or getattr(fn, 'attr', None)
        if name in ('T', 'TCard'):
            # ALLE Str-Konstanten irgendwo im Call-Teilbaum gelten als gewickelt
            # (deckt TCard('A' if x else 'B') und T(key, r=TCard(...)) ab).
            for sub in ast.walk(node):
                if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    self.wrapped.add(id(sub))
        elif name in ('getattr', 'setattr', 'hasattr'):
            # Attributname-Literale ('tödlich', 'schützt') sind keine Anzeige.
            for a in node.args[1:2]:
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    self.skip.add(id(a))
        self.generic_visit(node)

    def visit_Constant(self, node):
        if isinstance(node.value, str) and display_like(node.value):
            if id(node) not in self.wrapped and id(node) not in self.skip:
                self.hits.append((node.lineno, node.value))
        self.generic_visit(node)

total = 0
for f in FILES:
    path = os.path.join(ROOT, f)
    if not os.path.exists(path):
        continue
    src = open(path, encoding='utf-8').read()
    tree = ast.parse(src)
    fnd = Finder(src)
    # Zwei Durchläufe: erst Calls (füllt wrapped), dann erneut für Constants.
    fnd.visit(tree)
    # Constants, die in T()/TCard() stecken, nachträglich rausfiltern:
    hits = [(ln, t) for ln, t in fnd.hits]
    if hits:
        print(f"\n=== {f}: {len(hits)} ungewickelte Anzeige-Literale ===")
        for ln, t in sorted(hits):
            short = (t[:90] + '…') if len(t) > 90 else t
            print(f"  {f}:{ln}  {short!r}")
        total += len(hits)

print(f"\n--- {total} Treffer gesamt (manuell sichten; lang.py wird bewusst NICHT gescannt) ---")
