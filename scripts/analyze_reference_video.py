import argparse
import json
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw


def run_capture(cmd):
    return subprocess.run(cmd, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace")


def ffprobe_json(ffmpeg, video):
    ffprobe = str(Path(ffmpeg).with_name("ffprobe.exe")) if Path(ffmpeg).name.endswith(".exe") else "ffprobe"
    if not Path(ffprobe).exists() and ffprobe != "ffprobe":
        return ffmpeg_metadata(ffmpeg, video)
    result = run_capture([
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video),
    ])
    if result.returncode == 0 and result.stdout.strip():
        return json.loads(result.stdout)
    return ffmpeg_metadata(ffmpeg, video)


def ffmpeg_metadata(ffmpeg, video):
    result = run_capture([ffmpeg, "-hide_banner", "-i", str(video)])
    text = (result.stderr or "") + (result.stdout or "")
    duration = 0.0
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if match:
        h, m, s = match.groups()
        duration = int(h) * 3600 + int(m) * 60 + float(s)
    size = None
    fps = None
    video_match = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5}).*?(\d+(?:\.\d+)?)\s*fps", text)
    if video_match:
        size = [int(video_match.group(1)), int(video_match.group(2))]
        fps = float(video_match.group(3))
    return {
        "format": {"duration": str(duration)},
        "streams": [{"codec_type": "video", "width": size[0], "height": size[1], "fps": fps}] if size else [],
        "source": "ffmpeg-stderr",
        "raw_excerpt": text[:2000],
    }


def parse_duration(meta):
    try:
        return float(meta.get("format", {}).get("duration", 0))
    except Exception:
        return 0.0


def extract_frames(ffmpeg, video, out_dir, duration):
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 9
    if duration <= 0:
        stamps = list(range(count))
    else:
        stamps = [duration * i / (count - 1) for i in range(count)]
    frames = []
    for idx, ts in enumerate(stamps):
        out = out_dir / f"ref_{idx:02d}.png"
        subprocess.run([
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{ts:.2f}",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out),
        ], check=False)
        if out.exists():
            frames.append(out)
    return frames


def make_contact_sheet(frames, out):
    imgs = []
    for p in frames:
        im = Image.open(p).convert("RGB")
        im.thumbnail((180, 320))
        can = Image.new("RGB", (180, 350), "white")
        can.paste(im, ((180 - im.width) // 2, 0))
        ImageDraw.Draw(can).text((8, 326), p.stem, fill=(0, 0, 0))
        imgs.append(can)
    cols = 3
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 180, rows * 350), (245, 245, 245))
    for idx, im in enumerate(imgs):
        sheet.paste(im, ((idx % cols) * 180, (idx // cols) * 350))
    sheet.save(out, quality=92)


def extract_audio(ffmpeg, video, out):
    subprocess.run([
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video),
        "-vn",
        "-acodec",
        "copy",
        str(out),
    ], check=False)
    return out.exists()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference-video", required=True)
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--ffmpeg", required=True)
    parser.add_argument("--extract-audio", action="store_true")
    args = parser.parse_args()

    video = Path(args.reference_video)
    out_dir = Path(args.work_dir) / "reference_analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = ffprobe_json(args.ffmpeg, video)
    duration = parse_duration(meta)
    frames = extract_frames(args.ffmpeg, video, out_dir / "frames", duration)
    if frames:
        make_contact_sheet(frames, out_dir / "contact_sheet.jpg")
    if args.extract_audio:
        extract_audio(args.ffmpeg, video, out_dir / "reference_bgm.m4a")
    (out_dir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out_dir)


if __name__ == "__main__":
    main()
