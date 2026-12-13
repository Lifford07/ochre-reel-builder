#!/usr/bin/env python3
"""
Ochré Reel Builder — Automated 90s 4K Vertical Video Pipeline

Assembles multi-clip vertical (9:16) reels using FFmpeg with:
  - 4K (2160x3840) or 1080p (1080x1920) Lanczos scaling, unsharp masking, and subtle color grading
  - Programmatic ASS subtitle & review-card styling
  - Optional speech-to-text testimonial quote extraction (SpeechRecognition or Whisper)
  - Sidechain audio ducking (sidechaincompress) + EBU R128 loudness normalization (loudnorm)
  - Optional Google Drive folder download via gdown (passed via --drive-url or DRIVE_URL env var)
"""

import argparse
import os
import subprocess
import tempfile
from pathlib import Path


def build_ass(testimonial_quote: str, testimonial_author: str) -> str:
    safe_quote = testimonial_quote.replace("\n", "\\N").replace("{", "").replace("}", "")
    safe_author = testimonial_author.replace("\n", " ").replace("{", "").replace("}", "")
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,DejaVu Sans,74,&H0037AFD4,&H00FFFFFF,&H00121212,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,5,70,70,260,1
Style: Caption,DejaVu Sans,56,&H00F8F6F2,&H0037AFD4,&H00121212,&H90000000,-1,0,0,0,100,100,0,0,1,3,2,2,70,70,280,1
Style: ReviewCard,DejaVu Sans,42,&H00F8F6F2,&H0037AFD4,&H00182436,&HC8182436,-1,0,0,0,100,100,0,0,3,18,0,8,80,80,170,1
Style: CTA,DejaVu Sans,60,&H0037AFD4,&H00F8F6F2,&H00121212,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,5,70,70,200,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:03.50,Hook,,0,0,0,,{{\\fad(150,200)}}NO ART SKILLS NEEDED.\\N{{\\c&H00F8F6F2&}}JUST YOUR FINGERPRINT.
Dialogue: 0,0:00:03.70,0:00:09.50,Caption,,0,0,0,,Today we are creating art around {{\\c&H0037AFD4&}}peace.
Dialogue: 0,0:00:09.70,0:00:15.50,Caption,,0,0,0,,You do not have to be artistic — {{\\c&H0037AFD4&}}this is for everybody.
Dialogue: 0,0:00:15.70,0:00:22.00,Caption,,0,0,0,,In the world we live in, {{\\c&H0037AFD4&}}peace starts with each of us.
Dialogue: 0,0:00:22.20,0:00:31.00,Caption,,0,0,0,,Gold leaf on glass — {{\\c&H0037AFD4&}}verre églomisé. An ancient craftsmanship.
Dialogue: 0,0:00:31.20,0:00:39.50,Caption,,0,0,0,,British, Irish, Nigerian, Jamaican — {{\\c&H0037AFD4&}}identity turned into shared art.
Dialogue: 0,0:00:39.70,0:00:46.50,Caption,,0,0,0,,Clean. Dab. {{\\c&H0037AFD4&}}All angles.
Dialogue: 0,0:00:46.70,0:00:55.50,Caption,,0,0,0,,Children, elders, neighbours — {{\\c&H0037AFD4&}}one collective canvas.
Dialogue: 0,0:00:55.70,0:01:02.50,ReviewCard,,0,0,0,,{{\\fad(200,200)}}"It's been such a blessing today. It's all about peace."\\N— Workshop Attendee
Dialogue: 0,0:01:02.70,0:01:10.00,ReviewCard,,0,0,0,,{{\\fad(200,200)}}"We've curated something together that's gonna be there forever."\\N— Workshop Guest
Dialogue: 0,0:01:10.20,0:01:17.00,ReviewCard,,0,0,0,,{{\\fad(200,200)}}"If I could give it a 12, I'd give it a 10 definitely."\\N— Teacher · Coventry
Dialogue: 0,0:01:17.20,0:01:24.00,ReviewCard,,0,0,0,,{{\\fad(200,200)}}"{safe_quote}"\\N— {safe_author}
Dialogue: 0,0:01:24.20,0:01:30.00,CTA,,0,0,0,,{{\\fad(250,0)}}OCHRÉ · FINGERPRINT OF PEACE\\N{{\\fs44\\c&H00F8F6F2&}}Book for your team, school, or community\\Nochrestore.co.uk
"""


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


def ensure_clips_dir(clips_dir: Path | None, drive_url: str | None, cache_dir: Path) -> Path:
    if clips_dir and clips_dir.exists():
        return clips_dir
    if not drive_url:
        raise ValueError("Provide --clips-dir <path> or --drive-url <google_drive_folder_url> (or set DRIVE_URL).")
    target = cache_dir / "drive_clips"
    target.mkdir(parents=True, exist_ok=True)
    existing = list(target.rglob("07_ink-demo_fingerprinting.mp4"))
    if existing:
        return existing[0].parent
    print(f"[Auto-Fetch] Downloading Drive folder via gdown: {drive_url}")
    run(["gdown", "--folder", drive_url, "-O", str(target)])
    found = list(target.rglob("07_ink-demo_fingerprinting.mp4"))
    if not found:
        raise FileNotFoundError(
            f"Downloaded {drive_url} into {target}, but could not find expected source clips inside it."
        )
    return found[0].parent


def ensure_music(music_path: Path | None, cache_dir: Path) -> Path:
    if music_path and music_path.exists():
        return music_path
    synth = cache_dir / "warm_ambient_bed.wav"
    if not synth.exists():
        print("[Auto-Fetch] Generating warm copyright-free ambient pad via FFmpeg ...")
        run([
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", "aevalsrc=0.18*sin(2*PI*130.81*t)+0.14*sin(2*PI*196.00*t)+0.12*sin(2*PI*246.94*t)+0.10*sin(2*PI*329.63*t):s=48000:d=92",
            "-af", "lowpass=f=650,afade=t=in:st=0:d=2,afade=t=out:st=88:d=4",
            str(synth),
        ])
    return synth


def transcribe_clip(video_path: Path, model_size: str = "medium") -> str:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as wav_tmp:
        wav_path = Path(wav_tmp.name)

    try:
        run([
            "ffmpeg", "-y", "-i", str(video_path),
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            str(wav_path),
        ])

        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            with sr.AudioFile(str(wav_path)) as source:
                audio = recognizer.record(source)
            transcript = recognizer.recognize_google(audio, language="en-GB").strip()
            print(f"[SpeechRecognition] Extracted quote: {transcript}")
            return transcript
        except ImportError:
            pass

        try:
            import whisper
            model = whisper.load_model(model_size)
            result = model.transcribe(str(wav_path))
            transcript = (result.get("text") or "").strip()
            print(f"[openai-whisper] Extracted quote: {transcript}")
            return transcript
        except ImportError:
            pass

        raise RuntimeError("Install SpeechRecognition or openai-whisper to auto-transcribe clips.")
    finally:
        wav_path.unlink(missing_ok=True)


def cut_segment(src: Path, start: float, duration: float, dst: Path, width: int, height: int) -> None:
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={width}:{height},"
        "unsharp=5:5:0.75:3:3:0.0,"
        "eq=contrast=1.04:saturation=1.05,"
        "fps=25,format=yuv420p"
    )
    run([
        "ffmpeg", "-y",
        "-ss", str(start),
        "-t", str(duration),
        "-i", str(src),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "256k",
        str(dst),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 90s 4K vertical reel with FFmpeg, ASS captions, and audio ducking")
    parser.add_argument("--clips-dir", type=Path, default=None, help="Local directory containing source video clips")
    parser.add_argument("--drive-url", type=str, default=os.getenv("DRIVE_URL"), help="Optional Google Drive folder URL")
    parser.add_argument("--testimonial-clip", type=Path, default=None, help="Optional second testimonial video clip")
    parser.add_argument("--guest-clip", type=Path, default=None, help="Optional guest testimonial video clip to transcribe")
    parser.add_argument("--guest-quote", type=str, default="", help="Optional manual quote override")
    parser.add_argument("--guest-author", type=str, default="Workshop Guest", help="Attribution label for guest quote")
    parser.add_argument("--music", type=Path, default=None, help="Optional royalty-free .mp3/.wav background track")
    parser.add_argument("--quality", choices=["4k", "1080p"], default="4k", help="Output resolution: 4k or 1080p")
    parser.add_argument("--out", type=Path, default=Path("fingerprint_of_peace_90s_4k_master.mp4"))
    args = parser.parse_args()

    cache_dir = Path("_media_cache")
    cache_dir.mkdir(exist_ok=True)

    clips_dir = ensure_clips_dir(args.clips_dir, args.drive_url, cache_dir)
    music_file = ensure_music(args.music, cache_dir)

    fallback_broll = clips_dir / "08_all-ages_fingerprint-group-work_blurred.mp4"
    testimonial_visual = args.testimonial_clip if args.testimonial_clip else fallback_broll
    guest_visual = args.guest_clip if args.guest_clip else fallback_broll
    guest_start = 0.0 if args.guest_clip else 12.0

    shots = [
        (clips_dir / "07_ink-demo_fingerprinting.mp4", 0.0, 3.5),
        (clips_dir / "01_intro_creating-art-around-peace.mp4", 0.0, 6.0),
        (clips_dir / "03_for-everybody_festival-of-peace.mp4", 0.0, 6.0),
        (clips_dir / "04_peace-starts-with-us_thanks-coventry-city-council.mp4", 0.0, 6.5),
        (clips_dir / "05_gold-leaf-on-glass_verre-eglomise.mp4", 0.0, 9.0),
        (clips_dir / "06_identity_british-irish-nigerian-jamaican.mp4", 0.0, 8.5),
        (clips_dir / "07_ink-demo_fingerprinting.mp4", 3.5, 7.0),
        (fallback_broll, 0.0, 9.0),
        (clips_dir / "09_testimonials_DMZ-and-guest.mp4", 2.0, 7.0),
        (clips_dir / "09_testimonials_DMZ-and-guest.mp4", 44.0, 7.5),
        (testimonial_visual, 0.0, 7.0),
        (guest_visual, guest_start, 7.0),
        (clips_dir / "02_setting-the-scene_templates.mp4", 0.0, 6.0),
    ]

    width, height = (2160, 3840) if args.quality == "4k" else (1080, 1920)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        seg_files = []
        for idx, (src, start, dur) in enumerate(shots):
            if not src.exists():
                raise FileNotFoundError(f"Missing required clip: {src}")
            seg = tmp_dir / f"seg_{idx:02d}.mp4"
            cut_segment(src, start, dur, seg, width, height)
            seg_files.append(seg)

        concat_txt = tmp_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{s}'" for s in seg_files), encoding="utf-8")

        raw_concat = tmp_dir / "raw_concat.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_concat)])

        ass_file = tmp_dir / "captions_90s.ass"
        guest_quote = args.guest_quote.strip()
        if not guest_quote and args.guest_clip:
            guest_quote = transcribe_clip(args.guest_clip)
        if not guest_quote:
            guest_quote = "An unforgettable, grounding creative experience for every person in the room."
        ass_file.write_text(build_ass(guest_quote, args.guest_author), encoding="utf-8")

        ass_escaped = str(ass_file).replace("\\", "/").replace(":", "\\:")

        filter_complex = (
            f"[0:v]ass='{ass_escaped}'[vout];"
            "[0:a]aresample=48000,asplit=2[voice_main][voice_sc];"
            "[1:a]aresample=48000,aloop=loop=-1:size=2e+09,atrim=0:90,volume=0.22,"
            "afade=t=in:st=0:d=1.5,afade=t=out:st=87.0:d=3.0[music_bed];"
            "[music_bed][voice_sc]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=350[music_ducked];"
            "[voice_main][music_ducked]amix=inputs=2:duration=first:dropout_transition=2,"
            "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        )

        run([
            "ffmpeg", "-y",
            "-i", str(raw_concat),
            "-i", str(music_file),
            "-filter_complex", filter_complex,
            "-map", "[vout]",
            "-map", "[aout]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
            "-c:a", "aac", "-b:a", "256k",
            "-movflags", "+faststart",
            str(args.out),
        ])

    print(f"Done! Exported 90s {args.quality} master reel to: {args.out}")


if __name__ == "__main__":
    main()
