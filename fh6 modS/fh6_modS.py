import os
import socket
import threading
import time
import pygame
import yt_dlp
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)
pygame.mixer.init()
pygame.mixer.music.set_volume(0.8)

state = {
    "current_song": "Brak utworu — wyszukaj coś poniżej",
    "is_playing": False,
    "volume": 80,
    "queue": []
}

HTML_APP = """
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="theme-color" content="#121212">
    <meta name="mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <link rel="manifest" href="/manifest.json">
    <title>FH6 Radio</title>
    <style>
        * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body { background: #121212; color: #fff; margin: 0; padding: 16px; display: flex; flex-direction: column; align-items: center; }
        .app { width: 100%; max-width: 440px; }
        .player { background: #1e1e1e; border-radius: 18px; padding: 18px; box-shadow: 0 8px 24px rgba(0,0,0,0.4); margin-bottom: 16px; }
        .badge { color: #ff0055; font-size: 12px; font-weight: bold; letter-spacing: 1px; text-transform: uppercase; }
        .title { font-size: 17px; font-weight: bold; margin: 8px 0 14px; min-height: 22px; color: #00e676; }
        .controls { display: flex; gap: 10px; justify-content: center; margin-bottom: 16px; }
        button { background: #ff0055; color: #fff; border: none; padding: 12px 18px; border-radius: 12px; font-size: 15px; font-weight: bold; cursor: pointer; flex: 1; }
        button.sec { background: #2c2c2c; }
        .vol-box { display: flex; align-items: center; gap: 10px; background: #262626; padding: 10px 14px; border-radius: 12px; }
        input[type="range"] { flex: 1; accent-color: #ff0055; height: 6px; }
        .search-box { display: flex; gap: 8px; margin-bottom: 12px; }
        input[type="text"] { flex: 1; padding: 13px; border-radius: 12px; border: none; background: #1e1e1e; color: #fff; font-size: 15px; outline: none; }
        .results { display: flex; flex-direction: column; gap: 8px; }
        .item { background: #1e1e1e; padding: 12px; border-radius: 12px; display: flex; justify-content: space-between; align-items: center; gap: 10px; }
        .item-title { font-size: 14px; text-align: left; flex: 1; }
        .item-btn { flex: 0 0 auto; padding: 8px 14px; font-size: 13px; border-radius: 8px; }
    </style>
</head>
<body>
<div class="app">
    <div class="player">
        <div class="badge">Forza Horizon 6 • Custom Radio</div>
        <div class="title" id="nowPlaying">Ładowanie...</div>
        <div class="controls">
            <button class="sec" onclick="cmd('/pause')">⏯ Pauza</button>
            <button class="sec" onclick="cmd('/next')">⏭ Następny</button>
            <button class="sec" onclick="cmd('/stop')">⏹ Stop</button>
        </div>
        <div class="vol-box">
            <span>🔊</span>
            <input type="range" id="volSlider" min="0" max="100" value="80" oninput="setVol(this.value)">
            <span id="volVal">80%</span>
        </div>
    </div>

    <div class="search-box">
        <input type="text" id="query" placeholder="Wpisz tytuł piosenki z YouTube..." onkeypress="if(event.key==='Enter') searchYT()">
        <button style="flex:0 0 auto;" onclick="searchYT()">🔍 Szukaj</button>
    </div>

    <div id="statusMsg" style="font-size:13px; color:#aaa; margin-bottom:8px; text-align:center;"></div>
    <div class="results" id="results"></div>
</div>

<script>
async function cmd(url) {
    await fetch(url, {method: 'POST'});
    updateStatus();
}
async function setVol(v) {
    document.getElementById('volVal').innerText = v + '%';
    await fetch('/volume', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({volume: parseInt(v)})
    });
}
async function searchYT() {
    const q = document.getElementById('query').value.trim();
    if (!q) return;
    document.getElementById('statusMsg').innerText = 'Szukam w YouTube...';
    document.getElementById('results').innerHTML = '';
    const res = await fetch('/search?q=' + encodeURIComponent(q));
    const data = await res.json();
    document.getElementById('statusMsg').innerText = data.length ? 'Kliknij utwór, aby puścić:' : 'Brak wyników';
    const box = document.getElementById('results');
    data.forEach(item => {
        const div = document.createElement('div');
        div.className = 'item';
        div.innerHTML = `<div class="item-title">${item.title}</div>
                         <button class="item-btn" onclick="playTrack('${item.url}', '${item.title.replace(/'/g, "")}')">▶ Graj</button>`;
        box.appendChild(div);
    });
}
async function playTrack(url, title) {
    document.getElementById('statusMsg').innerText = 'Dodano do kolejki: ' + title;
    await fetch('/add', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({url: url, title: title})
    });
    updateStatus();
}
async function updateStatus() {
    try {
        const res = await fetch('/status');
        const data = await res.json();
        document.getElementById('nowPlaying').innerText = data.current_song;
    } catch(e) {}
}
setInterval(updateStatus, 2500);
updateStatus();
</script>
</body>
</html>
"""

