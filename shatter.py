"""Geometry for the card-shatter animation (Zersprengungsanimation).

Zwei Ausbaustufen:
  • build_shatter()        – eine KARTE zerspringt (Rechteck = Kartengröße)
  • build_screen_shatter() – der BILDSCHIRM zerspringt um eine intakte Karte
                             herum (Todesanimation, s. deathanim.py)
"""

import math
import random

# ── Hilfsfunktionen Grenze ───────────────────────────────────────────────────

def _t_to_xy(t, w, h):
    """Perimeter-Parameter t → (x,y) am Rechteck-Rand, im Uhrzeigersinn ab (0,0)."""
    P = 2 * (w + h)
    t = t % P
    if t < w:
        return (t, 0.0)
    t -= w
    if t < h:
        return (float(w), t)
    t -= h
    if t < w:
        return (w - t, float(h))
    t -= w
    return (0.0, h - t)


def _point_on_boundary_t(x, y, w, h, eps=2.0):
    """Gibt den Perimeter-Parameter t ∈ [0, 2(w+h)) für einen Randpunkt zurück."""
    if y < eps:          return float(x)
    if x > w - eps:      return float(w + y)
    if y > h - eps:      return float(w + h + (w - x))
    return float(2 * w + h + (h - y))


def _boundary_arc_verts(t1, t2, w, h):
    """Eckpunkte des Rechteck-Rands, die im CW-Bogen von t1 nach t2 liegen (exkl. Endpunkte).
    t2 > t1 (ggf. schon um 2*(w+h) erhöht für Wrap-around)."""
    P = 2 * (w + h)
    corners = [0.0, float(w), float(w + h), float(2 * w + h)]
    result = []
    for c in corners:
        # Normiere c in (t1, t2)
        c_adj = c
        while c_adj <= t1:
            c_adj += P
        if c_adj < t2:
            result.append(c_adj % P)
    result.sort()
    return [_t_to_xy(c, w, h) for c in result]


# ── Richtungs-Sampling ───────────────────────────────────────────────────────

def _sample_n_directions(n, min_gap=25.0):
    """n Winkel in [0°,360°) mit ≥min_gap paarw. Abstand via Stick-Breaking.
    Ergibt dieselbe Gleichverteilung wie Rejection-Sampling, in O(n)."""
    free = 360.0 - min_gap * n   # freie Länge, ≥0 für n≤14 (bei min_gap=25)
    cuts = sorted(random.uniform(0.0, free) for _ in range(n - 1))
    extras = []
    prev = 0.0
    for c in cuts:
        extras.append(c - prev)
        prev = c
    extras.append(free - prev)
    start = random.uniform(0.0, 360.0)
    angles, a = [], start
    for e in extras:
        angles.append(a % 360.0)
        a += min_gap + e
    return angles


# ── Geometrie-Hilfsfunktionen ────────────────────────────────────────────────

def _ray_rect_intersection(ox, oy, angle_deg, w, h):
    """Schnittpunkt des Strahls (ox,oy)→angle_deg mit dem Rect [0,w]×[0,h]."""
    rad = math.radians(angle_deg)
    dx, dy = math.cos(rad), math.sin(rad)
    candidates = []
    if abs(dx) > 1e-9:
        for edge_x in (0.0, float(w)):
            t = (edge_x - ox) / dx
            if t > 1e-9:
                y = oy + t * dy
                if -1e-6 <= y <= h + 1e-6:
                    candidates.append(t)
    if abs(dy) > 1e-9:
        for edge_y in (0.0, float(h)):
            t = (edge_y - oy) / dy
            if t > 1e-9:
                x = ox + t * dx
                if -1e-6 <= x <= w + 1e-6:
                    candidates.append(t)
    if not candidates:
        return float(w) / 2, float(h) / 2   # Fallback (sollte nie eintreten)
    t = min(candidates)
    # Klemme auf Rect-Rand
    rx = max(0.0, min(w, ox + t * dx))
    ry = max(0.0, min(h, oy + t * dy))
    return rx, ry


