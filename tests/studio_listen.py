"""Listening experiment with CC0 ManaTTS recordings and two synthetic controls."""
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
# ManaTTS Persian single-speaker TTS dataset, CC0. Fetrat Qharabagh
# et al., https://arxiv.org/abs/2409.07259. Do not upload source recordings.
import io
import urllib.request
import zipfile
import tempfile
from scipy.io import wavfile

revision = "5ee92110143b01cdf46ee27e0df1cb7ebb39a7f0"
source = "https://raw.githubusercontent.com/MahtaFetrat/ManaTTS-Persian-Speech-Dataset/" + revision + "/sample_data/data.zip"
with urllib.request.urlopen(source, timeout=100) as response:
    payload = response.read(17422496)
if len(payload) != 17422495 or engine.git_blob_hash(payload) != "15ff8f08b433698c13b79aa2c88fbb77ec94487b":
    raise ValueError("Unexpected ManaTTS archive")
refs = tempfile.TemporaryDirectory()
cases = [("06-mana-free", "mana", .52, .64, .32), ("07-parisa-free", "parisa", .52, .64, .32)]
metrics = {}
with zipfile.ZipFile(io.BytesIO(payload)) as archive:
    for label, clip in zip("ABCD", ["77-49", "95-95", "169-9", "379-46"]):
        member = next(m for m in archive.infolist() if Path(m.filename).name == clip + ".wav")
        if member.file_size > 6000000:
            raise ValueError("Unexpected recording size")
        rate, samples = wavfile.read(io.BytesIO(archive.read(member)))
        y = samples.astype(np.float64)
        if samples.dtype.kind == "i":
            y /= float(2**(8*samples.itemsize-1))
        if y.ndim == 2:
            y = y.mean(axis=1)
        if not (rate >= 16000 and 4.9 <= len(y)/rate <= 10 and np.isfinite(y).all()):
            raise ValueError("Unsupported recording")
        length = rate // 50
        frames = y[:len(y)//length*length].reshape(-1, length)
        rms = np.sqrt(np.mean(frames**2, axis=1))
        peak = np.max(abs(y))
        if peak < .01:
            raise ValueError("No reference signal")
        metrics[label] = dict(clip=clip, rate=rate, duration=len(y)/rate, peak=float(peak),
                              clipped=float(np.mean(abs(y)>=.999)), rms=float(np.sqrt(np.mean(y*y))),
                              range_db=float(20*np.log10(np.percentile(rms,90)/max(1e-7,np.percentile(rms,10)))))
        print("REFERENCE", label, metrics[label], flush=True)
        path = Path(refs.name) / (clip + ".wav")
        wavfile.write(path, rate, np.rint(y * (26000/peak)).astype("<i2"))
        cases.append((label + "-human", str(path.resolve()), .52, .64, .32))
(out / "references.json").write_text(json.dumps(metrics), encoding="utf-8")
runtime = engine.Studio("cpu")
for name, ref, emotion, temp, cfg in cases:
    torch.manual_seed(235)
    np.random.seed(235)
    random.seed(235)
    runtime.model.conds = runtime.builtin
    try:
        prompt = ref if name.endswith("-human") else str(Path("candidate") / (ref + ".wav"))
        wav = runtime.model.generate(engine.normalize(TEXT), language_id=None,
            audio_prompt_path=prompt, exaggeration=emotion, cfg_weight=cfg,
            temperature=temp, repetition_penalty=1.6)
        y = engine.join_audio([(wav.detach().cpu().numpy().reshape(-1), 0)])
        write(out / (name + ".wav"), y)
        report = dict(name=name, reference=Path(ref).name, seconds=len(y)/24000, emotion=emotion,
                      temperature=temp, cfg=cfg, peak=float(np.abs(y).max()), text=TEXT)
        (out / (name + ".json")).write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
        print("LISTEN", name, len(y)/24000, flush=True)
    finally:
        runtime.model.conds = runtime.builtin
