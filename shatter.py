"""Geometry for the card-shatter animation (Zersprengungsanimation)."""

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

def _sample_n_directions(n):
    """n Winkel in [0°,360°) mit ≥25° paarw. Abstand via Stick-Breaking.
    Ergibt dieselbe Gleichverteilung wie Rejection-Sampling, in O(n)."""
    min_gap = 25.0
    free = 360.0 - min_gap * n   # freie Länge, ≥0 für n≤14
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
