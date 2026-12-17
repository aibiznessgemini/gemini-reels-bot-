#!/usr/bin/env python3
"""hybrid/mix.py — voice clips + generated music + SFX -> final MP4.

  python3 hybrid/mix.py --project hybrid/anor-buvi

Reads build/timeline.json (written by engine.py), voice/<shot>.wav if present,
music plan from shots.json ("music": [{"mood","intensity","end": fraction 0..1}]).
"""
import argparse, json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "razgon-2d-studio", "audio"))
sys.path.insert(0, os.path.join(HERE, "..", "razgon-2d-studio", "tools"))
from dsp import SR, secs, db, place, write_wav, as_stereo   # noqa: E402
import sfx as SFX, music as MUSIC                           # noqa: E402


def load_wav(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--project", required=True); a = ap.parse_args(); P = a.project
    film = json.load(open(os.path.join(P, "shots.json"), encoding="utf-8"))
    tl = json.load(open(os.path.join(P, "build", "timeline.json"), encoding="utf-8"))
    total = tl[-1]["start"] + tl[-1]["dur"]; n = secs(total + 0.3)
    voice = np.zeros((n, 2), np.float32); sfxb = np.zeros((n, 2), np.float32)
    for s in tl:
        if s.get("voice"):
            v = load_wav(s["voice"]); place(voice, v, secs(s["start"] + s["vat"]))
        for e in s.get("sfx", []):
            x = SFX.make(e["name"], seed=e.get("seed"), dur=e.get("dur"))
            place(sfxb, x * db(e.get("gain", -10)), secs(s["start"] + e.get("at", 0)))
    plan, st = [], 0.0
    for m in film.get("music", [{"mood": "playful", "intensity": .5, "end": 1}]):
        en = m["end"] * total; plan.append({"start": st, "end": en, "mood": m["mood"], "intensity": m.get("intensity", .5)}); st = en
    mus = as_stereo(MUSIC.render_score(plan, total, 3))[:n]
    mus = np.concatenate([mus, np.zeros((n - len(mus), 2), np.float32)])
    has_voice = np.abs(voice).max() > 1e-4
    # duck music under voice
    lvl = np.abs(voice).mean(1); k = secs(0.25)
    env = np.convolve(lvl > 0.01, np.ones(k) / k, "same")
    mus *= (1 - 0.6 * np.clip(env * 3, 0, 1))[:, None]
    mix = voice * 1.0 + mus * db(-4 if has_voice else 0) + sfxb
    peak = np.abs(mix).max(); mix *= db(-1) / max(peak, 1e-6)
    os.makedirs(os.path.join(P, "out"), exist_ok=True)
    wav = os.path.join(P, "build", "mix.wav"); write_wav(wav, mix)
    out = os.path.join(P, "out", "film.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(P, "build", "video_silent.mp4"), "-i", wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print(out, f"{total:.1f}s", "voice" if has_voice else "no voice")


if __name__ == "__main__":
    main()