def player_worker():
    file_idx = 0
    while True:
        if not pygame.mixer.music.get_busy() and state["is_playing"] and len(state["queue"]) == 0:
            state["is_playing"] = False
            state["current_song"] = "Koniec kolejki"

        if not pygame.mixer.music.get_busy() and len(state["queue"]) > 0 and not state["is_playing"]:
            track = state["queue"].pop(0)
            state["current_song"] = "Pobieranie: " + track["title"]
            file_idx = (file_idx + 1) % 5
            out_name = f"track_{file_idx}"
            if os.path.exists(out_name + ".mp3"):
                try: os.remove(out_name + ".mp3")
                except: pass

            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': out_name + '.%(ext)s',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'quiet': True
            }
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([track["url"]])
                pygame.mixer.music.load(out_name + ".mp3")
                pygame.mixer.music.play()
                state["current_song"] = track["title"]
                state["is_playing"] = True
            except Exception as e:
                state["current_song"] = "Błąd pobierania utworu"
                state["is_playing"] = False
        time.sleep(0.5)

@app.route("/")
def index():
    return render_template_string(HTML_APP)

@app.route("/manifest.json")
def manifest():
    return jsonify({
        "name": "FH6 Custom Radio",
        "short_name": "FH6 Radio",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#121212",
        "theme_color": "#121212"
    })

@app.route("/search")
def search():
    q = request.args.get("q", "")
    ydl_opts = {'quiet': True, 'extract_flat': True}
    results = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch6:{q}", download=False)
        for entry in info.get('entries', []):
            results.append({
                "title": entry.get("title", "Bez tytułu"),
                "url": "https://youtube.com" + "/watch?v=" + str(entry.get('id'))

            })
    return jsonify(results)

@app.route("/add", methods=["POST"])
def add():
    data = request.json
    state["queue"].append({"url": data["url"], "title": data["title"]})
    if not state["is_playing"]:
        pygame.mixer.music.stop()
    return jsonify({"ok": True})

@app.route("/volume", methods=["POST"])
def volume():
    vol = request.json.get("volume", 80)
    state["volume"] = vol
    pygame.mixer.music.set_volume(vol / 100.0)
    return jsonify({"ok": True})

@app.route("/pause", methods=["POST"])
def pause():
    if state["is_playing"]:
        pygame.mixer.music.pause()
        state["is_playing"] = False
    else:
        pygame.mixer.music.unpause()
        state["is_playing"] = True
    return jsonify({"ok": True})

@app.route("/next", methods=["POST"])
def next_track():
    pygame.mixer.music.stop()
    state["is_playing"] = False
    return jsonify({"ok": True})

@app.route("/stop", methods=["POST"])
def stop():
    state["queue"].clear()
    pygame.mixer.music.stop()
    state["is_playing"] = False
    state["current_song"] = "Zatrzymano"
    return jsonify({"ok": True})

@app.route("/status")
def status():
    return jsonify(state)

if __name__ == "__main__":
    threading.Thread(target=player_worker, daemon=True).start()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except:
        ip = '127.0.0.1'
    finally:
        s.close()
    print(f"\nOTWÓRZ NA TELEFONIE: http://{ip}:5000\n")
    app.run(host="0.0.0.0", port=5000)





