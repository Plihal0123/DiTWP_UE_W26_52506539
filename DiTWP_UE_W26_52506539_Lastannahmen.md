# Lastannahmen – DiTWP Übung W26
Matrikelnummer 52506539 → X = 5, Y = 3, Z = 9 → XY = 53 → Standort **Bregenz**

## 1 System (aus IFC `ifc_539.ifc`, Höhe angepasst)
| Bauteil | Abmessung | Lage |
|---|---|---|
| Bodenplatte (nicht modelliert) | 7000 × 3550 × 450 mm | OK Platte z = 0,45 m |
| Stützen C1–C3 | 450 × 450 mm, **H = 3,60 m** (statt 4,50 m) | x = 0,45 / 3,50 / 6,55 m; y = 1,775 m |
| Riegel Beam_1, Beam_2 | b/h = 450 × 675 mm, Zweifeldträger 2 × 3,05 m | Systemachse z = 0,45 + 3,60 + 0,3375 = 4,3875 m |

Auflager: Stützenfüße auf z = 0,45 m (Punktlager, eingespannt bzw. lt. Vorgabe).
Bauwerkshöhe über Gelände: h ≈ 0,45 + 3,60 + 0,675 = **4,73 m**

## 2 Material (Vorschlag)
Beton **C30/37**, Betonstahl B550B, Betondeckung c_nom = **30 mm** (wie Beispiel in der Angabe)

## 3 Lastfälle
### LF 1 – Eigengewicht G
Automatisch in SOFiSTiK (γ = 25 kN/m³). Kontrolle Riegel: 0,45 · 0,675 · 25 = 7,59 kN/m

### LF 2 – Nutzlast Q_N
q = 5 + 0,1 · Z = 5 + 0,1 · 9 = **5,90 kN/m** (Gleichlast auf Riegel)
Feldweise Anordnung (LF 2a Feld 1, LF 2b Feld 2) empfohlen → max. Feld- und Stützmoment.

### LF 3 – Schnee S (ÖNORM B 1991-1-3:2022-05)
- eHORA, Bregenz Rathausstraße, Seehöhe 399 m: **s_k = 1,1 kN/m²**
- Flachdach: μ₁ = 0,8; C_e = 1,0; C_t = 1,0
- s = 0,8 · 1,0 · 1,0 · 1,1 = 0,88 kN/m²
- Einflussbreite 4 m → **s = 3,52 kN/m** auf Riegel

### LF 4 – Wind W (ÖNORM B 1991-1-4)
- eHORA, Bregenz: **v_b,0 = 25,50 m/s, q_b,0 = 0,41 kN/m²**
- Geländekategorie II (konservativ), z = 4,73 m < z_min = 5 m → z = 5 m
- q_p = q_b,0 · 2,1 · (z/10)^0,24 = 0,41 · 2,1 · 0,5^0,24 = **0,73 kN/m²**
- Wind in Rahmenebene (x-Richtung), d = 7,0 m, h/d = 0,68 → c_pe,10 interpoliert: Zone D = +0,76, Zone E = −0,41
- Einflussbreite 4 m, Linienlast auf Stützen (beide in +x):
  - Luvstütze C1: w_D = 0,76 · 0,73 · 4 = **2,22 kN/m**
  - Leestütze C3: w_E = 0,41 · 0,73 · 4 = **1,20 kN/m**
- Optional (offener Rahmen ohne Wände ⇒ ggf. Dachsog): c_pe ≈ −0,7 → 0,7 · 0,73 · 4 = 2,04 kN/m nach oben auf Riegel. Mit Lehrveranstaltung abklären, sonst nur horizontal ansetzen.

## 4 Kombinationsbeiwerte (ÖNORM B 1990-1)
| Einwirkung | γ (GZT) | ψ₀ | ψ₂ |
|---|---|---|---|
| G | 1,35 / 1,00 | – | – |
| Nutzlast (Kat. A/B) | 1,50 | 0,7 | 0,3 |
| Schnee (< 1000 m) | 1,50 | 0,5 | 0,0 |
| Wind | 1,50 | 0,6 | 0,0 |

## 5 Kombinationen
**GZT (6.10)**, z. B. Leiteinwirkung Nutzlast:
1,35 G + 1,5 Q_N + 1,5·0,5 S + 1,5·0,6 W
weitere Varianten mit Schnee bzw. Wind als Leiteinwirkung → in SOFiSTiK automatisch über AQB/`SUPERPOSITION` mit Einwirkungen (`ACT G, Q, S, W`) erzeugen lassen.

**GZG quasi-ständig:** G + 0,3 Q_N (+ 0 · S + 0 · W)

## 6 Plausibilitätskontrolle (Handrechnung Riegel)
q_Ed ≈ 1,35·7,59 + 1,5·5,90 + 0,75·3,52 = 21,7 kN/m
Stützmoment Zweifeldträger: M ≈ −q·l²/8 = −21,7 · 3,05² / 8 ≈ **−25 kNm**
→ SOFiSTiK-Ergebnis sollte in dieser Größenordnung liegen (Rahmenwirkung verringert es etwas).

Quellen: eHORA (hora.gv.at), Abfrage 05.12.2026; Angabe DiTWP_UE_Aufgabe_W26.pdf
