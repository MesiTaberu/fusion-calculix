$ErrorActionPreference="Stop"
$root=Split-Path $PSScriptRoot
$dir=Join-Path $env:APPDATA "Autodesk\Autodesk Fusion 360\API\AddIns\StandFEM"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
Copy-Item "$root\fusion_addin\StandFEM.*" -Destination $dir
Copy-Item "$root\fusion_addin\ci_io.py" -Destination $dir
Set-Content (Join-Path $dir root.txt) -Value $root -Encoding UTF8
Write-Output $dir