def _cross2d(ax, ay, bx, by):
    return ax * by - ay * bx


def _segments_cross(p0, p1, q0, q1, eps=1e-6):
    """True wenn zwei Segmente sich echt schneiden (nicht nur Endpunkte berühren)."""
    for a, b in ((p0, q0), (p0, q1), (p1, q0), (p1, q1)):
        if abs(a[0] - b[0]) < eps and abs(a[1] - b[1]) < eps:
            return False   # gemeinsamer Endpunkt → kein echtes Kreuzung
    dx = p1[0] - p0[0]; dy = p1[1] - p0[1]
    ex = q1[0] - q0[0]; ey = q1[1] - q0[1]
    c1 = _cross2d(dx, dy, q0[0] - p0[0], q0[1] - p0[1])
    c2 = _cross2d(dx, dy, q1[0] - p0[0], q1[1] - p0[1])
    if c1 * c2 >= 0:
        return False
    c3 = _cross2d(ex, ey, p0[0] - q0[0], p0[1] - q0[1])
    c4 = _cross2d(ex, ey, p1[0] - q0[0], p1[1] - q0[1])
    return c3 * c4 < 0


# ── Schwerpunkt ──────────────────────────────────────────────────────────────

def polygon_centroid(verts):
    """Exakter Flächenschwerpunkt via Shoelace-Formel, O(n)."""
    n = len(verts)
    area = cx = cy = 0.0
    for i in range(n):
        j = (i + 1) % n
        cross = verts[i][0] * verts[j][1] - verts[j][0] * verts[i][1]
        area += cross
        cx += (verts[i][0] + verts[j][0]) * cross
        cy += (verts[i][1] + verts[j][1]) * cross
    area /= 2.0
    if abs(area) < 1e-4:
        cx = sum(v[0] for v in verts) / n
        cy = sum(v[1] for v in verts) / n
        return cx, cy
    return cx / (6.0 * area), cy / (6.0 * area)


# ── Polygon-Partition ─────────────────────────────────────────────────────────

def _build_polygons(ox, oy, rays, w, h):
    """Baut die Polygon-Partition aus dem Baum + Rechteck-Rand.

    rays: Liste von Dicts mit Feldern
        forked, fork, fork_dist, terminals [(x,y),...], terminal_dists [float,...], ray_id
    """
    # Alle Terminals sammeln
    terminals = []
    for ray in rays:
        if ray['forked']:
            fork = ray['fork']
            for (tx, ty), td in zip(ray['terminals'], ray['terminal_dists']):
                terminals.append({
                    'pos': (tx, ty),
                    'path': [(ox, oy), fork, (tx, ty)],
                    'ray': ray,
                })
        else:
            (tx, ty) = ray['terminals'][0]
            terminals.append({
                'pos': (tx, ty),
                'path': [(ox, oy), (tx, ty)],
                'ray': ray,
            })

    # Sortiere nach Perimeter-Parameter (entspricht CW-Winkelreihenfolge von O)
    for t in terminals:
        t['t_param'] = _point_on_boundary_t(t['pos'][0], t['pos'][1], w, h)
    terminals.sort(key=lambda t: t['t_param'])

    N = len(terminals)
    P = 2 * (w + h)
    polygons = []

    for i in range(N):
        Ti = terminals[i]
        Tj = terminals[(i + 1) % N]

        # Gemeinsamer Vorfahr (LCA) bestimmen
        if Ti['ray'] is Tj['ray'] and Ti['ray']['forked']:
            lca = Ti['ray']['fork']
            path_to_Ti = [lca, Ti['pos']]
            path_to_Tj = [lca, Tj['pos']]
        else:
            lca = (ox, oy)
            path_to_Ti = Ti['path']     # [O, (fork?), Ti]
            path_to_Tj = Tj['path']     # [O, (fork?), Tj]

        # Rand-Bogen von Ti nach Tj (CW, kurzer Bogen zwischen aufeinanderfolgenden Terminals)
        ti_p = Ti['t_param']
        tj_p = Tj['t_param']
        if i < N - 1:
            # Normaler Fall: ti_p < tj_p
            arc = _boundary_arc_verts(ti_p, tj_p, w, h)
        else:
            # Letztes Polygon: Wrap-around
            arc = _boundary_arc_verts(ti_p, tj_p + P, w, h)

        # Polygon-Ecken:
        # path_to_Ti (LCA → Ti), Rand-Bogen Ti→Tj, path_to_Tj rückwärts (Tj → LCA, ohne Endpunkte)
        verts = list(path_to_Ti)                         # [LCA, ..., Ti]
        verts.extend(arc)                                 # Rand-Ecken zwischen Ti und Tj
        verts.append(Tj['pos'])                           # Tj
        # Rückweg Tj → LCA (innere Punkte, ohne Tj und LCA selbst)
        back = list(reversed(path_to_Tj))[1:-1]          # z.B. [Fork] oder []
        verts.extend(back)
        # Polygon schließt implizit zurück zu LCA (= verts[0])

        centroid = polygon_centroid(verts)
        polygons.append({'verts': verts, 'centroid': centroid})

    return polygons


