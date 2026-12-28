import os
import webbrowser
import requests
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from matematyka import oblicz_h2h, oblicz_szanse_1x2
from pobieranie import (
    BASE_URL, STREFACZASOWA_PL, WSZYSTKIE_KODY_LIG,
    pobierz_dane_druzyny, pobierz_liderow_druzyny, pobierz_sklady_i_sedziego, parsuj_kursy_1x2
)
from rynki_pro import pobierz_rynki_pro
from szablon_strony import generuj_pelny_html
from powiadomienia import wyslij_alerty_na_telefon
from nba_silnik import pobierz_i_zbuduj_nba

def analizuj_lige_dzien(args):
    kod, data_str = args
    wyniki_ligi, bezp_typy = [], []
    try:
        res = requests.get(f"{BASE_URL}/{kod}/scoreboard", params={"dates": data_str}, timeout=8)
        if res.status_code != 200:
            return wyniki_ligi, bezp_typy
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
            r = pobierz_rynki_pro(xg_g, xg_a, st_g, st_a, sedzia)

            p1x, px2, p12 = round(p1 + px, 1), round(p2 + px, 1), round(p1 + p2, 1)
            un35, un45 = round(100.0 - r["ov35"], 1), round(100.0 - r["ov45"], 1)

            kandydaci = [
                (p1, f"1 ({g_naz})", kursy["k1"] if kursy else 1.40),
                (p2, f"2 ({a_naz})", kursy["k2"] if kursy else 1.40),
                (p1x, f"Podwojna szansa 1X ({g_naz})", 1.30),
                (px2, f"Podwojna szansa X2 ({a_naz})", 1.30),
                (p12, "Podwojna szansa 12", 1.25),
                (r["h_g_p15"], f"Handicap {g_naz} +1.5", 1.30),
                (r["h_a_p15"], f"Handicap {a_naz} +1.5", 1.32),
                (r["ov15"], "Over 1.5 gola w meczu", 1.30),
                (un35, "Under 3.5 gola w meczu", 1.35),
                (un45, "Under 4.5 gola w meczu", 1.20),
                (r["g_ov05"], f"{g_naz} Over 0.5 gola", 1.25),
                (r["a_ov05"], f"{a_naz} Over 0.5 gola", 1.28),
                (r["p1x_ht"], f"1. Polowa: 1X ({g_naz})", 1.25),
                (r["px2_ht"], f"1. Polowa: X2 ({a_naz})", 1.28)
            ]
            naj = max(kandydaci, key=lambda x: x[0])
            has_vb = naj[0] >= 80.0
            best_ev = round(naj[0] - 75.0, 1) if has_vb else 0.0
            werd = f"{naj[1]} ({naj[0]}%)" if has_vb else f"POMINAC (max {naj[0]}% < 80%)"

            if has_vb:
                bezp_typy.append({
                    "mecz": f"{g_naz} vs {a_naz}".replace("'", ""),
                    "typ": f"{naj[1]} ({naj[0]}%)", "kurs": naj[2], "szansa": naj[0], "sport": "pilka"
                })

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
    return wyniki_ligi, bezp_typy

def _zbuduj_5_kuponow(pilka_typy, nba_typy):
    pilka_typy.sort(key=lambda x: -x["szansa"])
    nba_typy.sort(key=lambda x: -x["szansa"])
    wszystkie = sorted(pilka_typy + nba_typy, key=lambda x: -x["szansa"])
    if len(wszystkie) < 3:
        return [("KUPON #1: NAJPEWNIEJSZE (80%+)", wszystkie)] if wszystkie else []

    kupony = []
    kupony.append(("KUPON #1: TOP 3 NAJPEWNIEJSZE (80%+)", wszystkie[:3]))

    k2 = pilka_typy[:2] + nba_typy[:1]
    if len(k2) == 3:
        kupony.append(("KUPON #2: MIESZANY PRO (2x PILKA + 1x NBA)", k2))

    k3 = pilka_typy[2:3] + nba_typy[1:3]
    if len(k3) == 3:
        kupony.append(("KUPON #3: MIESZANY PRO (1x PILKA + 2x NBA)", k3))

    if len(wszystkie) >= 6:
        kupony.append(("KUPON #4: TREBEL SNAJPERA (80%+)", wszystkie[3:6]))
    if len(wszystkie) >= 9:
        kupony.append(("KUPON #5: TREBEL REZERWOWY (80%+)", wszystkie[6:9]))
    elif len(wszystkie) >= 5:
        kupony.append(("KUPON #5: MIX PEWNIAKOW (80%+)", [wszystkie[1], wszystkie[3], wszystkie[4]]))

    return kupony[:5]

def uruchom():
    dzis = datetime.now(STREFACZASOWA_PL)
    dni = [(dzis + timedelta(days=i)).strftime("%Y%m%d") for i in range(3)]
    analizy, pilka_bezp, widziane_id = [], [], set()

    zadania = [(kod, d) for kod in WSZYSTKIE_KODY_LIG for d in dni]
    with ThreadPoolExecutor(max_workers=15) as pool:
        for w_ligi, bezp in pool.map(analizuj_lige_dzien, zadania):
            for m in w_ligi:
                if m["event_id"] not in widziane_id:
                    widziane_id.add(m["event_id"])
                    analizy.append(m)
            pilka_bezp.extend(bezp)

    analizy.sort(key=lambda x: (-int(x["has_vb"]), -x["best_ev"], x["sort_dt"]))
    nba_html, alerty_nba, ile_nba, nba_bezp = pobierz_i_zbuduj_nba(dzis)
    piec_kuponow = _zbuduj_5_kuponow(pilka_bezp, nba_bezp)

    html = generuj_pelny_html(dzis.strftime("%d.%m.%Y %H:%M"), analizy, piec_kuponow, nba_html, ile_nba)
    wyslij_alerty_na_telefon(analizy + alerty_nba, piec_kuponow)

    sciezka = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(html)
    if os.name == "nt":
        webbrowser.open("file://" + os.path.realpath(sciezka))

if __name__ == "__main__":
    uruchom()
