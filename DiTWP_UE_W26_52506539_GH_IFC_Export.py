# -*- coding: utf-8 -*-
"""
DiTWP UE W26 - Matr.Nr. 52506539
Grasshopper Script-Komponente (Rhino 8, Python 3): IFC-Export mit PSets

Schreibt das in Grasshopper geaenderte Modell (neue Stuetzenhoehe H) als neue
IFC4-Datei. Geometrie, Namen und GlobalIds stammen aus der Original-IFC,
geaendert werden:
  - Extrusionslaenge der Stuetzen  -> H
  - Hoehenlage der Riegel          -> auf neue Stuetzenoberkante
  - Pset_ConcreteElementGeneral    -> ConcreteCover, StrengthClass ausgefuellt
  - Pset_ColumnCommon / Pset_BeamCommon (LoadBearing = TRUE) neu angelegt

Eingaenge (Rechtsklick auf Eingang -> Type Hint):
    ifc_path : str    Original-IFC (gleiche File Path Komponente wie beim Import)
    H        : float  Stuetzenhoehe in m (gleicher Slider wie beim Import)
    cover    : float  Betondeckung in mm (z. B. 30)
    strength : str    Festigkeitsklasse (z. B. C30/37)
    write    : bool   True = Datei schreiben (Boolean Toggle)

Ausgaenge:
    out_path : str    Pfad der geschriebenen IFC-Datei
    info     : str    Zusammenfassung
"""
import os
import re
import time
import uuid

OUT_NAME = "DiTWP_UE_W26_52506539_3D-Modell_PSets.ifc"
_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def new_guid():
    """IFC-GlobalId (22 Zeichen, base64 nach IFC-Norm) aus einer UUID."""
    n = uuid.uuid4().int
    s = ""
    for _ in range(22):
        s = _CHARS[n % 64] + s
        n //= 64
    return _CHARS[int(_CHARS.index(s[0])) % 4] + s[1:]


def split_args(s):
    out, depth, cur, inq = [], 0, "", False
    for ch in s:
        if ch == "'":
            inq = not inq
        if not inq and ch == "(":
            depth += 1
        elif not inq and ch == ")":
            depth -= 1
        if ch == "," and depth == 0 and not inq:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return out


def ref(a):
    return int(a.strip().strip("()").split(",")[0].strip().lstrip("#"))


def fmt(v):
    return ("%.4f" % v).rstrip("0") if v != int(v) else "%d." % v


def export(ifc_path, H, cover=30.0, strength="C30/37", out_path=None):
    pat = re.compile(r"^#(\d+)\s*=\s*([A-Z0-9_]+)\s*\((.*)\);\s*$")
    with open(ifc_path, encoding="utf-8", errors="ignore") as f:
        lines = f.read().splitlines()
    ents, idx = {}, {}
    for i, line in enumerate(lines):
        m = pat.match(line.strip())
        if m:
            n = int(m.group(1))
            ents[n] = (m.group(2), m.group(3))
            idx[n] = i

    def solid_of(prod_args):
        pds = ref(split_args(prod_args)[6])
        rep = ref(split_args(ents[pds][1])[2])
        return ref(split_args(ents[rep][1])[3])

    def point_of(prod_args):
        lp = ref(split_args(prod_args)[5])
        ax = ref(split_args(ents[lp][1])[1])
        return ref(split_args(ents[ax][1])[0])

    def set_line(n, typ, args):
        lines[idx[n]] = "#%d=%s(%s);" % (n, typ, ",".join(args))

    cols = [n for n, (t, _) in sorted(ents.items()) if t == "IFCCOLUMN"]
    beams = [n for n, (t, _) in sorted(ents.items()) if t == "IFCBEAM"]

    # 1) Stuetzenhoehe
    H_new = float(H) * 1000.0
    H_old = 0.0
    for c in cols:
        s = solid_of(ents[c][1])
        a = split_args(ents[s][1])
        H_old = max(H_old, float(a[3]))
        a[3] = fmt(H_new)
        set_line(s, "IFCEXTRUDEDAREASOLID", a)
    dz = H_new - H_old

    # 2) Riegel absenken/anheben
    for b in beams:
        p = point_of(ents[b][1])
        xyz = [float(v) for v in re.findall(r"-?\d+\.?\d*(?:E[-+]?\d+)?", ents[p][1])]
        xyz[2] += dz
        lines[idx[p]] = "#%d=IFCCARTESIANPOINT((%s));" % (p, ",".join(fmt(v) for v in xyz))

    # 3) Pset_ConcreteElementGeneral ausfuellen
    for n, (t, a) in ents.items():
        if t == "IFCPROPERTYSINGLEVALUE":
            name = split_args(a)[0]
            if name == "'ConcreteCover'":
                lines[idx[n]] = "#%d=IFCPROPERTYSINGLEVALUE('ConcreteCover',$,IFCPOSITIVELENGTHMEASURE(%s),$);" % (n, fmt(float(cover)))
            elif name == "'StrengthClass'":
                lines[idx[n]] = "#%d=IFCPROPERTYSINGLEVALUE('StrengthClass',$,IFCLABEL('%s'),$);" % (n, strength)

    # 4) Pset_ColumnCommon / Pset_BeamCommon neu
    nid = max(ents) + 1
    new = []
    for elems, pset in ((cols, "Pset_ColumnCommon"), (beams, "Pset_BeamCommon")):
        for e in elems:
            prop, ps, rel = nid, nid + 1, nid + 2
            nid += 3
            new.append("#%d=IFCPROPERTYSINGLEVALUE('LoadBearing',$,IFCBOOLEAN(.T.),$);" % prop)
            new.append("#%d=IFCPROPERTYSET('%s',$,'%s',$,(#%d));" % (ps, new_guid(), pset, prop))
            new.append("#%d=IFCRELDEFINESBYPROPERTIES('%s',$,$,$,(#%d),#%d);" % (rel, new_guid(), e, ps))
    end = lines.index("ENDSEC;", idx[max(ents)])
    lines[end:end] = new

    # Header
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    for i, line in enumerate(lines):
        if line.startswith("FILE_NAME("):
            lines[i] = ("FILE_NAME('%s','%s',('52506539'),('HCW DiTWP'),"
                        "'Grasshopper Python IFC-Export','Rhino 8 / Grasshopper','');" % (OUT_NAME, stamp))
            break

    if not out_path:
        out_path = os.path.join(os.path.dirname(os.path.abspath(ifc_path)), OUT_NAME)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    msg = ("IFC geschrieben: %s | Stuetzen %.2f m -> %.2f m, Riegel dz = %.1f mm | "
           "%d Stuetzen, %d Riegel, Deckung %s mm, %s"
           % (os.path.basename(out_path), H_old / 1000, H_new / 1000, dz,
              len(cols), len(beams), fmt(float(cover)), strength))
    return out_path, msg


# ------------------------------------------------------ Grasshopper-Aufruf
try:
    import Rhino  # noqa: F401  -> laeuft in Grasshopper
    IN_GH = True
except ImportError:
    IN_GH = False

_g = globals()
if IN_GH:
    if _g.get("ifc_path") and _g.get("write"):
        out_path, info = export(ifc_path, _g.get("H") or 3.60,
                                _g.get("cover") or 30.0, _g.get("strength") or "C30/37")
    else:
        out_path, info = None, "write = False: keine Datei geschrieben"

if not IN_GH and __name__ == "__main__":
    import sys
    print(export(sys.argv[1], float(sys.argv[2]), out_path=sys.argv[3] if len(sys.argv) > 3 else None)[1])
