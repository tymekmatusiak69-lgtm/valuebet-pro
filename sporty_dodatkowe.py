import math
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from matematyka import poisson_over, oblicz_ev
from dane_pro_v2 import pobierz_kontuzje_espn, sprawdz_spadek_kursu

STREFACZASOWA_PL = ZoneInfo("Europe/Warsaw")
_BASE = "".join(["https://", "site.api.", "espn", ".com/apis/site/v2/sports"])
NHL_URL = f"{_BASE}/hockey/nhl"
TENIS_URLS = [
    ("ATP", f"{_BASE}/tennis/atp"),
    ("WTA", f"{_BASE}/tennis/wta")
]

def _dane_nhl_druzyna(team_id, dt_meczu):
    zd, st, ost5, b2b = [], [], [], False
    try:
        res = requests.get(f"{NHL_URL}/teams/{team_id}/schedule", timeout=6)
        if res.status_code == 200:
            for ev in res.json().get("events", []):
                komp = ev.get("competitions", [{}])[0]
                if not komp.get("status", {}).get("type", {}).get("completed", False):
                    continue
                dr = komp.get("competitors", [])
                if len(dr) != 2:
                    continue
                m = next((d for d in dr if str(d["team"]["id"]) == str(team_id)), None)
                r = next((d for d in dr if str(d["team"]["id"]) != str(team_id)), None)
                if m and r:
                    gm = int(float(m.get("score", {}).get("value", 0) if isinstance(m.get("score"), dict) else (m.get("score") or 0)))
                    gr = int(float(r.get("score", {}).get("value", 0) if isinstance(r.get("score"), dict) else (r.get("score") or 0)))
                    zd.append(gm); st.append(gr)
                    lit = "W" if gm > gr else "P"
                    ost5.append({"lit": lit, "date": ev.get("date", ""), "opis": f"{lit} {gm}:{gr} vs {r['team'].get('abbreviation', 'NHL')}"})
    except Exception:
        pass

    ost5 = ost5[-5:]
    if ost5 and dt_meczu:
        try:
            last_dt = datetime.fromisoformat(ost5[-1]["date"].replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
            if (dt_meczu - last_dt).total_seconds() <= 90000:
                b2b = True
        except Exception:
            pass
    sr_zd = round(sum(zd[-12:]) / len(zd[-12:]), 2) if zd else 3.05
    sr_st = round(sum(st[-12:]) / len(st[-12:]), 2) if st else 3.05
    return {"sr_zd": sr_zd, "sr_st": sr_st, "mecze": ost5, "b2b": b2b}

def pobierz_nhl(dzis_dt, historia_kursow):
    karty, typy_nhl, licznik = [], [], 0
    dni = [(dzis_dt + timedelta(days=i)).strftime("%Y%m%d") for i in range(3)]
    widziane = set()

    for d_str in dni:
        try:
            res = requests.get(f"{NHL_URL}/scoreboard", params={"dates": d_str}, timeout=8)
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

                sg, sa = _dane_nhl_druzyna(g_id, dt_pl), _dane_nhl_druzyna(a_id, dt_pl)
                kara_g, abs_g = pobierz_kontuzje_espn("hockey/nhl", g_id)
                kara_a, abs_a = pobierz_kontuzje_espn("hockey/nhl", a_id)

                xg_g = round(((sg["sr_zd"] + sa["sr_st"]) / 2.0) * 1.05 * (1.0 - kara_g) * (0.93 if sg["b2b"] else 1.0), 2)
                xg_a = round(((sa["sr_zd"] + sg["sr_st"]) / 2.0) * 0.95 * (1.0 - kara_a) * (0.93 if sa["b2b"] else 1.0), 2)

                p1_reg, px_reg, p2_reg = 0.0, 0.0, 0.0
                for g in range(9):
                    pg = (xg_g**g * math.exp(-xg_g)) / math.factorial(g)
                    for a in range(9):
                        pa = (xg_a**a * math.exp(-xg_a)) / math.factorial(a)
                        if g > a: p1_reg += pg * pa
                        elif g == a: px_reg += pg * pa
                        else: p2_reg += pg * pa

                p1_ml = round((p1_reg + px_reg * 0.52) * 100, 1)
                p2_ml = round(100.0 - p1_ml, 1)
                ov55 = poisson_over(xg_g + xg_a, 5.5) or 52.0
                ov65 = poisson_over(xg_g + xg_a, 6.5) or 36.0

                k1, k2 = None, None
                odds = komp.get("odds", [])
                if odds:
                    for key_o, tgt in [("homeTeamOdds", "k1"), ("awayTeamOdds", "k2")]:
                        ml = odds[0].get(key_o, {}).get("moneyLine")
                        if ml:
                            ml = float(ml)
                            dec = round((ml / 100.0) + 1.0, 2) if ml > 0 else round((100.0 / abs(ml)) + 1.0, 2)
                            if tgt == "k1": k1 = dec
                            else: k2 = dec

                spadek_txt, spadek_val = sprawdz_spadek_kursu(historia_kursow, eid, k1, k2)
                ev1, ev2 = oblicz_ev(p1_ml, k1), oblicz_ev(p2_ml, k2)
                best_ev = max([x for x in [ev1, ev2] if x is not None] or [0.0])
                has_vb = (best_ev >= 3.0) or (spadek_val >= 7.0)

                mecz_c = f"{g_naz} vs {a_naz}".replace("'", "")
                if has_vb:
                    wyb_typ = f"NHL ML 1: {g_naz} ({p1_ml}%)" if (ev1 or 0) >= (ev2 or 0) else f"NHL ML 2: {a_naz} ({p2_ml}%)"
                    wyb_k = k1 if (ev1 or 0) >= (ev2 or 0) else k2
                    wyb_sz = p1_ml if (ev1 or 0) >= (ev2 or 0) else p2_ml
                    if wyb_k:
                        typy_nhl.append({"mecz": mecz_c, "typ": wyb_typ, "kurs": wyb_k, "szansa": wyb_sz, "ev": best_ev, "sport": "nhl", "spadek": spadek_txt})

                kaf_g = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sg["mecze"]])
                kaf_a = "".join([f"<span class='badge {'win' if x['lit']=='W' else 'loss'}'>{x['opis']}</span>" for x in sa["mecze"]])
                werd = f"ML 1 ({p1_ml}% | EV +{ev1}%)" if (ev1 and ev1 >= 3.0) else (f"ML 2 ({p2_ml}% | EV +{ev2}%)" if (ev2 and ev2 >= 3.0) else f"Analiza: {p1_ml}% vs {p2_ml}%")
                sp_badge = f"<span class='vb-banner' style='background:#f59e0b;color:#000;'>{spadek_txt}</span>" if spadek_txt else ""

                karty.append(
                    f"<div class='card {'card-vb' if has_vb else ''}' data-sport='nhl' data-search='nhl hokej {g_naz.lower()} {a_naz.lower()}' data-vb='{'1' if has_vb else '0'}' data-spadek='{'1' if spadek_txt else '0'}' data-sklad='1'>"
                    f"<div class='match-header'><div><span class='league-badge' style='background:#0284c7;'>NHL</span><b>{c_str}</b>{sp_badge}</div><span class='verdict'>{werd}</span></div>"
                    f"<div class='teams-row'><div class='team'><div class='team-name'>{g_naz}</div><div class='team-record'>{bil_g} | xG: <b>{xg_g}</b></div><div class='team-prob'>{p1_ml}%</div></div>"
                    f"<div class='draw-box'><div class='draw-lbl'>REMIS 60'</div><div class='draw-prob'>{round(px_reg*100,1)}%</div></div>"
                    f"<div class='team'><div class='team-name'>{a_naz}</div><div class='team-record'>{bil_a} | xG: <b>{xg_a}</b></div><div class='team-prob'>{p2_ml}%</div></div></div>"
                    f"<div class='lineup-box'><span style='color:#94a3b8;'>{g_naz}:</span> {abs_g}<br><span style='color:#94a3b8;'>{a_naz}:</span> {abs_a}</div>"
                    f"<table class='comp-tbl'><tr><th>Rynek NHL</th><th>Szansa modelu</th><th>Kurs realny</th></tr>"
                    f"<tr><td>Zwyciezca z dogrywka (ML)</td><td>1: <b>{p1_ml}%</b> | 2: <b>{p2_ml}%</b></td><td>1: <b>@{k1 or '-'}</b> | 2: <b>@{k2 or '-'}</b></td></tr>"
                    f"<tr><td>Gole w meczu (Over / Under)</td><td>Ov 5.5: <b>{ov55}%</b> | Ov 6.5: <b>{ov65}%</b></td><td>Un 5.5: <b>{round(100-ov55,1)}%</b></td></tr></table>"
                    f"<div class='form-row'><div><div class='badges'>{kaf_g}</div></div><div><div class='badges'>{kaf_a}</div></div></div>"
                    f"<div class='card-footer'><div class='add-group'>"
                    f"<button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"NHL ML 1: {g_naz.replace(chr(39),'')}\", {k1 or 1.85}, {p1_ml})'>+ ML 1 (@{k1 or '-'})</button>"
                    f"<button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"NHL ML 2: {a_naz.replace(chr(39),'')}\", {k2 or 1.85}, {p2_ml})'>+ ML 2 (@{k2 or '-'})</button>"
                    f"<button class='btn-add sec' onclick='dodajDoKuponu(\"{mecz_c}\", \"NHL Over 5.5 gola\", 1.80, {ov55})'>+ Ov 5.5 ({ov55}%)</button>"
                    f"</div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet NHL &nearr;</a></div></div>"
                )
                licznik += 1
        except Exception:
            pass
    return "".join(karty), typy_nhl, licznik

