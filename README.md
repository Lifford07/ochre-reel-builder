# Ochré Reel Builder

Automated Python + FFmpeg pipeline for assembling 90-second vertical (`9:16`) 4K master reels from raw workshop clips.

## Features

- **4K & 1080p Vertical Mastering**: Lanczos scaling (`2160x3840` or `1080x1920`), unsharp masking, subtle contrast/saturation lift, and high-profile H.264 (`crf 16`, `+faststart`).
- **Programmatic ASS Captions & Review Cards**: Generates timed `.ass` subtitles with custom typography, fade transitions, and testimonial cards.
- **Sidechain Audio Ducking & Loudness Normalization**: Automatically ducks background music under speech via `sidechaincompress` and normalizes final audio to `-14 LUFS` (`loudnorm`).
- **Speech-to-Text Testimonial Extraction**: Optionally transcribes a guest video clip via `SpeechRecognition` or `openai-whisper` and injects the quote into the reel.
- **Zero-Dependency Ambient Fallback**: Synthesizes a warm copyright-free ambient pad with FFmpeg if no `--music` track is supplied.

## Requirements

- Python 3.10+
- [FFmpeg](https://ffmpeg.org/) installed and available on `PATH`
- Optional Python packages:
  ```bash
  pip install -r requirements.txt
  ```

## Usage

From a local clips directory:
```bash
python build_reel.py --clips-dir ./clips --music ./soundtrack.mp3 --quality 4k
```

Or auto-fetch clips from a Google Drive folder URL:
```bash
python build_reel.py --drive-url "https://drive.google.com/drive/folders/YOUR_FOLDER_ID" --quality 1080p
```

With an auto-transcribed guest testimonial clip:
```bash
python build_reel.py --clips-dir ./clips --guest-clip ./guest.mp4 --guest-author "Workshop Guest"
```
