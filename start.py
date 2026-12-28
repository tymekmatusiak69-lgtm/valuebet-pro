import os
import webbrowser
import requests
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from matematyka import oblicz_h2h, oblicz_szanse_1x2, oblicz_ev
from pobieranie import (
    BASE_URL, STREFACZASOWA_PL, WSZYSTKIE_KODY_LIG,
    pobierz_dane_druzyny, pobierz_liderow_druzyny, pobierz_sklady_i_sedziego, parsuj_kursy_1x2
)
from rynki_pro import pobierz_rynki_pro
from szablon_strony import generuj_pelny_html
from powiadomienia import wyslij_alerty_na_telefon
from nba_silnik import pobierz_i_zbuduj_nba
from dane_pro_v2 import (
    wczytaj_historie_kursow, zapisz_historie_kursow,
    sprawdz_spadek_kursu, pobierz_kontuzje_espn
)
from sporty_dodatkowe import pobierz_nhl, pobierz_tenis

def _min_kurs_pl(szansa_pct):
    if not szansa_pct or szansa_pct <= 5:
        return 2.00
    return round(max(1.25, 1.03 / ((szansa_pct / 100.0) * 0.88)), 2)

def analizuj_lige_dzien(args):
    kod, data_str = args
    wyniki_ligi, bezp_typy, zapasowe = [], [], []
    try:
        res = requests.get(f"{BASE_URL}/{kod}/scoreboard", params={"dates": data_str}, timeout=8)
        if res.status_code != 200:
            return wyniki_ligi, bezp_typy, zapasowe
        dane = res.json()
        nazwa_ligi = dane.get("leagues", [{}])[0].get("name", kod.upper())
        for ev in dane.get("events", []):
            if ev.get("status", {}).get("type", {}).get("state", "") != "pre":
                continue
            event_id = ev.get("id", "")
            try:
                dt_pl = datetime.fromisoformat(ev.get("date", "").replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
                c_str = dt_pl.strftime("%d.%m.%Y godz. %H:%M")
            except Exception:
                dt_pl, c_str = None, ""
            komp = ev.get("competitions", [{}])[0]
            dr = komp.get("competitors", [])
            if len(dr) != 2:
                continue
            gosp = next((d for d in dr if d.get("homeAway") == "home"), dr[0])
            gosc = next((d for d in dr if d.get("homeAway") == "away"), dr[1])
            g_id, g_naz, f_g = gosp["team"]["id"], gosp["team"]["displayName"], gosp.get("form", "")
            a_id, a_naz, f_a = gosc["team"]["id"], gosc["team"]["displayName"], gosc.get("form", "")
            bil_g = gosp.get("records", [{}])[0].get("summary", "-")
            bil_a = gosc.get("records", [{}])[0].get("summary", "-")

            st_g = pobierz_dane_druzyny(kod, g_id, dt_pl, f_g)
            st_a = pobierz_dane_druzyny(kod, a_id, dt_pl, f_a)
            lid_g = pobierz_liderow_druzyny(kod, g_id)
            lid_a = pobierz_liderow_druzyny(kod, a_id)
            sklad_g, sklad_a, sedzia = pobierz_sklady_i_sedziego(kod, event_id, g_id, a_id)
            h2h_txt, h2h_g, h2h_a = oblicz_h2h(st_g["wszystkie"], a_id)
            kursy = parsuj_kursy_1x2(komp)
            p1, px, p2, xg_g, xg_a = oblicz_szanse_1x2(st_g, st_a, bil_g, bil_a, h2h_g, h2h_a, kursy)

            if kod in ("eng.1", "esp.1", "ger.1", "ita.1", "fra.1", "uefa.champions"):
                kg, _ = pobierz_kontuzje_espn(f"soccer/{kod}", g_id)
                ka, _ = pobierz_kontuzje_espn(f"soccer/{kod}", a_id)
                xg_g = round(xg_g * (1.0 - kg), 2)
                xg_a = round(xg_a * (1.0 - ka), 2)

            r = pobierz_rynki_pro(xg_g, xg_a, st_g, st_a, sedzia)
            p1x, px2 = round(p1 + px, 1), round(p2 + px, 1)
            mecz_clean = f"{g_naz} vs {a_naz}".replace("'", "")

            naj_bezp = max([
                (p1x, f"Podwojna szansa 1X ({g_naz})"),
                (px2, f"Podwojna szansa X2 ({a_naz})"),
                (r["ov15"], "Over 1.5 gola w meczu")
            ], key=lambda x: x[0])

            if naj_bezp[0] >= 75.0:
                mk = _min_kurs_pl(naj_bezp[0])
                zapasowe.append({
                    "mecz": mecz_clean,
                    "typ": f"{naj_bezp[1]} ({naj_bezp[0]}% | min @{mk})",
                    "kurs": mk, "szansa": naj_bezp[0], "ev": 3.0, "sport": "pilka"
                })

            ocenione = []
            if kursy and kursy.get("k1") and kursy.get("k2"):
                for sz, et, kr in [(p1, f"1 ({g_naz})", kursy["k1"]), (p2, f"2 ({a_naz})", kursy["k2"])]:
                    ev_val = oblicz_ev(sz, kr)
                    if ev_val and ev_val >= 3.0 and sz >= 52.0:
                        ocenione.append((sz, et, kr, ev_val))

            if ocenione:
                naj = max(ocenione, key=lambda x: x[3])
                has_vb, best_ev = True, naj[3]
                werd = f"VALUEBET: {naj[1]} ({naj[0]}% | @{naj[2]} | EV +{naj[3]}%)"
                bezp_typy.append({
                    "mecz": mecz_clean,
                    "typ": f"{naj[1]} ({naj[0]}% | EV +{naj[3]}%)", "kurs": naj[2],
                    "szansa": naj[0], "ev": naj[3], "sport": "pilka"
                })
            else:
                has_vb, best_ev = False, 0.0
                mk = _min_kurs_pl(naj_bezp[0])
                werd = f"Bezpieczny typ: {naj_bezp[1]} ({naj_bezp[0]}% | min @{mk})"

            wyniki_ligi.append({
                "event_id": event_id, "liga": nazwa_ligi, "czas": c_str, "gosp": g_naz, "gosc": a_naz,
                "bil_g": bil_g, "bil_a": bil_a, "st_g": st_g, "st_a": st_a,
                "lid_g": lid_g, "lid_a": lid_a, "sklad_g": sklad_g, "sklad_a": sklad_a,
                "sedzia": sedzia, "h2h": h2h_txt, "kursy": kursy, "p1": p1, "px": px, "p2": p2,
                "xg_g": xg_g, "xg_a": xg_a,
                "werdykt": werd, "has_vb": has_vb, "best_ev": best_ev,
                "sort_dt": dt_pl.timestamp() if dt_pl else 9999999999
            })
    except Exception:
        pass
    return wyniki_ligi, bezp_typy, zapasowe

def _zbuduj_5_kuponow_pro(wszystkie_vb, zapasowe_typy):
    if wszystkie_vb:
        pula = sorted(wszystkie_vb, key=lambda x: -x.get("ev", 0))
        etyk = "VALUEBET PRO"
    else:
        pula = sorted(zapasowe_typy, key=lambda x: -x.get("szansa", 0))
        etyk = "TOP PEWNIAKI (GRAJ OD KURSU MIN)"

    if not pula:
        return []

    kupony = []
    kupony.append((f"KUPON #1: SINGIEL DNIA ({etyk})", [pula[0]]))
    if len(pula) >= 2:
        kupony.append((f"KUPON #2: SINGIEL #2 ({etyk})", [pula[1]]))
    if len(pula) >= 2:
        kupony.append((f"KUPON #3: DUBEL DNIA (TOP 2)", pula[:2]))
    if len(pula) >= 4:
        kupony.append((f"KUPON #4: DUBEL PRO #2", pula[2:4]))
    if len(pula) >= 6:
        kupony.append((f"KUPON #5: DUBEL REZERWOWY", pula[4:6]))
    return kupony[:5]

def uruchom():
    dzis = datetime.now(STREFACZASOWA_PL)
    dni = [(dzis + timedelta(days=i)).strftime("%Y%m%d") for i in range(3)]
    historia_kursow = wczytaj_historie_kursow()
    analizy, pilka_vb, pilka_zap, widziane_id = [], [], [], set()

    zadania = [(kod, d) for kod in WSZYSTKIE_KODY_LIG for d in dni]
    with ThreadPoolExecutor(max_workers=15) as pool:
        for w_ligi, vb, zap in pool.map(analizuj_lige_dzien, zadania):
            for m in w_ligi:
                if m["event_id"] not in widziane_id:
                    widziane_id.add(m["event_id"])
                    k = m.get("kursy") or {}
                    sp_txt, _ = sprawdz_spadek_kursu(historia_kursow, m["event_id"], k.get("k1"), k.get("k2"))
                    if sp_txt:
                        m["werdykt"] = f"{sp_txt} | {m['werdykt']}"
                        m["has_vb"] = True
                    analizy.append(m)
            pilka_vb.extend(vb)
            pilka_zap.extend(zap)

    analizy.sort(key=lambda x: (-int(x["has_vb"]), -x["best_ev"], x["sort_dt"]))
    nba_html, alerty_nba, ile_nba, nba_vb = pobierz_i_zbuduj_nba(dzis, historia_kursow)
    nhl_html, nhl_vb, ile_nhl = pobierz_nhl(dzis, historia_kursow)
    tenis_html, tenis_vb, ile_tenis = pobierz_tenis(dzis, historia_kursow)

    zapisz_historie_kursow(historia_kursow)
    piec_kuponow = _zbuduj_5_kuponow_pro(pilka_vb + nba_vb + nhl_vb + tenis_vb, pilka_zap)

    dodatki = {
        "nba_html": nba_html, "ile_nba": ile_nba,
        "nhl_html": nhl_html, "ile_nhl": ile_nhl,
        "tenis_html": tenis_html, "ile_tenis": ile_tenis
    }
    html = generuj_pelny_html(dzis.strftime("%d.%m.%Y %H:%M"), analizy, piec_kuponow, dodatki)
    wyslij_alerty_na_telefon(analizy + alerty_nba, piec_kuponow)

    sciezka = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(html)
    if os.name == "nt":
        webbrowser.open("file://" + os.path.realpath(sciezka))

if __name__ == "__main__":
    uruchom()
