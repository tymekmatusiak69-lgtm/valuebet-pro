import json
import math
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from matematyka import oblicz_ev

NBA_URL = "".join(["https://", "site.api.", "espn", ".com/apis/site/v2/sports/basketball/nba"])
STREFACZASOWA_PL = ZoneInfo("Europe/Warsaw")

def _norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def _win_pct(bilans_str):
    try:
        if "-" in bilans_str:
            cz = [int(x) for x in bilans_str.split("-")]
            if len(cz) >= 2 and (cz[0] + cz[1]) > 0:
                return cz[0] / (cz[0] + cz[1])
    except Exception:
        pass
    return 0.50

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

    sr_zd5 = round(sum(x["zd"] for x in ost5) / len(ost5), 1) if ost5 else 113.5
    sr_st5 = round(sum(x["st"] for x in ost5) / len(ost5), 1) if ost5 else 113.5
    return {
        "dom_zd": round(sum(zd_dom) / len(zd_dom), 1) if zd_dom else sr_zd5,
        "dom_st": round(sum(st_dom) / len(st_dom), 1) if st_dom else sr_st5,
        "wyj_zd": round(sum(zd_wyj) / len(zd_wyj), 1) if zd_wyj else sr_zd5,
        "wyj_st": round(sum(st_wyj) / len(st_wyj), 1) if st_wyj else sr_st5,
        "sr_zd5": sr_zd5, "sr_st5": sr_st5, "mecze": ost5, "odp": odp, "b2b": b2b
    }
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

                of_g = sg["dom_zd"] * 0.65 + sg["sr_zd5"] * 0.35
                df_g = sg["dom_st"] * 0.65 + sg["sr_st5"] * 0.35
                of_a = sa["wyj_zd"] * 0.65 + sa["sr_zd5"] * 0.35
                df_a = sa["wyj_st"] * 0.65 + sa["sr_st5"] * 0.35

                pkt_g = round(((of_g * df_a) / 113.5) + 2.2 - (2.8 if sg["b2b"] else 0), 1)
                pkt_a = round(((of_a * df_g) / 113.5) - (2.8 if sa["b2b"] else 0), 1)

                korekta_bil = (_win_pct(bil_g) - _win_pct(bil_a)) * 12.0
                roznica = (pkt_g - pkt_a) + korekta_bil
                suma_pkt = round(pkt_g + pkt_a, 1)

                p1_raw = _norm_cdf(roznica / 12.5) * 100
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

                if k1 and k2:
                    imp1, imp2 = 1.0 / k1, 1.0 / k2
                    r_p1 = (imp1 / (imp1 + imp2)) * 100
                    p1_raw = (p1_raw * 0.60) + (r_p1 * 0.40)

                p1 = round(max(12.0, min(88.0, p1_raw)), 1)
                p2 = round(100.0 - p1, 1)

                p_g_plus45 = round(_norm_cdf((roznica + 4.5) / 12.5) * 100, 1)
                p_a_plus45 = round(_norm_cdf((-roznica + 4.5) / 12.5) * 100, 1)
                p_over = round((1.0 - _norm_cdf((linia_ou - suma_pkt) / 15.0)) * 100, 1)
                p_under = round(100.0 - p_over, 1)
                p_safe_ov = round((1.0 - _norm_cdf(((linia_ou - 6.0) - suma_pkt) / 15.0)) * 100, 1)

                ev1, ev2 = oblicz_ev(p1, k1), oblicz_ev(p2, k2)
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
                g_clean, a_clean = g_naz.replace("'", ""), a_naz.replace("'", "")
                uid = abs(hash(mecz_clean + c_str)) % 1000000
                b2b_g = "<span class='tag-warn'>B2B (zmeczenie)</span>" if sg["b2b"] else f"<span class='tag-ok'>Odp: {sg['odp']}d</span>"
                b2b_a = "<span class='tag-warn'>B2B (zmeczenie)</span>" if sa["b2b"] else f"<span class='tag-ok'>Odp: {sa['odp']}d</span>"
                kaf_g = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sg["mecze"]])
                kaf_a = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sa["mecze"]])
                szukaj = f"nba {g_naz} {a_naz} {'value' if has_vb else ''}".lower()

                bezp_h = (p_g_plus45, f"NBA Handicap {g_clean} +4.5", 1.55) if p1 >= p2 else (p_a_plus45, f"NBA Handicap {a_clean} +4.5", 1.55)
                bezp_ou = (p_safe_ov, f"NBA Safe Over {round(linia_ou - 6.0, 1)} pkt", 1.45)
                top2_json = json.dumps([
                    {"mecz": mecz_clean, "typ": bezp_h[1], "kurs": bezp_h[2], "szansa": bezp_h[0]},
                    {"mecz": mecz_clean, "typ": bezp_ou[1], "kurs": bezp_ou[2], "szansa": bezp_ou[0]}
                ], ensure_ascii=False).replace("'", "")

                opcje = (
                    f"<option value='{p1}|NBA 1: {g_clean}'>1 - {g_clean} wygra ({p1}%)</option>"
                    f"<option value='{p2}|NBA 2: {a_clean}'>2 - {a_clean} wygra ({p2}%)</option>"
                    f"<option value='{p_g_plus45}|NBA {g_clean} +4.5'>Handicap {g_clean} +4.5 ({p_g_plus45}%)</option>"
                    f"<option value='{p_a_plus45}|NBA {a_clean} +4.5'>Handicap {a_clean} +4.5 ({p_a_plus45}%)</option>"
                    f"<option value='{p_over}|NBA Over {linia_ou}'>Over {linia_ou} pkt ({p_over}%)</option>"
                    f"<option value='{p_under}|NBA Under {linia_ou}'>Under {linia_ou} pkt ({p_under}%)</option>"
                )

                karty.append(f"<div class='card card-nba {'card-vb' if has_vb else ''}' data-sport='nba' data-search='{szukaj}' data-vb='{'1' if has_vb else '0'}' data-sklad='1' data-pewniak='{'1' if max(p1,p2)>=68 else '0'}'><div class='match-header'><div><span class='league-badge' style='background:#ea580c;'>NBA</span><span>{c_str}</span>{f"<span class='vb-banner'>VALUEBET (+{best_ev}%)</span>" if has_vb else ''}</div><span class='verdict'>Model PRO: <b>{werd}</b></span></div><div class='teams-row'><div class='team'><div class='team-name'>{g_naz}</div><div class='team-record'>{bil_g} | Prog: <b>{pkt_g} pkt</b></div><div>{b2b_g}</div><div class='team-prob'>{p1}%</div></div><div class='draw-box'><div class='draw-lbl'>SUMA PKT</div><div class='draw-prob'>{suma_pkt}</div></div><div class='team'><div class='team-name'>{a_naz}</div><div class='team-record'>{bil_a} | Prog: <b>{pkt_a} pkt</b></div><div>{b2b_a}</div><div class='team-prob'>{p2}%</div></div></div><div class='progress-bar'><div class='p-home' style='width:{p1}%;'></div><div class='p-away' style='width:{p2}%;'></div></div><div class='market-box'><b style='color:#fb923c;'>Superbet NBA:</b> <select id='sel-{uid}' style='background:#1e293b;color:#fff;max-width:220px;' onchange='sprawdzVB({uid})'>{opcje}</select> Kurs: <input type='number' id='kurs-{uid}' step='0.05' style='width:60px;background:#1e293b;color:#fff;' oninput='sprawdzVB({uid})'> <span id='wynik-{uid}'></span> <button class='btn-add' onclick=\"dodajZKalkulatora({uid}, '{mecz_clean}')\">+ Kupon</button></div><table class='comp-tbl'><tr><th>Analiza NBA PRO</th><th>{g_naz}</th><th>{a_naz}</th></tr><tr><td>Srednia pkt (Dom/Wyj)</td><td>Dom: <b>{sg['dom_zd']}</b> / Str: <b>{sg['dom_st']}</b></td><td>Wyj: <b>{sa['wyj_zd']}</b> / Str: <b>{sa['wyj_st']}</b></td></tr><tr><td>Handicap (+4.5 pkt)</td><td>{g_clean} +4.5: <b>{p_g_plus45}%</b></td><td>{a_clean} +4.5: <b>{p_a_plus45}%</b></td></tr><tr><td>Linia O/U ({linia_ou} pkt)</td><td>Over {linia_ou}: <b>{p_over}%</b></td><td>Under {linia_ou}: <b>{p_under}%</b></td></tr></table><div class='form-row'><div><div class='badges'>{kaf_g}</div></div><div><div class='badges'>{kaf_a}</div></div></div><div style='background:rgba(16,185,129,0.12);border:1px solid #10b981;border-radius:8px;padding:8px 10px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;font-size:12px;'><div><b style='color:#10b981;'>Bezpieczny typ PRO:</b> {bezp_h[1]} (<b>{bezp_h[0]}%</b>) + {bezp_ou[1]} (<b>{bezp_ou[0]}%</b>)</div><button class='btn-add' onclick='dodajPakiet({top2_json})'>+ Wrzuć na kupon</button></div><div class='card-footer'><div class='add-group'><button class='btn-add' onclick=\"dodajDoKuponu('{mecz_clean}', 'NBA 1: {g_clean}', {k1 or 1.85}, {p1})\">+ 1</button><button class='btn-add' onclick=\"dodajDoKuponu('{mecz_clean}', 'NBA 2: {a_clean}', {k2 or 1.85}, {p2})\">+ 2</button><button class='btn-add sec' onclick=\"dodajDoKuponu('{mecz_clean}', 'Over {linia_ou} pkt', 1.85, {p_over})\">+ Ov {linia_ou}</button></div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet &nearr;</a></div></div>")
                licznik += 1
        except Exception:
            pass
    return "".join(karty), alerty_nba, licznik
