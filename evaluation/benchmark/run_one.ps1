<#
.SYNOPSIS
Run one baseline evaluation video through the OpenShorts pipeline using docker exec on the running container.

.DESCRIPTION
Copies the H.264 video into the running openshorts-backend container, runs main.py with
baseline.env + gemini.env, writes outputs to C:\openshorts_benchmark\runs\baseline_v1\<id>\
with full logging.

.PARAMETER VideoId
The video ID from manifest.csv (e.g., "01", "02", ..., "07")

.PARAMETER BaselineEnv
Path to baseline.env file (default: evaluation/baseline.env relative to repo root)

.PARAMETER GemEnv
Path to gemini.env file with GEMINI_API_KEY (default: C:\openshorts_benchmark\gemini.env.txt)

.PARAMETER RepoRoot
Path to OpenShorts repo root (default: C:\Users\shimp\OneDrive\Desktop\openshorts)

.PARAMETER VideosRoot
Path to H.264 benchmark videos (default: C:\openshorts_benchmark\videos_h264)

.PARAMETER RunsRoot
Output root for this baseline run (default: C:\openshorts_benchmark\runs\baseline_v1)

.PARAMETER ContainerName
Docker container name (default: openshorts-backend)

.EXAMPLE
.\run_one.ps1 -VideoId 01

.EXAMPLE
.\run_one.ps1 -VideoId 03 -ContainerName my-backend
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$VideoId,

    [string]$BaselineEnv = "C:\Users\shimp\OneDrive\Desktop\openshorts\evaluation\baseline.env",
    [string]$GemEnv = "C:\openshorts_benchmark\gemini.env",
    [string]$RepoRoot = "C:\Users\shimp\OneDrive\Desktop\openshorts",
    [string]$VideosRoot = "C:\openshorts_benchmark\videos_h264",
    [string]$RunsRoot = "C:\openshorts_benchmark\runs\baseline_v1",
    [string]$ContainerName = "openshorts-backend"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss.fff"
    Write-Host "[$timestamp] $Message"
}

function Get-ManifestEntry {
    param([string]$Id)
    $manifest = "C:\Users\shimp\OneDrive\Desktop\openshorts\evaluation\benchmark\manifest.csv"
    if (-not (Test-Path $manifest)) {
        throw "Manifest not found: $manifest"
    }
    $lines = Get-Content $manifest
    $header = $lines[0].Split(',')
    foreach ($line in $lines[1..($lines.Count-1)]) {
        $fields = $line.Split(',')
        if ($fields[0] -eq $Id) {
            $result = @{}
            for ($i=0; $i -lt $header.Count; $i++) {
                $result[$header[$i]] = $fields[$i]
            }
            return $result
        }
    }
    throw "Video ID '$Id' not found in manifest"
}

# --- Validate inputs ---
Write-Log "=== Baseline Run: Video $VideoId ==="
Write-Log "Repo: $RepoRoot"
Write-Log "Videos: $VideosRoot"
Write-Log "Runs: $RunsRoot"
Write-Log "Container: $ContainerName"

if (-not (Test-Path $RepoRoot)) { throw "Repo root not found: $RepoRoot" }
if (-not (Test-Path $VideosRoot)) { throw "Videos root not found: $VideosRoot" }
if (-not (Test-Path $BaselineEnv)) { throw "Baseline env not found: $BaselineEnv" }
if (-not (Test-Path $GemEnv)) { throw "Gemini env not found: $GemEnv" }

$manifestEntry = Get-ManifestEntry $VideoId
$origFilename = $manifestEntry.filename
$h264Filename = "$VideoId.mp4"
$videoPath = Join-Path $VideosRoot $h264Filename
if (-not (Test-Path $videoPath)) { throw "H.264 video file not found: $videoPath" }

