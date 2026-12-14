"""Voiceover for the explainer films: Kokoro-82M (Apache-2.0), a free open-source voice that runs on the CPU.
No account, no API key, no cost. The model files (~120 MB) are downloaded once from GitHub and cached in .cache/tts.

Voice: af_heart (female, American). "Roota" is forced to a clear "ROO-tuh" (otherwise it's read "Ruda").
Each phrase is spoken separately so its start time is known exactly; words inside a phrase are timed by length.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np

from .render import ROOT

VOICE = os.getenv("ROOTA_VOICE") or "af_heart"
SPEED = float(os.getenv("ROOTA_VOICE_SPEED") or 1.0)
SR = 24_000
MODEL_DIR = Path(os.getenv("ROOTA_TTS_DIR") or ROOT / ".cache" / "tts")
FILES = {
    "kokoro-v1.0.int8.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
_ENGINE = None

# what the voice should SAY for things that are written differently on screen
SPOKEN = [
    (r"\btryroota\.dev\b", "try Roota dot dev"), (r"\bSIGSEGV\b", "seg fault"), (r"\bSIGABRT\b", "sig abort"),
    (r"\bPRs?\b", lambda m: "P Rs" if m.group(0).endswith("s") else "P R"), (r"\bASan\b", "address sanitizer"),
    (r"\bUBSan\b", "U B san"), (r"\bTSan\b", "thread sanitizer"), (r"\bPDBs?\b", "P D B"), (r"\bDWARF\b", "dwarf"),
    (r"\b(\d{1,2}):(\d{2}) ?AM\b", r"\1 \2 A M"), (r"\b(\d{1,2}) ?AM\b", r"\1 A M"),
    (r"\bO\(1\)", "O of one"), (r"\bO\(n\)", "O of n"), (r"\bO\(log n\)", "O of log n"), (r"\bO\(n log n\)", "O of n log n"),
    (r"\bO\(n\^?2\)|O\(n²\)", "O of n squared"), (r"\bO\((\w+)\)", r"O of \1"),
    (r"\bstd::", "standard "), (r"\bk8s\b", "Kubernetes"), (r"\bLLMs\b", "L L Ms"), (r"\bLLM\b", "L L M"),
    (r"\bRAG\b", "rag"), (r"\bSQL\b", "sequel"), (r"\bCPU\b", "C P U"), (r"\bGPU\b", "G P U"),
    (r"`", ""), (r"->", " "), (r"::", " "), (r"\(\)", ""),
]
ROOTA_BAD, ROOTA_GOOD = "ɹˈuːɾə", "ɹˈuːtə"          # flap t ("Ruda") -> clear t ("Roo-tuh")


def _download() -> None:
    import requests
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        p = MODEL_DIR / name
        if p.exists() and p.stat().st_size > 1_000_000:
            continue
        print(f"  downloading voice model {name} ...")
        with requests.get(url, stream=True, timeout=300) as r:
            r.raise_for_status()
            tmp = p.with_suffix(".part")
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
            tmp.rename(p)


def engine():
    global _ENGINE
    if _ENGINE is None:
        _download()
        from kokoro_onnx import Kokoro
        _ENGINE = Kokoro(str(MODEL_DIR / "kokoro-v1.0.int8.onnx"), str(MODEL_DIR / "voices-v1.0.bin"))
    return _ENGINE


def spoken(text: str) -> str:
    t = text
    for pat, rep in SPOKEN:
        t = re.sub(pat, rep, t)
    return re.sub(r"\s+", " ", t).strip()


def speak(text: str, voice: str | None = None, speed: float | None = None) -> np.ndarray:
    """Synthesize one phrase (float32, 24 kHz, trimmed)."""
    k = engine()
    from kokoro_onnx.tokenizer import Tokenizer
    tok = getattr(k, "tokenizer", None) or Tokenizer()
    ph = tok.phonemize(spoken(text), "en-us").replace(ROOTA_BAD, ROOTA_GOOD)
    audio, _ = k.create(ph, voice=voice or VOICE, speed=speed or SPEED, lang="en-us", is_phonemes=True)
    return np.asarray(audio, dtype=np.float32)


def phrases(text: str) -> list[str]:
    """Split a line into spoken phrases at sentence and clause breaks (keeps them short for exact sync)."""
    parts = re.split(r"(?<=[.!?;:])\s+|(?<=,)\s+(?=\S{3,})", text.strip())
    out: list[str] = []
    for p in parts:
        if out and len(out[-1].split()) < 3:          # don't leave one- or two-word fragments alone
            out[-1] = f"{out[-1]} {p}"
        else:
            out.append(p)
    return [p for p in out if p.strip()]


def word_times(phrase: str, start: float, dur: float) -> list[tuple[str, float]]:
    """Approximate when each word starts inside a spoken phrase (weighted by spoken length)."""
    words = phrase.split()
    weights = [max(1.0, len(spoken(w))) + (2.5 if re.search(r"[,.;:!?]$", w) else 0) for w in words]
    total = sum(weights) or 1
    t, out = start, []
    for w, wt in zip(words, weights):
        out.append((w, round(t, 3)))
        t += dur * wt / total
    return out


def say(text: str, gap: float = 0.16, voice: str | None = None, speed: float | None = None) -> tuple[np.ndarray, list[tuple[str, float]]]:
    """Speak a whole line phrase by phrase. Returns (audio at 24 kHz, [(word, start seconds)])."""
    chunks, words, t = [], [], 0.0
    for ph in phrases(text):
        a = speak(ph, voice, speed)
        d = len(a) / SR
        words += word_times(ph, t, d * 0.94)
        chunks += [a, np.zeros(int(SR * gap), np.float32)]
        t += d + gap
    audio = np.concatenate(chunks[:-1]) if chunks else np.zeros(1, np.float32)
    return audio, words


def write_track(clips: list[tuple[float, np.ndarray]], total: float, out: Path) -> Path:
    """Place clips (start seconds, 24 kHz audio) on one 48 kHz stereo WAV."""
    import wave
    sr2 = 48_000
    mix = np.zeros(int(sr2 * (total + 0.5)), np.float32)
    for start, a in clips:
        up = np.interp(np.arange(int(len(a) * 2)) / 2, np.arange(len(a)), a).astype(np.float32)
        o = int(start * sr2)
        end = min(len(mix), o + len(up))
        mix[o:end] += up[: end - o]
    peak = float(np.abs(mix).max() or 1)
    mix = mix / peak * 0.89
    st = np.stack([mix, mix], axis=1)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr2)
        w.writeframes((st * 32767).astype("<i2").tobytes())
    return out


def pitch(audio: np.ndarray, factor: float) -> np.ndarray:
    """Shift pitch by `factor` (1.3 = higher, like a child) without changing the length."""
    if not factor or abs(factor - 1.0) < 0.01:
        return audio
    import subprocess
    import tempfile
    tempo, chain = 1.0 / factor, []
    while tempo < 0.5:
        chain.append("atempo=0.5"); tempo /= 0.5
    while tempo > 2.0:
        chain.append("atempo=2.0"); tempo /= 2.0
    chain.append(f"atempo={tempo:.5f}")
    af = f"asetrate={int(SR * factor)},aresample={SR}," + ",".join(chain)
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "a.f32", Path(d) / "b.f32"
        audio.astype(np.float32).tofile(src)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(src), "-af", af,
                        "-f", "f32le", "-ar", str(SR), "-ac", "1", str(dst)], check=True)
        return np.fromfile(dst, dtype=np.float32)


def voiced(text: str, cfg: dict | None, gap: float = 0.16) -> tuple[np.ndarray, list[tuple[str, float]]]:
    """say() with a character voice: {"voice": "af_sky", "pitch": 1.32, "speed": 0.95}."""
    cfg = cfg or {}
    audio, words = say(text, gap=gap, voice=cfg.get("voice"), speed=cfg.get("speed"))
    f = float(cfg.get("pitch") or 1.0)
    if abs(f - 1.0) >= 0.01:
        n0 = len(audio)
        audio = pitch(audio, f)
        k = len(audio) / max(1, n0)
        words = [(w, t * k) for w, t in words]
    return audio, words


def envelope(audio: np.ndarray, fps: int = 30) -> list[float]:
    """Loudness per video frame, 0..1, for lip sync."""
    hop = SR // fps
    n = max(1, len(audio) // hop)
    rms = np.sqrt(np.add.reduceat(audio[: n * hop] ** 2, np.arange(0, n * hop, hop)) / hop) if n else np.zeros(1)
    top = float(np.percentile(rms, 95) or 1e-6)
    return [round(float(min(1.0, v / top)), 2) for v in rms]
