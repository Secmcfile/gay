import os
import time
import json
import requests
from flask import Flask, request, jsonify, render_template_string, Response

app = Flask(__name__)

# --- YAPILANDIRMA VE VERİTABANI YÖNETİMİ ---
CONFIG_FILE = 'deepy_config.json'
DEFAULT_CONFIG = {
    "setup_code": "2+2-5x",
    "admin_pass": "xz18yAdmimN",
    "proxy_code": "x0x71y",
    "search_code": "0xx26z",
    "last_updated": time.time()
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    with open(CONFIG_FILE, 'r') as f:
        config = json.load(f)
        # 14 Günlük sıfırlama kontrolü (14 gün = 1209600 saniye)
        if time.time() - config.get("last_updated", 0) > 1209600:
            config["proxy_code"] = "RESET" # Sıfırlanmış durumu belirtmek için
            config["search_code"] = "RESET"
            save_config(config)
        return config

def save_config(config):
    config["last_updated"] = time.time()
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f)

# --- MATEMATİK MOTORU ---
def solve_deep_math(equation):
    try:
        import sympy
        # Güvenli matematiksel çözümleme
        x = sympy.Symbol('x')
        # Eşitlik varsa çöz
        if '=' in equation:
            left, right = equation.split('=')
            eq = sympy.Eq(sympy.sympify(left), sympy.sympify(right))
            result = sympy.solve(eq, x)
            return f"x = {result}"
        else:
            result = sympy.simplify(equation)
            return str(result)
    except Exception as e:
        return "Analiz Edilemedi / Geçersiz Denklem"

