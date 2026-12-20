#!/usr/bin/env python3
"""Regenerate every audio clip (audio/<lang>/<id>.mp3) and audio/manifest.json from js/data.js.

Run this on your own computer only; nothing here runs on the website.

Setup, once, in a temporary folder OUTSIDE the repo (no admin password needed):
    python3 -m venv /tmp/tts-venv
    /tmp/tts-venv/bin/pip install espeakng-loader imageio-ffmpeg
Run from the repo folder:
    /tmp/tts-venv/bin/python scripts/generate-audio.py            # all clips
    /tmp/tts-venv/bin/python scripts/generate-audio.py --only 594 1278 --out /tmp/test-clips
After regenerating existing clips, bump the number in AUDIO_CACHE in sw.js.

What a clip says: only the first word or phrase of the field. Text in (round) or
[square] brackets is left out; of alternatives joined by a slash only the first is
read ("die alte/neue Schöpfung" -> "die alte Schöpfung"); then the text is cut at the
first comma, semicolon, "--" or line break. A field with nothing left (e.g. only a note in brackets)
and an empty field get no clip. SPOKEN_OVERRIDES covers the few fields this rule
cannot read well.
"""
import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor

import espeakng_loader
import imageio_ffmpeg

# ---- Settings (measured against the clips made in December 2025: same voices,
# pitch and trailing silence; speed chosen per language for the closest length) ----
VOICES = {"en": "en-us", "de": "de", "ru": "ru"}
RATE = {"en": 150, "de": 150, "ru": 145}   # words per minute; closest to the old clips
PITCH = 50          # 0-100 (espeak-ng default)
TAIL_SILENCE = 0.39  # seconds of silence after the word, like the espeak-ng command-line tool
MP3_ARGS = ["-ac", "1", "-ar", "22050", "-codec:a", "libmp3lame", "-b:a", "48k"]  # mono, 22,050 Hz, 48 kbps

# Fields the rule reads badly; key "id/lang", value = what the clip says.
SPOKEN_OVERRIDES = {
    "575/ru": "обитающий в ком-либо",              # "к/л" is short for "кого-либо"
    "209/de": "ein Bekenntnis ablegen",            # "ein Bekenntnis/ ein Sündenbekenntnis ablegen"
    "413/ru": "Вскоре после своего спасения",      # "Вскоре/Сразу же после своего спасения"
    # [[...]] is espeak-ng phoneme notation, for words espeak-ng reads wrongly by itself:
    "1278/en": "[['O2lt3 _Vv 'InsEns]]",          # altar of incense: no run-together "altar-rof"
    "1278/de": "[[dEr r'OYC3?alt,A:r]]",           # der Räucheraltar: espeak misses the join ("Räu-chee-raltar")
    "47/de": "[[br'andOpf3?alt,A:r]]",             # Brandopferaltar: the same join
    "482/de": "[[e:vaNg'e:li:Um]]",                # Evangelium: espeak drops the g
    "1002/de": "[[fEr'zi:g@lUN]]",                 # Versiegelung: espeak says "Wer-sie-GELL-ung"
}

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ("en", "de", "ru")


def load_terms():
    src = open(os.path.join(REPO, "js", "data.js"), encoding="utf-8").read()
    start = src.index("const TERMS = ") + len("const TERMS = ")
    end = src.index("];", start) + 1
    return json.loads(src[start:end])


def spoken_text(text, term_id=None, lang=None):
    """The part of a field that the clip reads (see the module docstring)."""
    key = f"{term_id}/{lang}"
    if key in SPOKEN_OVERRIDES:
        return SPOKEN_OVERRIDES[key]
    if not text:
        return ""
    s = re.sub(r"\([^)]*\)?", " ", text)       # (notes), also an unclosed "("
    s = re.sub(r"\[[^\]]*\]?", " ", s)          # [notes]
    s = re.sub(r"\s*/\s*[^\s,;/]+", "", s)    # "A/B C" -> "A C"
    s = re.split(r"[,;\n]|--", s)[0]
    if ":" in s:                                # "label: word" -> "word"
        s = s.split(":")[-1]
    s = re.sub(r"[\"«»„“”…]|\.{2,}", " ", s)
    return re.sub(r"\s+", " ", s).strip(" .")


def voice_lang(voice):
    return next(lang for lang, v in VOICES.items() if v == voice)