# ── Haupt-Einstiegspunkt ──────────────────────────────────────────────────────

def build_shatter(card_w, card_h, max_attempts=300, origin=None):
    """Berechnet Zersprengungsgeometrie für eine Karte.

    Gibt zurück: (origin, segments, polygons)
        origin:   (ox, oy)
        segments: Liste von Dicts {p0, p1, tree_dist_start, tree_dist_end}
        polygons: Liste von Dicts {verts: [(x,y),...], centroid: (cx,cy)}

    origin (optional): (px, py) als Anteil [0,1] der Kartengröße – überschreibt
        den zufälligen Startpunkt.
    """
    if origin is not None:
        ox = max(card_w * 0.05, min(card_w * 0.95, origin[0] * card_w))
        oy = max(card_h * 0.05, min(card_h * 0.95, origin[1] * card_h))
    else:
        ox = random.uniform(card_w * 0.25, card_w * 0.75)
        oy = random.uniform(card_h * 0.25, card_h * 0.75)
    n = random.randint(5, 10)

    for _attempt in range(max_attempts):
        angles = _sample_n_directions(n)
        rays = []
        all_segments = []

        for ray_id, angle in enumerate(angles):
            bx, by = _ray_rect_intersection(ox, oy, angle, card_w, card_h)
            dist_to_boundary = math.hypot(bx - ox, by - oy)

            if random.random() < 0.30:
                f = random.uniform(0.2, 0.8)
                fx = ox + (bx - ox) * f
                fy = oy + (by - oy) * f
                fork_dist = dist_to_boundary * f

                dev_L = random.uniform(10.0, 50.0)
                dev_R = random.uniform(10.0, 50.0)

                bx_L, by_L = _ray_rect_intersection(fx, fy, angle - dev_L, card_w, card_h)
                bx_R, by_R = _ray_rect_intersection(fx, fy, angle + dev_R, card_w, card_h)
                dist_L = math.hypot(bx_L - fx, by_L - fy)
                dist_R = math.hypot(bx_R - fx, by_R - fy)

                seg_trunk = {'p0': (ox, oy),   'p1': (fx, fy),
                             'tree_dist_start': 0.0, 'tree_dist_end': fork_dist}
                seg_L     = {'p0': (fx, fy),   'p1': (bx_L, by_L),
                             'tree_dist_start': fork_dist, 'tree_dist_end': fork_dist + dist_L}
                seg_R     = {'p0': (fx, fy),   'p1': (bx_R, by_R),
                             'tree_dist_start': fork_dist, 'tree_dist_end': fork_dist + dist_R}

                rays.append({
                    'forked': True,
                    'fork': (fx, fy),
                    'fork_dist': fork_dist,
                    'terminals': [(bx_L, by_L), (bx_R, by_R)],
                    'terminal_dists': [fork_dist + dist_L, fork_dist + dist_R],
                    'segments': [seg_trunk, seg_L, seg_R],
                    'ray_id': ray_id,
                })
                all_segments.extend([seg_trunk, seg_L, seg_R])
            else:
                seg = {'p0': (ox, oy), 'p1': (bx, by),
                       'tree_dist_start': 0.0, 'tree_dist_end': dist_to_boundary}
                rays.append({
                    'forked': False,
                    'fork': None,
                    'terminals': [(bx, by)],
                    'terminal_dists': [dist_to_boundary],
                    'segments': [seg],
                    'ray_id': ray_id,
                })
                all_segments.append(seg)

        # Kreuzungs-Prüfung (O(#segs²), max ~30 Segs → ~435 Paare)
        seg_pairs = [(s['p0'], s['p1']) for s in all_segments]
        crossed = any(
            _segments_cross(seg_pairs[i][0], seg_pairs[i][1],
                            seg_pairs[j][0], seg_pairs[j][1])
            for i in range(len(seg_pairs))
            for j in range(i + 1, len(seg_pairs))
        )
        if crossed:
            continue

        polygons = _build_polygons(ox, oy, rays, card_w, card_h)
        return (ox, oy), all_segments, polygons

    # Fallback: keine Linien, eine ganzes Polygon
    verts = [(0.0, 0.0), (float(card_w), 0.0),
             (float(card_w), float(card_h)), (0.0, float(card_h))]
    return (ox, oy), [], [{'verts': verts, 'centroid': (card_w / 2.0, card_h / 2.0)}]


