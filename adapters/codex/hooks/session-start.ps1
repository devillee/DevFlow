$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$configDir = $env:CODEX_HOME
if (-not $configDir) {
    $configDir = Join-Path $HOME '.codex'
}
$setting = Join-Path $configDir 'devflow-mode'
if ((Test-Path -LiteralPath $setting -PathType Leaf) -and
    ((Get-Content -LiteralPath $setting -Raw) -cmatch '\Aoff[\r\n]*\z')) {
    exit 0
}

$pluginDir = Split-Path -Parent $PSScriptRoot
Get-Content -LiteralPath (Join-Path $PSScriptRoot 'mode-routing.md')
'To enter mode, read `{0}` and follow it from the installed skill directory.' -f (Join-Path $pluginDir 'skills/mode/SKILL.md')
