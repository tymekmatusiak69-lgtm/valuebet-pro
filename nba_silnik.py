import math
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from matematyka import oblicz_ev
from dane_pro_v2 import pobierz_kontuzje_espn, sprawdz_spadek_kursu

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
                    if moja.get("homeAway") == "home":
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

def pobierz_i_zbuduj_nba(dzis_dt, historia_kursow=None):
    historia_kursow = historia_kursow if historia_kursow is not None else {}
    karty, alerty_nba, bezp_nba, licznik = [], [], [], 0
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

                sg, sa = _pobierz_dane_nba(g_id, dt_pl), _pobierz_dane_nba(a_id, dt_pl)
                kara_g, abs_g = pobierz_kontuzje_espn("basketball/nba", g_id)
                kara_a, abs_a = pobierz_kontuzje_espn("basketball/nba", a_id)

                of_g = sg["dom_zd"] * 0.65 + sg["sr_zd5"] * 0.35
                df_g = sg["dom_st"] * 0.65 + sg["sr_st5"] * 0.35
                of_a = sa["wyj_zd"] * 0.65 + sa["sr_zd5"] * 0.35
                df_a = sa["wyj_st"] * 0.65 + sa["sr_st5"] * 0.35

                pkt_g = round((((of_g * df_a) / 113.5) + 2.2 - (2.8 if sg["b2b"] else 0)) * (1.0 - kara_g * 0.4), 1)
                pkt_a = round((((of_a * df_g) / 113.5) - (2.8 if sa["b2b"] else 0)) * (1.0 - kara_a * 0.4), 1)
                roznica = (pkt_g - pkt_a) + ((_win_pct(bil_g) - _win_pct(bil_a)) * 12.0)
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

                spadek_txt, spadek_val = sprawdz_spadek_kursu(historia_kursow, eid, k1, k2)
                if k1 and k2:
                    imp1, imp2 = 1.0 / k1, 1.0 / k2
                    p1_raw = (p1_raw * 0.55) + ((imp1 / (imp1 + imp2)) * 100 * 0.45)

                p1 = round(max(12.0, min(88.0, p1_raw)), 1)
                p2 = round(100.0 - p1, 1)
                p_over = round((1.0 - _norm_cdf((linia_ou - suma_pkt) / 15.0)) * 100, 1)
                p_under = round(100.0 - p_over, 1)

                # Liczymy prawdziwe EV wylacznie na realnych kursach z API (zero sztucznych 1.25!)
                ev1, ev2 = oblicz_ev(p1, k1), oblicz_ev(p2, k2)
                best_ev = max([x for x in [ev1, ev2] if x is not None] or [0.0])
                has_vb = (best_ev >= 3.0) or (spadek_val >= 7.0)

                g_clean, a_clean = g_naz.replace("'", ""), a_naz.replace("'", "")
                mecz_clean = f"{g_clean} vs {a_clean}"
                uid = abs(hash(mecz_clean + c_str)) % 1000000

                if has_vb:
                    wyb_typ = f"NBA 1: {g_clean} ({p1}% | EV +{ev1}%)" if (ev1 or 0) >= (ev2 or 0) else f"NBA 2: {a_clean} ({p2}% | EV +{ev2}%)"
                    wyb_k = k1 if (ev1 or 0) >= (ev2 or 0) else k2
                    wyb_sz = p1 if (ev1 or 0) >= (ev2 or 0) else p2
                    if wyb_k:
                        bezp_nba.append({"mecz": mecz_clean, "typ": wyb_typ, "kurs": wyb_k, "szansa": wyb_sz, "ev": best_ev, "sport": "nba"})

                werd = f"VALUEBET: 1 ({p1}% | @{k1} | EV +{ev1}%)" if (ev1 and ev1 >= 3.0) else (f"VALUEBET: 2 ({p2}% | @{k2} | EV +{ev2}%)" if (ev2 and ev2 >= 3.0) else f"Model: {p1}% vs {p2}%")
                sp_badge = f"<span class='vb-banner' style='background:#f59e0b;color:#000;'>{spadek_txt}</span>" if spadek_txt else ""
                b2b_g = "<span class='tag-warn'>B2B</span>" if sg["b2b"] else f"<span class='tag-ok'>Odp: {sg['odp']}d</span>"
                b2b_a = "<span class='tag-warn'>B2B</span>" if sa["b2b"] else f"<span class='tag-ok'>Odp: {sa['odp']}d</span>"
                kaf_g = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sg["mecze"]])
                kaf_a = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sa["mecze"]])

                h_g_p45 = round(_norm_cdf((roznica + 4.5) / 12.5) * 100, 1)
                h_g_p75 = round(_norm_cdf((roznica + 7.5) / 12.5) * 100, 1)
                h_a_p45 = round(_norm_cdf((-roznica + 4.5) / 12.5) * 100, 1)
                h_a_p75 = round(_norm_cdf((-roznica + 7.5) / 12.5) * 100, 1)
                ov_safe = round((1.0 - _norm_cdf(((linia_ou - 6.5) - suma_pkt) / 15.0)) * 100, 1)
                un_safe = round(_norm_cdf(((linia_ou + 6.5) - suma_pkt) / 15.0) * 100, 1)

                opcje_nba = (
                    f"<option value='{p1}|NBA 1: {g_clean}'>1 - {g_clean} ({p1}%)</option>"
                    f"<option value='{p2}|NBA 2: {a_clean}'>2 - {a_clean} ({p2}%)</option>"
                    f"<option value='{h_g_p45}|NBA {g_clean} +4.5'>Handicap {g_clean} +4.5 ({h_g_p45}%)</option>"
                    f"<option value='{h_g_p75}|NBA {g_clean} +7.5'>Handicap {g_clean} +7.5 ({h_g_p75}%)</option>"
                    f"<option value='{h_a_p45}|NBA {a_clean} +4.5'>Handicap {a_clean} +4.5 ({h_a_p45}%)</option>"
                    f"<option value='{h_a_p75}|NBA {a_clean} +7.5'>Handicap {a_clean} +7.5 ({h_a_p75}%)</option>"
                    f"<option value='{ov_safe}|NBA Over {round(linia_ou-6.5,1)}'>Over {round(linia_ou-6.5,1)} pkt ({ov_safe}%)</option>"
                    f"<option value='{p_over}|NBA Over {linia_ou}'>Over {linia_ou} pkt ({p_over}%)</option>"
                    f"<option value='{p_under}|NBA Under {linia_ou}'>Under {linia_ou} pkt ({p_under}%)</option>"
                    f"<option value='{un_safe}|NBA Under {round(linia_ou+6.5,1)}'>Under {round(linia_ou+6.5,1)} pkt ({un_safe}%)</option>"
                )

                pelna_nba = (
                    f"<details style='background:#0f172a;border:1px solid #fb923c;border-radius:8px;padding:10px;margin-bottom:10px;'>"
                    f"<summary style='cursor:pointer;font-weight:bold;color:#fb923c;font-size:13px;'>PELNA OFERTA NBA (HANDICAPY I LINIE PUNKTOWE) &darr;</summary>"
                    f"<table class='comp-tbl' style='margin-top:8px;'><tr><th>Rynek NBA</th><th>{g_naz}</th><th>{a_naz}</th></tr>"
                    f"<tr><td>Handicap +4.5 pkt</td><td><b>{h_g_p45}%</b></td><td><b>{h_a_p45}%</b></td></tr>"
                    f"<tr><td>Handicap +7.5 pkt</td><td><b>{h_g_p75}%</b></td><td><b>{h_a_p75}%</b></td></tr>"
                    f"<tr><td>Safe Linie O/U</td><td>Ov {round(linia_ou-6.5,1)}: <b>{ov_safe}%</b></td><td>Un {round(linia_ou+6.5,1)}: <b>{un_safe}%</b></td></tr>"
                    f"</table></details>"
                )

                nag = f"<div class='match-header'><div><span class='league-badge' style='background:#ea580c;'>NBA</span><span>{c_str}</span>{sp_badge}</div><span class='verdict'><b>{werd}</b></span></div>"
                dru = f"<div class='teams-row'><div class='team'><div class='team-name'>{g_naz}</div><div class='team-record'>{bil_g} | {pkt_g} pkt</div><div>{b2b_g}</div><div class='team-prob'>{p1}%</div></div><div class='draw-box'><div class='draw-lbl'>SUMA</div><div class='draw-prob'>{suma_pkt}</div></div><div class='team'><div class='team-name'>{a_naz}</div><div class='team-record'>{bil_a} | {pkt_a} pkt</div><div>{b2b_a}</div><div class='team-prob'>{p2}%</div></div></div>"
                abs_box = f"<div class='lineup-box'><span style='color:#94a3b8;'>{g_naz}:</span> {abs_g}<br><span style='color:#94a3b8;'>{a_naz}:</span> {abs_a}</div>"
                kal = f"<div class='market-box'><b style='color:#fb923c;'>Sprawdz kurs z Superbet:</b> <select id='sel-{uid}' style='background:#1e293b;color:#fff;max-width:210px;' onchange='sprawdzVB({uid})'>{opcje_nba}</select> Kurs: <input type='number' id='kurs-{uid}' step='0.05' style='width:60px;background:#1e293b;color:#fff;' oninput='sprawdzVB({uid})'> <span id='wynik-{uid}'></span> <button class='btn-add' onclick='dodajZKalkulatora({uid}, \"{mecz_clean}\")'>+ Kupon</button></div>"
                tab = f"<table class='comp-tbl'><tr><th>Statystyka NBA</th><th>{g_naz}</th><th>{a_naz}</th></tr><tr><td>Dom/Wyj</td><td>{sg['dom_zd']} / {sg['dom_st']}</td><td>{sa['wyj_zd']} / {sa['wyj_st']}</td></tr><tr><td>Linia O/U ({linia_ou})</td><td>Over: <b>{p_over}%</b></td><td>Under: <b>{p_under}%</b></td></tr></table><div class='form-row'><div><div class='badges'>{kaf_g}</div></div><div><div class='badges'>{kaf_a}</div></div></div>"
                sto = f"<div class='card-footer'><div class='add-group'><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_clean}\", \"NBA 1: {g_clean}\", {k1 or 1.85}, {p1})'>+ 1 (@{k1 or '-'})</button><button class='btn-add' onclick='dodajDoKuponu(\"{mecz_clean}\", \"NBA 2: {a_clean}\", {k2 or 1.85}, {p2})'>+ 2 (@{k2 or '-'})</button><button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_clean}\", \"NBA {g_clean} +4.5\", 1.50, {h_g_p45})'>+ {g_clean} +4.5</button></div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet &nearr;</a></div>"

                karty.append(f"<div class='card card-nba {'card-vb' if has_vb else ''}' data-sport='nba' data-search='nba {g_naz.lower()} {a_naz.lower()}' data-vb='{'1' if has_vb else '0'}' data-sklad='1'>{nag}{dru}{abs_box}{pelna_nba}{kal}{tab}{sto}</div>")

                licznik += 1
        except Exception:
            pass
    return "".join(karty), alerty_nba, licznik, bezp_nba
