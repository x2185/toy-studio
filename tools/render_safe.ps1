[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$KeyShotExe,
    [Parameter(Mandatory)][string]$Scene,
    [Parameter(Mandatory)][string]$Job,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [ValidateRange(30,3600)][int]$TimeoutSeconds = 600,
    [string]$ResumeFrom
)
$ErrorActionPreference = 'Stop'
$runner = Join-Path $HOME '.codex/skills/keyshot10-product-variants/scripts/Run-KeyShotVariants.ps1'
$command = Get-Command -Name $runner
$options = @{
    KeyShotExe = (Get-Item -LiteralPath $KeyShotExe).FullName
    Scene = (Get-Item -LiteralPath $Scene).FullName
    Job = (Get-Item -LiteralPath $Job).FullName
    OutputDirectory = $OutputDirectory
    TimeoutSeconds = $TimeoutSeconds
    RetryOnRenderInterruption = $true
    InitializeBeforeRender = $true
}
if ($ResumeFrom) { $options.ResumeFrom = (Get-Item -LiteralPath $ResumeFrom).FullName }
foreach ($key in $options.Keys) {
    if (-not $command.Parameters.ContainsKey($key)) { throw "Missing runner option $key" }
}
if (Test-Path -LiteralPath $OutputDirectory) { throw 'Choose a new output directory.' }
if ($PSCmdlet.ShouldProcess($Scene, 'Run KeyShot variants with recovery')) {
    try {
        & $runner @options
    } catch {
        if ($_.Exception.Message -match 'Could not create camera (KSReview_[a-z0-9-]+)') {
            Write-Warning "Check for an existing $($Matches[1]) camera. Use a new view slug or select the saved camera explicitly."
        }
        throw
    }
}
