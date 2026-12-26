# Free stand-in narration from Windows' own voice, only for timing. The real voice comes later.
Add-Type -AssemblyName System.Speech
$out = Join-Path $PSScriptRoot "..\..\pipeline\slaughterfish\standin"
New-Item -ItemType Directory -Force $out | Out-Null
$lines = @(
  "Whiterun's waters are full of life.",
  "Slaughterfish eat all of it. Even their own.",
  "True to its name, it has one thing on its mind. Unyielding. Unrelenting.",
  "Slaughter.",
  "It can strike in one tenth of the blink of an eye.",
  "Now it turns the smaller one head first.",
  "It can swim three times as fast as a bear.",
  "So can they.",
  "Folk say it's teeming with slaughterfish.")
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Male)
$s.Rate = 0
for ($i = 0; $i -lt $lines.Count; $i++) { $s.SetOutputToWaveFile((Join-Path $out "$($i + 1).wav")); $s.Speak($lines[$i]) }
$s.Dispose()