Write-Log "Original: $origFilename"
Write-Log "H.264: $h264Filename"
Write-Log "Duration: $($manifestEntry.duration_s)s"
Write-Log "Resolution: $($manifestEntry.resolution)"

# --- Check container is running ---
$containerStatus = docker inspect $ContainerName --format '{{.State.Status}}' 2>$null
if (-not $containerStatus -or $containerStatus -ne 'running') {
    throw "Container '$ContainerName' is not running (status: $containerStatus)"
}
Write-Log "Container status: $containerStatus"

# --- Prepare output directory ---
$runDir = Join-Path $RunsRoot $VideoId
if (-not (Test-Path $runDir)) {
    New-Item -ItemType Directory -Path $runDir | Out-Null
}
Write-Log "Output dir: $runDir"

# --- Get git commit and docker image info ---
$gitCommit = & git -C $RepoRoot rev-parse HEAD
$gitShort = $gitCommit.Substring(0, 8)
Write-Log "Git commit: $gitShort"

$imageId = docker inspect $ContainerName --format '{{.Image}}'
Write-Log "Docker image: $imageId"

# --- Prepare combined env file for container ---
$containerEnvFile = Join-Path $runDir "container.env"
$baselineContent = Get-Content $BaselineEnv -Raw
$geminiContent = Get-Content $GemEnv -Raw
$containerEnvContent = $baselineContent + "`n" + $geminiContent
Set-Content -Path $containerEnvFile -Value $containerEnvContent -Encoding UTF8

# Save sanitized copy (no secrets) for the run record
$sanitizedEnv = $baselineContent + "`nGEMINI_API_KEY=<redacted>"
Set-Content -Path (Join-Path $runDir "env_used.txt") -Value $sanitizedEnv -Encoding UTF8

# --- Copy video into container ---
$containerVideoPath = "/tmp/$h264Filename"
$containerOutputDir = "/tmp/out$VideoId"

Write-Log "Copying video to container..."
docker cp $videoPath "${ContainerName}:${containerVideoPath}"
if ($LASTEXITCODE -ne 0) { throw "docker cp failed" }

Write-Log "Creating output directory in container..."
docker exec $ContainerName mkdir -p $containerOutputDir
if ($LASTEXITCODE -ne 0) { throw "docker exec mkdir failed" }

# --- Run the pipeline ---
$logFile = Join-Path $runDir "run.log"
Write-Log "Starting pipeline..."
Write-Log "Log file: $logFile"

$startTime = [DateTime]::UtcNow

# Build the command
$cmd = "python main.py -i $containerVideoPath -o $containerOutputDir"

# Run with env file and capture output (combine stderr into stdout via bash)
$dockerArgs = @(
    "exec",
    "--env-file", $containerEnvFile,
    $ContainerName,
    "bash", "-c", "$cmd 2>&1"
)

Write-Log "Command: docker $($dockerArgs -join ' ')"

# Run and redirect to log file
$proc = Start-Process docker -ArgumentList $dockerArgs -NoNewWindow -Wait -PassThru `
    -RedirectStandardOutput $logFile
$exitCode = $proc.ExitCode

$endTime = [DateTime]::UtcNow
$wallClockSec = ($endTime - $startTime).TotalSeconds

# --- Post-run: collect artifacts ---
Write-Log "Pipeline exit code: $exitCode"
Write-Log "Wall-clock time: $([math]::Round($wallClockSec, 1))s"

# Copy outputs from container
Write-Log "Copying outputs from container..."
docker cp "${ContainerName}:${containerOutputDir}/." $runDir
if ($LASTEXITCODE -ne 0) {
    Write-Log "Warning: docker cp output failed (may be no outputs)"
}

# Also copy any render_decisions files that might be in /tmp
$rdFiles = docker exec $ContainerName find /tmp -name "*_render_decisions.json" 2>$null
if ($rdFiles) {
    foreach ($rd in $rdFiles.Split("`n")) {
        $rd = $rd.Trim()
        if ($rd) {
            $destName = Split-Path $rd -Leaf
            docker cp "${ContainerName}:${rd}" (Join-Path $runDir $destName)
        }
    }
}

