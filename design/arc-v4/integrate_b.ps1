# Encode the finished concept B masters into the site's own image sets, beside the originals (nothing in
# public/spin, public/spin-s or public/journey is touched):
#   public/renders-b/spin/<finish>       1200x900 WEBP 85     public/renders-b/spin-s/<finish>   960x720
#   public/renders-b/journey/desktop     1920x1200 WEBP 88    public/renders-b/journey/desktop-s  1440x900
#   public/renders-b/journey/phone       828x1794 WEBP 88
# Refuses to run while any set is incomplete (96 frames per finish, 193 per journey device).
# The site switches to these with RENDER_ROOT in src/media.ts.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$dst = Join-Path $root 'public\renders-b'

$missing = @()
foreach ($fin in 'graphite', 'silver', 'ember') {
    $n = @(Get-ChildItem "work\spin-b\$fin\*.webp" -ErrorAction SilentlyContinue).Count
    if ($n -ne 96) { $missing += "spin $fin $n/96" }
}
foreach ($dev in 'desktop', 'phone') {
    $n = @(Get-ChildItem "work\journey-b\$dev\*.png" -ErrorAction SilentlyContinue).Count
    if ($n -ne 193) { $missing += "journey $dev $n/193" }
}
if ($missing.Count) { throw "Masters incomplete: $($missing -join ', ')" }

foreach ($fin in 'graphite', 'silver', 'ember') {
    & $blender --background --factory-startup --python design/arc-v4/reencode.py -- "work\spin-b\$fin" "$dst\spin\$fin" 85 '*.webp' 1200 2>&1 | Select-String 're-encoded'
    & $blender --background --factory-startup --python design/arc-v4/reencode.py -- "work\spin-b\$fin" "$dst\spin-s\$fin" 85 '*.webp' 960 2>&1 | Select-String 're-encoded'
}
& $blender --background --factory-startup --python design/arc-v4/encode_journey.py -- "$dst\journey" 88 'desktop,desktop-s,phone' (Join-Path $root 'work\journey-b') 2>&1 | Select-String 'ENCODED'
