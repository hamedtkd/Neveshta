# Neveshta Voice — experimental community fork

Based on Ehsan Masoomi's Neveshta (GPL-3.0-or-later). This is an unofficial modified fork, not an upstream release or endorsement.

## Install models (Windows x64)
Install Python 3.11 x64 first. The desktop speech dialog includes an explicit model installation button. Open PowerShell in the installed app directory:
```powershell
.\voice\setup.ps1 fast
.\voice\setup.ps1 studio
```
Each engine uses its own virtual environment under LOCALAPPDATA\NeveshtaVoice. Initial setup requires internet; synthesis is local. Fast uses Tiny-Ava V2 with Persian G2P and English lexicon, lightweight CPU inference. Studio uses Persian Expressive Chatterbox. Start with CPU on low-VRAM machines and compare CUDA on your own hardware. CPU may be slow. Studio defaults to the built-in Chatterbox voice (conds.pt). Custom voices require a 3–20 second WAV owned or explicitly authorized by its speaker. No celebrity voice presets are included. Disclose synthetic speech as appropriate. For GPU acceleration see "GPU (Studio only)" below.

## Global dictation
Enable the checkbox in the running desktop window; minimize it, focus an editable field in another program and press Ctrl+Shift+Space to start (microphone only), then press it again to stop. Text is entered only if the original foreground window is still active; otherwise copy the transcript manually. Do not use in password fields. No clipboard access or automatic submission. Text is typed one character at a time, about 25 characters per second, so that Windows 11 Notepad keeps it intact; do not type while it runs. If focus moves while typing, typing stops and the text already typed stays. The checkbox is off again after every restart.

## CLI
```powershell
$python="$env:LOCALAPPDATA\NeveshtaVoice\fast\Scripts\python.exe"
& $python .\voice\voice.py tts --text "سلام، خوش آمدید." --output speech.wav
$studio="$env:LOCALAPPDATA\NeveshtaVoice\studio\Scripts\python.exe"
& $studio .\voice\voice.py tts --model studio --device cpu --text "سلام، روز خوبی داشته باشید." --output default.wav
& $studio .\voice\voice.py tts --model studio --text-file narration.txt --reference my-voice.wav --consent --emotion 0.55 --output narration.wav
```
Use the fast environment with `voice.py transcribe --input recording.wav` for TinyASR transcription.

CLI never overwrites an existing output. WAV is 24kHz mono; use .mp3 output to encode MP3. Voice controls vary by engine. Studio speed/pitch are not supported yet.

## Agents / API
Configure MCP stdio with command set to the absolute path of the environment's Python and arguments set to the absolute path of voice/voice.py plus mcp. It offers list_models, generate_speech and transcribe_audio (PCM WAV). Use studio Python for studio calls, fast Python for fast calls. An opt-in API for fast speech is available:
```powershell
$env:NEVESHTA_API_TOKEN = [guid]::NewGuid().ToString("N")+[guid]::NewGuid().ToString("N")
& $python .\voice\voice.py serve
```
GET /v1/models and POST /v1/audio/speech at 127.0.0.1:8765 require Authorization: Bearer TOKEN. JSON body: text, model="fast", voice="mana", speed=1. WAV response. API rejects reference file paths. Do not expose this port to the internet; remote agents require an authenticated gateway. No automatic microphone access.

## Attribution
Powered by tiny-ava (Mehdi Allahyari / OncillaAI), https://huggingface.co/mehdi-hf/tiny-ava (CC BY 4.0); G2P MIT, architecture Apache-2.0. Studio checkpoint https://huggingface.co/ramin-mahmoodi/Chatterbox-Persian-Expressive declares MIT; review underlying training data and voice rights before commercial deployment. Weights are fetched separately, not redistributed here.

## Release and qualification
Preview release only after automated installer, CPU TTS and ASR smoke checks pass; GPU and interactive listening remain independent acceptance checks. Experimental implementation. Unit checks cover contracts, not actual inference quality. Required before release: Windows installer, real CPU and CUDA inference, Persian/English mixed text, pronunciation/number handling, long text, cancellation, STT regression, license and listening review. MP3 export, global dictation and agent ASR have implementation candidates but require runtime checks.

### Repeated download prompts on startup
The desktop recognizer includes fa.tzf.gz and silero_vad.onnx.gz inside Neveshta.exe. If a download manager prompts for these from 127.0.0.1, cancel the prompts. Saving copies in Downloads cannot repair the worker. Use a build with inline ASR endpoints. This leaves download manager settings unchanged. The separate Fast and Studio setup buttons are for text-to-speech.

