$ErrorActionPreference = 'Stop'
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$src = Join-Path $PSScriptRoot 'product-design-review'
$dst = Join-Path $root 'skills/product-design-review'
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'files.json') -Raw | ConvertFrom-Json
$changes = @()
foreach ($item in $manifest) {
    if ($item.file -notmatch '^[a-zA-Z0-9_./-]+$' -or $item.file.Contains('..') -or $item.file.StartsWith('/')) { throw 'Invalid path' }
    $from = Join-Path $src $item.file
    $to = Join-Path $dst $item.file
    if ((Get-FileHash -LiteralPath $from).Hash -ne $item.hash) { throw "Invalid package: $from" }
    if (Test-Path -LiteralPath $to) {
        $hash = (Get-FileHash -LiteralPath $to).Hash
        if ($hash -eq $item.hash) { continue }
        if ($hash -notin $item.previous) { throw "Custom file preserved. Review manually: $to" }
    }
    $changes += $item
}
if (!$changes.Count) { Write-Output 'Already installed.'; return }
if (Test-Path -LiteralPath $dst) {
    $backup = Join-Path $root ('skill-backups/product-design-review-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path (Split-Path $backup) -Force | Out-Null
    Copy-Item -LiteralPath $dst -Destination $backup -Recurse
    Write-Output "Backup: $backup"
}
foreach ($item in ($changes | Sort-Object { $_.file -eq 'SKILL.md' })) {
    $to = Join-Path $dst $item.file
    New-Item -ItemType Directory -Path (Split-Path $to) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $src $item.file) -Destination $to -Force
    if ((Get-FileHash -LiteralPath $to).Hash -ne $item.hash) { throw "Verify failed: $to" }
}
Write-Output "Installed $($changes.Count) files: $dst"