class Espeak:
    """Minimal ctypes binding to the espeak-ng library that espeakng-loader ships."""
    SYNCHRONOUS = 0x02
    CHARS_UTF8 = 1
    PHONEMES = 0x100   # espeakPHONEMES: allow [[...]] phoneme input
    P_RATE, P_PITCH = 1, 3   # espeak_PARAMETER ids

    def __init__(self):
        self.lib = ctypes.cdll.LoadLibrary(espeakng_loader.get_library_path())
        data = espeakng_loader.get_data_path().encode()
        self.rate = self.lib.espeak_Initialize(self.SYNCHRONOUS, 0, os.path.dirname(data), 0)
        if self.rate <= 0:
            sys.exit("espeak-ng failed to start")
        self.samples = []
        CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)

        def collect(wav, n, _events):
            if n > 0:
                self.samples.append(ctypes.string_at(wav, n * 2))
            return 0
        self._cb = CB(collect)  # keep a reference
        self.lib.espeak_SetSynthCallback(self._cb)
        self.lib.espeak_Synth.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_int,
                                          ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]

    def version(self):
        self.lib.espeak_Info.restype = ctypes.c_char_p
        return self.lib.espeak_Info(None).decode()

    def wav(self, text, voice, path, rate=None, pitch=None):
        if self.lib.espeak_SetVoiceByName(voice.encode()) != 0:
            sys.exit(f"voice {voice} not found")
        self.lib.espeak_SetParameter(self.P_RATE, rate or RATE[voice_lang(voice)], 0)
        self.lib.espeak_SetParameter(self.P_PITCH, PITCH if pitch is None else pitch, 0)
        self.samples = []
        b = text.encode("utf-8")
        # [[...]] = espeak-ng phoneme notation (only used in SPOKEN_OVERRIDES)
        flags = self.CHARS_UTF8 | (self.PHONEMES if "[[" in text else 0)
        self.lib.espeak_Synth(b, len(b) + 1, 0, 0, 0, flags, None, None)
        self.lib.espeak_Synchronize()
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self.rate)
            w.writeframes(b"".join(self.samples) + b"\x00\x00" * int(TAIL_SILENCE * self.rate))


def to_mp3(wav_path, mp3_path):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", wav_path,
                    *MP3_ARGS, mp3_path], check=True)


def make_clip(say, lang, mp3):
    """One clip, in this (fresh) process. espeak-ng keeps a little internal state from
    one utterance to the next, so each clip gets its own process: then the same text
    always gives the same file, and a rerun only changes clips whose text changed."""
    os.makedirs(os.path.dirname(mp3), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "clip.wav")
        Espeak().wav(say, VOICES[lang], wav)
        to_mp3(wav, mp3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", type=int, help="only these ids (manifest is then not rewritten)")
    ap.add_argument("--out", default=os.path.join(REPO, "audio"), help="output folder (default: audio/)")
    ap.add_argument("--dry-run", action="store_true", help="print what each clip would say")
    ap.add_argument("--clip", nargs=3, metavar=("TEXT", "LANG", "MP3"), help=argparse.SUPPRESS)  # internal
    args = ap.parse_args()
    if args.clip:
        make_clip(*args.clip)
        return

    terms = load_terms()
    if args.only:
        terms = [t for t in terms if t["id"] in set(args.only)]
    if not args.dry_run:
        print("espeak-ng", Espeak().version(), "| voices", VOICES, "| rate", RATE, "| pitch", PITCH)
    manifest, jobs = {}, []
    for t in terms:
        manifest[str(t["id"])] = {}
        for lang in LANGS:
            say = spoken_text(t.get(lang), t["id"], lang)
            mp3 = os.path.join(args.out, lang, f"{t['id']}.mp3")
            manifest[str(t["id"])][lang] = bool(say)
            if args.dry_run:
                if say:
                    print(f"{t['id']}\t{lang}\t{say}")
            elif say:
                jobs.append((say, lang, mp3))
            elif os.path.exists(mp3) and not args.only:
                os.remove(mp3)                  # field is empty now: no clip
    if args.dry_run:
        return

    def run(job):
        subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--clip", *job], check=True)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        list(pool.map(run, jobs))
    if not args.only:
        with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f)
    print(f"{len(jobs)} clips written to {args.out}")


if __name__ == "__main__":
    main()
