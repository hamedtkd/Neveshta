"""Listening experiment. Use only internal synthetic presets, never user recordings."""
import sys
import json
from pathlib import Path
import wave
import random

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "voice"))
import engine

TEXT = "ساعت هشت و نیم، کلاس پایتون شروع می‌شود. آماده‌ای؟ امروز با هم یک برنامه می‌نویسیم."
PROMPT = "صبح که بیدار شدم، پنجره رو باز کردم. می‌دونی چی دیدم؟ یه گنجشک کوچولو روی شاخه نشسته بود."
out = Path("listening")
out.mkdir(exist_ok=True)


def write(path, y):
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        w.writeframes((y * 32767).astype("<i2").tobytes())


if sys.argv[1] == "prompts":
    fast = engine.Fast()
    for voice in ["mana", "parisa"]:
        parts = engine.narration(PROMPT)
        y = engine.join_audio((fast.synth(s, voice, 1., 0., .55), p) for s, p in parts)
        print(voice, len(y)/24000, flush=True)
        assert 3 <= len(y)/24000 <= 15
        write(Path(voice + ".wav"), y)
    sys.exit()

if sys.argv[1] == "verify":
    import asr
    for p in sorted(out.glob("*.wav")):
        text = asr.transcribe(p)["text"]
        (out / (p.stem + ".txt")).write_text(text, encoding="utf-8")
        print(p.name, ascii(text))
    sys.exit()

import torch
runtime = engine.Studio("cpu")
cases = [
    ("01-control", "reference", .55, .60, .50),
    ("02-native", None, .55, .60, .50),
    ("03-mana", "mana", .55, .60, .50),
    ("04-parisa", "parisa", .55, .60, .50),
    ("05-native-soft", None, .43, .58, .50),
    ("06-mana-free", "mana", .52, .64, .32),
    ("07-parisa-free", "parisa", .52, .64, .32),
]
for name, ref, emotion, temp, cfg in cases:
    torch.manual_seed(235)
    np.random.seed(235)
    random.seed(235)
    runtime.model.conds = runtime.builtin
    try:
        prompt = str(Path("candidate") / (ref + ".wav")) if ref else None
        wav = runtime.model.generate(engine.normalize(TEXT), language_id=None,
            audio_prompt_path=prompt, exaggeration=emotion, cfg_weight=cfg,
            temperature=temp, repetition_penalty=1.6)
        y = engine.join_audio([(wav.detach().cpu().numpy().reshape(-1), 0)])
        write(out / (name + ".wav"), y)
        report = dict(name=name, reference=ref, seconds=len(y)/24000, emotion=emotion,
                      temperature=temp, cfg=cfg, peak=float(np.abs(y).max()), text=TEXT)
        (out / (name + ".json")).write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
        print("LISTEN", name, len(y)/24000, flush=True)
    finally:
        runtime.model.conds = runtime.builtin