# ══ Bildschirm-Zersprengung (Todesanimation) ══════════════════════════════════
#
# KREUZUNGSFREIHEIT OHNE PRÜFUNG
# ------------------------------
# Beim Karten-Shatter oben wird die Geometrie so lange neu gewürfelt, bis sich
# kein Segmentpaar schneidet (max. ~30 Segmente, ~435 Paare). Hier geht das
# nicht: zwölf bis fünfzehn Wurzelstrahlen mit mehreren Verästelungsebenen
# ergeben hunderte Segmente, und ein einziger Treffer würfe den ganzen Baum weg.
#
# Stattdessen ist die Kreuzungsfreiheit KONSTRUIERT, und zwar über eine einzige
# Regel: EIN NEUER AST DARF KEINEN FREMDEN AST AUF DEM BILDRAND ÜBERHOLEN.
#
# Gerechnet wird also nicht mit Richtungen, sondern mit AUFTREFFPUNKTEN: um den
# Bildschirm liegt ein Maßband (Perimeter-Parameter t, s. _t_to_xy), und jeder
# Ast zielt auf einen Punkt darauf. Jeder Ast merkt sich seine Vorfahren; für
# ein Kind wird unter ALLEN bisher erzeugten Ästen – gleich welcher Generation,
# nur die eigenen Vorfahren zählen nicht mit – der nächste Auftreffpunkt in
# seiner Richtung gesucht. Das Kind darf bis _SCR_REACH des Weges dorthin
# wandern, nie darüber hinaus.
#
# Warum die Regel genügt:
#   • Die Wurzeln starten alle im Bildmittelpunkt; ihre Auftreffpunkte liegen
#     auf dem Maßband in derselben Reihenfolge wie ihre Winkel.
#   • Ein neuer Ast Y setzt im Scheitel Q an, und Q liegt auf dem Strahl seines
#     Vorfahren P. Für jeden fremden Ast X gilt: entweder liegt P schon auf
#     einer Seite von X – dann per Induktion ganz, und damit auch Q –, oder die
#     Nachbarregel verbietet Y, Xs Auftreffpunkt zu überschreiten.
#   • Y beginnt also auf einer Seite von X und endet auf derselben Seite. Um
#     hinüberzuwechseln, müsste es X eine ungerade Zahl von Malen schneiden –
#     zwei Strecken schneiden sich aber höchstens einmal. Also gar nicht.
#   • Vorfahrenstrahlen sind kein Sonderfall: die ENDEN an der Gabelung, hinter
#     der der Nachkomme überhaupt erst anfängt.
#
# Der Vorteil gegenüber einer Regel über Winkel: zwei Äste dürfen sich hier
# beliebig weit zueinander neigen, solange ihre Ziele auf dem Rand die Ordnung
# wahren. Sie füllen die Freiflächen dadurch deutlich besser aus.
#
# Der Punkt, den man dabei leicht übersieht: BEIDE Kinder müssen in die
# Nachbarliste eingetragen sein, bevor eines von ihnen wächst. Sonst kennt der
# linke Unterbaum seinen rechten Bruder nicht und darf ihn überholen.
#
# Nachgerechnet: kein einziges sich schneidendes Segmentpaar, Polygonfläche
# stets = Bildschirmfläche.

