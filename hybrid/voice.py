#!/usr/bin/env python3
"""hybrid/voice.py — Uzbek voice per shot via VoiceLab TTS (api.voicelab.uz).

  python3 hybrid/voice.py --voices                       # list available voices
  python3 hybrid/voice.py --project hybrid/anor-buvi      # voice/<shot>.wav for every shot with "say"

Key: VOICELAB_API_KEY env var, or a network secret for api.voicelab.uz (then the proxy injects it).
Voice per speaker: shots.json "voices": {"NARR": "<voice_id>", "ANOR": ..., "OLMA": ..., "POMI": ...}.
Clips are cached by text+voice, so re-running only voices changed lines.
"""
import argparse, hashlib, json, os, subprocess, sys, time, urllib.request, urllib.error

BASE = "https://api.voicelab.uz"
KEY = os.environ.get("VOICELAB_API_KEY") or "proxy-injected"


def req(method, path, body=None, raw=False):
    url = path if path.startswith("http") else BASE + path
    r = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                               headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            return f.status, f.headers.get("Content-Type", ""), f.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read()


def tts(text, voice_id, out, language="uz", pitch=0):
    code, ct, data = req("POST", "/v1/tts", {"text": text, "language": language, "voice_id": voice_id})
    if code == 202:
        st = json.loads(data)["status_url"]
        if st.startswith(BASE): st = st[len(BASE):]
        if not st.startswith("/"): raise SystemExit("unexpected status url")
        t0 = time.time()
        while time.time() - t0 < 120:
            time.sleep(1)
            c, _, d = req("GET", st); job = json.loads(d)
            if job.get("status") == "completed":
                code, ct, data = req("GET", job["audio_url"]); break
            if job.get("status") == "failed": raise SystemExit(f"tts failed: {job}")
    if code != 200 or not ct.startswith("audio/"):
        raise SystemExit(f"tts error {code}: {data[:400]!r}")
    tmp = out + ".src"; open(tmp, "wb").write(data)
    # trim leading/trailing silence, 48 kHz mono wav
    af = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
    if pitch:                                   # semitones, keeps tempo
        r = 2 ** (pitch / 12); af += f",aresample=48000,asetrate={48000 * r:.0f},aresample=48000,atempo={1 / r:.5f}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", af,
                    "-ac", "1", "-ar", "48000", out], check=True)
    os.remove(tmp)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--project"); ap.add_argument("--voices", action="store_true"); ap.add_argument("--lang", default="uz")
    a = ap.parse_args()
    if a.voices:
        code, _, d = req("GET", "/v1/voices"); print(code); print(d.decode()[:4000]); return
    P = a.project; film = json.load(open(os.path.join(P, "shots.json"), encoding="utf-8"))
    os.makedirs(os.path.join(P, "voice"), exist_ok=True)
    cache = os.path.join(P, "voice", "cache.json"); C = json.load(open(cache)) if os.path.exists(cache) else {}
    for s in film["shots"]:
        say = s.get("say")
        if not say: continue
        vid = film["voices"].get(say["who"])
        if not vid: raise SystemExit(f"no voice id for {say['who']} in shots.json voices")
        pitch = film.get("voice_pitch", {}).get(say["who"], 0)
        h = hashlib.sha1(f"{vid}|{pitch}|{say['text']}".encode()).hexdigest()
        out = os.path.join(P, "voice", s["id"] + ".wav")
        if C.get(s["id"]) == h and os.path.exists(out): continue
        print(f"{s['id']} {say['who']}: {say['text']}", flush=True)
        tts(say["text"], vid, out, a.lang, pitch); C[s["id"]] = h
        json.dump(C, open(cache, "w"), indent=1)


if __name__ == "__main__":
    main()
