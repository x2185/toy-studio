param([string]$Router, [switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
function Get-RhinoEntry {
    $raw = & codex mcp list --json
    if ($LASTEXITCODE -ne 0 -or -not $raw) { throw 'Cannot read Codex MCP settings.' }
    $raw | ConvertFrom-Json | ForEach-Object { $_ } | Where-Object { $_.name -eq 'rhino' }
}
function Test-RhinoEntry($entry) {
    $a = @($entry.transport.args)
    $idx = [array]::IndexOf($a, '--default-version')
    $entry.enabled -and $entry.transport.command -and
        [IO.Path]::GetFileNameWithoutExtension($entry.transport.command) -eq 'rhino-mcp-router' -and
        $idx -ge 0 -and $a[$idx+1] -eq '9'
}
$entry = Get-RhinoEntry
if ($entry) {
    if (!(Test-RhinoEntry $entry)) { throw 'Existing rhino configuration differs. Kept unchanged. Check MCPConnect.' }
    Write-Output 'Rhino 9 registration found. Verify live document in Codex.'
    return
}
if ($CheckOnly) { Write-Output 'No rhino registration. No changes.'; return }
if (!$Router) {
    Add-Type -AssemblyName System.Windows.Forms
    $dialog = New-Object System.Windows.Forms.OpenFileDialog
    $dialog.Title = 'Select the Rhino 9 router shown by MCPConnect'
    $dialog.Filter = 'Rhino MCP router|rhino-mcp-router.exe'
    if ($dialog.ShowDialog() -ne 'OK') { return }
    $Router = $dialog.FileName
}
$app = Get-Item -LiteralPath $Router
if ($app.PSIsContainer -or $app.Name -ne 'rhino-mcp-router.exe') { throw 'Select rhino-mcp-router.exe from MCPConnect.' }
$sig = Get-AuthenticodeSignature -LiteralPath $app.FullName
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'McNeel') {
    throw 'Publisher not verified. No changes. Use the official MCPConnect instructions.'
}
& codex mcp add rhino -- $app.FullName --default-version 9
if ($LASTEXITCODE -ne 0) { throw 'Codex registration failed.' }
if (!(Test-RhinoEntry (Get-RhinoEntry))) { throw 'Registration could not be verified. Check Codex MCP settings.' }
Write-Output 'Registered. Restart Codex and verify the active document.'
