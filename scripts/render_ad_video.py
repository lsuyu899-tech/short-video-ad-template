import argparse
import csv
import math
import os
import shutil
import subprocess
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
except ImportError as exc:
    raise SystemExit("Missing Pillow. Run scripts/bootstrap_render.ps1 first, or install pillow.") from exc


W, H = 720, 1280
FPS = 30
DUR = 8.73
N = int(round(FPS * DUR))


def find_font(bold=True):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    return None


FONT_REGULAR = find_font(False)
FONT_BOLD = find_font(True) or FONT_REGULAR
FONTS = {}


def font(size, bold=True):
    key = (size, bold)
    if key not in FONTS:
        font_path = FONT_BOLD if bold else FONT_REGULAR
        if not font_path:
            raise SystemExit("No Chinese-capable font found. Install Microsoft YaHei, SimHei, PingFang, or Noto Sans CJK.")
        FONTS[key] = ImageFont.truetype(font_path, size)
    return FONTS[key]


def load_copy(copy_table, video_id):
    with Path(copy_table).open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    row = next((r for r in rows if r["id"] == video_id), None)
    if row is None:
        raise SystemExit(f"Video id {video_id!r} not found in {copy_table}")
    return {
        "badge": row["top_badge"],
        "title": [(row["title_line_1"], "white"), (row["title_line_2"], "yellow")],
        "box": [row["red_box_line_1"], row["red_box_line_2"]],
        "body": [
            (row["body_line_1"], "white"),
            (row["body_line_2"], "white"),
            (row["body_line_3"], "yellow"),
            (row["body_line_4"], "yellow"),
        ],
        "cta": row["bottom_cta"],
    }


def fit_font(text, max_width, start_size, min_size=20, stroke_width=8):
    test = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    size = start_size
    while size >= min_size:
        f = font(size, True)
        box = test.textbbox((0, 0), text, font=f, stroke_width=stroke_width)
        if box[2] - box[0] <= max_width:
            return f
        size -= 2
    return font(min_size, True)


def cover_crop(im, w, h, zoom=1.0, dx=0, dy=0):
    iw, ih = im.size
    scale = max(w / iw, h / ih) * zoom
    nw, nh = int(iw * scale), int(ih * scale)
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2 + int(dx)
    top = (nh - h) // 2 + int(dy)
    left = max(0, min(left, nw - w))
    top = max(0, min(top, nh - h))
    return im.crop((left, top, left + w, top + h))


def placeholder_backgrounds():
    colors = [(65, 125, 170), (42, 55, 120), (110, 120, 116), (120, 92, 66)]
    out = []
    for color in colors:
        im = Image.new("RGB", (W, H), color)
        d = ImageDraw.Draw(im)
        for y in range(0, H, 18):
            d.line((0, y, W, y + 260), fill=tuple(min(255, v + 20) for v in color), width=2)
        out.append(im)
    return out


def load_backgrounds(assets_dir):
    paths = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        paths.extend(sorted(Path(assets_dir).glob(ext)))
    if not paths:
        return placeholder_backgrounds()
    bgs = []
    for path in paths[:6]:
        try:
            bgs.append(Image.open(path).convert("RGB"))
        except Exception:
            pass
    return bgs or placeholder_backgrounds()


def ease(x):
    x = max(0, min(1, x))
    return 1 - (1 - x) ** 3


def appear_alpha(t, start, dur=0.18):
    return ease((t - start) / dur)


def paste_layer(base, layer, alpha):
    if alpha <= 0:
        return
    if alpha < 1:
        a = layer.getchannel("A").point(lambda p: int(p * alpha))
        layer = layer.copy()
        layer.putalpha(a)
    base.alpha_composite(layer)


def draw_centered_heavy(draw, cx, y, text, fnt, fill, stroke=8):
    box = draw.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    x = cx - (box[2] - box[0]) / 2
    draw.text((x + 6, y + 7), text, font=fnt, fill=(0, 0, 0, 205), stroke_width=stroke, stroke_fill=(0, 0, 0, 220))
    draw.text((x, y), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))


