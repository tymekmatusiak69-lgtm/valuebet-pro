import math

PODATEK_PL = 0.88

WAGA_LIGI = {
    "eng.1": 1.00, "esp.1": 0.98, "ger.1": 0.96, "ita.1": 0.96, "fra.1": 0.94,
    "por.1": 0.88, "ned.1": 0.88, "bel.1": 0.85, "tur.1": 0.84, "bra.1": 0.86,
    "pol.1": 0.80, "sco.1": 0.80, "gre.1": 0.81, "sui.1": 0.80, "aut.1": 0.81,
    "cze.1": 0.81, "den.1": 0.80, "swe.1": 0.78, "nor.1": 0.78, "usa.1": 0.80,
    "arg.1": 0.83, "mex.1": 0.81, "jpn.1": 0.78, "sau.1": 0.79, "aus.1": 0.75,
    "eng.2": 0.82, "esp.2": 0.78, "ger.2": 0.79, "ita.2": 0.78, "fra.2": 0.77, "ned.2": 0.72,
    "eng.3": 0.70, "eng.4": 0.65, "amatorzy": 0.50
}

def poisson_over(srednia, linia):
    if srednia is None or srednia <= 0:
        return None
    prog = math.floor(linia) + 1
    p_ponizej = sum((srednia**k * math.exp(-srednia)) / math.factorial(k) for k in range(prog))
    return round((1.0 - p_ponizej) * 100, 1)

def oblicz_ev(szansa_pct, kurs, podatek=PODATEK_PL):
    if szansa_pct is None or not kurs or kurs <= 1.0 or szansa_pct <= 0:
        return None
    ev = ((szansa_pct / 100.0) * kurs * podatek) - 1.0
    return round(ev * 100, 1)

def oblicz_h2h(wszystkie_gosp, gosc_id):
    bezp = [m for m in wszystkie_gosp if m["rywal_id"] == str(gosc_id)]
    if not bezp:
        return "Brak H2H", 0, 0
    w_g = sum(1 for m in bezp if m["litera"] == "W")
    w_a = sum(1 for m in bezp if m["litera"] == "P")
    return f"H2H: {w_g}W-{len(bezp)-w_g-w_a}R-{w_a}P", w_g, w_a

def oblicz_szanse_1x2(st_g, st_a, bil_g, bil_a, h2h_g, h2h_a, kursy=None):
    zd_g = (st_g["sez_dom_zd"] * 0.65) + (st_g["sr_zd"] * 0.35)
    st_g_val = (st_g["sez_dom_st"] * 0.65) + (st_g["sr_st"] * 0.35)
    zd_a = (st_a["sez_wyj_zd"] * 0.65) + (st_a["sr_zd"] * 0.35)
    st_a_val = (st_a["sez_wyj_st"] * 0.65) + (st_a["sr_st"] * 0.35)

    zd_g = (zd_g * 0.72) + (1.35 * 0.28)
    st_g_val = (st_g_val * 0.72) + (1.35 * 0.28)
    zd_a = (zd_a * 0.72) + (1.35 * 0.28)
    st_a_val = (st_a_val * 0.72) + (1.35 * 0.28)

    w_g = WAGA_LIGI.get(st_g.get("liga_macierzysta", ""), 0.72)
    w_a = WAGA_LIGI.get(st_a.get("liga_macierzysta", ""), 0.72)
    roznica_klasy = (w_g / max(0.50, w_a)) ** 0.85

    xg_g = ((zd_g + st_a_val) / 2.0) * 1.06 * roznica_klasy
    xg_a = ((zd_a + st_g_val) / 2.0) * 0.94 / roznica_klasy

    if st_g.get("zmeczenie"):
        xg_g *= 0.92
    if st_a.get("zmeczenie"):
        xg_a *= 0.92

    xg_g = max(0.35, min(3.0, xg_g))
    xg_a = max(0.35, min(3.0, xg_a))

    p1, px, p2 = 0.0, 0.0, 0.0
    for g in range(9):
        pg = (xg_g**g * math.exp(-xg_g)) / math.factorial(g)
        for a in range(9):
            pa = (xg_a**a * math.exp(-xg_a)) / math.factorial(a)
            prob = pg * pa
            if (g == 0 and a == 0) or (g == 1 and a == 1):
                prob *= 1.22
            if g > a:
                p1 += prob
            elif g == a:
                px += prob
            else:
                p2 += prob

    suma = p1 + px + p2
    m_p1, m_px, m_p2 = (p1 / suma) * 100, (px / suma) * 100, (p2 / suma) * 100

    if kursy and kursy.get("k1") and kursy.get("kx") and kursy.get("k2"):
        imp1, impx, imp2 = 1.0 / kursy["k1"], 1.0 / kursy["kx"], 1.0 / kursy["k2"]
        imp_sum = imp1 + impx + imp2
        r_p1, r_px, r_p2 = (imp1 / imp_sum) * 100, (impx / imp_sum) * 100, (imp2 / imp_sum) * 100
        m_p1 = (m_p1 * 0.50) + (r_p1 * 0.50)
        m_px = (m_px * 0.50) + (r_px * 0.50)
        m_p2 = (m_p2 * 0.50) + (r_p2 * 0.50)

    p1_pct = round(m_p1, 1)
    px_pct = round(m_px, 1)
    p2_pct = round(100.0 - p1_pct - px_pct, 1)
    return p1_pct, px_pct, p2_pct, round(xg_g, 2), round(xg_a, 2)
