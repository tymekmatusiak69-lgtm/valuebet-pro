import math
from matematyka import poisson_over

def pobierz_rynki_pro(xg_g, xg_a, st_g, st_a, sedzia=""):
    p_g0 = math.exp(-xg_g)
    p_a0 = math.exp(-xg_a)
    btts_tak = round((1.0 - p_g0) * (1.0 - p_a0) * 100, 1)

    sr_roz = (st_g.get("sr_roz", 5.0) + st_a.get("sr_roz", 5.0))
    roz_over95 = poisson_over(sr_roz, 9.5) or 52.0

    sr_kar = (st_g.get("sr_kar", 2.0) + st_a.get("sr_kar", 2.0))
    kar_over35 = poisson_over(sr_kar, 3.5) or 54.0

    return {
        "btts_tak": btts_tak,
        "roz_over95": roz_over95,
        "kar_over35": kar_over35
    }