def draw_soft_shadow_round_rect(layer, box, radius, fill, shadow_offset=(0, 8)):
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    x0, y0, x1, y1 = box
    ox, oy = shadow_offset
    sd.rounded_rectangle((x0 + ox, y0 + oy, x1 + ox, y1 + oy), radius=radius, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    layer.alpha_composite(shadow)
    ImageDraw.Draw(layer).rounded_rectangle(box, radius=radius, fill=fill)


def draw_badge(layer, text, alpha):
    d = ImageDraw.Draw(layer)
    scale = 0.88 + 0.12 * alpha
    bw, bh = int(300 * scale), int(104 * scale)
    x0 = (W - bw) // 2
    y0 = int(88 - (1 - alpha) * 22)
    draw_soft_shadow_round_rect(layer, (x0, y0, x0 + bw, y0 + bh), 20, (232, 0, 30, 250), (0, 7))
    f = fit_font(text, bw - 36, int(54 * scale), 28, stroke_width=3)
    box = d.textbbox((0, 0), text, font=f, stroke_width=3)
    x = W / 2 - (box[2] - box[0]) / 2
    y = y0 + (bh - (box[3] - box[1])) / 2 - 7
    d.text((x + 4, y + 5), text, font=f, fill=(0, 0, 0, 145), stroke_width=3, stroke_fill=(0, 0, 0, 150))
    d.text((x, y), text, font=f, fill="white", stroke_width=3, stroke_fill=(150, 0, 15))


def render_frames(assets_dir, copy, frames_dir):
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True)

    bgs = load_backgrounds(assets_dir)
    visible_count = min(4, len(bgs))
    segment_len = DUR / visible_count
    segments = [(i * segment_len, (i + 1) * segment_len if i < visible_count - 1 else DUR, i) for i in range(visible_count)]

    for i in range(N):
        t = i / FPS
        seg_start, seg_end, idx = segments[-1]
        for start, end, bg_idx in segments:
            if start <= t < end:
                seg_start, seg_end, idx = start, end, bg_idx
                break

        p = (t - seg_start) / max(0.01, (seg_end - seg_start))
        bg = cover_crop(bgs[idx], W, H, zoom=1.05 + 0.06 * p, dx=(p - 0.5) * 22 * ((idx % 2) * 2 - 1), dy=(p - 0.5) * 16)
        bg = ImageEnhance.Color(bg).enhance(1.02)
        bg = ImageEnhance.Contrast(bg).enhance(1.08)
        base = bg.convert("RGBA")

        a = appear_alpha(t, 0.70, 0.16)
        if a > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_badge(layer, copy["badge"], a)
            paste_layer(base, layer, a)

        for n, (txt, col) in enumerate(copy["title"]):
            a = appear_alpha(t, 1.16 + n * 0.34, 0.18)
            if a > 0:
                layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                fill = (255, 255, 255) if col == "white" else (255, 232, 0)
                f = fit_font(txt, 690, [76, 78][n], 38, stroke_width=10)
                draw_centered_heavy(ImageDraw.Draw(layer), W // 2, [250, 360][n] - int((1 - a) * 20), txt, f, fill, stroke=10)
                paste_layer(base, layer, a)

        a = appear_alpha(t, 2.20, 0.18)
        if a > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            bw = int(575 * (0.94 + 0.06 * a))
            bh = int(230 * (0.94 + 0.06 * a))
            x0 = (W - bw) // 2
            y0 = int(492 - (1 - a) * 24)
            draw_soft_shadow_round_rect(layer, (x0, y0, x0 + bw, y0 + bh), 22, (232, 0, 30, 250), (0, 10))
            box_items = []
            for txt in copy["box"]:
                f = fit_font(txt, bw - 56, 72, 44, stroke_width=3)
                text_box = d.textbbox((0, 0), txt, font=f, stroke_width=3)
                box_items.append((txt, f, text_box))
            gap = 20
            total_h = sum(item[2][3] - item[2][1] for item in box_items) + gap * (len(box_items) - 1)
            cursor_y = y0 + (bh - total_h) / 2 - 10
            for txt, f, box in box_items:
                x = W / 2 - (box[2] - box[0]) / 2
                y = cursor_y - box[1]
                d.text((x + 5, y + 6), txt, font=f, fill=(0, 0, 0, 150), stroke_width=3, stroke_fill=(0, 0, 0, 145))
                d.text((x, y), txt, font=f, fill="white", stroke_width=3, stroke_fill=(178, 0, 20))
                cursor_y += box[3] - box[1] + gap
            paste_layer(base, layer, a)

        for n, (txt, col) in enumerate(copy["body"]):
            a = appear_alpha(t, 3.30 + n * 0.48, 0.16)
            if a > 0:
                layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                fill = (255, 255, 255) if col == "white" else (255, 232, 0)
                f = fit_font(txt, 690, [57, 57, 62, 62][n], 32, stroke_width=8)
                draw_centered_heavy(ImageDraw.Draw(layer), W // 2, [800, 890, 996, 1090][n] - int((1 - a) * 18), txt, f, fill, stroke=8)
                paste_layer(base, layer, a)

        a = appear_alpha(t, 5.25, 0.2)
        if a > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            y0, h = 1190, 90
            d.rectangle((0, y0, W, H), fill=(232, 0, 36, 250))
            f = fit_font(copy["cta"], 690, int(38 * (1 + 0.018 * math.sin(t * math.pi * 4))), 24, stroke_width=4)
            box = d.textbbox((0, 0), copy["cta"], font=f, stroke_width=4)
            x = W / 2 - (box[2] - box[0]) / 2
            y = y0 + (h - (box[3] - box[1])) / 2 - 6
            d.text((x + 4, y + 5), copy["cta"], font=f, fill=(0, 0, 0, 145), stroke_width=4, stroke_fill=(0, 0, 0, 150))
            d.text((x, y), copy["cta"], font=f, fill="white", stroke_width=4, stroke_fill=(156, 0, 18))
            paste_layer(base, layer, a)

        base.convert("RGB").save(frames_dir / f"frame_{i:04d}.jpg", quality=93)


def find_ffmpeg(explicit):
    if explicit:
        return explicit
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def encode_video(ffmpeg, frames_dir, audio, output):
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames_dir / "frame_%04d.jpg")]
    if audio and Path(audio).exists():
        cmd += ["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS)]
    if audio and Path(audio).exists():
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-movflags", "+faststart", str(output)]
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--video-id", default="01")
    parser.add_argument("--copy-table")
    parser.add_argument("--assets-dir")
    parser.add_argument("--audio")
    parser.add_argument("--output")
    parser.add_argument("--ffmpeg")
    args = parser.parse_args()

    work_dir = Path(args.work_dir)
    skill_root = Path(__file__).resolve().parents[1]
    copy_table = Path(args.copy_table) if args.copy_table else work_dir / "copy_bank.tsv"
    assets_dir = Path(args.assets_dir) if args.assets_dir else work_dir / "assets"
    audio = Path(args.audio) if args.audio else skill_root / "assets" / "default_bgm.m4a"
    output = Path(args.output) if args.output else work_dir / f"video_{args.video_id}.mp4"
    frames_dir = work_dir / ".render_frames" / args.video_id

    copy = load_copy(copy_table, args.video_id)
    render_frames(assets_dir, copy, frames_dir)
    encode_video(find_ffmpeg(args.ffmpeg), frames_dir, audio, output)
    print(output)


if __name__ == "__main__":
    main()
