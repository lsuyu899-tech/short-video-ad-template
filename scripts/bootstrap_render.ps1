param(
  [Parameter(Mandatory=$true)][string]$WorkDir,
  [string]$VideoId = "01",
  [string]$CopyTable = "",
  [string]$AssetsDir = "",
  [string]$Audio = "",
  [string]$Output = "",
  [string]$Python = "",
  [switch]$AnalyzeOnly,
  [string]$ReferenceVideo = ""
)

$ErrorActionPreference = "Stop"

function Find-Python {
  param([string]$Explicit)
  if ($Explicit -and (Test-Path -LiteralPath $Explicit)) { return $Explicit }

  $codexPython = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
  if (Test-Path -LiteralPath $codexPython) { return $codexPython }

  $cmd = Get-Command python -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }

  $py = Get-Command py -ErrorAction SilentlyContinue
  if ($py) { return $py.Source }

  $winget = Get-Command winget -ErrorAction SilentlyContinue
  if ($winget) {
    Write-Host "Python not found. Installing Python 3.12 with winget..."
    winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) { return $py.Source }
  }

  throw "Python was not found and could not be installed automatically. Install Python 3.10+ and rerun."
}

$pythonExe = Find-Python -Explicit $Python
$runtime = Join-Path $WorkDir ".runtime"
$pkgDir = Join-Path $runtime "python-packages"
New-Item -ItemType Directory -Force -Path $pkgDir | Out-Null

Write-Host "Using Python: $pythonExe"
Write-Host "Installing local render dependencies into: $pkgDir"
& $pythonExe -m pip install --quiet --upgrade --target $pkgDir pillow imageio-ffmpeg

$env:PYTHONPATH = "$pkgDir;$env:PYTHONPATH"
$ffmpegPathFile = Join-Path $runtime "ffmpeg_path.txt"
$env:SHORT_VIDEO_AD_PKG_DIR = $pkgDir
$env:SHORT_VIDEO_AD_FFMPEG_PATH_FILE = $ffmpegPathFile
& $pythonExe -c "import os, sys; sys.path.insert(0, os.environ['SHORT_VIDEO_AD_PKG_DIR']); import imageio_ffmpeg; open(os.environ['SHORT_VIDEO_AD_FFMPEG_PATH_FILE'], 'w', encoding='utf-8').write(imageio_ffmpeg.get_ffmpeg_exe())"
$ffmpeg = (Get-Content -LiteralPath $ffmpegPathFile -Encoding UTF8 -Raw).Trim()
if (-not $ffmpeg) { throw "Could not resolve local ffmpeg from imageio-ffmpeg." }
if (-not (Test-Path -LiteralPath $ffmpeg)) { throw "Resolved ffmpeg path does not exist: $ffmpeg" }

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$analyzeScript = Join-Path $scriptDir "analyze_reference_video.py"
$script = Join-Path $scriptDir "render_ad_video.py"
$defaultAudio = Join-Path (Split-Path -Parent $scriptDir) "assets\default_bgm.m4a"

if ($AnalyzeOnly) {
  if (-not $ReferenceVideo) { throw "ReferenceVideo is required when AnalyzeOnly is set." }
  & $pythonExe $analyzeScript --reference-video $ReferenceVideo --work-dir $WorkDir --ffmpeg $ffmpeg --extract-audio
  exit $LASTEXITCODE
}

$args = @("--work-dir", $WorkDir, "--video-id", $VideoId, "--ffmpeg", $ffmpeg)
if ($CopyTable) { $args += @("--copy-table", $CopyTable) }
if ($AssetsDir) { $args += @("--assets-dir", $AssetsDir) }
if ($Audio) { $args += @("--audio", $Audio) } elseif (Test-Path -LiteralPath $defaultAudio) { $args += @("--audio", $defaultAudio) }
if ($Output) { $args += @("--output", $Output) }

& $pythonExe $script @args