def pobierz_tenis(dzis_dt, historia_kursow):
    karty, typy_tenis, licznik = [], [], 0
    widziane = set()

    for cykl, base_t in TENIS_URLS:
        try:
            res = requests.get(f"{base_t}/scoreboard", timeout=8)
            if res.status_code != 200:
                continue
            for ev in res.json().get("events", []):
                turniej = ev.get("name", cykl)
                for grp in ev.get("groupings", [{}]):
                    for komp in grp.get("competitions", []):
                        cid = komp.get("id", "")
                        if cid in widziane or komp.get("status", {}).get("type", {}).get("state", "") != "pre":
                            continue
                        widziane.add(cid)
                        dr = komp.get("competitors", [])
                        if len(dr) != 2:
                            continue
                        z1, z2 = dr[0], dr[1]
                        n1 = z1.get("athlete", {}).get("displayName", "Zawodnik 1")
                        n2 = z2.get("athlete", {}).get("displayName", "Zawodnik 2")
                        r1 = int(z1.get("curatedRank", {}).get("current", 120) or 120)
                        r2 = int(z2.get("curatedRank", {}).get("current", 120) or 120)
                        dt_pl = datetime.fromisoformat(komp.get("date", ev.get("date", "")).replace("Z", "+00:00")).astimezone(STREFACZASOWA_PL)
                        c_str = dt_pl.strftime("%d.%m.%Y godz. %H:%M")

                        # Model rankingowy + Market Blend (jesli API podaje realne kursy)
                        roznica_log = math.log(max(1, r2) / max(1, r1))
                        p1_raw = (1.0 / (1.0 + math.exp(-roznica_log * 0.65))) * 100

                        k1, k2 = None, None
                        odds = komp.get("odds", [])
                        if odds:
                            for key_o, tgt in [("homeTeamOdds", "k1"), ("awayTeamOdds", "k2")]:
                                ml = odds[0].get(key_o, {}).get("moneyLine")
                                if ml:
                                    ml = float(ml)
                                    dec = round((ml / 100.0) + 1.0, 2) if ml > 0 else round((100.0 / abs(ml)) + 1.0, 2)
                                    if tgt == "k1": k1 = dec
                                    else: k2 = dec

                        if k1 and k2:
                            imp1, imp2 = 1.0 / k1, 1.0 / k2
                            p1_raw = (p1_raw * 0.45) + ((imp1 / (imp1 + imp2)) * 100 * 0.55)

                        p1 = round(max(10.0, min(90.0, p1_raw)), 1)
                        p2 = round(100.0 - p1, 1)

                        spadek_txt, spadek_val = sprawdz_spadek_kursu(historia_kursow, cid, k1, k2)
                        ev1, ev2 = oblicz_ev(p1, k1), oblicz_ev(p2, k2)
                        best_ev = max([x for x in [ev1, ev2] if x is not None] or [0.0])
                        has_vb = (best_ev >= 3.0) or (spadek_val >= 7.0)

                        mecz_c = f"{n1} vs {n2}".replace("'", "")
                        if has_vb:
                            wyb_typ = f"Tenis 1: {n1} ({p1}%)" if (ev1 or 0) >= (ev2 or 0) else f"Tenis 2: {n2} ({p2}%)"
                            wyb_k = k1 if (ev1 or 0) >= (ev2 or 0) else k2
                            wyb_sz = p1 if (ev1 or 0) >= (ev2 or 0) else p2
                            if wyb_k:
                                typy_tenis.append({"mecz": mecz_c, "typ": wyb_typ, "kurs": wyb_k, "szansa": wyb_sz, "ev": best_ev, "sport": "tenis", "spadek": spadek_txt})

                        werd = f"1 ({p1}% | EV +{ev1}%)" if (ev1 and ev1 >= 3.0) else (f"2 ({p2}% | EV +{ev2}%)" if (ev2 and ev2 >= 3.0) else f"Model: {p1}% vs {p2}%")
                        sp_badge = f"<span class='vb-banner' style='background:#f59e0b;color:#000;'>{spadek_txt}</span>" if spadek_txt else ""

                        karty.append(
                            f"<div class='card {'card-vb' if has_vb else ''}' data-sport='tenis' data-search='tenis {cykl.lower()} {n1.lower()} {n2.lower()} {turniej.lower()}' data-vb='{'1' if has_vb else '0'}' data-spadek='{'1' if spadek_txt else '0'}' data-sklad='1'>"
                            f"<div class='match-header'><div><span class='league-badge' style='background:#8b5cf6;'>{cykl} | {turniej}</span><b>{c_str}</b>{sp_badge}</div><span class='verdict'>{werd}</span></div>"
                            f"<div class='teams-row'><div class='team'><div class='team-name'>{n1}</div><div class='team-record'>Ranking {cykl}: #{r1}</div><div class='team-prob'>{p1}%</div></div>"
                            f"<div class='draw-box'><div class='draw-lbl'>KURSY</div><div class='draw-prob' style='font-size:14px;'>{k1 or '-'} / {k2 or '-'}</div></div>"
                            f"<div class='team'><div class='team-name'>{n2}</div><div class='team-record'>Ranking {cykl}: #{r2}</div><div class='team-prob'>{p2}%</div></div></div>"
                            f"<div class='card-footer'><div class='add-group'>"
                            f"<button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"Tenis 1: {n1.replace(chr(39),'')}\", {k1 or 1.85}, {p1})'>+ 1 (@{k1 or '-'})</button>"
                            f"<button class='btn-add' onclick='dodajDoKuponu(\"{mecz_c}\", \"Tenis 2: {n2.replace(chr(39),'')}\", {k2 or 1.85}, {p2})'>+ 2 (@{k2 or '-'})</button>"
                            f"</div><a href='https://superbet.pl' target='_blank' class='btn-superbet'>Superbet Tenis &nearr;</a></div></div>"
                        )
                        licznik += 1
        except Exception:
            pass
    return "".join(karty), typy_tenis, licznik
