import math
from matematyka import poisson_over

def _p_dokladny(xg_g, xg_a, g, a):
    pg = (xg_g**g * math.exp(-xg_g)) / math.factorial(g)
    pa = (xg_a**a * math.exp(-xg_a)) / math.factorial(a)
    prob = pg * pa
    if (g == 0 and a == 0) or (g == 1 and a == 1):
        prob *= 1.22
    return prob

def _polowa(xg_g, xg_a, wsp):
    xg1, xg2 = xg_g * wsp, xg_a * wsp
    w1, wx, w2 = 0.0, 0.0, 0.0
    for g in range(6):
        pg = (xg1**g * math.exp(-xg1)) / math.factorial(g)
        for a in range(6):
            pa = (xg2**a * math.exp(-xg2)) / math.factorial(a)
            if g > a: w1 += pg * pa
            elif g == a: wx += pg * pa
            else: w2 += pg * pa
    s = w1 + wx + w2
    return round((w1 / s) * 100, 1), round((wx / s) * 100, 1), round((w2 / s) * 100, 1)

def pobierz_rynki_pro(xg_g, xg_a, st_g, st_a, sedzia=""):
    suma_xg = xg_g + xg_a
    p_g0, p_a0 = math.exp(-xg_g), math.exp(-xg_a)
    btts_tak = round((1.0 - p_g0) * (1.0 - p_a0) * 100, 1)
    btts_nie = round(100.0 - btts_tak, 1)

    macierz = {}
    tot = 0.0
    for g in range(9):
        for a in range(9):
            w = _p_dokladny(xg_g, xg_a, g, a)
            macierz[(g, a)] = w
            tot += w
    for k in macierz:
        macierz[k] = (macierz[k] / tot) * 100.0

    top_cs = sorted(macierz.items(), key=lambda x: -x[1])[:8]
    cs_str = " | ".join([f"<b>{g}:{a}</b> ({round(p,1)}%)" for (g, a), p in top_cs])

    g01 = round(sum(p for (g, a), p in macierz.items() if g + a <= 1), 1)
    g23 = round(sum(p for (g, a), p in macierz.items() if 2 <= g + a <= 3), 1)
    g45 = round(sum(p for (g, a), p in macierz.items() if 4 <= g + a <= 5), 1)
    g6p = round(max(0.1, 100.0 - g01 - g23 - g45), 1)
    parz = round(sum(p for (g, a), p in macierz.items() if (g + a) % 2 == 0), 1)

    h_g_m25 = round(sum(p for (g, a), p in macierz.items() if (g - a) >= 3), 1)
    h_g_m15 = round(sum(p for (g, a), p in macierz.items() if (g - a) >= 2), 1)
    h_g_p15 = round(sum(p for (g, a), p in macierz.items() if (g - a) >= -1), 1)
    h_g_p25 = round(sum(p for (g, a), p in macierz.items() if (g - a) >= -2), 1)

    h_a_m25 = round(sum(p for (g, a), p in macierz.items() if (a - g) >= 3), 1)
    h_a_m15 = round(sum(p for (g, a), p in macierz.items() if (a - g) >= 2), 1)
    h_a_p15 = round(sum(p for (g, a), p in macierz.items() if (a - g) >= -1), 1)
    h_a_p25 = round(sum(p for (g, a), p in macierz.items() if (a - g) >= -2), 1)

        p1x_ov15 = round(sum(p for (g, a), p in macierz.items() if g >= a and (g + a) >= 2), 1)
    px2_ov15 = round(sum(p for (g, a), p in macierz.items() if a >= g and (g + a) >= 2), 1)
    p1x_un35 = round(sum(p for (g, a), p in macierz.items() if g >= a and (g + a) <= 3), 1)
    px2_un35 = round(sum(p for (g, a), p in macierz.items() if a >= g and (g + a) <= 3), 1)
    p1_ov15 = round(sum(p for (g, a), p in macierz.items() if g > a and (g + a) >= 2), 1)
    p2_ov15 = round(sum(p for (g, a), p in macierz.items() if a > g and (g + a) >= 2), 1)
    p1_btts = round(sum(p for (g, a), p in macierz.items() if g > a and g >= 1 and a >= 1), 1)
    p2_btts = round(sum(p for (g, a), p in macierz.items() if a > g and g >= 1 and a >= 1), 1)
    p1x_btts = round(sum(p for (g, a), p in macierz.items() if g >= a and g >= 1 and a >= 1), 1)
    px2_btts = round(sum(p for (g, a), p in macierz.items() if a >= g and g >= 1 and a >= 1), 1)
    ov25_btts = round(sum(p for (g, a), p in macierz.items() if (g + a) >= 3 and g >= 1 and a >= 1), 1)

    p1_ht, px_ht, p2_ht = _polowa(xg_g, xg_a, 0.44)
    p1_2h, px_2h, p2_2h = _polowa(xg_g, xg_a, 0.56)
    btts_ht = round((1.0 - math.exp(-xg_g * 0.44)) * (1.0 - math.exp(-xg_a * 0.44)) * 100, 1)

    sr_roz = st_g.get("sr_roz", 5.0) + st_a.get("sr_roz", 5.0)
    sr_kar = st_g.get("sr_kar", 2.0) + st_a.get("sr_kar", 2.0)
    sr_strz = (xg_g + xg_a) * 3.4

    return {
        "btts_tak": btts_tak, "btts_nie": btts_nie, "cs_str": cs_str,
        "ov05": poisson_over(suma_xg, 0.5) or 92.0, "ov15": poisson_over(suma_xg, 1.5) or 72.0,
        "ov25": poisson_over(suma_xg, 2.5) or 48.0, "ov35": poisson_over(suma_xg, 3.5) or 26.0,
        "ov45": poisson_over(suma_xg, 4.5) or 12.0, "ov55": poisson_over(suma_xg, 5.5) or 5.0,
        "g_ov05": poisson_over(xg_g, 0.5) or 72.0, "g_ov15": poisson_over(xg_g, 1.5) or 38.0,
        "g_ov25": poisson_over(xg_g, 2.5) or 15.0, "g_cs": round(p_a0 * 100, 1),
        "a_ov05": poisson_over(xg_a, 0.5) or 68.0, "a_ov15": poisson_over(xg_a, 1.5) or 32.0,
        "a_ov25": poisson_over(xg_a, 2.5) or 12.0, "a_cs": round(p_g0 * 100, 1),
        "g01": g01, "g23": g23, "g45": g45, "g6p": g6p, "parz": parz, "nieparz": round(100.0 - parz, 1),
        "h_g_m25": h_g_m25, "h_g_m15": h_g_m15, "h_g_p15": h_g_p15, "h_g_p25": h_g_p25,
        "h_a_m25": h_a_m25, "h_a_m15": h_a_m15, "h_a_p15": h_a_p15, "h_a_p25": h_a_p25,
        "p1x_ov15": p1x_ov15, "px2_ov15": px2_ov15, "p1x_un35": p1x_un35, "px2_un35": px2_un35,
        "p1_ov15": p1_ov15, "p2_ov15": p2_ov15, "p1_btts": p1_btts, "p2_btts": p2_btts,
        "p1x_btts": p1x_btts, "px2_btts": px2_btts, "ov25_btts": ov25_btts,
        "p1_ht": p1_ht, "px_ht": px_ht, "p2_ht": p2_ht,
        "p1x_ht": round(p1_ht + px_ht, 1), "px2_ht": round(p2_ht + px_ht, 1),
        "ov05_ht": poisson_over(suma_xg * 0.44, 0.5) or 68.0,
        "ov15_ht": poisson_over(suma_xg * 0.44, 1.5) or 31.0,
        "btts_ht": btts_ht, "p1_2h": p1_2h, "px_2h": px_2h, "p2_2h": p2_2h,
        "roz_ov75": poisson_over(sr_roz, 7.5) or 76.0, "roz_ov85": poisson_over(sr_roz, 8.5) or 64.0,
        "roz_ov95": poisson_over(sr_roz, 9.5) or 52.0, "roz_ov105": poisson_over(sr_roz, 10.5) or 40.0,
        "roz_ov115": poisson_over(sr_roz, 11.5) or 28.0,
        "kar_ov25": poisson_over(sr_kar, 2.5) or 74.0, "kar_ov35": poisson_over(sr_kar, 3.5) or 56.0,
        "kar_ov45": poisson_over(sr_kar, 4.5) or 38.0, "kar_ov55": poisson_over(sr_kar, 5.5) or 22.0,
        "strz_ov75": poisson_over(sr_strz, 7.5) or 65.0, "strz_ov95": poisson_over(sr_strz, 9.5) or 42.0
    }