_SCR_RAYS           = (12, 15)  # Zahl der Wurzelstrahlen (einschließlich)
_SCR_MIN_GAP        = 360.0 / 18.0   # 20° – Mindestwinkel zwischen zwei Wurzeln
_SCR_MAX_DEPTH      = 14      # reiner Rekursionsschutz; begrenzend ist Poisson
_SCR_MIN_LEN        = 25.0    # kürzere Reststrecke → keine Gabelung mehr
_SCR_MAX_TERMINALS  = 400     # Notbremse gegen Speicherexplosion, kein Sollwert
_SCR_CARD_MARGIN    = 30.0    # erste Gabelung erst so weit hinter der Kartenkante

# Teilungsdichte: so viele Gabelungen macht EINE laufende Risslinie im Mittel
# pro Sekunde. Der Prozess ist gedächtnislos (Exponentialverteilung), die Dichte
# läuft also auf jedem Ast gleich weiter – auch unmittelbar nach einer Teilung.
SPLIT_RATE = 1.5

# Wie weit der Auftreffpunkt eines Kindes höchstens zum ersten fremden Nachbarn
# hinwandert (gleichverteilt zwischen 0 und diesem Anteil). 0.75 heißt: von „auf
# demselben Randpunkt wie der Vorfahre" bis „drei Viertel des Weges zum Nachbarn".
_SCR_REACH          = 0.75
# Wie weit die Auftreffpunkte zweier Geschwister auf dem Rand mindestens
# auseinanderliegen müssen (px). Ohne diese Schranke spaltet sich auch ein Ast,
# der links wie rechts eingekeilt ist – die Kinder liefen dann fast parallel und
# das Bild bekäme Büschel statt Risse. Wo kein Platz mehr ist, teilt sich nichts.
_SCR_MIN_OPEN       = 40.0
# Um höchstens so viel Grad darf ein Kind von der Richtung seines Vorfahren
# abweichen. Begrenzt wird dabei NICHT die Richtung selbst, sondern die erlaubte
# Zielspanne auf dem Rand – ein nachträglich gedrehter Strahl träfe woanders auf
# und könnte damit doch einen Nachbarn überholen.
_SCR_MAX_TURN       = 45.0

# Umwegfaktor: die längste Baumdistanz (max_vis_dist) liegt bei diesem
# Vielfachen der Luftlinie Kartenkante→entfernteste Bildecke. Daraus ergibt sich
# die Frontgeschwindigkeit und aus ihr der mittlere Abstand zwischen zwei
# Teilungen. Über 60 Bäume gemessen: 916 px bei 930 px Luftlinie. Dass der Wert
# knapp unter 1 liegt, ist kein Widerspruch – die längsten Äste knicken selten
# genau zur Ecke, das kostet mehr, als die Knicke an Umweg einbringen.
_SCR_UMWEG          = 0.985


def _rect_exit_dist(ox, oy, angle_deg, rect):
    """Abstand vom Ursprung bis dorthin, wo der Strahl `rect` verlässt.
    Der Ursprung muss in `rect` (x, y, w, h) liegen."""
    rx, ry, rw, rh = rect
    ex, ey = _ray_rect_intersection(ox - rx, oy - ry, angle_deg, rw, rh)
    return math.hypot(ex - (ox - rx), ey - (oy - ry))


