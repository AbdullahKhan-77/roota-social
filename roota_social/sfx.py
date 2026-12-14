"""Sound for the brand videos: a royalty-free music track (assets/audio/music/) with a few
quiet, real recorded UI sounds (Kenney "Interface Sounds", CC0) placed on on-screen events.

No alarms, drones, whooshes or impacts: the music carries the mood and the UI sounds only
mark moments (a card arriving, the crash being found, a check passing).
"""
from __future__ import annotations

import hashlib
import subprocess
import wave
from pathlib import Path

import numpy as np

from .render import ROOT

SR = 48_000
UI = ROOT / "assets" / "audio" / "ui"
MUSIC_DIR = ROOT / "assets" / "audio" / "music"
LESSON_BED = 0.2          # ambient bed level under the lesson voice (about 22 dB below speech)
KIDS_BED = 0.17                                    # the kids loop has more rhythm, so it sits a bit lower

# scene cue name -> (file, gain). None = silent (the cue is kept in the timeline but makes no sound).
CUE_MAP: dict[str, tuple[str, float] | None] = {
    "alert": ("glass_001.wav", 0.55),       # soft notification instead of a pager alarm
    "ping": ("drop_002.wav", 0.6),           # Roota card arrives
    "tick": ("click_003.wav", 0.18),         # scanner steps
    "red": ("glass_003.wav", 0.5),           # crash frame found
    "row": ("select_002.wav", 0.3),          # evidence row appears
    "type": ("click_002.wav", 0.08),         # typing (thinned out below)
    "chime0": ("glass_006.wav", 0.4), "chime1": ("glass_002.wav", 0.4), "chime2": ("glass_006.wav", 0.4),
    "success": ("confirmation_001.wav", 0.45),
    "pop": ("drop_003.wav", 0.45),           # logo dot / CTA
    "cta": ("toggle_001.wav", 0.3),
    # removed by request: no whooshes, impacts, swells or drones
    "whoosh": None, "whoosh_soft": None, "impact": None, "impact_soft": None, "swell": None,
}


def _load(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        n, sr, ch, sw = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
        x = np.frombuffer(w.readframes(n), dtype={1: np.int8, 2: np.int16}[sw]).astype(float)
    x = x.reshape(-1, ch).mean(1) / (2 ** (8 * sw - 1))
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    return x


def pick_music(seed: str, fmt: str | None = None) -> Path | None:
    """Choose a track for this post: from tracks.json entries matching the post format, rotating by post."""
    import json
    tracks: list[Path] = []
    cat = MUSIC_DIR / "tracks.json"
    if cat.exists():
        entries = json.loads(cat.read_text(encoding="utf-8")).get("tracks", [])
        match = [e for e in entries if not fmt or fmt in e.get("formats", [])] or entries
        tracks = [MUSIC_DIR / e["file"] for e in match if (MUSIC_DIR / e["file"]).exists()]
    if not tracks:
        tracks = sorted(p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".flac"))
    if not tracks:
        return None
    return tracks[int(hashlib.md5(seed.encode()).hexdigest(), 16) % len(tracks)]


def render_ui_track(cues: list[tuple[float, str]], total: float, out: Path, gain: float = 1.0) -> Path:
    mix = np.zeros(int(SR * (total + 0.2)))
    cache: dict[str, np.ndarray] = {}
    last_type = -1.0
    for t, name in sorted(cues):
        spec = CUE_MAP.get(name)
        if not spec or t < 0 or t >= total:
            continue
        if name == "type":                    # a soft key click roughly every 0.12 s, not every character
            if t - last_type < 0.12:
                continue
            last_type = t
        f, g = spec
        s = cache.setdefault(f, _load(UI / f)) * g * gain
        o = int(SR * t)
        end = min(len(mix), o + len(s))
        mix[o:end] += s[: end - o]
    mix = np.clip(mix, -0.95, 0.95)
    stereo = np.stack([mix, mix], axis=1)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((stereo * 32767).astype("<i2").tobytes())
    return out


def mix_audio(video: Path, cues: list[tuple[float, str]], total: float, out: Path, seed: str,
              music: str | None = None, ui: bool = True, work: Path | None = None, fmt: str | None = None,
              voice: Path | None = None) -> Path:
    """Mux the silent video with music (looped/trimmed, faded) + UI sounds, loudness-normalised for social.
    With a voice track, the music sits low and dips further while she speaks (sidechain ducking)."""
    work = work or out.parent
    ui_wav = work / "ui.wav"
    render_ui_track(cues if ui else [], total, ui_wav, gain=0.6 if voice else 1.0)
    lesson = fmt in ("lesson", "kids")
    if lesson:                                          # teaching channels: a generated bed (calm pads, or a happy loop for kids)
        from .ambient import make_bed, make_kids_bed
        render_ui_track(cues if ui else [], total, ui_wav, gain=0.35)
        track = (make_kids_bed if fmt == "kids" else make_bed)(total, seed, work / "bed.wav")
    else:
        track = (ROOT / music) if music else pick_music(seed, fmt)
    base = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-i", str(ui_wav)]
    if lesson and voice and Path(voice).exists():
        graph = ("[3:a]aresample=48000,asplit=2[vo][sc];"
                 f"[2:a]aresample=48000,volume={KIDS_BED if fmt == 'kids' else LESSON_BED},highpass=f=90[m];"
                 "[m][sc]sidechaincompress=threshold=0.02:ratio=3:attack=60:release=900:makeup=1[md];"
                 "[md][1:a][vo]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5:LRA=9[a]")
        cmd = base + ["-i", str(track), "-i", str(voice), "-filter_complex", graph]
    elif voice and Path(voice).exists():
        fade = max(0.0, total - 2.2)
        if track and track.exists():
            graph = (f"[3:a]aresample=48000,volume=1.0,asplit=2[vo][sc];"
                     f"[2:a]aresample=48000,volume=0.42,afade=t=in:d=0.6,afade=t=out:st={fade:.2f}:d=2.2[m];"
                     f"[m][sc]sidechaincompress=threshold=0.015:ratio=6:attack=25:release=450:makeup=1[md];"
                     f"[md][u][vo]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5:LRA=9[a]")
            graph = graph.replace("[md][u][vo]", "[md][1:a][vo]")
            cmd = base + ["-stream_loop", "-1", "-i", str(track), "-i", str(voice), "-filter_complex", graph]
        else:
            graph = "[2:a]aresample=48000[vo];[1:a][vo]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5[a]"
            cmd = base + ["-i", str(voice), "-filter_complex", graph]
    elif track and track.exists():
        fade = max(0.0, total - 1.8)
        graph = (f"[2:a]aresample=48000,volume=0.9,afade=t=in:d=0.4,afade=t=out:st={fade:.2f}:d=1.8[m];"
                 f"[1:a]volume=1.0[u];[m][u]amix=inputs=2:normalize=0:duration=first,"
                 f"loudnorm=I=-16:TP=-1.5:LRA=11[a]")
        cmd = base + ["-stream_loop", "-1", "-i", str(track), "-filter_complex", graph]
    else:
        cmd = base + ["-filter_complex", "[1:a]loudnorm=I=-24:TP=-3[a]"]   # clicks only: keep them gentle
    cmd += ["-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    return out