# Parse console.log for JOB_CPU
$logContent = Get-Content $logFile -Raw -ErrorAction SilentlyContinue
$jobCpuMatch = [regex]::Match($logContent, 'JOB_CPU (\{.+\})')
$jobCpuJson = if ($jobCpuMatch.Success) { $jobCpuMatch.Groups[1].Value } else { "null" }

# Find output clips
$clips = Get-ChildItem $runDir -Filter "*_clip_*.mp4" | Sort-Object Name
$metadataFiles = Get-ChildItem $runDir -Filter "*_metadata.json"
$renderDecisionFiles = Get-ChildItem $runDir -Filter "*_render_decisions.json"

# Build summary
$summary = @{
    video_id = $VideoId
    original_filename = $origFilename
    h264_filename = $h264Filename
    git_commit = $gitShort
    docker_image_id = $imageId
    started_utc = $startTime.ToString("o")
    ended_utc = $endTime.ToString("o")
    wall_clock_seconds = [math]::Round($wallClockSec, 1)
    exit_code = $exitCode
    job_cpu = $jobCpuJson
    clips = @()
    metadata_files = $metadataFiles.Name
    render_decision_files = $renderDecisionFiles.Name
}

foreach ($clip in $clips) {
    $clipName = $clip.Name
    $clipPath = $clip.FullName
    $clipSize = $clip.Length
    $summary.clips += @{
        filename = $clipName
        path = $clipPath
        size_bytes = $clipSize
    }
}

# If metadata exists, parse clip info
if ($metadataFiles.Count -gt 0) {
    $meta = Get-Content $metadataFiles[0].FullName -Raw | ConvertFrom-Json
    if ($meta.shorts) {
        $summary.clip_details = $meta.shorts | ForEach-Object {
            @{
                start = $_.start
                end = $_.end
                duration = [math]::Round($_.end - $_.start, 3)
                title = $_.video_title_for_youtube_short
            }
        }
    }
    $summary.transcript_segments = ($meta.transcript.segments | Measure-Object).Count
    $summary.transcript_words = ($meta.transcript.segments | ForEach-Object { ($_.text -split '\s+').Count } | Measure-Object -Sum).Sum
}

# If render decisions exist, parse layout per scene
if ($renderDecisionFiles.Count -gt 0) {
    $rd = Get-Content $renderDecisionFiles[0].FullName -Raw | ConvertFrom-Json
    $summary.scene_layouts = $rd.scenes | ForEach-Object {
        @{
            scene_index = $_.scene_index
            layout = $_.layout
            start_time = $_.start_time
            end_time = $_.end_time
            duration = $_.duration
        }
    }
}

# Save summary
$summaryJson = $summary | ConvertTo-Json -Depth 10
Set-Content -Path (Join-Path $runDir "summary.json") -Value $summaryJson -Encoding UTF8

Write-Log "=== Summary ==="
Write-Log "Exit code: $exitCode"
Write-Log "Clips produced: $($summary.clips.Count)"
if ($summary.clip_details) {
    foreach ($c in $summary.clip_details) {
        Write-Log "  Clip: $($c.start)s - $($c.end)s ($($c.duration)s) - $($c.title)"
    }
}
if ($summary.scene_layouts) {
    Write-Log "Scene layouts:"
    foreach ($s in $summary.scene_layouts) {
        Write-Log "  Scene $($s.scene_index): $($s.layout) ($($s.start_time)s - $($s.end_time)s)"
    }
}
Write-Log "Transcript segments: $($summary.transcript_segments)"
Write-Log "Transcript words: $($summary.transcript_words)"
Write-Log "Summary saved to: $(Join-Path $runDir 'summary.json')"

# Return exit code
exit $exitCode