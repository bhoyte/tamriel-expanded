param([switch]$Check)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../pipeline/unreal/Whiterun/Whiterun.uproject')).Path
$binary = 'Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe'
$editor = @($env:WHITERUN_EDITOR, (Join-Path $env:USERPROFILE $binary), (Join-Path $env:ProgramFiles $binary)) |
    Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } | Select-Object -First 1
if (-not $editor) {throw 'Set WHITERUN_EDITOR to the installed UnrealEditor.exe path.'}
$running = Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue
if ($Check) { Write-Output $project, $editor
    return
}
if ($running | Where-Object { $_.MainWindowTitle -like 'Whiterun*' }) {
    Write-Output 'Whiterun is already open. Switch to the Whiterun editor window.'
    return
}
if ($running) {
    Write-Warning 'An Unreal instance is already running. Check the project attached to MCP before making changes.'
}
Start-Process -FilePath $editor -ArgumentList ('"' + $project + '"'), '-ModelContextProtocolStartServer','-NoP4'
