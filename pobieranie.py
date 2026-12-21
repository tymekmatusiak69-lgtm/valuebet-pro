import requests
from pobieranie_pomoc import (
    BASE_URL, STREFACZASOWA_PL, WSZYSTKIE_KODY_LIG, MAPA_PUCHAR,
    pobierz_boxscore_meczu, pobierz_mecze_z_ligi
)

cache_druzyn = {}

def pobierz_sklady_i_sedziego(liga_kod, event_id, gosp_id, gosc_id):
    sklad_g, sklad_a, sedzia = [], [], ""
    try:
        res = requests.get(f"{BASE_URL}/{liga_kod}/summary", params={"event": event_id}, timeout=5)
        if res.status_code == 200:
            data = res.json()
            for roster in data.get("rosters", []):
                t_id = str(roster.get("team", {}).get("id"))
                gracze = [p.get("athlete", {}).get("displayName", "") for p in roster.get("roster", []) if p.get("starter", False)]
                if t_id == str(gosp_id):
                    sklad_g = gracze[:11]
                elif t_id == str(gosc_id):
                    sklad_a = gracze[:11]
            officials = data.get("gameInfo", {}).get("officials", [])
            if officials:
                sedzia = officials[0].get("displayName", "")
    except Exception:
        pass
    return sklad_g, sklad_a, sedzia

