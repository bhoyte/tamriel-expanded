# Free stand-in narration from Windows' own voice, only for timing. The real voice comes later.
Add-Type -AssemblyName System.Speech
$out = Join-Path $PSScriptRoot "..\..\pipeline\skeever\standin"
$lines = @(
  "They say skeevers can't stand the cold. Look behind the barrels.",
  "Eyes still shut, they fight the cold together. Each one burrows in, and they keep trading places.",
  "One slips clear of the warmth. Out here, heat drains fast.",
  "To us, silence. Above our hearing, a cold pup is calling.",
  "She lifts its nape. It tucks for the ride.",
  "Skyrim calls them pests. In the cold, all they have is each other.")
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Male)
$s.Rate = 0
for ($i = 0; $i -lt $lines.Count; $i++) { $s.SetOutputToWaveFile((Join-Path $out "$($i + 1).wav")); $s.Speak($lines[$i]) }
$s.Dispose()
