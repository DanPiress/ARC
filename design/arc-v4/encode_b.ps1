# Encode the concept B masters into review sets under design/concepts/frames-b (public/ is not touched).
#   spin/<finish>    1200x900 WEBP 85, as shipped      spin-s/<finish>  960x720
#   journey/desktop  1920x1200 WEBP 88                 journey/phone    828x1794
# Run any time; it encodes whatever frames exist so far.
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$dst = Join-Path $root 'design\concepts\frames-b'
foreach ($fin in 'graphite', 'silver', 'ember') {
    $src = Join-Path $root "work\spin-b\$fin"
    if (-not (Test-Path $src)) { continue }
    & $blender --background --factory-startup --python design/arc-v4/reencode.py -- $src "$dst\spin\$fin" 85 '*.webp' 1200 2>&1 | Select-String 're-encoded'
    & $blender --background --factory-startup --python design/arc-v4/reencode.py -- $src "$dst\spin-s\$fin" 85 '*.webp' 960 2>&1 | Select-String 're-encoded'
}
if (Test-Path (Join-Path $root 'work\journey-b')) {
    & $blender --background --factory-startup --python design/arc-v4/encode_journey.py -- "$dst\journey" 88 'desktop,phone' (Join-Path $root 'work\journey-b') 2>&1 | Select-String 'ENCODED'
}
