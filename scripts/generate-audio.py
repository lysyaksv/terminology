#!/usr/bin/env python3
"""Regenerate every audio clip (audio/<lang>/<id>.mp3) and audio/manifest.json from js/data.js.

Run this on your own computer only; nothing here runs on the website.
Clips are made with the open-source speech engine Piper (neural voices).

Setup, once (no admin password needed):
 1. A Python environment in a temporary folder OUTSIDE the repo:
        python3 -m venv /tmp/tts-venv
        /tmp/tts-venv/bin/pip install piper-tts==1.9.3 pyloudnorm imageio-ffmpeg
 2. The three voices (about 63 MB each) in ../terminology-notes/piper-voices/, next to
    the notes file, also outside the repo. For each voice, download <name>.onnx and
    <name>.onnx.json (and MODEL_CARD, which holds the licence) from
        https://huggingface.co/rhasspy/piper-voices/resolve/main/<path>/<name>.onnx
        https://huggingface.co/rhasspy/piper-voices/resolve/main/<path>/<name>.onnx.json
    en_US-kathleen-medium  path en/en_US/kathleen/medium   (licence CC0)
    de_DE-kerstin-medium   path de/de_DE/kerstin/medium    (licence CC0)
    ru_RU-natasha-medium   path ru/ru_RU/natasha/medium    (CC BY 4.0: credit on about.html)
    e.g. curl -fLO https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/kathleen/medium/en_US-kathleen-medium.onnx
Run from the repo folder:
    /tmp/tts-venv/bin/python scripts/generate-audio.py            # all clips
    /tmp/tts-venv/bin/python scripts/generate-audio.py --only 594 1278 --out /tmp/test-clips
    /tmp/tts-venv/bin/python scripts/generate-audio.py --phonemes  # what each clip says, in IPA
After regenerating existing clips, bump the number in AUDIO_CACHE in sw.js.

What a clip says: only the first word or phrase of the field. Text in (round) or
[square] brackets is left out; of alternatives joined by a slash only the first is
read ("die alte/neue Schöpfung" -> "die alte Schöpfung"); then the text is cut at the
first comma, semicolon, "--" or line break. A field with nothing left (e.g. only a note in brackets)
and an empty field get no clip. SPOKEN_OVERRIDES covers the few fields this rule
cannot read well.

Every clip: Piper with noise 0 (the same text always gives the same file, so a rerun only
changes clips whose text changed), silence trimmed, the same loudness (LOUDNESS, peaks
kept below PEAK_LIMIT), TAIL_SILENCE added, then mono 22,050 Hz 48 kbps MP3.
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ProcessPoolExecutor

import imageio_ffmpeg
import numpy as np
import onnxruntime
import pyloudnorm
from piper_tts import PiperVoice, SynthesisConfig
from piper_tts.config import PiperConfig

# ---- Settings ----
VOICES = {"en": "en_US-kathleen-medium", "de": "de_DE-kerstin-medium", "ru": "ru_RU-natasha-medium"}
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOICE_DIR = os.path.join(os.path.dirname(REPO), "terminology-notes", "piper-voices")
SYNTH = SynthesisConfig(noise_scale=0.0, noise_w_scale=0.0, length_scale=1.0)  # noise 0 = same file every run
LOUDNESS = -20.0     # LUFS (EBU R128 / ITU-R BS.1770), the same for every clip
PEAK_LIMIT = -1.0    # dBFS; a clip whose peaks would go higher gets less gain instead
SILENCE_DB = -50.0   # dBFS; quieter samples at the start and end count as silence and are trimmed
HEAD_SILENCE = 0.03  # seconds kept before the word
TAIL_SILENCE = 0.39  # seconds of silence after the word (as in the espeak-ng clips)
MP3_ARGS = ["-ac", "1", "-ar", "22050", "-codec:a", "libmp3lame", "-b:a", "48k"]  # mono, 22,050 Hz, 48 kbps

# Fields the rule reads badly; key "id/lang", value = what the clip says (WORD_FIXES still apply).
SPOKEN_OVERRIDES = {
    "575/ru": "обитающий в ком-либо",              # "к/л" is short for "кого-либо"
    "209/de": "ein Bekenntnis ablegen",            # "ein Bekenntnis/ ein Sündenbekenntnis ablegen"
    "413/ru": "Вскоре после своего спасения",      # "Вскоре/Сразу же после своего спасения"
    "90/de": "vor Christus",                       # "v. Chr." would be read letter by letter
    "90/ru": "до Рождества Христова",              # "до Р.Х."
    "11/ru": "осуществлять домострои́тельство Божье",  # "дом-во" is short for "домостроительство"
    "481/ru": "добрые дела́",                      # делá (plural), not дéла
    # Linking r: "altar of" without an extra r ("altar-rof"); the r-coloured vowel stays.
    "1278/en": "[[ˈɔltɚ ʌv ˈɪnsɛns]]",
    "47/en": "[[ˈɔltɚ ʌv bˈɜːnt ˈɔfɚɹɪŋ]]",
}

# Words Piper says wrongly, fixed wherever they occur (whole words, exact spelling).
# German and English: [[...]] = Piper's phoneme notation (IPA as espeak-ng writes it;
# ˈ = main stress, ˌ = secondary stress, ʔ = the break before a vowel in a compound).
# Russian: the same word with a stress mark (U+0301 after the stressed vowel) or with ё.
# Check a reading with --phonemes --only <id>.
WORD_FIXES = {
    "de": {
        # Compounds: German stresses the first part; Piper often stresses the end and
        # runs the parts together ("Räu-chee-raltar").
        "Räucheraltar": "rˈɔøçɜʔaltˌɑːɾ", "Brandopferaltar": "brˈandɔpfɜʔaltˌɑːɾ",
        "Hintergrund": "hˈɪntɜɡrˌʊnt", "Lebensstrom": "lˈeːbənsʃtrˌoːm",
        "Lebensstudium": "lˈeːbənsʃtˌuːdiːʊm", "Kristallisationsstudium": "krɪstaliːzatsjˈoːnsʃtˌuːdiːʊm",
        "Machttaten": "mˈaxttˌɑːtən", "Missetat": "mˈɪsətˌɑːt", "Oberpriester": "ˈoːbɜprˌiːstɜ",
        "Schlangennatur": "ʃlˈaŋənnatˌuːɾ", "Unterordnung": "ˈʊntɜʔˌɔɾdnʊŋ", "Unterpfand": "ˈʊntɜpfˌant",
        "Wiedererlangung": "vˈiːdɜʔɛɾlˌaŋʊŋ", "Wiedererlangungsübersetzung": "vˈiːdɜʔɛɾlˌaŋʊŋsʔyːbɜzˌɛtsʊŋ",
        "Wiedergeburt": "vˈiːdɜɡəbˌuːɾt", "wiedererlangen": "vˈiːdɜʔɛɾlˌaŋən",
        "wiedergeboren": "vˈiːdɜɡəbˌoːrən", "wiedergebären": "vˈiːdɜɡəbˌɛːrən",
        "wiederherstellen": "viːdɜhˈeːɾʃtɛlən", "Zunahme": "tsˈuːnˌɑːmə", "Zurüstung": "tsˈuːrʏstʊŋ",
        "zusätzliche": "tsˈuːzɛtslɪçə", "zuteilen": "tsˈuːtaɪlən", "Überfluss": "ˈyːbɜflˌʊs",
        "Übergabe": "ˈyːbɜɡˌɑːbə", "Überrest": "ˈyːbɜrˌɛst", "überfließen": "ˈyːbɜflˌiːsən",
        "übersprudeln": "ˈyːbɜʃprˌuːdəln", "untertauchen": "ˈʊntɜtˌaʊxən", "grundlegend": "ɡrˈʊntleːɡənt",
        "Ernährungsverordnung": "ɛɾnˈɛːrʊŋsfɛɾʔˌɔɾdnʊŋ", "Zeremonialgesetz": "tseːreːmoːniːˈɑːlɡəzˌɛts",
        "Ineinanderwohnen": "ɪnʔaɪnˈandɜvˌoːnən", "einziggeboren": "ˈaɪntsɪçɡəbˌoːrən",
        "vollzeitig": "fˈɔltsaɪtɪç", "vollzeitiger": "fˈɔltsaɪtɪɡɜ",
        "vorherrschen": "fˈoːɾhɛɾʃən", "vorherrschendes": "fˈoːɾhɛɾʃəndəs",
        "durchführen": "dˈʊɐçfˌyːrən", "miteinander": "mɪtʔaɪnˈandɜ", "herzutreten": "hɛɾtsˈuːtreːtən",
        # durch- that cannot be separated here: stress on the second part
        "durchdringen": "dʊɐçdrˈɪŋən", "durchsättigen": "dʊɐçzˈɛtɪɡən",
        "Durchsättigung": "dʊɐçzˈɛtɪɡʊŋ", "durchtränkt": "dʊɐçtrˈɛŋkt",
        # Read as English or with a wrong sound
        "Innewohnen": "ˈɪnəvˌoːnən", "innewohnen": "ˈɪnəvˌoːnən", "innewohnende": "ˈɪnəvˌoːnəndə",
        "Skythe": "skˈyːtə", "hingeben": "hˈɪnɡeːbən", "begnaden": "bəɡnˈɑːdən",
        "gehorsam": "ɡəhˈoːɾzaːm", "anwenden": "ˈanvˌɛndən", "emporheben": "ɛmpˈoːɾheːbən",
        "vergeblich": "fɛɾɡˈeːplɪç",
        # Stress or sound of single words
        "Evangelium": "eːvaŋɡˈeːliːʊm",                 # Piper drops the g
        "Versiegelung": "fɛɾzˈiːɡəlʊŋ", "versiegelnde": "fɛɾzˈiːɡəlndə",  # Piper reads "Vers-iegelung"
        "Jehovah": "jeːhˈoːva",                          # Piper drops the h, stress on "Je-"
        "Offenbarung": "ɔfənbˈɑːɾʊŋ", "Golgatha": "ɡˈɔlɡataː",
        "Proselyt": "proːzeːlˈyːt", "Prototyp": "prˈoːtoːtˌyːp",
    },
    "en": {
        "Alford": "ˈɔlfɚd", "Judaistic": "dʒuːdeɪˈɪstɪk", "Sheol": "ʃˈiːoʊl",
        "Herodians": "hɪɹˈoʊdiənz", "Ignatius": "ɪɡnˈeɪʃəs", "Septuagint": "sˈɛptuːədʒˌɪnt",
    },
    "ru": {
        "Господом": "Госпо́дом", "осыновлять": "осыновля́ть", "богочеловеки": "богочелове́ки",
        "предызображать": "предызобража́ть", "пророчествование": "проро́чествование",
        "умилостивления": "умилостивле́ния", "взаимоприсутствие": "взаимопрису́тствие",
        "взаимоприсущие": "взаимопрису́щие", "иродиане": "иродиа́не", "иудействующий": "иуде́йствующий",
        "сообразование": "сообразова́ние", "шеол": "шео́л", "Шеол": "Шео́л",
        # written without ё in the data
        "ребенок": "ребёнок", "ягненок": "ягнёнок", "недочет": "недочёт", "серьезно": "серьёзно",
    },
}
# Abbreviations in the reading: Russian "кому-л." = "кому-либо".
ABBREVIATIONS = {"ru": [(r"(?<=\w)-л\b", "-либо")]}

LANGS = ("en", "de", "ru")


def load_terms():
    src = open(os.path.join(REPO, "js", "data.js"), encoding="utf-8").read()
    start = src.index("const TERMS = ") + len("const TERMS = ")
    end = src.index("];", start) + 1
    return json.loads(src[start:end])


def spoken_text(text, term_id=None, lang=None):
    """What the clip says: the reading rule (see the module docstring), then WORD_FIXES."""
    key = f"{term_id}/{lang}"
    if key in SPOKEN_OVERRIDES:
        return fix_words(SPOKEN_OVERRIDES[key], lang)
    return fix_words(first_phrase(text), lang)


def fix_words(say, lang):
    """Apply WORD_FIXES and ABBREVIATIONS outside [[...]] blocks."""
    fixes = WORD_FIXES.get(lang, {})
    parts = re.split(r"(\[\[.*?\]\])", say)
    for i in range(0, len(parts), 2):
        part = parts[i]
        for pattern, repl in ABBREVIATIONS.get(lang, []):
            part = re.sub(pattern, repl, part)
        part = re.sub(r"[^\W\d_]+(?:-[^\W\d_]+)*",
                      lambda m: fix_one(m.group(0), fixes, lang), part)
        parts[i] = part
    return "".join(parts)


def fix_one(word, fixes, lang):
    if word not in fixes:
        return word
    return fixes[word] if lang == "ru" else f"[[{fixes[word]}]]"


def first_phrase(text):
    """The first word or phrase of a field (the reading rule in the module docstring)."""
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


# ---- One worker process: loads each voice the first time it needs it, then keeps it ----
_voices = {}


def voice(lang):
    if lang not in _voices:
        model = os.path.join(VOICE_DIR, VOICES[lang] + ".onnx")
        if not os.path.exists(model):
            sys.exit(f"Voice missing: {model} (see the setup notes at the top of this script)")
        with open(model + ".json", encoding="utf-8") as f:
            config = PiperConfig.from_dict(json.load(f))
        # One thread per voice: the workers run side by side, and the result does not
        # depend on how many workers there are.
        opts = onnxruntime.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        session = onnxruntime.InferenceSession(model, sess_options=opts, providers=["CPUExecutionProvider"])
        _voices[lang] = PiperVoice(session=session, config=config)
    return _voices[lang]


def phonemes(say, lang):
    return " | ".join("".join(s) for s in voice(lang).phonemize(say))


def samples(say, lang):
    """Float samples (22,050 Hz) of one clip: speech, trimmed, set to LOUDNESS, plus tail."""
    v = voice(lang)
    rate = v.config.sample_rate
    x = np.concatenate([c.audio_float_array for c in v.synthesize(say, syn_config=SYNTH)]).astype(np.float64)
    loud = np.flatnonzero(np.abs(x) > 10 ** (SILENCE_DB / 20))
    if len(loud):
        x = x[max(0, loud[0] - int(HEAD_SILENCE * rate)):loud[-1] + 1]
    # The loudness meter needs at least 0.4 s; silence does not count towards loudness.
    padded = np.concatenate([x, np.zeros(max(0, int(0.45 * rate) - len(x)))])
    gain_db = LOUDNESS - pyloudnorm.Meter(rate).integrated_loudness(padded)
    peak_db = 20 * np.log10(np.max(np.abs(x)))
    gain_db = min(gain_db, PEAK_LIMIT - peak_db)
    x = x * 10 ** (gain_db / 20)
    return np.concatenate([x, np.zeros(int(TAIL_SILENCE * rate))]), rate


def make_clip(job):
    say, lang, mp3 = job
    x, rate = samples(say, lang)
    os.makedirs(os.path.dirname(mp3), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = os.path.join(tmp, "clip.wav")
        with wave.open(wav_path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", wav_path,
                        "-map_metadata", "-1", *MP3_ARGS, mp3], check=True)
    return mp3


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", type=int, help="only these ids (manifest is then not rewritten)")
    ap.add_argument("--out", default=os.path.join(REPO, "audio"), help="output folder (default: audio/)")
    ap.add_argument("--dry-run", action="store_true", help="print what each clip would say")
    ap.add_argument("--phonemes", action="store_true", help="print what each clip would say, in IPA")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1), help="processes side by side")
    args = ap.parse_args()

    terms = load_terms()
    if args.only:
        terms = [t for t in terms if t["id"] in set(args.only)]
    manifest, jobs = {}, []
    for t in terms:
        manifest[str(t["id"])] = {}
        for lang in LANGS:
            say = spoken_text(t.get(lang), t["id"], lang)
            mp3 = os.path.join(args.out, lang, f"{t['id']}.mp3")
            manifest[str(t["id"])][lang] = bool(say)
            if args.dry_run or args.phonemes:
                if say:
                    print(f"{t['id']}\t{lang}\t{say}" + (f"\t/{phonemes(say, lang)}/" if args.phonemes else ""))
            elif say:
                jobs.append((say, lang, mp3))
            elif os.path.exists(mp3) and not args.only:
                os.remove(mp3)                  # field is empty now: no clip
    if args.dry_run or args.phonemes:
        return

    print("voices", VOICES, "| loudness", LOUDNESS, "LUFS | workers", args.workers)
    jobs.sort(key=lambda j: j[1])               # one language after another: fewer voice loads
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for n, _ in enumerate(pool.map(make_clip, jobs, chunksize=16), 1):
            if n % 500 == 0:
                print(f"  {n} of {len(jobs)}")
    if not args.only:
        with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f)
    print(f"{len(jobs)} clips written to {args.out}")


if __name__ == "__main__":
    main()
