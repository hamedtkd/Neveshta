# Community fork — experimental Voice extension

This unofficial fork adds local TTS; see [Voice setup and agent usage](Voice.md). The upstream installer link below is unchanged and **does not contain these extensions**. Find the experimental Windows builds in [fork releases](https://github.com/hamedtkd/Neveshta/releases).

برای تولید گفتار با صدای عادی، در «تبدیل متن به صدا» موتور استودیویی را انتخاب کنید. فایل WAV و اجازهٔ صاحب صدا فقط برای صدای دلخواه لازم‌اند.

برای تبدیل ضبط‌های طولانی تلگرام، «آپلود فایل» را باز کنید و مدت هر بخش AAC را انتخاب کنید. فایل اصلی تغییر نمی‌کند و متن بخش‌ها پشت سر هم ذخیره می‌شود. این قابلیت برای فایل‌های AAC با ساختار ADTS است.

<div align="center">
  <img src="docs/social-preview.png" width="100%" alt="Neveshta — Offline Persian speech-to-text for Windows">
  <h1>Neveshta</h1>
  <p><strong>Speak freely. Get your words in writing.</strong></p>
  <p>Offline Persian speech-to-text for Windows.</p>
  <a href="https://github.com/ehsancollab-lab/Neveshta/releases/download/v3.0.1/Neveshta-Setup-3.0.1-x64.exe"><img src="https://img.shields.io/badge/Download_for_Windows_x64-0B53F5?style=for-the-badge" alt="Download for Windows x64"></a>
  <p><a href="https://github.com/ehsancollab-lab/Neveshta/releases">All releases</a> · Windows 10/11 · Version 3.0.1 (Preview) · <a href="LICENSE">GPL-3.0-or-later</a></p>
</div>

Neveshta turns Persian speech into editable text on your own computer. Transcribe meetings, voice notes and audio files without uploading your recordings to a cloud service or creating an account. The Persian recognition model is bundled with the application.

![Live transcription interface](docs/live.png)

*Illustrative screenshot with sample entries. A new installation starts with no sample data.*

## Features

- Live transcription from the microphone and default Windows audio output, including online meetings.
- Audio file transcription with progress, elapsed time and cancellation.
- Editable transcripts, one-click copying and TXT export.
- Local history with folders, pinned items, renaming, moving and deletion.
- Compact floating widget while the main window is minimized.
- Persian right-to-left interface with Dastkhat typography.
- Local CPU-based recognition with up to four threads.

## Download and installation

1. Download `Neveshta-Setup-3.0.1-x64.exe` from the [Releases page](https://github.com/ehsancollab-lab/Neveshta/releases).
2. Close any running previous version and run the installer. If the installer cannot overwrite Neveshta.exe, end the Neveshta process in Task Manager and choose Retry.
3. Open Neveshta from the desktop shortcut or Start menu.

**Preview:** This is the first public release. The installer is unsigned and may trigger Windows SmartScreen. Verify the SHA-256 checksum in the release notes before running it. This is a preview build; compatibility testing is ongoing.

Requires Windows 10 or 11 (x64) and an up-to-date Microsoft Edge or Google Chrome. The recognition model is included. No internet connection is required for transcription. Source code archives are intended for developers, not installation. For a buildable checkout including the bundled model, WASM runtime and fonts, download the [complete source distribution](https://github.com/ehsancollab-lab/Neveshta/releases/download/v3.0.1/Neveshta-3.0.1-Source.zip).

## How to use

**Live transcription:** Select live transcription and start recording. Neveshta captures the microphone and default Windows playback device when available. For Google Meet, use the default Windows playback device. Headphones help avoid capturing speaker audio twice. The waveform, elapsed time and transcript appear during recording. Use the red stop button to finish.

**Audio files:** Select file upload and choose or drop an audio file. Common formats include MP3, WAV, M4A, OGG and WEBM, subject to browser codec support. Progress indicates how much audio has been submitted to the recognition engine. Cancel discards the incomplete file result.

![Folder and transcript history](docs/desktop.png)

*Example of a populated history after adding your own data.*

**History:** Select a folder in the right sidebar to see its contents in the main area. Open a row to edit, copy or export its transcript. Changes are saved automatically. Use the three-dot menu to rename, pin, move or delete an item. Deleting a folder preserves its transcripts.

**Floating widget:** During live recording, closing the widget hides it without stopping recording; use the red square to stop. During file transcription, the cross cancels processing.

## Privacy

Audio capture starts only when recording is requested. Speech recognition runs locally; raw audio is not retained in history. Obtain consent before recording meetings. Transcripts are stored locally without encryption at:

```text
%LOCALAPPDATA%\Neveshta\History
```

Version 3.0.1 starts with a separate history. To copy selected records from earlier versions, open About from the bottom of the sidebar and choose the recovery button above Close. Select a folder and its entries together to preserve their grouping. Existing files in the former Transcript App folder stay untouched. Reinstalling preserves your new Neveshta history. Delete individual transcripts through the application. Exported TXT files are independent of history.

## Limitations and support

Recognition is Persian only. Noise, overlapping speech and proper names can affect accuracy. Review names and numbers before relying on a transcript. Long files may require more memory. Report issues on [GitHub Issues](https://github.com/ehsancollab-lab/Neveshta/issues/new), including Windows version, application version and reproduction steps. Do not include private recordings or confidential transcripts.

## License and brand rights

Neveshta was created for personal use. The creator prefers personal, non-commercial use; this preference does not restrict rights granted by the software license.

**All applicable rights in the Neveshta brand, name, logo and official marks, including the right to authorize commercial use of those marks as branding, are reserved by Ehsan Masoomi.** Obtain prior written permission for commercial branding where required by law.

The application code and bundled TinyASR engine and Persian model are distributed under [GPL-3.0-or-later](LICENSE), which permits commercial use subject to its terms. See [Brand policy](BRAND.md) and [Build and third-party licensing](BUILD.md).

## Creator and credits

Designed and developed by **Ehsan Masoomi**, using [TinyASR](https://github.com/dkaraush/tinyasr), [Silero VAD](https://github.com/snakers4/silero-vad) and Dastkhat typography.

[Portfolio](https://ehsandesigns.com/) · [GitHub](https://github.com/ehsancollab-lab) · [LinkedIn](https://www.linkedin.com/in/ehsan-masoomi/) · [X](https://x.com/ehsandesignss)