# --- HTML / CSS / JS (TEK PARÇA FRONTEND) ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Deepy-Math</title>
    <style>
        :root {
            --bg-color: #050505;
            --surface-color: #121212;
            --primary-glow: rgba(0, 255, 136, 0.4);
            --primary-color: #00ff88;
            --secondary-color: #ff0055;
            --text-main: #ffffff;
            --text-muted: #888888;
            --glass-bg: rgba(20, 20, 20, 0.8);
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background-color: var(--bg-color); color: var(--text-main); display: flex; justify-content: center; align-items: center; min-height: 100vh; overflow: hidden; }
        
        .container {
            width: 100%; max-width: 450px; height: 90vh; max-height: 800px;
            background: var(--surface-color); border-radius: 20px;
            box-shadow: 0 0 30px rgba(0,0,0,0.8), 0 0 10px var(--primary-glow);
            overflow: hidden; display: flex; flex-direction: column; position: relative;
            border: 1px solid rgba(255,255,255,0.05);
        }

        /* Akıllı Tahta ve Tablet Uyumluluğu için Medya Sorguları */
        @media (min-width: 768px) { .container { max-width: 800px; height: 85vh; flex-direction: row; } .view-section { width: 100%; } }

        /* Ortak Görünüm Sınıfları */
        .view-section { display: none; flex-direction: column; height: 100%; width: 100%; padding: 20px; animation: fadeIn 0.3s ease; }
        .view-section.active { display: flex; }
        @keyframes fadeIn { from { opacity: 0; transform: scale(0.98); } to { opacity: 1; transform: scale(1); } }

        /* Üst Bar */
        .top-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
        .btn-nav { background: transparent; color: var(--text-muted); border: 1px solid var(--text-muted); padding: 5px 15px; border-radius: 5px; cursor: pointer; transition: 0.2s; }
        .btn-nav:hover { color: var(--primary-color); border-color: var(--primary-color); box-shadow: 0 0 10px var(--primary-glow); }

        /* Hesap Makinesi Özel */
        #calc-display { background: #0a0a0a; height: 100px; border-radius: 10px; margin-bottom: 20px; padding: 20px; font-size: 2rem; text-align: right; color: var(--primary-color); border: 1px solid #222; overflow-x: auto; }
        .calc-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; flex-grow: 1; }
        .calc-btn { background: #1a1a1a; border: none; border-radius: 10px; color: white; font-size: 1.5rem; cursor: pointer; transition: 0.1s; }
        .calc-btn:active { transform: scale(0.95); background: #333; }
        .calc-btn.action { background: #2a2a2a; color: var(--primary-color); }
        .calc-btn.eq { background: var(--primary-color); color: #000; font-weight: bold; }
        .deep-math-trigger { grid-column: span 4; background: linear-gradient(45deg, #111, #222); border: 1px solid #333; color: var(--text-muted); font-size: 1rem; }

        /* Deep Math Özel */
        .dm-input-area { flex-grow: 1; display: flex; flex-direction: column; gap: 15px; }
        .dm-input { background: #0a0a0a; border: 1px solid #333; color: var(--primary-color); padding: 15px; font-size: 1.2rem; border-radius: 10px; outline: none; }
        .dm-input:focus { border-color: var(--primary-color); box-shadow: 0 0 10px var(--primary-glow); }
        .dm-result { background: #0a0a0a; border: 1px dashed #333; padding: 15px; border-radius: 10px; min-height: 100px; color: white; word-break: break-all; }

        /* Proxy & Arama Motoru */
        .browser-container { flex-grow: 1; display: flex; flex-direction: column; border-radius: 10px; overflow: hidden; background: #fff; }
        iframe { width: 100%; height: 100%; border: none; background: #fff; }
        select, .action-input { padding: 10px; background: #1a1a1a; color: white; border: 1px solid #333; border-radius: 5px; outline: none; width: 100%; }

        /* Admin Panel */
        .admin-form { display: flex; flex-direction: column; gap: 15px; }
        .admin-form label { font-size: 0.9rem; color: var(--primary-color); }
        .btn-save { background: var(--primary-color); color: black; border: none; padding: 15px; border-radius: 5px; cursor: pointer; font-weight: bold; margin-top: 10px; }
    </style>
</head>
<body>

    <div class="container" id="main-container">
        
        <div id="view-calc" class="view-section active">
            <div id="calc-display">0</div>
            <div class="calc-grid">
                <button class="calc-btn action" onclick="calcAppend('C')">C</button>
                <button class="calc-btn action" onclick="calcAppend('(')">(</button>
                <button class="calc-btn action" onclick="calcAppend(')')">)</button>
                <button class="calc-btn action" onclick="calcAppend('/')">/</button>
                <button class="calc-btn" onclick="calcAppend('7')">7</button>
                <button class="calc-btn" onclick="calcAppend('8')">8</button>
                <button class="calc-btn" onclick="calcAppend('9')">9</button>
                <button class="calc-btn action" onclick="calcAppend('*')">*</button>
                <button class="calc-btn" onclick="calcAppend('4')">4</button>
                <button class="calc-btn" onclick="calcAppend('5')">5</button>
                <button class="calc-btn" onclick="calcAppend('6')">6</button>
                <button class="calc-btn action" onclick="calcAppend('-')">-</button>
                <button class="calc-btn" onclick="calcAppend('1')">1</button>
                <button class="calc-btn" onclick="calcAppend('2')">2</button>
                <button class="calc-btn" onclick="calcAppend('3')">3</button>
                <button class="calc-btn action" onclick="calcAppend('+')">+</button>
                <button class="calc-btn" onclick="calcAppend('0')">0</button>
                <button class="calc-btn" onclick="calcAppend('.')">.</button>
                <button class="calc-btn eq" onclick="calcEval()" style="grid-column: span 2;">=</button>
                <button class="calc-btn deep-math-trigger" onclick="switchView('view-dm')">Deep Math</button>
            </div>
        </div>

        <div id="view-dm" class="view-section">
            <div class="top-bar">
                <span style="color: var(--primary-color); font-weight: bold;">Deep Math <span style="font-size:0.7em; color:#555">v2.0</span></span>
                <button class="btn-nav" onclick="switchView('view-calc')">Geri</button>
            </div>
            <div class="dm-input-area">
                <input type="text" id="dm-input" class="dm-input" placeholder="x'li problem girin veya komut yazın..." onkeyup="checkSecret(event)" autocomplete="off">
                <div id="dm-result" class="dm-result">Çözüm bekleniyor...</div>
                <button class="btn-save" onclick="solveMath()">Analiz Et & Çöz</button>
            </div>
        </div>

        <div id="view-proxy" class="view-section">
            <div class="top-bar">
                <button class="btn-nav" onclick="switchView('view-calc')">Ana Ekran</button>
                <input type="text" id="proxy-url" class="action-input" style="width: 60%; margin: 0 10px;" placeholder="https://..." onkeypress="if(event.key === 'Enter') loadProxy()">
                <button class="btn-nav" onclick="loadProxy()">Git</button>
            </div>
            <div class="browser-container">
                <iframe id="proxy-frame" src="about:blank"></iframe>
            </div>
        </div>

        <div id="view-search" class="view-section">
            <div class="top-bar">
                <button class="btn-nav" onclick="switchView('view-calc')">Ana Ekran</button>
                <select id="search-engine" style="width: 30%; margin: 0 10px;">
                    <option value="https://duckduckgo.com/?q=">DuckDuckGo</option>
                    <option value="https://www.google.com/search?q=">Google</option>
                    <option value="https://yandex.com/search/?text=">Yandex</option>
                    <option value="https://www.bing.com/search?q=">Bing</option>
                    <option value="https://search.yahoo.com/search?p=">Yahoo</option>
                    <option value="https://www.ecosia.org/search?q=">Ecosia</option>
                    <option value="https://www.startpage.com/sp/search?query=">Startpage</option>
                    <option value="https://www.qwant.com/?q=">Qwant</option>
                    <option value="https://search.brave.com/search?q=">Brave Search</option>
                    <option value="https://swisscows.com/web?query=">Swisscows</option>
                </select>
                <input type="text" id="search-query" class="action-input" style="width: 40%; margin-right: 10px;" placeholder="Ara..." onkeypress="if(event.key === 'Enter') loadSearch()">
                <button class="btn-nav" onclick="loadSearch()">Ara</button>
            </div>
            <div class="browser-container">
                <iframe id="search-frame" src="about:blank"></iframe>
            </div>
        </div>

        <div id="view-admin" class="view-section">
            <div class="top-bar">
                <span style="color: var(--secondary-color); font-weight: bold;">[ ROOT ACCESS ]</span>
                <button class="btn-nav" onclick="switchView('view-calc')">Çıkış</button>
            </div>
            <div class="admin-form">
                <label>Setup Kodu (Zorunlu Öncül)</label>
                <input type="text" id="cfg-setup" class="action-input">
                <label>Admin Şifresi</label>
                <input type="text" id="cfg-admin" class="action-input">
                <label>Proxy/URL Kodu</label>
                <input type="text" id="cfg-proxy" class="action-input">
                <label>Arama Motoru Kodu</label>
                <input type="text" id="cfg-search" class="action-input">
                <button class="btn-save" onclick="saveAdminConfig()">Yapılandırmayı Güncelle</button>
                <p id="admin-msg" style="color:var(--primary-color); font-size:0.8rem; text-align:center;"></p>
            </div>
        </div>

    </div>

    <script>
        // DURUM YÖNETİMİ & GÜVENLİK
        let config = {{ config_json | safe }};
        let setupUnlocked = false;
        let afkTimer;
        
        // Geçmişe kaydedilmesini önleme (SPA mantığı)
        history.pushState(null, null, location.href);
        window.onpopstate = function () { history.go(1); };

        function resetAFK() {
            clearTimeout(afkTimer);
            afkTimer = setTimeout(() => {
                setupUnlocked = false;
                document.getElementById('dm-input').value = "";
                switchView('view-calc');
            }, 300000); // 5 dakika (300,000 ms)
        }
        
        // Tüm etkileşimlerde AFK sıfırlama
        document.addEventListener('mousemove', resetAFK);
        document.addEventListener('keypress', resetAFK);
        document.addEventListener('click', resetAFK);
        resetAFK();

        // GÖRÜNÜM DEĞİŞTİRME
        function switchView(viewId) {
            document.querySelectorAll('.view-section').forEach(el => el.classList.remove('active'));
            document.getElementById(viewId).classList.add('active');
            if(viewId === 'view-dm') document.getElementById('dm-input').focus();
            if(viewId === 'view-calc') {
                setupUnlocked = false; // Ana ekrana dönünce güvenlik kilidi tekrar kapanır
                document.getElementById('dm-input').value = "";
            }
        }

        // HESAP MAKİNESİ MANTIĞI
        let calcVal = "";
        function calcAppend(val) {
            if(val === 'C') { calcVal = ""; document.getElementById('calc-display').innerText = "0"; return; }
            calcVal += val;
            document.getElementById('calc-display').innerText = calcVal;
        }
        function calcEval() {
            try {
                let res = eval(calcVal);
                document.getElementById('calc-display').innerText = res;
                calcVal = res.toString();
            } catch(e) {
                document.getElementById('calc-display').innerText = "Hata";
                calcVal = "";
            }
        }

        // GİZLİ KOD KONTROL SİSTEMİ
        function checkSecret(e) {
            let val = e.target.value.trim();
            
            // Setup kilidi açma (Alert yok, sessiz)
            if(val === config.setup_code) {
                setupUnlocked = true;
                e.target.value = ""; 
                e.target.placeholder = "Erişim Sağlandı. Hedef Komut?";
                return;
            }

            if(setupUnlocked) {
                if(val === config.proxy_code && val !== "RESET") { switchView('view-proxy'); e.target.value = ""; }
                else if(val === config.search_code && val !== "RESET") { switchView('view-search'); e.target.value = ""; }
                else if(val === config.admin_pass) { openAdmin(); e.target.value = ""; }
            }
        }

        // DEEP MATH API
        async function solveMath() {
            let eq = document.getElementById('dm-input').value;
            let resBox = document.getElementById('dm-result');
            resBox.innerText = "Quantum motoru analiz ediyor...";
            try {
                let response = await fetch('/api/solve', {
                    method: 'POST', headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({equation: eq})
                });
                let data = await response.json();
                resBox.innerText = data.result;
            } catch(e) { resBox.innerText = "Bağlantı hatası."; }
        }

        // PROXY FONKSİYONU
        function loadProxy() {
            let url = document.getElementById('proxy-url').value;
            if(!url.startsWith('http')) url = 'https://' + url;
            // Sunucu üzerinden fetch işlemi yaparak MEB/IP engelini aşma
            document.getElementById('proxy-frame').src = '/proxy?url=' + encodeURIComponent(url);
        }

        // ARAMA MOTORU FONKSİYONU
        function loadSearch() {
            let engine = document.getElementById('search-engine').value;
            let query = document.getElementById('search-query').value;
            // Frame engellemelerini (X-Frame-Options) aşmak için proxy üzerinden geçiriyoruz
            document.getElementById('search-frame').src = '/proxy?url=' + encodeURIComponent(engine + query);
        }

        // ADMIN FONKSİYONLARI
        function openAdmin() {
            document.getElementById('cfg-setup').value = config.setup_code;
            document.getElementById('cfg-admin').value = config.admin_pass;
            document.getElementById('cfg-proxy').value = config.proxy_code;
            document.getElementById('cfg-search').value = config.search_code;
            switchView('view-admin');
        }

        async function saveAdminConfig() {
            let newConfig = {
                setup_code: document.getElementById('cfg-setup').value,
                admin_pass: document.getElementById('cfg-admin').value,
                proxy_code: document.getElementById('cfg-proxy').value,
                search_code: document.getElementById('cfg-search').value
            };
            
            let response = await fetch('/api/admin/save', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(newConfig)
            });
            let data = await response.json();
            if(data.status === 'ok') {
                config = newConfig; // Frontend objesini güncelle
                document.getElementById('admin-msg').innerText = "Veri tabanına kaydedildi. Zamanlayıcı sıfırlandı.";
                setTimeout(()=> document.getElementById('admin-msg').innerText = "", 3000);
            }
        }
    </script>
</body>
</html>
"""

# --- FLASK ROUTE'LARI ---

@app.route('/')
def index():
    # Uygulama açılırken konfigürasyonu frontend'e gönder
    current_config = load_config()
    return render_template_string(HTML_TEMPLATE, config_json=json.dumps(current_config))

@app.route('/api/solve', methods=['POST'])
def api_solve():
    data = request.json
    equation = data.get('equation', '')
    result = solve_deep_math(equation)
    return jsonify({"result": result})

@app.route('/api/admin/save', methods=['POST'])
def api_admin_save():
    new_config = request.json
    save_config(new_config)
    return jsonify({"status": "ok"})

@app.route('/proxy')
def proxy_handler():
    """
    Bu endpoint, MEB erişim engellerini aşmak ve HTML/CSS/JS'yi eksiksiz 
    çekmek için sunucu tarafında veri çeker (Server-Side Request).
    Kullanıcının IP'sini gizler, hedefe sunucunun (Render/Vercel vb.) IP'si gider.
    """
    url = request.args.get('url')
    if not url:
        return "URL girilmedi."
    
    try:
        # Browser gibi davranmak için sahte User-Agent
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        resp = requests.get(url, headers=headers, timeout=10)
        
        content_type = resp.headers.get('Content-Type', '')
        content = resp.content

        # Eğer gelen veri HTML ise, base tag'i ekleyerek CSS ve JS'lerin (relative path) düzgün çalışmasını sağla
        if 'text/html' in content_type:
            html_content = content.decode('utf-8', errors='ignore')
            base_tag = f'<base href="{url}">'
            if '<head>' in html_content:
                html_content = html_content.replace('<head>', f'<head>{base_tag}')
            else:
                html_content = base_tag + html_content
            return Response(html_content, mimetype='text/html')
            
        return Response(content, mimetype=content_type)
    except Exception as e:
        return f"Proxy Hatası: Hedefe ulaşılamadı veya bağlantı reddedildi. Detay: {str(e)}"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
