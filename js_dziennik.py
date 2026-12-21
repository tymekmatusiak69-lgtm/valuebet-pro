def pobierz_js_dziennik():
    return """
    function pobierzHistorie(){ return JSON.parse(localStorage.getItem('vb_historia') || '[]'); }
    function zapiszHistorie(h){ localStorage.setItem('vb_historia', JSON.stringify(h)); renderujHistorie(); }

    function zapiszWDzienniku(){
        if(kupon.length === 0) return;
        let ako = 1.0;
        let opisy = kupon.map(p => { ako *= p.kurs; return `${p.mecz} (${p.typ} @${p.kurs})`; });
        let st = parseFloat(document.getElementById('stawka-input').value) || 50;
        let h = pobierzHistorie();
        h.push({ id: Date.now(), data: new Date().toLocaleString('pl-PL'), opis: opisy.join(' + '), ako: parseFloat(ako.toFixed(2)), stawka: st, wygrana: parseFloat((st * ako * 0.88).toFixed(2)), status: 'OCZEKUJE' });
        zapiszHistorie(h);
        kupon = [];
        renderujKupon();
    }

    function rozliczKupon(id, nowyStatus){
        let h = pobierzHistorie();
        let poz = h.find(x => x.id === id);
        if(poz) poz.status = nowyStatus;
        zapiszHistorie(h);
    }

    function usunZHistorii(id){
        zapiszHistorie(pobierzHistorie().filter(x => x.id !== id));
    }

    function wykryjKategorie(opis){
        let t = opis.toLowerCase();
        if(t.includes('kartk') || t.includes('faul')) return 'Kartki i Faule';
        if(t.includes('rozn')) return 'Rzuty Rozne';
        if(t.includes('gol') || t.includes('btts') || t.includes('dokladny')) return 'Bramki / BTTS';
        if(t.includes('strzal')) return 'Strzaly / Zawodnicy';
        return '1X2 / Podwojna Szansa';
    }

    function renderujHistorie(){
        let h = pobierzHistorie();
        let startBudzet = parseFloat(document.getElementById('bankroll-input').value) || 1000;
        let aktualny = startBudzet, obrot = 0, zyskNetto = 0, trafione = 0, rozliczone = 0;
        let etykiety = ['Start'], wartosci = [startBudzet];
        let rynkiStat = {};
        let html = "";

        h.forEach((p, i) => {
            let kolor = p.status === 'WYGRANY' ? '#10b981' : (p.status === 'PRZEGRANY' ? '#ef4444' : '#f59e0b');
            let kat = wykryjKategorie(p.opis);
            if(!rynkiStat[kat]) rynkiStat[kat] = {w: 0, r: 0, zysk: 0};

            if(p.status === 'WYGRANY'){
                let bilans = p.wygrana - p.stawka;
                aktualny += bilans; zyskNetto += bilans; obrot += p.stawka; trafione++; rozliczone++;
                rynkiStat[kat].w++; rynkiStat[kat].r++; rynkiStat[kat].zysk += bilans;
                etykiety.push(`#${i+1}`); wartosci.push(parseFloat(aktualny.toFixed(2)));
            } else if(p.status === 'PRZEGRANY'){
                aktualny -= p.stawka; zyskNetto -= p.stawka; obrot += p.stawka; rozliczone++;
                rynkiStat[kat].r++; rynkiStat[kat].zysk -= p.stawka;
                etykiety.push(`#${i+1}`); wartosci.push(parseFloat(aktualny.toFixed(2)));
            }
            html = `<div style='background:#0f172a;padding:10px;border-radius:8px;margin-bottom:8px;border-left:4px solid ${kolor};font-size:12px;'>
                <div style='display:flex;justify-content:space-between;'><b>${p.data} | AKO: ${p.ako} | Stawka: ${p.stawka} PLN</b><span style='color:#94a3b8;cursor:pointer;' onclick='usunZHistorii(${p.id})'>Usun</span></div>
                <div style='margin:4px 0;color:#cbd5e1;'>${p.opis}</div>
                <div style='display:flex;justify-content:space-between;align-items:center;margin-top:6px;'>
                    <span>Status: <b style='color:${kolor};'>${p.status}</b> (Wygrana: ${p.wygrana} PLN)</span>
                    <div>
                        <button class='btn-add' style='padding:3px 8px;font-size:11px;' onclick="rozliczKupon(${p.id}, 'WYGRANY')">Wygrany</button>
                        <button class='btn-add' style='background:#ef4444;color:#fff;padding:3px 8px;font-size:11px;' onclick="rozliczKupon(${p.id}, 'PRZEGRANY')">Przegrany</button>
                    </div>
                </div>
            </div>` + html;
        });

        let audytHtml = "<table class='comp-tbl' style='margin-top:10px;font-size:11px;'><tr><th>Rynek</th><th>Trafienia</th><th>Bilans</th></tr>";
        Object.keys(rynkiStat).forEach(k => {
            let s = rynkiStat[k];
            if(s.r > 0){
                let pct = ((s.w / s.r) * 100).toFixed(0);
                let col = s.zysk >= 0 ? '#10b981' : '#ef4444';
                audytHtml += `<tr><td>${k}</td><td><b>${pct}%</b> (${s.w}/${s.r})</td><td style='color:${col};'><b>${s.zysk>=0?'+':''}${s.zysk.toFixed(1)} PLN</b></td></tr>`;
            }
        });
        audytHtml += "</table>";

        let yieldPct = obrot > 0 ? ((zyskNetto / obrot) * 100).toFixed(1) : "0.0";
        let skutPct = rozliczone > 0 ? ((trafione / rozliczone) * 100).toFixed(0) : "0";
        document.getElementById('statystyki-budzetu').innerHTML = `Budzet: <b style='color:#10b981;font-size:16px;'>${aktualny.toFixed(2)} PLN</b> | Zysk: <b style='color:${zyskNetto>=0?"#10b981":"#ef4444"};'>${zyskNetto>=0?"+":""}${zyskNetto.toFixed(2)} PLN</b> | Yield: <b>${yieldPct}%</b> | Skutecznosc: <b>${skutPct}%</b> (${trafione}/${rozliczone})${rozliczone > 0 ? audytHtml : ''}`;
        document.getElementById('lista-historii').innerHTML = html || "<p style='color:#94a3b8;font-size:12px;'>Brak zapisanych kuponow.</p>";

        const ctx = document.getElementById('wykresBudzetu');
        if(ctx && typeof Chart !== 'undefined'){
            if(wykresBudzetu) wykresBudzetu.destroy();
            wykresBudzetu = new Chart(ctx, {
                type: 'line',
                data: { labels: etykiety, datasets: [{ label: 'Budzet (PLN)', data: wartosci, borderColor: '#10b981', backgroundColor: 'rgba(16,185,129,0.15)', tension: 0.25, fill: true }] },
                options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { ticks: { color: '#94a3b8' } }, x: { ticks: { color: '#94a3b8' } } } }
            });
        }
    }
    """
