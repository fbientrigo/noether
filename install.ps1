param(
    [switch]$Uninstall,
    [string[]]$Target = @()
)
$ErrorActionPreference = 'Stop'
$argsList = @()
if ($Uninstall) { $argsList += '--uninstall' }
foreach ($t in $Target) {
    $argsList += '--target'
    $argsList += $t
}
& python (Join-Path $PSScriptRoot 'install.py') @argsList
if ($LASTEXITCODE -ne 0) { throw 'Noether installation failed.' }
