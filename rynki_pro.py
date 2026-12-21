import math
from matematyka import poisson_over

def _p_dok(sr, k):
    if sr is None or sr <= 0:
        return 0.0
    return (sr**k * math.exp(-sr)) / math.factorial(k)

def oblicz_wszystkie_rynki(m):
    xg_g = m.get("xg_g", 1.35)
    xg_a = m.get("xg_a", 1.15)
    gosp = m["gosp"].replace("'", "")
    gosc = m["gosc"].replace("'", "")

    btts_tak = 0.0
    # Handicap 3-drogowy (0:1 -> Gospodarz -1 | 1:0 -> Gosc -1)
    h01_1, h01_x, h01_2 = 0.0, 0.0, 0.0
    h10_1, h10_x, h10_2 = 0.0, 0.0, 0.0
    wyniki = []

    for g in range(7):
        pg = _p_dok(xg_g, g)
        for a in range(7):
            pa = _p_dok(xg_a, a)
            prob = pg * pa
            if (g == 0 and a == 0) or (g == 1 and a == 1):
                prob *= 1.18
            wyniki.append((f"{g}:{a}", prob))
            if g >= 1 and a >= 1:
                btts_tak += prob
            # Handicap (0:1)
            if (g - a) >= 2:
                h01_1 += prob
            elif (g - a) == 1:
                h01_x += prob
            else:
                h01_2 += prob
            # Handicap (1:0)
            if (a - g) >= 2:
                h10_2 += prob
            elif (a - g) == 1:
                h10_x += prob
            else:
                h10_1 += prob

    sm = sum(w[1] for w in wyniki) or 1.0
    btts_tak_p = round((btts_tak / sm) * 100, 1)
    btts_nie_p = round(100.0 - btts_tak_p, 1)

    h01 = (round((h01_1 / sm) * 100, 1), round((h01_x / sm) * 100, 1), round((h01_2 / sm) * 100, 1))
    h10 = (round((h10_1 / sm) * 100, 1), round((h10_x / sm) * 100, 1), round((h10_2 / sm) * 100, 1))

    wyniki_norm = sorted([(w, round((p / sm) * 100, 1)) for w, p in wyniki], key=lambda x: x[1], reverse=True)[:5]
    gole_g_0_5 = {k: round(_p_dok(xg_g, k) * 100, 1) for k in range(6)}
    gole_a_0_5 = {k: round(_p_dok(xg_a, k) * 100, 1) for k in range(6)}

    # Kandydaci do automatycznego Kuponu Meczowego (wybieramy top 3 najbezpieczniejsze)
    kandydaci = [
        (round(m["p1"] + m["px"], 1), f"1X ({gosp} lub X)", 1.35),
        (round(m["p2"] + m["px"], 1), f"X2 ({gosc} lub X)", 1.40),
        (poisson_over(xg_g + xg_a, 1.5), "Mecz Over 1.5 Gola", 1.30),
        (btts_tak_p, "BTTS: Obie strzela TAK", 1.75)
    ]

    opcje = [
        f"<option value='{m['p1']}|{gosp} wygra (1)'>1 - {gosp} wygra ({m['p1']}%)</option>",
        f"<option value='{m['px']}|Remis (X)'>X - Remis ({m['px']}%)</option>",
        f"<option value='{m['p2']}|{gosc} wygra (2)'>2 - {gosc} wygra ({m['p2']}%)</option>",
        f"<option value='{round(m['p1']+m['px'], 1)}|1X ({gosp} lub X)'>1X - {gosp} lub Remis ({round(m['p1']+m['px'], 1)}%)</option>",
        f"<option value='{round(m['p2']+m['px'], 1)}|X2 ({gosc} lub X)'>X2 - {gosc} lub Remis ({round(m['p2']+m['px'], 1)}%)</option>",
        f"<option value='{h01[0]}|Handicap (0:1) Typ 1'>Handicap (0:1) Typ 1 ({h01[0]}%)</option>",
        f"<option value='{h01[1]}|Handicap (0:1) Typ X'>Handicap (0:1) Typ X ({h01[1]}%)</option>",
        f"<option value='{h01[2]}|Handicap (0:1) Typ 2'>Handicap (0:1) Typ 2 ({h01[2]}%)</option>",
        f"<option value='{h10[0]}|Handicap (1:0) Typ 1'>Handicap (1:0) Typ 1 ({h10[0]}%)</option>",
        f"<option value='{h10[1]}|Handicap (1:0) Typ X'>Handicap (1:0) Typ X ({h10[1]}%)</option>",
        f"<option value='{h10[2]}|Handicap (1:0) Typ 2'>Handicap (1:0) Typ 2 ({h10[2]}%)</option>",
        f"<option value='{btts_tak_p}|BTTS: TAK'>BTTS: Obie strzela TAK ({btts_tak_p}%)</option>",
        f"<option value='{btts_nie_p}|BTTS: NIE'>BTTS: Obie strzela NIE ({btts_nie_p}%)</option>"
    ]

    for dw, pdw in wyniki_norm:
        opcje.append(f"<option value='{pdw}|Dokladny wynik {dw}'>Dokladny wynik: {dw} ({pdw}%)</option>")
    for k in range(6):
        opcje.append(f"<option value='{gole_g_0_5[k]}|{gosp}: dokladnie {k} goli'>{gosp} dokladnie {k} goli ({gole_g_0_5[k]}%)</option>")
    for k in range(6):
        opcje.append(f"<option value='{gole_a_0_5[k]}|{gosc}: dokladnie {k} goli'>{gosc} dokladnie {k} goli ({gole_a_0_5[k]}%)</option>")

    # Rożne przedziały
    rg, ra = m["st_g"]["sr_rozne"], m["st_a"]["sr_rozne"]
    rozne_prz = "Brak realnych danych"
    if rg is not None and ra is not None:
        sr_r = rg + ra
        p07 = round(sum(_p_dok(sr_r, k) for k in range(8)) * 100, 1)
        p810 = round(sum(_p_dok(sr_r, k) for k in range(8, 11)) * 100, 1)
        p11 = round(max(0.0, 100.0 - p07 - p810), 1)
        rozne_prz = f"0-7: <b>{p07}%</b> | 8-10: <b>{p810}%</b> | 11+: <b>{p11}%</b>"
        opcje.extend([
            f"<option value='{p07}|Rozne przedzial 0-7'>Rozne przedzial 0-7 ({p07}%)</option>",
            f"<option value='{p810}|Rozne przedzial 8-10'>Rozne przedzial 8-10 ({p810}%)</option>",
            f"<option value='{p11}|Rozne przedzial 11+'>Rozne przedzial 11+ ({p11}%)</option>"
        ])

    # Kartki przedziały
    kg, ka = m["st_g"]["sr_kartki"], m["st_a"]["sr_kartki"]
    kartki_prz = "Brak realnych danych"
    if kg is not None and ka is not None:
        sr_k = kg + ka
        pk02 = round(sum(_p_dok(sr_k, k) for k in range(3)) * 100, 1)
        pk34 = round(sum(_p_dok(sr_k, k) for k in range(3, 5)) * 100, 1)
        pk5 = round(max(0.0, 100.0 - pk02 - pk34), 1)
        kartki_prz = f"0-2: <b>{pk02}%</b> | 3-4: <b>{pk34}%</b> | 5+: <b>{pk5}%</b>"
        opcje.extend([
            f"<option value='{pk02}|Kartki przedzial 0-2'>Kartki przedzial 0-2 ({pk02}%)</option>",
            f"<option value='{pk34}|Kartki przedzial 3-4'>Kartki przedzial 3-4 ({pk34}%)</option>",
            f"<option value='{pk5}|Kartki przedzial 5+'>Kartki przedzial 5+ ({pk5}%)</option>"
        ])

    # Faule (mecz oraz drużyny)
    fg, fa = m["st_g"].get("sr_faule"), m["st_a"].get("sr_faule")
    faule_txt = "Brak realnych danych"
    if fg is not None and fa is not None:
        pf_m = poisson_over(fg + fa, 21.5)
        pf_g = poisson_over(fg, 10.5)
        pf_a = poisson_over(fa, 10.5)
        faule_txt = f"Mecz Ov 21.5: <b>{pf_m}%</b> | {gosp} Ov 10.5: <b>{pf_g}%</b> | {gosc} Ov 10.5: <b>{pf_a}%</b>"
        kandydaci.append((pf_m, "Faule w meczu Over 21.5", 1.75))
        opcje.extend([
            f"<option value='{pf_m}|Faule mecz: Over 21.5'>Mecz faule Ov 21.5 ({pf_m}%)</option>",
            f"<option value='{pf_g}|{gosp} faule: Over 10.5'>{gosp} faule Ov 10.5 ({pf_g}%)</option>",
            f"<option value='{pf_a}|{gosc} faule: Over 10.5'>{gosc} faule Ov 10.5 ({pf_a}%)</option>"
        ])

    # Celne strzały (mecz oraz drużyny)
    cg, ca = m["st_g"]["sr_celne"], m["st_a"]["sr_celne"]
    strzaly_txt = "Brak realnych danych"
    if cg is not None and ca is not None:
        psm = poisson_over(cg + ca, 7.5)
        psg = poisson_over(cg, 3.5)
        psa = poisson_over(ca, 3.5)
        strzaly_txt = f"Mecz Ov 7.5: <b>{psm}%</b> | {gosp} Ov 3.5: <b>{psg}%</b> | {gosc} Ov 3.5: <b>{psa}%</b>"
        opcje.extend([
            f"<option value='{psm}|Strzaly celne mecz: Over 7.5'>Mecz strzaly celne Ov 7.5 ({psm}%)</option>",
            f"<option value='{psg}|{gosp} strzaly celne: Over 3.5'>{gosp} strzaly celne Ov 3.5 ({psg}%)</option>",
            f"<option value='{psa}|{gosc} strzaly celne: Over 3.5'>{gosc} strzaly celne Ov 3.5 ({psa}%)</option>"
        ])

    # Zawodnicy: strzały (sh) i strzały celne (sot) z ostatnich 6 meczów
    zaw_html_g, zaw_html_a = [], []
    for dr_key, lista_out, sklad_potw in [("st_g", zaw_html_g, m["sklad_g"]), ("st_a", zaw_html_a, m["sklad_a"])]:
        for gr in m[dr_key].get("top_strzelcy", []):
            naz = gr["nazwa"].replace("'", "")
            p_sot = poisson_over(gr["sr_sot"], 0.5)
            p_sh = poisson_over(gr["sr_sh"], 1.5)
            w_skl = " <b style='color:#10b981;'>[SKLAD]</b>" if (sklad_potw and any(naz.split()[-1].lower() in x.lower() for x in sklad_potw)) else ""
            lista_out.append(f"<div><b>{naz}</b>{w_skl}: 1+ celny (<b>{p_sot}%</b>) | 2+ strzaly (<b>{p_sh}%</b>)</div>")
            opcje.append(f"<option value='{p_sot}|{naz}: 1+ strzal celny'>{naz}: 1+ strzal celny ({p_sot}%)</option>")
            opcje.append(f"<option value='{p_sh}|{naz}: 2+ strzaly ogolnie'>{naz}: 2+ strzaly ({p_sh}%)</option>")

    # Wybór Top 3 najbezpieczniejszych typów do automatycznego kuponu przy tym meczu
    kandydaci = [k for k in kandydaci if k[0] is not None]
    kandydaci.sort(key=lambda x: x[0], reverse=True)
    top3_mecz = kandydaci[:3]

    return {
        "opcje_html": "".join(opcje),
        "btts": f"TAK: <b>{btts_tak_p}%</b> | NIE: <b>{btts_nie_p}%</b>",
        "h01": f"1: <b>{h01[0]}%</b> | X: <b>{h01[1]}%</b> | 2: <b>{h01[2]}%</b>",
        "h10": f"1: <b>{h10[0]}%</b> | X: <b>{h10[1]}%</b> | 2: <b>{h10[2]}%</b>",
        "dw_top": " | ".join([f"<b>{w}</b> ({p}%)" for w, p in wyniki_norm[:3]]),
        "gole_g_0_5": " ".join([f"{k}g:<b>{v}%</b>" for k, v in gole_g_0_5.items()]),
        "gole_a_0_5": " ".join([f"{k}g:<b>{v}%</b>" for k, v in gole_a_0_5.items()]),
        "rozne_prz": rozne_prz, "kartki_prz": kartki_prz,
        "faule": faule_txt, "strzaly": strzaly_txt,
        "zaw_g": "".join(zaw_html_g) or "Brak danych strzalow",
        "zaw_a": "".join(zaw_html_a) or "Brak danych strzalow",
        "top3_mecz": top3_mecz
    }