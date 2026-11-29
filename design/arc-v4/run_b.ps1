# Concept B full sequences on the CPU: three night turntables, then the journey (desktop, then phone).
# Resumable: frames already written are skipped, so re-running this after a stop continues where it left off.
# Log: work/render-b.log. Stop: close the Blender process (Stop-Process -Name blender).
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$log = Join-Path $root 'work\render-b.log'
"=== start $(Get-Date -Format s)" | Out-File $log -Append -Encoding utf8
foreach ($job in @(@('turntable', 'all'), @('journey', 'desktop'), @('journey', 'phone'))) {
    "=== $($job -join ' ') $(Get-Date -Format s)" | Out-File $log -Append -Encoding utf8
    & $blender --background --factory-startup --python design/arc-v4/render_b.py -- @job 2>&1 |
        Where-Object { $_ -match 'FRAME|Error|Traceback' } |
        ForEach-Object { "$(Get-Date -Format HH:mm:ss) $_" | Out-File $log -Append -Encoding utf8 }
}
"=== done $(Get-Date -Format s)" | Out-File $log -Append -Encoding utf8
