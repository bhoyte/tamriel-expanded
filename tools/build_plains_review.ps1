# Build into a new local review package. Run with the Whiterun editor closed.
param(
    [string]$Revision = ("R" + (Get-Date -Format yyyyMMddHHmmss)),
    [string]$Editor = "$env:USERPROFILE/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe",
    [string]$Blender = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot/..").Path
$UE = "$Root/pipeline/unreal/Whiterun"
$Out = "$Root/pipeline/urban/ue5-plains-pla"
$Script = "$PSScriptRoot/ue5_spawn_plains_pla.py"
if ($Revision -notmatch '^[A-Za-z0-9]+$' -or (Test-Path -LiteralPath "$UE/Content/WR_Plains/$Revision")) {
    throw 'Use a new alphanumeric revision.'
}
if (Get-Process -Name UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue) {
    throw 'Close the editor before generating the new review.'
}
foreach ($File in @($Editor,$Blender,"$UE/Whiterun.uproject")) {
    if (-not (Test-Path -LiteralPath $File)) { throw "Missing $File" }
}
$oldMode = $env:WR_PLAINS_MODE
$oldRevision = $env:WR_PLAINS_REVISION
try {
    $env:WR_PLAINS_REVISION = $Revision
    python "$PSScriptRoot/plains_placements.py"
    if ($LASTEXITCODE) { throw 'Failed the register check' }
    & $Blender -b --factory-startup --python-exit-code 1 -P "$PSScriptRoot/build_plains_trims.py" -- --preview
    if ($LASTEXITCODE) { throw 'Check the Blender build' }
    python "$PSScriptRoot/plains_review.py"
    if ($LASTEXITCODE) { throw 'Check the studio review' }
    $Common = @('-unattended','-nosound','-nop4','-nosplash','-multiprocess','-ddc=WRLocal',
        '-ini:Engine:[DerivedDataCacheGraphs]:WRLocal=(Local)',"-LocalDataCachePath=$UE/Saved/WRLocalDDC",
        '-stdout','-FullStdOutLogOutput')
    foreach ($Mode in @('stage','pack','verify')) {
        $env:WR_PLAINS_MODE = $Mode
        $logfile = "$Out/$Revision-$Mode.log"
        Write-Host "Plains $Revision $Mode"
        if ($Mode -eq 'pack') {
            & $Editor "$UE/Whiterun.uproject" /Engine/Maps/Entry "-ExecutePythonScript=$Script" -RenderOffscreen -d3d11 -NoRestoreOpenAssetTabs @Common *> $logfile
        } else {
            & $Editor "$UE/Whiterun.uproject" -run=pythonscript "-script=$Script" -nullrhi -NoShaderCompile @Common *> $logfile
        }
        if ($LASTEXITCODE -ne 0) { throw "See $logfile" }
        $result = Get-Content -LiteralPath "$Out/$Revision.json" -Raw | ConvertFrom-Json
        $expected = @{stage='Staged';pack='Saved';verify='Verified'}
        if ($result.stage -ne $expected[$Mode]) { throw "Check $logfile" }
    }
    python "$PSScriptRoot/check_plains_review.py" $Revision
    if ($LASTEXITCODE) { throw 'Check the review package and its local links' }
    Write-Host "Verified $($result.instances) placements in $($result.level)"
} finally {
    $env:WR_PLAINS_MODE = $oldMode
    $env:WR_PLAINS_REVISION = $oldRevision
}
