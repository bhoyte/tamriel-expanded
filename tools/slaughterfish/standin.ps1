# Free stand-in narration from Windows' own voice, only for timing. The real voice comes later.
Add-Type -AssemblyName System.Speech
$out = Join-Path $PSScriptRoot "..\..\pipeline\slaughterfish\standin"
New-Item -ItemType Directory -Force $out | Out-Null
$lines = @(
  "That was a miss. Folk say this lake's teeming with slaughterfish.",
  "With jaws like a gar's, it edges alongside. Watch where the tips line up.",
  "One fin twitches.",
  "Two rivals? Watch the jaws. It's trying to swallow the smaller one head first.",
  "The jaws open to shift their grip.",
  "And it's gone.",
  "It's clear. But folk say this lake is teeming.")
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Male)
$s.Rate = 0
for ($i = 0; $i -lt $lines.Count; $i++) { $s.SetOutputToWaveFile((Join-Path $out "$($i + 1).wav")); $s.Speak($lines[$i]) }
$s.Dispose()
