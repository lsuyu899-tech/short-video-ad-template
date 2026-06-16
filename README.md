# Short Video Ad Template

Codex skill for creating reusable short-video ad templates from either:

- a reference video plus a business knowledge base, or
- an existing saved template plus a copy table and background assets.

It includes the approved `laoxi-red-box-v1` style:

- 720x1280 vertical MP4
- 8.73 seconds, 30fps
- huge Chinese headline with thick black stroke
- red top badge, large red center box, bottom comment CTA
- sequential text reveal
- bundled default BGM
- local dependency bootstrap for Python, Pillow, and ffmpeg

## Install

Download this repository and place the folder here:

```text
C:\Users\<you>\.codex\skills\short-video-ad-template
```

Restart Codex. The skill should then be discoverable as `short-video-ad-template`.

## Quick Render

Create a project folder with:

```text
copy_bank.tsv
assets/
  bg_01.jpg
  bg_02.jpg
```

Then run on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap_render.ps1 -WorkDir "D:\path\to\project" -VideoId "01"
```

The bootstrapper installs Pillow and imageio-ffmpeg into the project-local `.runtime` folder.

## Reference Video Workflow

Use this when you want Codex to imitate a new video style:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap_render.ps1 -WorkDir "D:\path\to\project" -AnalyzeOnly -ReferenceVideo "D:\path\to\reference.mp4"
```

Codex should then:

1. inspect the generated contact sheet and metadata,
2. read the user's business knowledge base,
3. write matching short-video copy,
4. find or use background assets,
5. render a sample,
6. apply user feedback,
7. save the approved effect as a new template JSON under `templates/`.

## Audio Rights

`assets/default_bgm.m4a` is bundled to reproduce the template effect. Confirm rights before commercial distribution or replace it with licensed audio.

