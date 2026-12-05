# -*- coding: utf-8 -*-
"""
DiTWP UE W26 - Matr.Nr. 52506539
Grasshopper Script-Komponente (Rhino 8, Python 3)

Liest das IFC-Modell (ifc_539.ifc) direkt als Text ein, erzeugt die Volumen
von Stuetzen und Balken und passt die Stuetzenhoehe parametrisch an.
Zusaetzlich werden die Systemlinien (Stabachsen) und Auflagerpunkte fuer die
SOFiSTiK-Schnittstelle ausgegeben.

Eingaenge (Rechtsklick auf Eingang -> Type Hint):
    ifc_path : str    Pfad zur IFC-Datei (File Path Komponente)
    H        : float  neue Stuetzenhoehe in m (Number Slider, 3.60)
    show_slab: bool   Bodenplatte mitausgeben (nur Darstellung)

Ausgaenge:
    columns, beams, slab : Brep        Volumenkoerper (fuer Darstellung / IFC-Export)
    col_axes, beam_axes  : Line        Stabachsen (Berechnungsmodell)
    supports             : Point3d     Stuetzenfuesse (Auflager)
    col_names, beam_names: str         Bauteilnamen aus IFC (C1..C3, Beam_1..2)
    col_guids, beam_guids: str         IFC GlobalIds
    info                 : str         Zusammenfassung
Einheit im Rhino-Dokument: Meter.
"""
import re

try:
    import Rhino.Geometry as rg
except ImportError:          # ausserhalb von Rhino (Test)
    rg = None

MM = 0.001  # IFC in Millimeter -> Rhino in Meter


# ----------------------------------------------------------------- Parser
def read_ifc(path):
    ents = {}
    pat = re.compile(r"^#(\d+)\s*=\s*([A-Z0-9_]+)\s*\((.*)\);\s*$")
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                ents[int(m.group(1))] = (m.group(2), m.group(3))
    return ents


def split_args(s):
    out, depth, cur, inq = [], 0, "", False
    for ch in s:
        if ch == "'" :
            inq = not inq
        if not inq and ch == "(":
            depth += 1
        elif not inq and ch == ")":
            depth -= 1
        if ch == "," and depth == 0 and not inq:
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return out


def ref(a):
    return int(a.strip().lstrip("#"))


def nums(a):
    return [float(x) for x in re.findall(r"-?\d+\.?\d*(?:E[-+]?\d+)?", a)]


def placement(ents, lp_id):
    """IFCLOCALPLACEMENT -> (origin, zaxis, xaxis) in mm (nur absolute Platzierung)."""
    _, a = ents[lp_id]
    ax = ref(split_args(a)[1])
    _, aa = ents[ax]
    p, z, x = split_args(aa)
    o = nums(ents[ref(p)][1])
    zd = nums(ents[ref(z)][1]) if z != "$" else [0, 0, 1]
    xd = nums(ents[ref(x)][1]) if x != "$" else [1, 0, 0]
    return o, zd, xd


def extrusion(ents, pds_id):
    """IFCPRODUCTDEFINITIONSHAPE -> (Profilpunkte 2D, Tiefe) in mm."""
    reps = split_args(ents[pds_id][1])[2]
    rep_id = ref(reps.strip("()").split(",")[0])
    items = split_args(ents[rep_id][1])[3]
    solid_id = ref(items.strip("()").split(",")[0])
    prof, _pos, _dir, depth = split_args(ents[solid_id][1])
    poly_id = ref(split_args(ents[ref(prof)][1])[2])
    plist_id = ref(split_args(ents[poly_id][1])[0])
    vals = nums(ents[plist_id][1])
    pts = list(zip(vals[0::2], vals[1::2]))
    return pts, float(depth)


def elements(ents, typ):
    res = []
    for i, (t, a) in sorted(ents.items()):
        if t == typ:
            args = split_args(a)
            guid = args[0].strip("'")
            name = args[2].strip("'")
            o, z, x = placement(ents, ref(args[5]))
            pts, depth = extrusion(ents, ref(args[6]))
            res.append(dict(guid=guid, name=name, o=o, z=z, x=x, pts=pts, depth=depth))
    return res


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def build_model(path, H):
    ents = read_ifc(path)
    cols = elements(ents, "IFCCOLUMN")
    beams = elements(ents, "IFCBEAM")
    slabs = elements(ents, "IFCSLAB")
    H_old = max(c["depth"] for c in cols)       # mm
    H_new = H * 1000.0
    dz = H_new - H_old                          # Verschiebung der Balken
    for c in cols:
        c["depth"] = H_new
    for b in beams:
        b["o"] = [b["o"][0], b["o"][1], b["o"][2] + dz]
    return cols, beams, slabs, H_old, H_new


# ------------------------------------------------------------ Geometrie
def box_brep(e):
    o, z, x = e["o"], e["z"], e["x"]
    y = cross(z, x)
    pl = rg.Plane(rg.Point3d(*[v*MM for v in o]), rg.Vector3d(*x), rg.Vector3d(*y))
    xs = [p[0] for p in e["pts"]]; ys = [p[1] for p in e["pts"]]
    bx = rg.Box(pl, rg.Interval(min(xs)*MM, max(xs)*MM),
                rg.Interval(min(ys)*MM, max(ys)*MM),
                rg.Interval(0, e["depth"]*MM))
    return bx.ToBrep()


def axis(e):
    """Schwerachse eines Stabes (Profil zentrisch um Platzierung)."""
    o, z = e["o"], e["z"]
    p0 = rg.Point3d(*[v*MM for v in o])
    p1 = p0 + rg.Vector3d(*z) * (e["depth"]*MM)
    return rg.Line(p0, p1)


if rg is not None and globals().get("ifc_path"):
    H = globals().get("H") or 3.60
    cols, bms, slabs, H_old, H_new = build_model(ifc_path, H)
    columns = [box_brep(c) for c in cols]
    beams = [box_brep(b) for b in bms]
    slab = [box_brep(s) for s in slabs] if globals().get("show_slab") else []

    beam_axes = [axis(b) for b in bms]
    z_sys = beam_axes[0].From.Z                     # Systemachse Riegel
    col_axes, supports = [], []
    for c in cols:
        p0 = rg.Point3d(c["o"][0]*MM, c["o"][1]*MM, c["o"][2]*MM)
        col_axes.append(rg.Line(p0, rg.Point3d(p0.X, p0.Y, z_sys)))
        supports.append(p0)

    col_names = [c["name"] for c in cols]
    col_guids = [c["guid"] for c in cols]
    beam_names = [b["name"] for b in bms]
    beam_guids = [b["guid"] for b in bms]
    info = ("Stuetzenhoehe IFC: {:.2f} m -> neu: {:.2f} m | Systemachse Riegel z = {:.4f} m | "
            "{} Stuetzen, {} Balken").format(H_old/1000, H_new/1000, z_sys, len(cols), len(bms))