def _scr_seg(p0, p1, d0, d1, exit_d, depth):
    """Ein Riss-Segment. `vis_*` misst ab der KARTENKANTE statt ab dem
    Ursprung – die Rissfront startet sichtbar am Kartenrand und muss nicht
    erst die Strecke hinter der Karte abarbeiten. `width` verjüngt den Riss mit
    jeder Ebene, damit man dem Bild die Verästelung ansieht."""
    return {'p0': p0, 'p1': p1,
            'tree_dist_start': d0,          'tree_dist_end': d1,
            'vis_start': d0 - exit_d,       'vis_end': d1 - exit_d,
            'width': 3 if depth < 2 else (2 if depth < 4 else 1)}


def _scr_neighbour_gap(parent_t, ancestors, branches, side, perim):
    """Abstand auf dem Maßband um den Bildschirm vom Auftreffpunkt des Eltern-
    astes bis zum ERSTEN Nicht-Vorfahren auf dieser Seite (side=-1 rückwärts,
    +1 vorwärts). Das ist der Platz, den ein neues Kind beanspruchen darf.

    Gesucht wird über ALLE bereits erzeugten Äste, gleich welcher Generation –
    nur die eigenen Vorfahren zählen nicht mit."""
    best = perim
    for b_t, b_id in branches:
        if b_id in ancestors:
            continue
        delta = ((parent_t - b_t) if side < 0 else (b_t - parent_t)) % perim
        if 1e-9 < delta < best:
            best = delta
    return best


def _scr_turn_limit(Q, theta, side, t_ziel, w, h, perim):
    """Wie weit der Auftreffpunkt vom Ziel des Vorfahren wegwandern darf, ohne
    dass der Strahl von Q aus mehr als _SCR_MAX_TURN abknickt. Der Randpunkt bei
    genau dieser Abweichung wird angepeilt, sein Abstand ist die Grenze."""
    bx, by = _ray_rect_intersection(Q[0], Q[1], theta + side * _SCR_MAX_TURN,
                                    w, h)
    t_b = _point_on_boundary_t(bx, by, w, h)
    return ((t_ziel - t_b) if side < 0 else (t_b - t_ziel)) % perim


def _scr_grow(P, t_ziel, depth, dist0, exit_d, w, h, mean_px, perim,
              budget, segments, terminals, path, ancestors, branches):
    """Wächst einen Ast von P aus, gezielt auf den Randpunkt `t_ziel`.

    `mean_px` ist der mittlere Abstand zwischen zwei Teilungen (= Front-
    geschwindigkeit ÷ SPLIT_RATE). Die Wartestrecke bis zur nächsten Gabelung
    ist exponentialverteilt und wird bei JEDEM Aufruf frisch gezogen – daher
    läuft die Teilungsdichte auf jedem Ast unverändert weiter, auch direkt
    hinter einer Gabelung.

    `branches` ist die laufende Liste (Rand-Parameter, Ast-ID) ALLER bisher
    erzeugten Äste, `ancestors` die ID-Menge der eigenen Vorfahren."""
    E       = _t_to_xy(t_ziel, w, h)
    seg_len = math.hypot(E[0] - P[0], E[1] - P[1])

    # Ab wo darf gespalten werden? Bei den Wurzelstrahlen erst hinter der Karte:
    # davor ist der Riss unsichtbar, und hätten die Kinder eigene Kartenaus-
    # tritte, liefe die Front unter der Karte auseinander.
    ab = max(0.0, exit_d - dist0 + _SCR_CARD_MARGIN) if depth == 0 else 0.0
    d  = ab + random.expovariate(1.0 / mean_px)

    f     = min(1.0, d / seg_len) if seg_len > 1e-6 else 1.0
    Q     = (P[0] + (E[0] - P[0]) * f, P[1] + (E[1] - P[1]) * f)
    theta = math.degrees(math.atan2(E[1] - P[1], E[0] - P[0]))

    # Jedes Kind darf mit seinem Auftreffpunkt bis zu _SCR_REACH des Weges zum
    # ersten fremden Nachbarn wandern – bis knapp an ihn heran, nie vorbei.
    # Zusätzlich gedeckelt auf den Rand, den man von Q aus mit höchstens
    # _SCR_MAX_TURN Abweichung noch trifft.
    gap_l = min(_scr_neighbour_gap(t_ziel, ancestors, branches, -1, perim),
                _scr_turn_limit(Q, theta, -1, t_ziel, w, h, perim))
    gap_r = min(_scr_neighbour_gap(t_ziel, ancestors, branches, +1, perim),
                _scr_turn_limit(Q, theta, +1, t_ziel, w, h, perim))
    t_l   = t_ziel - random.uniform(0.0, _SCR_REACH) * gap_l
    t_r   = t_ziel + random.uniform(0.0, _SCR_REACH) * gap_r

    if (d > seg_len - _SCR_MIN_LEN or budget[0] <= 0
            or depth >= _SCR_MAX_DEPTH or t_r - t_l < _SCR_MIN_OPEN):
        segments.append(_scr_seg(P, E, dist0, dist0 + seg_len, exit_d, depth))
        terminals.append({'pos': E, 'path': path + [E]})
        return

    budget[0] -= 1
    segments.append(_scr_seg(P, Q, dist0, dist0 + d, exit_d, depth))
    qpath = path + [Q]

    # BEIDE Kinder eintragen, bevor eines von ihnen wächst: sonst wüchse der
    # linke Unterbaum, ohne den rechten Bruder als Nachbarn zu kennen, und
    # könnte ihn überholen.
    kid_l = len(branches); branches.append((t_l % perim, kid_l))
    kid_r = len(branches); branches.append((t_r % perim, kid_r))
    _scr_grow(Q, t_l % perim, depth + 1, dist0 + d, exit_d, w, h, mean_px, perim,
              budget, segments, terminals, qpath, ancestors | {kid_l}, branches)
    _scr_grow(Q, t_r % perim, depth + 1, dist0 + d, exit_d, w, h, mean_px, perim,
              budget, segments, terminals, qpath, ancestors | {kid_r}, branches)


