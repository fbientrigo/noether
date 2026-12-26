param([switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$argsList = @()
if ($Uninstall) { $argsList += '--uninstall' }
& python (Join-Path $PSScriptRoot 'install.py') @argsList
if ($LASTEXITCODE -ne 0) { throw 'Noether installation failed.' }
