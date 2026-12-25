# Create a fresh local envelope study. Preserve existing maps.
param([string]$Editor = "$env:USERPROFILE/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot/../..").Path
$Folder = "$Root/pipeline/urban/whiterun-terrain/WhiterunTerraces"
$Project = "$Folder/WhiterunTerraces.uproject"
if (Test-Path -LiteralPath "$Folder/Content/City/WhiterunLots.umap") {
    throw "The review map already exists. Preserve the review folder elsewhere before rebuilding."
}
if (-not (Test-Path -LiteralPath $Editor)) { throw "Supply the installed UnrealEditor-Cmd path with -Editor" }
New-Item -ItemType Directory -Force "$Folder/Content","$Folder/Config" | Out-Null
if (-not (Test-Path -LiteralPath $Project)) {
    '{"FileVersion":3,"EngineAssociation":"5.9","Category":"Film","Plugins":[{"Name":"PythonScriptPlugin","Enabled":true},{"Name":"EditorScriptingUtilities","Enabled":true}]}' | Set-Content -LiteralPath $Project -Encoding ascii
}
$Config = "$Folder/Config/DefaultEngine.ini"
if (-not (Test-Path -LiteralPath $Config)) {
    @("[/Script/AndroidFileServerEditor.AndroidFileServerRuntimeSettings]","bEnablePlugin=False","bAllowNetworkConnection=False") | Set-Content -LiteralPath $Config -Encoding ascii
}
& $Editor $Project -run=pythonscript "-script=$PSScriptRoot/unreal_check.py" -unattended -nullrhi -nosound -nop4 -nosplash -NoShaderCompile
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath "$Folder/../ue_check.json")) { throw "See commandlet result" }
if (-not (Select-String -LiteralPath $Config -Pattern 'EditorStartupMap')) {
    @("","[/Script/EngineSettings.GameMapsSettings]","EditorStartupMap=/Game/City/WhiterunLots.WhiterunLots") | Add-Content -LiteralPath $Config -Encoding ascii
}

