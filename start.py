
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
from szablon_strony import generuj_pelny_html
from powiadomienia import wyslij_alerty_na_telefon
from nba_silnik import pobierz_i_zbuduj_nba

def analizuj_lige_dzien(args):
    kod, data_str = args
    wyniki_ligi, vb_ligi = [], []
    try:
        res = requests.get(f"{BASE_URL}/{kod}/scoreboard", params={"dates": data_str}, timeout=8)
        if res.status_code != 200:
            return wyniki_ligi, vb_ligi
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
            werd = f"1 ({g_naz} - {p1}%)" if (p1 > p2 and p1 > px) else (f"2 ({a_naz} - {p2}%)" if (p2 > p1 and p2 > px) else f"X (Remis - {px}%)")

            has_vb, best_ev = False, 0.0
            if kursy and kursy["k1"] and kursy["k2"]:
                for t_kod, sz, kr in [("1", p1, kursy["k1"]), ("X", px, kursy["kx"]), ("2", p2, kursy["k2"])]:
                    ev_val = oblicz_ev(sz, kr)
                    if ev_val and ev_val > 2.0 and sz >= 45.0:
                        has_vb = True
                        if ev_val > best_ev:
                            best_ev = ev_val
                        vb_ligi.append({
                            "mecz": f"{g_naz} vs {a_naz}".replace("'", ""),
                            "typ": f"Wynik: {t_kod}", "kurs": kr, "szansa": sz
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
    return wyniki_ligi, vb_ligi

def uruchom():
    dzis = datetime.now(STREFACZASOWA_PL)
    dni = [(dzis + timedelta(days=i)).strftime("%Y%m%d") for i in range(3)]
    analizy, auto_kupon, widziane_id = [], [], set()

    zadania = [(kod, d) for kod in WSZYSTKIE_KODY_LIG for d in dni]
    with ThreadPoolExecutor(max_workers=15) as pool:
        for w_ligi, vb_ligi in pool.map(analizuj_lige_dzien, zadania):
            for m in w_ligi:
                if m["event_id"] not in widziane_id:
                    widziane_id.add(m["event_id"])
                    analizy.append(m)
            auto_kupon.extend(vb_ligi)

    analizy.sort(key=lambda x: (-int(x["has_vb"]), -x["best_ev"], x["sort_dt"]))
    nba_html, alerty_nba, ile_nba = pobierz_i_zbuduj_nba(dzis)
    html = generuj_pelny_html(dzis.strftime("%d.%m.%Y %H:%M"), analizy, auto_kupon[:3], nba_html, ile_nba)
    wyslij_alerty_na_telefon(analizy + alerty_nba)

    sciezka = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(html)
    if os.name == "nt":
        webbrowser.open("file://" + os.path.realpath(sciezka))

if __name__ == "__main__":
    uruchom()
