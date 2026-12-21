import requests
from datetime import datetime
from zoneinfo import ZoneInfo

BASE_URL = "".join(["https://", "site.api.", "espn", ".com/apis/site/v2/sports/soccer"])
STREFACZASOWA_PL = ZoneInfo("Europe/Warsaw")

WSZYSTKIE_KODY_LIG = [
    "pol.1", "pol.cup", "eng.1", "eng.2", "eng.3", "eng.4", "eng.fa", "eng.league_cup",
    "esp.1", "esp.2", "esp.copa_del_rey", "ita.1", "ita.2", "ita.coppa_italia",
    "ger.1", "ger.2", "ger.dfb_pokal", "fra.1", "fra.2", "fra.coupe_de_france",
    "ned.1", "ned.2", "por.1", "bel.1", "tur.1", "sco.1", "gre.1", "sui.1", "aut.1", "cze.1",
    "den.1", "swe.1", "nor.1", "rou.1", "hun.1", "cro.1",
    "uefa.champions", "uefa.europa", "uefa.europa.conf", "fifa.worldq.uefa",
    "usa.1", "mex.1", "bra.1", "arg.1", "sau.1", "jpn.1", "aus.1"
]

LIGI_KRAJOWE = [
    "pol.1", "eng.1", "eng.2", "eng.3", "eng.4", "esp.1", "esp.2",
    "ita.1", "ita.2", "ger.1", "ger.2", "fra.1", "fra.2",
    "ned.1", "ned.2", "por.1", "bel.1", "tur.1", "sco.1", "gre.1",
    "sui.1", "aut.1", "cze.1", "den.1", "swe.1", "nor.1"
]

MAPA_PUCHAR = {
    "pol.cup": ["pol.1"], "eng.fa": ["eng.1", "eng.2", "eng.3", "eng.4"],
    "eng.league_cup": ["eng.1", "eng.2", "eng.3", "eng.4"],
    "esp.copa_del_rey": ["esp.1", "esp.2"], "ita.coppa_italia": ["ita.1", "ita.2"],
    "ger.dfb_pokal": ["ger.1", "ger.2"], "fra.coupe_de_france": ["fra.1", "fra.2"],
    "uefa.champions": LIGI_KRAJOWE, "uefa.europa": LIGI_KRAJOWE, "uefa.europa.conf": LIGI_KRAJOWE
}

cache_boxscore = {}

def pobierz_boxscore_meczu(liga_kod, event_id, team_id):
    klucz = f"{event_id}_{team_id}"
    if klucz in cache_boxscore:
        return cache_boxscore[klucz]

    wynik = {"rozne": None, "kartki": None, "strzaly_celne": None, "faule": None, "gracze": {}}
    try:
        res = requests.get(f"{BASE_URL}/{liga_kod}/summary", params={"event": event_id}, timeout=5)
        if res.status_code == 200:
            data = res.json()
            for tm in data.get("boxscore", {}).get("teams", []):
                if str(tm.get("team", {}).get("id")) == str(team_id):
                    stats = {s.get("name"): s.get("displayValue") for s in tm.get("statistics", [])}
                    r_val = stats.get("wonCorners", stats.get("cornerKicks"))
                    y_val = stats.get("yellowCards")
                    s_val = stats.get("shotsOnTarget")
                    f_val = stats.get("foulsCommitted")
                    wynik["rozne"] = float(r_val) if r_val is not None else None
                    wynik["kartki"] = (float(y_val) + float(stats.get("redCards", 0))) if y_val is not None else None
                    wynik["strzaly_celne"] = float(s_val) if s_val is not None else None
                    wynik["faule"] = float(f_val) if f_val is not None else None
                    break

            for roster in data.get("rosters", []):
                if str(roster.get("team", {}).get("id")) == str(team_id):
                    for p in roster.get("roster", []):
                        # Liczymy strzały tylko z meczów, gdzie piłkarz grał w 1. składzie (starter)
                        if not p.get("starter", False):
                            continue
                        naz = p.get("athlete", {}).get("displayName", "")
                        if not naz:
                            continue
                        ps = {s.get("name"): float(s.get("value", 0)) for s in p.get("stats", []) if s.get("value") is not None}
                        wynik["gracze"][naz] = {
                            "sot": ps.get("shotsOnTarget", 0),
                            "sh": ps.get("totalShots", 0)
                        }
    except Exception:
        pass
    cache_boxscore[klucz] = wynik
    return wynik

def pobierz_mecze_z_ligi(kod_zrodla, team_id):
    zakonczone = []
    try:
        res = requests.get(f"{BASE_URL}/{kod_zrodla}/teams/{team_id}/schedule", params={"fixture": "false"}, timeout=6)
        if res.status_code == 200:
            for mecz in res.json().get("events", []):
                komp = mecz.get("competitions", [{}])[0]
                if komp.get("status", {}).get("type", {}).get("completed", False):
                    try:
                        m_dt = datetime.fromisoformat(mecz.get("date", "").replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
                    except Exception:
                        m_dt = None
                    dr = komp.get("competitors", [])
                    if len(dr) == 2:
                        moja = next((d for d in dr if str(d["team"]["id"]) == str(team_id)), None)
                        rywal = next((d for d in dr if str(d["team"]["id"]) != str(team_id)), None)
                        if moja and rywal:
                            sc_m, sc_r = moja.get("score", 0), rywal.get("score", 0)
                            g_zd = int(sc_m.get("value", 0)) if isinstance(sc_m, dict) else int(float(sc_m or 0))
                            g_st = int(sc_r.get("value", 0)) if isinstance(sc_r, dict) else int(float(sc_r or 0))
                            lit, pkt = ("W", 3) if g_zd > g_st else (("R", 1) if g_zd == g_st else ("P", 0))
                            skrot = rywal["team"].get("abbreviation", "???")
                            # Pobieramy bilans rywala do obliczenia Strength of Schedule (siły rywali)
                            bil_r = rywal.get("records", [{}])[0].get("summary", "")
                            waga_r = 1.0
                            if "-" in bil_r:
                                try:
                                    cz = [int(x) for x in bil_r.split("-")]
                                    if len(cz) == 3 and sum(cz) > 0:
                                        waga_r = 0.80 + ((cz[0] * 3 + cz[1]) / (sum(cz) * 3)) * 0.40
                                except Exception:
                                    pass
                            zakonczone.append({
                                "event_id": mecz.get("id", ""), "litera": lit, "pkt": pkt,
                                "zdobyte": g_zd, "stracone": g_st, "dom": (moja.get("homeAway") == "home"),
                                "rywal_id": str(rywal["team"]["id"]), "data_dt": m_dt,
                                "waga_rywala": round(waga_r, 2),
                                "opis": f"{lit} {g_zd}:{g_st} vs {skrot}"
                            })
    except Exception:
        pass
    return zakonczone