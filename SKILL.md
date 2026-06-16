---
name: short-video-ad-template
description: Create reusable short-video ad templates from either an existing saved template or a user-provided reference video. Use when Codex needs to analyze a reference video, find or use background assets, read a business knowledge base, write matching Chinese ad copy, generate an iterative sample video, apply user feedback, then record the final style as a reusable/batchable template for future MP4 production.
---

# Short Video Ad Template

Create and reuse short-video ad templates. This skill has two modes:

1. `imitate-reference`: user provides a reference video. Codex analyzes it, finds assets, reads the business knowledge base, writes matching copy, renders a sample, iterates from feedback, then records the final effect as a reusable template.
2. `render-existing-template`: user selects a saved template and provides a copy table/assets. Codex batch-renders videos directly.

Bundled default template:

- 720x1280, 30fps, 8.73 seconds
- bright background, slight push-in motion, fast cuts
- red top badge, huge white/yellow headline with thick black stroke
- large red center box with vertically centered two-line offer
- four big body lines and bottom red comment CTA bar
- sequential line reveal and pop-in red boxes
- bundled default BGM at `assets/default_bgm.m4a`
- recorded as `templates/laoxi-red-box-v1.json`

## Mode 1: Imitate Reference

Use this when the user says things like “参考这个视频做一版”, “模仿这个风格”, “按这个样片批量做”, or provides a reference video.

1. Analyze the reference video:
   - duration, resolution, fps, audio presence
   - scene rhythm and background type
   - text hierarchy, colors, box shapes, font weight, stroke/shadow
   - animation timing: when each line appears
   - CTA form and audio reuse requirement
2. Create a contact sheet and extract BGM if the user asks to reuse it.
3. Read the business knowledge base and write 5-10 short-video copy rows.
4. Find or use background assets. If using network素材, prefer clearly reusable stock sources and avoid unverifiable brand/school implication.
5. Render one sample video.
6. Apply user feedback to layout, style, timing, text, background, audio, and compliance.
7. Record the final effect:
   - add a template JSON under `templates/`
   - update or add a renderer if needed
   - keep a sample TSV row
   - note BGM/source assumptions and compliance boundaries

## Mode 2: Render Existing Template

Use this when the user asks to “用现有模板批量生成”, “用 laoxi-red-box-v1 出片”, or provides a compatible copy table.

1. Prepare a work folder with `copy_bank.tsv` and an `assets/` folder containing `bg_01.jpg`, `bg_02.jpg`, etc.
2. Use `templates/laoxi-red-box-v1.json` unless the user chooses another saved template.
3. Run `scripts/bootstrap_render.ps1` on Windows. It finds or installs Python, installs Pillow and imageio-ffmpeg locally, then renders.
4. Inspect key frames before batch generation.
5. Batch-render additional TSV rows.

## Quick Commands

Windows bootstrap and render:

```powershell
.\scripts\bootstrap_render.ps1 -WorkDir "D:\path\to\project" -VideoId "01"
```

If Windows blocks `.ps1` execution:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap_render.ps1 -WorkDir "D:\path\to\project" -VideoId "01"
```

Analyze a reference video:

```powershell
.\scripts\bootstrap_render.ps1 -WorkDir "D:\path\to\project" -AnalyzeOnly -ReferenceVideo "D:\path\to\reference.mp4"
```

Use custom audio:

```powershell
.\scripts\bootstrap_render.ps1 -WorkDir "D:\path\to\project" -VideoId "01" -Audio "D:\path\to\audio.m4a"
```

Direct Python render after dependencies exist:

```powershell
python .\scripts\render_ad_video.py --work-dir "D:\path\to\project" --video-id 01
```

## Dependency Rules

- Prefer Codex bundled Python if available.
- Otherwise use system `python`, then Windows `py`.
- If no Python exists, install it for the user:
  - Windows: `winget install --id Python.Python.3.12 -e`
  - macOS: `brew install python`
  - Ubuntu/Debian: `sudo apt-get update && sudo apt-get install -y python3 python3-pip`
- Do not require global ffmpeg. Use `imageio-ffmpeg` through the bootstrap script, or pass `--ffmpeg`.
- Install Python packages into project-local `.runtime/python-packages`.

## Copy Table

Use UTF-8 TSV. Required columns:

`id, topic, bg_keywords, top_badge, title_line_1, title_line_2, red_box_line_1, red_box_line_2, body_line_1, body_line_2, body_line_3, body_line_4, bottom_cta`

See `assets/sample_copy_bank.tsv` and `references/copy_table_schema.md`.

## Rendering Notes

- Keep the background bright by default; readability comes from heavy strokes and shadows.
- Center-box text must be vertically centered as a group.
- If text overflows, reduce font size before changing line breaks.
- The bundled BGM is convenient for template matching. For commercial distribution or ad placement, confirm the user has rights or replace it with licensed audio.
- For education ads, avoid absolute claims such as “包毕业”, “包就业”, “百分百录取”, or unverifiable school partnerships.

## Template Recording Rules

When the user approves a final result, record it as a template instead of leaving it only as an output video:

- Give the template a short lowercase id, for example `laoxi-red-box-v1`.
- Store visual/timing/audio/copy schema decisions in `templates/<template-id>.json`.
- If implementation differs materially from existing scripts, add or update a renderer.
- Preserve the final sample output path in the user's project, not inside the skill.
- If the template uses bundled BGM or copied BGM, include a rights note.

## Resources

- `scripts/bootstrap_render.ps1`: Windows dependency bootstrap and render launcher.
- `scripts/analyze_reference_video.py`: reference-video metadata, frame contact sheet, and optional BGM extraction.
- `scripts/render_ad_video.py`: deterministic renderer.
- `assets/default_bgm.m4a`: bundled default BGM.
- `assets/sample_copy_bank.tsv`: sample TSV row.
- `references/copy_table_schema.md`: copy-table schema and copy guidance.
- `templates/laoxi-red-box-v1.json`: recorded template from the approved red-box big-text version.
