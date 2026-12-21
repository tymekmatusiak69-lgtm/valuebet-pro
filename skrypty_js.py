from js_dziennik import pobierz_js_dziennik

def pobierz_js(auto_kupon_json):
    dziennik_kod = pobierz_js_dziennik()
    return f"""
    let kupon = {auto_kupon_json};
    let filtrTryb = 'wszystkie';
    let wykresBudzetu = null;

    function ustawFiltr(tryb){{
        filtrTryb = (filtrTryb === tryb) ? 'wszystkie' : tryb;
        ['vb', 'sklad', 'pewniak'].forEach(t => {{
            let b = document.getElementById('btn-' + t);
            if(b) b.style.background = (filtrTryb === t) ? '#0284c7' : '#334155';
        }});
        filtruj();
    }}
    function filtruj(){{
        let q = document.getElementById('szukaj').value.toLowerCase();
        document.querySelectorAll('.card').forEach(c => {{
            let okTekst = c.dataset.search.includes(q);
            let okTryb = true;
            if(filtrTryb === 'vb') okTryb = (c.dataset.vb === '1');
            if(filtrTryb === 'sklad') okTryb = (c.dataset.sklad === '1');
            if(filtrTryb === 'pewniak') okTryb = (c.dataset.pewniak === '1');
            c.style.display = (okTekst && okTryb) ? 'block' : 'none';
        }});
    }}
    function sprawdzVB(uid){{
        let val = document.getElementById('sel-' + uid).value.split('|');
        let sz = parseFloat(val[0]), kr = parseFloat(document.getElementById('kurs-' + uid).value);
        let out = document.getElementById('wynik-' + uid);
        if(!kr || kr <= 1.0){{ out.innerHTML = "Wpisz kurs"; out.style.color = "#94a3b8"; return; }}
        let ev = ((sz / 100.0) * kr * 0.88 - 1) * 100;
        let minK = (1 / ((sz / 100.0) * 0.88)).toFixed(2);
        out.innerHTML = ev > 0 ? `VALUEBET! +${{ev.toFixed(1)}}% (Min: @${{minK}})` : `Brak value (${{ev.toFixed(1)}}% | Min: @${{minK}})`;
        out.style.color = ev > 0 ? "#10b981" : "#ef4444";
    }}
    function dodajZKalkulatora(uid, mecz){{
        let val = document.getElementById('sel-' + uid).value.split('|');
        let kr = parseFloat(document.getElementById('kurs-' + uid).value) || 1.85;
        dodajDoKuponu(mecz, val[1], kr, parseFloat(val[0]));
    }}
    function dodajDoKuponu(mecz, typ, kurs, szansa){{ kupon.push({{mecz, typ, kurs, szansa}}); renderujKupon(); }}
    function dodajPakiet(lista){{ lista.forEach(p => kupon.push(p)); renderujKupon(); }}
    function usunZKuponu(idx){{ kupon.splice(idx, 1); renderujKupon(); }}
    function zmienKurs(idx, nowy){{ kupon[idx].kurs = parseFloat(nowy) || 1.01; renderujKupon(); }}

    function renderujKupon(){{
        const lista = document.getElementById('kupon-lista');
        const pod = document.getElementById('kupon-podsumowanie');
        if(kupon.length === 0){{ lista.innerHTML = "<p style='color:#94a3b8;font-size:13px;'>Kupon jest pusty.</p>"; pod.innerHTML = ""; return; }}
        let ako = 1.0, szL = 1.0, html = "";
        kupon.forEach((p, idx) => {{
            ako *= p.kurs; szL *= (p.szansa / 100.0);
            let ev = ((p.szansa / 100.0) * p.kurs * 0.88 - 1) * 100;
            html += `<div class='coupon-item'><div style='display:flex;justify-content:space-between;'><b>${{p.mecz}}</b><span style='color:#ef4444;cursor:pointer;' onclick='usunZKuponu(${{idx}})'>X</span></div><div style='color:#38bdf8;'>${{p.typ}} (${{p.szansa}}%)</div><div>Kurs: <input type='number' step='0.05' class='coupon-input' value='${{p.kurs}}' onchange='zmienKurs(${{idx}}, this.value)'> <span style='color:${{ev>0?"#10b981":"#94a3b8"}};'>EV: ${{ev.toFixed(1)}}%</span></div></div>`;
        }});
        lista.innerHTML = html;
        let st = parseFloat(document.getElementById('stawka-input').value) || 50;
        let bank = parseFloat(document.getElementById('bankroll-input').value) || 1000;
        let wyg = st * ako * 0.88;
        let evAko = (szL * ako * 0.88 - 1) * 100;
        let kNetto = ako * 0.88;
        let kelly = kNetto > 1 ? (((szL * kNetto - 1) / (kNetto - 1)) * 0.25 * bank) : 0;
        let kellyTxt = kelly > 0 ? `<b style='color:#10b981;'>${{kelly.toFixed(0)}} PLN</b> (0.25 Kelly)` : "<span style='color:#ef4444;'>0 PLN (Brak EV)</span>";
        pod.innerHTML = `<div style='border-top:1px solid #334155;padding-top:10px;margin-top:8px;font-size:13px;'><div>AKO: <b>${{ako.toFixed(2)}}</b> | Szansa: <b>${{(szL*100).toFixed(1)}}%</b></div><div>EV (podatek 12%): <b style='color:${{evAko>0?"#10b981":"#f59e0b"}};'>${{evAko.toFixed(1)}}%</b></div><div>Sugerowana stawka: ${{kellyTxt}}</div><div style='background:#064e3b;color:#6ee7b7;padding:8px;border-radius:6px;margin-top:8px;text-align:center;font-size:15px;'>Wygrana: <b>${{wyg.toFixed(2)}} PLN</b></div><button class='btn-add' style='width:100%;margin-top:8px;padding:8px;' onclick='zapiszWDzienniku()'>Zapisz kupon do Dziennika i Budzetu</button></div>`;
    }}

    {dziennik_kod}

    window.onload = function(){{ renderujKupon(); renderujHistorie(); }};
    """