def pobierz_dane_druzyny(liga_kod, team_id, data_meczu_dt, forma_str=""):
    klucz = f"{liga_kod}_{team_id}"
    if klucz in cache_druzyn:
        return cache_druzyn[klucz]

    zakonczone = pobierz_mecze_z_ligi(liga_kod, team_id)
    liga_macierzysta = liga_kod
    jest_puchar = liga_kod in MAPA_PUCHAR

    if jest_puchar:
        znaleziono = False
        for kandydat in MAPA_PUCHAR[liga_kod]:
            mecze_ligowe = pobierz_mecze_z_ligi(kandydat, team_id)
            if len(mecze_ligowe) >= 3:
                zakonczone = mecze_ligowe
                liga_macierzysta = kandydat
                znaleziono = True
                break
        if not znaleziono:
            liga_macierzysta = "amatorzy"

    realna_proba = len(zakonczone)
    ost5 = zakonczone[-5:]
    while len(ost5) < 5:
        ost5.insert(0, {"event_id": "", "litera": "R", "pkt": 1, "zdobyte": 1, "stracone": 1, "dom": True, "rywal_id": "", "data_dt": None, "waga_rywala": 1.0, "opis": "Brak danych"})

    # Ważymy gole siłą rywala (Strength of Schedule) oraz przycinamy wyniki skrajne (max 3)
    def g_waz(m):
        return min(3, m["zdobyte"]) * m.get("waga_rywala", 1.0)

    def s_waz(m):
        return min(3, m["stracone"]) / max(0.8, m.get("waga_rywala", 1.0))

    m_dom = [m for m in zakonczone if m.get("dom")]
    m_wyj = [m for m in zakonczone if not m.get("dom")]

    sez_dom_zd = round(sum(g_waz(m) for m in m_dom) / len(m_dom), 2) if m_dom else round(sum(g_waz(m) for m in ost5) / 5.0, 2)
    sez_dom_st = round(sum(s_waz(m) for m in m_dom) / len(m_dom), 2) if m_dom else round(sum(s_waz(m) for m in ost5) / 5.0, 2)
    sez_wyj_zd = round(sum(g_waz(m) for m in m_wyj) / len(m_wyj), 2) if m_wyj else round(sum(g_waz(m) for m in ost5) / 5.0, 2)
    sez_wyj_st = round(sum(s_waz(m) for m in m_wyj) / len(m_wyj), 2) if m_wyj else round(sum(s_waz(m) for m in ost5) / 5.0, 2)

    rozne_l, kartki_l, celne_l, faule_l = [], [], [], []
    gracze_agg = {}
    ost6 = [m for m in zakonczone[-6:] if m.get("event_id")]
    for m_hist in ost6:
        bx = pobierz_boxscore_meczu(liga_macierzysta, m_hist["event_id"], team_id)
        if bx["rozne"] is not None:
            rozne_l.append(bx["rozne"])
        if bx["kartki"] is not None:
            kartki_l.append(bx["kartki"])
        if bx["strzaly_celne"] is not None:
            celne_l.append(bx["strzaly_celne"])
        if bx["faule"] is not None:
            faule_l.append(bx["faule"])
        for naz, gs in bx["gracze"].items():
            if naz not in gracze_agg:
                gracze_agg[naz] = {"sot": 0.0, "sh": 0.0, "starty": 0}
            gracze_agg[naz]["sot"] += gs["sot"]
            gracze_agg[naz]["sh"] += gs["sh"]
            gracze_agg[naz]["starty"] += 1

    top_strzelcy = []
    for naz, gs in sorted(gracze_agg.items(), key=lambda x: (x[1]["sot"], x[1]["sh"]), reverse=True)[:4]:
        st_cnt = max(1, gs["starty"])
        if st_cnt >= 2:  # Pokazujemy tylko zawodników z min. 2 występami w 1. składzie
            top_strzelcy.append({
                "nazwa": naz,
                "sr_sot": round(gs["sot"] / st_cnt, 2),
                "sr_sh": round(gs["sh"] / st_cnt, 2),
                "starty": st_cnt
            })

    sr_kartki_raw = (sum(kartki_l) / len(kartki_l)) if len(kartki_l) >= 3 else None
    sr_kartki = round((sr_kartki_raw * 0.75) + (1.9 * 0.25), 1) if sr_kartki_raw is not None else None
    sr_rozne = round(sum(rozne_l) / len(rozne_l), 1) if len(rozne_l) >= 3 else None
    sr_celne = round(sum(celne_l) / len(celne_l), 1) if len(celne_l) >= 3 else None
    sr_faule = round(sum(faule_l) / len(faule_l), 1) if len(faule_l) >= 3 else None

    odp, zmeczenie = 4, False
    for m_hist in reversed(ost5):
        if m_hist.get("data_dt") and data_meczu_dt:
            odp = max(0, int(round((data_meczu_dt - m_hist["data_dt"]).total_seconds() / 86400.0)))
            zmeczenie = (odp <= 3)
            break

    wynik = {
        "pkt_5": sum(m["pkt"] for m in ost5), "rozegrane": 5, "realna_proba": realna_proba,
        "sr_zd": round(sum(g_waz(m) for m in ost5) / 5.0, 2),
        "sr_st": round(sum(s_waz(m) for m in ost5) / 5.0, 2),
        "sez_dom_zd": sez_dom_zd, "sez_dom_st": sez_dom_st,
        "sez_wyj_zd": sez_wyj_zd, "sez_wyj_st": sez_wyj_st,
        "sr_rozne": sr_rozne, "sr_kartki": sr_kartki, "sr_celne": sr_celne, "sr_faule": sr_faule,
        "top_strzelcy": top_strzelcy,
        "liga_macierzysta": liga_macierzysta, "jest_puchar": jest_puchar,
        "mecze": ost5, "wszystkie": zakonczone, "odpoczynek": odp, "zmeczenie": zmeczenie
    }
    cache_druzyn[klucz] = wynik
    return wynik

def pobierz_liderow_druzyny(liga_kod, team_id):
    return []

def parsuj_kursy_1x2(komp):
    odds_list = komp.get("odds", [])
    if not odds_list:
        return None
    od = odds_list[0]
    def ml_dec(ml):
        try:
            ml = float(ml)
            return round((ml / 100.0) + 1.0, 2) if ml > 0 else round((100.0 / abs(ml)) + 1.0, 2)
        except Exception:
            return None
    return {
        "k1": ml_dec(od.get("homeTeamOdds", {}).get("moneyLine")),
        "kx": ml_dec(od.get("drawOdds", {}).get("moneyLine")),
        "k2": ml_dec(od.get("awayTeamOdds", {}).get("moneyLine")),
        "ou": od.get("overUnder", "-")
    }