### Large Telegram AAC recordings
Choose Upload File, select 1, 3, 5 or 10 minutes per window, then select or drop a raw ADTS .aac or .adts recording. Neveshta scans frame headers locally and decodes one window at a time in Edge or Chrome. It keeps one TinyASR session for the entire recording. The editor and local history contain one continuous transcript. Cancelling leaves the text recognized so far. The original recording is unchanged. The interval controls decoding, not the creation of separate audio files. M4A and other formats still use the standard browser decoder. The agent transcribe command accepts 16-bit PCM WAV up to 30 minutes per call.

Studio CPU narration has a 30-minute desktop deadline. Use shorter passages for slower hardware. During initial installation allow the auxiliary spacy-pkuseg model to finish downloading. A missing pkg_resources import prevents the Perth watermarker from loading. Use the pinned Studio dependencies and rerun setup in the same Windows account.

## GPU (Studio only)
Fast runs on the CPU only. For Studio, keep the CPU environment as the fallback and create a second one for CUDA. From the installed app directory:
```powershell
py -3.11 -m venv "$env:LOCALAPPDATA\NeveshtaVoice\studio-cuda"
$gpu="$env:LOCALAPPDATA\NeveshtaVoice\studio-cuda\Scripts\python.exe"
& $gpu -m pip install -r .\voice\requirements-studio.txt
& $gpu -m pip install --force-reinstall --no-deps torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124
& $gpu -c "import torch; print(torch.cuda.is_available(), torch.__version__)"
& $gpu .\voice\voice.py tts --model studio --device cuda --text "سلام." --reference my-voice.wav --consent --output gpu.wav
```
When `studio-cuda` exists the desktop app uses it for Studio and retries on the CPU if GPU synthesis fails. Speed depends on free GPU memory. On a 4 GB GTX 1650 Ti, Studio peaked at about 3.4 GB of VRAM and was about four times faster than the CPU on an idle machine, but slower than the CPU while another heavy job was running. Use `--device cpu` in that case.

## Daily commands
Run from the installed app directory, with `$fast` and `$studio` set to each environment's `Scripts\python.exe`.
```powershell
& $fast .\voice\voice.py models
& $fast .\voice\voice.py tts --voice parisa --speed 1.1 --text "سلام." --output hello.mp3
& $studio .\voice\voice.py tts --model studio --device cpu --reference my-voice.wav --consent --text-file narration.txt --output narration.wav
& $fast .\voice\voice.py transcribe --input recording.wav
```
Call the local API after starting `serve` with NEVESHTA_API_TOKEN set:
```powershell
$headers=@{Authorization="Bearer $env:NEVESHTA_API_TOKEN"}
Invoke-WebRequest http://127.0.0.1:8765/v1/audio/speech -Method Post -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes('{"text":"سلام","voice":"mana"}')) -OutFile api.wav
```
Register the MCP server (replace the paths with your own):
```powershell
claude mcp add --scope user neveshta-fast -- "$env:LOCALAPPDATA\NeveshtaVoice\fast\Scripts\python.exe" "$env:LOCALAPPDATA\Programs\NeveshtaVoice\voice\voice.py" mcp
codex mcp add neveshta-fast -- "$env:LOCALAPPDATA\NeveshtaVoice\fast\Scripts\python.exe" "$env:LOCALAPPDATA\Programs\NeveshtaVoice\voice\voice.py" mcp
```

### Studio voice selection
در پنجرهٔ تبدیل متن به صدا، موتور استودیویی و «صدای عادی» را انتخاب کنید. صدای داخلی به فایل شخصی نیاز ندارد. برای صدای دلخواه، فقط فایل مجاز انتخاب کنید و رضایت را تأیید کنید. با تغییر فایل، تأیید قبلی پاک می‌شود. در سیستم‌هایی با حافظهٔ گرافیکی کم ابتدا CPU را امتحان کنید.

For Studio CLI or MCP, omit both reference and consent for the built-in voice. The desktop queries each environment separately. The models command checks files and dependencies visible from the current environment. Run real synthesis to confirm readiness. When switching between voices in a persistent session, custom conditioning is cleared after each synthesis call.

When Fast and Studio are both installed on Windows, the Studio voice selector also offers two Persian synthetic presets. Use `--model studio --voice persian-mana` or `--model studio --voice persian-parisa`. They generate a fixed phrase with Fast in a temporary directory, then use it to condition Studio. No user audio or personal WAV is needed. The default voice still works with Studio alone.