def _same_pt(a, b, eps=1e-6):
    return abs(a[0] - b[0]) < eps and abs(a[1] - b[1]) < eps


def _build_screen_polygons(origin, terminals, w, h):
    """Polygon-Partition des Bildschirms aus dem Rissbaum + Bildschirmrand.

    Wie _build_polygons, aber für beliebig tiefe Bäume: der gemeinsame Vorfahr
    zweier benachbarter Terminals ist das letzte Element ihres gemeinsamen
    Pfad-Präfixes."""
    for t in terminals:
        t['t_param'] = _point_on_boundary_t(t['pos'][0], t['pos'][1], w, h)
    terminals.sort(key=lambda t: t['t_param'])

    N = len(terminals)
    P = 2 * (w + h)
    polygons = []

    for i in range(N):
        Ti = terminals[i]
        Tj = terminals[(i + 1) % N]
        pi, pj = Ti['path'], Tj['path']

        k = 0
        while k < min(len(pi), len(pj)) and _same_pt(pi[k], pj[k]):
            k += 1
        lca = max(0, k - 1)

        up   = pi[lca:]          # LCA → Ti
        down = pj[lca:]          # LCA → Tj

        tj_p = Tj['t_param'] + (P if i == N - 1 else 0.0)
        arc  = _boundary_arc_verts(Ti['t_param'], tj_p, w, h)

        verts = list(up) + arc + list(reversed(down))[:-1]
        if len(verts) < 3:
            continue
        # ang: Richtung des LINKEN Begrenzungsastes, gemessen vom Ursprung.
        # Daran hängt später die Zündreihenfolge der Splitter.
        polygons.append({
            'verts': verts,
            'centroid': polygon_centroid(verts),
            'ang': math.degrees(math.atan2(Ti['pos'][1] - origin[1],
                                           Ti['pos'][0] - origin[0])) % 360.0,
        })

    return polygons


