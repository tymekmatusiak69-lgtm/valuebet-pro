import math
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from matematyka import oblicz_ev

NBA_URL = "".join(["https://", "site.api.", "espn", ".com/apis/site/v2/sports/basketball/nba"])
STREFACZASOWA_PL = ZoneInfo("Europe/Warsaw")

def _norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def _pobierz_dane_nba(team_id, dt_meczu):
    zd_dom, st_dom, zd_wyj, st_wyj, ost5 = [], [], [], [], []
    odp, b2b = 3, False
    try:
        res = requests.get(f"{NBA_URL}/teams/{team_id}/schedule", timeout=6)
        if res.status_code == 200:
            for ev in res.json().get("events", []):
                komp = ev.get("competitions", [{}])[0]
                if not komp.get("status", {}).get("type", {}).get("completed", False):
                    continue
                dr = komp.get("competitors", [])
                if len(dr) != 2:
                    continue
                moja = next((d for d in dr if str(d["team"]["id"]) == str(team_id)), None)
                rywal = next((d for d in dr if str(d["team"]["id"]) != str(team_id)), None)
                if moja and rywal:
                    sc_m, sc_r = moja.get("score", 0), rywal.get("score", 0)
                    pm = int(sc_m.get("value", 0)) if isinstance(sc_m, dict) else int(float(sc_m or 0))
                    pr = int(sc_r.get("value", 0)) if isinstance(sc_r, dict) else int(float(sc_r or 0))
                    dom = (moja.get("homeAway") == "home")
                    if dom:
                        zd_dom.append(pm); st_dom.append(pr)
                    else:
                        zd_wyj.append(pm); st_wyj.append(pr)
                    lit = "W" if pm > pr else "P"
                    ost5.append({
                        "lit": lit, "zd": pm, "st": pr, "date": ev.get("date", ""),
                        "opis": f"{lit} {pm}:{pr} vs {rywal['team'].get('abbreviation', 'NBA')}"
                    })
    except Exception:
        pass

    ost5 = ost5[-5:]
    if ost5 and dt_meczu:
        try:
            last_dt = datetime.fromisoformat(ost5[-1]["date"].replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
            odp = max(0, int(round((dt_meczu - last_dt).total_seconds() / 86400.0)))
            b2b = (odp <= 1)
        except Exception:
            pass

    sr_zd5 = round(sum(x["zd"] for x in ost5) / len(ost5), 1) if ost5 else 112.0
    sr_st5 = round(sum(x["st"] for x in ost5) / len(ost5), 1) if ost5 else 112.0
    return {
        "dom_zd": round(sum(zd_dom) / len(zd_dom), 1) if zd_dom else sr_zd5,
        "dom_st": round(sum(st_dom) / len(st_dom), 1) if st_dom else sr_st5,
        "wyj_zd": round(sum(zd_wyj) / len(zd_wyj), 1) if zd_wyj else sr_zd5,
        "wyj_st": round(sum(st_wyj) / len(st_wyj), 1) if st_wyj else sr_st5,
        "sr_zd5": sr_zd5, "sr_st5": sr_st5, "mecze": ost5, "odp": odp, "b2b": b2b
    }

def _pobierz_liderow_nba(team_id):
    out = []
    try:
        res = requests.get(f"{NBA_URL}/teams/{team_id}", timeout=5)
        if res.status_code == 200:
            for blok in res.json().get("team", {}).get("leaders", [])[:3]:
                kat = blok.get("shortDisplayName", blok.get("displayName", ""))
                ld = blok.get("leaders", [{}])[0]
                naz = ld.get("athlete", {}).get("displayName", "")
                val = ld.get("displayValue", "")
                if naz and val:
                    out.append(f"<b>{naz}</b> ({kat}: {val})")
    except Exception:
        pass
    return " | ".join(out) or "Brak danych liderow"
    def pobierz_i_zbuduj_nba(dzis_dt):
    karty, alerty_nba, licznik = [], [], 0
    dni = [(dzis_dt + timedelta(days=i)).strftime("%Y%m%d") for i in range(3)]
    widziane = set()

    for d_str in dni:
        try:
            res = requests.get(f"{NBA_URL}/scoreboard", params={"dates": d_str}, timeout=8)
            if res.status_code != 200:
                continue
            for ev in res.json().get("events", []):
                eid = ev.get("id", "")
                if eid in widziane or ev.get("status", {}).get("type", {}).get("state", "") != "pre":
                    continue
                widziane.add(eid)
                dt_pl = datetime.fromisoformat(ev.get("date", "").replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
                c_str = dt_pl.strftime("%d.%m.%Y godz. %H:%M")
                komp = ev.get("competitions", [{}])[0]
                dr = komp.get("competitors", [])
                if len(dr) != 2:
                    continue
                gosp = next((d for d in dr if d.get("homeAway") == "home"), dr[0])
                gosc = next((d for d in dr if d.get("homeAway") == "away"), dr[1])
                g_id, g_naz = gosp["team"]["id"], gosp["team"]["displayName"]
                a_id, a_naz = gosc["team"]["id"], gosc["team"]["displayName"]
                bil_g = gosp.get("records", [{}])[0].get("summary", "-")
                bil_a = gosc.get("records", [{}])[0].get("summary", "-")

                sg = _pobierz_dane_nba(g_id, dt_pl)
                sa = _pobierz_dane_nba(a_id, dt_pl)
                lid_g = _pobierz_liderow_nba(g_id)
                lid_a = _pobierz_liderow_nba(a_id)

                pkt_g = round(((sg["dom_zd"] * 0.6 + sg["sr_zd5"] * 0.4) + (sa["wyj_st"] * 0.6 + sa["sr_st5"] * 0.4)) / 2.0 + 1.8 - (2.5 if sg["b2b"] else 0), 1)
                pkt_a = round(((sa["wyj_zd"] * 0.6 + sa["sr_zd5"] * 0.4) + (sg["dom_st"] * 0.6 + sg["sr_st5"] * 0.4)) / 2.0 - (2.5 if sa["b2b"] else 0), 1)
                roznica = pkt_g - pkt_a
                suma_pkt = round(pkt_g + pkt_a, 1)

                p1 = round(_norm_cdf(roznica / 11.5) * 100, 1)
                p2 = round(100.0 - p1, 1)

                k1, k2, linia_ou = None, None, round(suma_pkt - 1.5, 1)
                odds = komp.get("odds", [])
                if odds:
                    od = odds[0]
                    if od.get("overUnder"):
                        linia_ou = float(od["overUnder"])
                    for key_o, target in [("homeTeamOdds", "k1"), ("awayTeamOdds", "k2")]:
                        ml = od.get(key_o, {}).get("moneyLine")
                        if ml:
                            ml = float(ml)
                            dec = round((ml / 100.0) + 1.0, 2) if ml > 0 else round((100.0 / abs(ml)) + 1.0, 2)
                            if target == "k1": k1 = dec
                            else: k2 = dec

                p_over = round((1.0 - _norm_cdf((linia_ou - suma_pkt) / 14.5)) * 100, 1)
                p_under = round(100.0 - p_over, 1)

                ev1 = oblicz_ev(p1, k1)
                ev2 = oblicz_ev(p2, k2)
                best_ev = max([x for x in [ev1, ev2] if x is not None] or [0.0])
                has_vb = best_ev > 2.0

                werd = f"1 ({g_naz} - {p1}%)" if p1 >= p2 else f"2 ({a_naz} - {p2}%)"
                if has_vb:
                    alerty_nba.append({
                        "event_id": eid, "liga": "NBA", "czas": c_str, "gosp": g_naz, "gosc": a_naz,
                        "werdykt": werd, "has_vb": True, "best_ev": best_ev,
                        "kursy": {"k1": k1, "kx": "-", "k2": k2}, "sklad_g": [], "sklad_a": []
                    })

                mecz_clean = f"{g_naz} vs {a_naz}".replace("'", "")
                uid = abs(hash(mecz_clean + c_str)) % 1000000
                b2b_g = "<span class='tag-warn'>B2B</span>" if sg["b2b"] else f"<span class='tag-ok'>Odp: {sg['odp']}d</span>"
                b2b_a = "<span class='tag-warn'>B2B</span>" if sa["b2b"] else f"<span class='tag-ok'>Odp: {sa['odp']}d</span>"
                kaf_g = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sg["mecze"]])
                kaf_a = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sa["mecze"]])
                szukaj = f"nba {g_naz} {a_naz} {'value' if has_vb else ''}".lower()

                opcje = (
                    f"<option value='{p1}|NBA 1: {g_naz.replace(chr(39),'')}'>1 - {g_naz} ({p1}%)</option>"
                    f"<option value='{p2}|NBA 2: {a_naz.replace(chr(39),'')}'>2 - {a_naz} ({p2}%)</option>"
                    f"<option value='{p_over}|NBA Over {linia_ou} pkt'>Over {linia_ou} ({p_over}%)</option>"
                    f"<option value='{p_under}|NBA Under {linia_ou} pkt'>Under {linia_ou} ({p_under}%)</option>"
                )

                karty.append(f"<div class='card card-nba {'card-vb' if has_vb else ''}' data-sport='nba' data-search='{szukaj}' data-vb='{'1' if has_vb else '0'}' data-sklad='1' data-pewniak='{'1' if max(p1,p2)>=68 else '0'}'><div class='match-header'><div><span class='league-badge' style='background:#ea580c;'>NBA</span><span>{c_str}</span></div><span class='verdict'>Model: <b>{werd}</b></span></div><div class='teams-row'><div class='team'><div class='team-name'>{g_naz}</div><div class='team-record'>{bil_g} | {pkt_g} pkt</div><div>{b2b_g}</div><div class='team-prob'>{p1}%</div></div><div class='draw-box'><div class='draw-lbl'>SUMA</div><div class='draw-prob'>{suma_pkt}</div></div><div class='team'><div class='team-name'>{a_naz}</div><div class='team-record'>{bil_a} | {pkt_a} pkt</div><div>{b2b_a}</div><div class='team-prob'>{p2}%</div></div></div><div class='market-box'><b style='color:#fb923c;'>Superbet NBA:</b> <select id='sel-{uid}' style='background:#1e293b;color:#fff;' onchange='sprawdzVB({uid})'>{opcje}</select> Kurs: <input type='number' id='kurs-{uid}' step='0.05' style='width:60px;background:#1e293b;color:#fff;' oninput='sprawdzVB({uid})'> <span id='wynik-{uid}'></span> <button class='btn-add' onclick=\"dodajZKalkulatora({uid}, '{mecz_clean}')\">+ Kupon</button></div><table class='comp-tbl'><tr><th>NBA</th><th>{g_naz}</th><th>{a_naz}</th></tr><tr><td>Dom/Wyj</td><td>{sg['dom_zd']} / {sg['dom_st']}</td><td>{sa['wyj_zd']} / {sa['wyj_st']}</td></tr><tr><td>O/U {linia_ou}</td><td>Over: <b>{p_over}%</b></td><td>Under: <b>{p_under}%</b></td></tr><tr><td>Liderzy</td><td style='font-size:11px;'>{lid_g}</td><td style='font-size:11px;'>{lid_a}</td></tr></table><div class='form-row'><div><div class='badges'>{kaf_g}</div></div><div><div class='badges'>{kaf_a}</div></div></div><div class='card-footer'><div class='add-group'><button class='btn-add' onclick=\"dodajDoKuponu('{mecz_clean}', 'NBA 1', {k1 or 1.85}, {p1})\">+ 1</button><button class='btn-add' onclick=\"dodajDoKuponu('{mecz_clean}', 'NBA 2', {k2 or 1.85}, {p2})\">+ 2</button><button class='btn-add sec' onclick=\"dodajDoKuponu('{mecz_clean}', 'Over {linia_ou}', 1.85, {p_over})\">+ Ov {linia_ou}</button></div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet &nearr;</a></div></div>")
                licznik += 1
        except Exception:
            pass
    return "".join(karty), alerty_nba, licznik
