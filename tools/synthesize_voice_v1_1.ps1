$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskScenes = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'video_script_v1_1.json') -Raw -Encoding utf8 | ConvertFrom-Json
$taskVoicePath = Join-Path $taskRoot '.build\voice-v1.1'
New-Item -ItemType Directory -Force -Path $taskVoicePath | Out-Null
$taskSpeaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$taskSpeaker.SelectVoice('Microsoft Huihui Desktop')
$taskSpeaker.Rate = 3
$taskSpeaker.Volume = 100
for ($taskIndex=0; $taskIndex -lt $taskScenes.Count; $taskIndex++) {
    $taskWav = Join-Path $taskVoicePath ('scene-{0:D2}.wav' -f ($taskIndex+1))
    $taskSpeaker.SetOutputToWaveFile($taskWav)
    $taskSpeaker.Speak($taskScenes[$taskIndex].voice)
    $taskSpeaker.SetOutputToNull()
}
$taskSpeaker.Dispose()
Write-Output 'Generated Chinese narration'