def screen_split_spacing(w, h, card_rect, crack_seconds, split_rate=SPLIT_RATE):
    """Mittlerer Abstand zweier Gabelungen in px.

    Die Rissfront läuft in `crack_seconds` einmal über die längste Baumdistanz;
    ihre Geschwindigkeit ist also max_vis_dist ÷ crack_seconds. Beim Bauen steht
    max_vis_dist noch nicht fest, es ist aber sehr stabil – praktisch immer die
    Luftlinie von der Kartenkante zur entferntesten Bildecke, mal einem kleinen
    Umwegfaktor für die Astknicke (_SCR_UMWEG, empirisch). Aus der so
    geschätzten Geschwindigkeit ergibt sich der Abstand zur gewünschten
    Teilungsdichte."""
    _rx, _ry, rw, rh = card_rect
    luftlinie = math.hypot(w / 2.0, h / 2.0) - min(rw, rh) / 2.0
    speed     = luftlinie * _SCR_UMWEG / max(0.01, crack_seconds)
    return max(20.0, speed / max(0.01, split_rate))


def build_screen_shatter(w, h, card_rect, crack_seconds, n_rays=None,
                         split_rate=SPLIT_RATE):
    """Rissgeometrie für den zerspringenden Bildschirm.

    card_rect:     (x, y, w, h) der intakt bleibenden Karte; ihr Mittelpunkt ist
                   zugleich der Ursprung aller Risse.
    crack_seconds: wie lange die Front von der Karte bis zum Rand braucht –
                   daraus wird die Teilungsdichte in eine Strecke umgerechnet.

    Gibt ein Dict zurück:
        origin        (ox, oy)
        segments      [{p0, p1, tree_dist_*, vis_start, vis_end, width}, ...]
        polygons      [{verts, centroid}, ...]
        max_vis_dist  längste sichtbare Baumdistanz (für die Rissfront)
    """
    rx, ry, rw, rh = card_rect
    ox, oy = rx + rw / 2.0, ry + rh / 2.0
    n = n_rays if n_rays is not None else random.randint(*_SCR_RAYS)

    angles = sorted(_sample_n_directions(n, min_gap=_SCR_MIN_GAP))

    mean_px = screen_split_spacing(w, h, card_rect, crack_seconds, split_rate)
    budget  = [_SCR_MAX_TERMINALS - n]      # gemeinsame Notbremse aller Strahlen
    perim   = 2.0 * (w + h)

    # Die Wurzeln sind über ihren Winkel definiert; gerechnet wird ab hier nur
    # noch mit ihrem Auftreffpunkt auf dem Bildrand.
    roots = []
    for a in angles:
        bx, by = _ray_rect_intersection(ox, oy, a, w, h)
        roots.append((_point_on_boundary_t(bx, by, w, h),
                      _rect_exit_dist(ox, oy, a, card_rect)))

    # Erst ALLE Wurzeln eintragen, dann wachsen lassen – jeder Ast muss von
    # Anfang an alle Nachbarn kennen, auch die noch ungewachsenen.
    branches = [(t, i) for i, (t, _e) in enumerate(roots)]

    segments, terminals = [], []
    for i, (t, exit_d) in enumerate(roots):
        _scr_grow((ox, oy), t, 0, 0.0, exit_d, w, h, mean_px, perim,
                  budget, segments, terminals, [(ox, oy)], {i}, branches)

    polygons = _build_screen_polygons((ox, oy), terminals, w, h)

    # Zündreihenfolge: beim Ast anfangen, der am weitesten nach links zeigt
    # (180°), und von dort einmal herum. Jeder Ast schießt den Splitter los, der
    # rechts von ihm liegt – das ist genau das Polygon, das er links begrenzt.
    # `launch` ist der Anteil [0,1) der Staffelzeit, s. deathanim.burst_offset.
    if polygons:
        npoly = len(polygons)
        start = min(range(npoly),
                    key=lambda k: abs((polygons[k]['ang'] - 180.0 + 180.0)
                                      % 360.0 - 180.0))
        for k, poly in enumerate(polygons):
            poly['launch'] = ((k - start) % npoly) / float(npoly)

    max_vis  = max((s['vis_end'] for s in segments), default=1.0)
    return {'origin': (ox, oy), 'segments': segments,
            'polygons': polygons, 'max_vis_dist': max(1.0, max_vis)}
