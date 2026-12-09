# Local-only assignment demo. Secrets stay in the process, not the project files.
Set-Location -LiteralPath $PSScriptRoot
$previousPythonPath = $env:PYTHONPATH
if (Test-Path (Join-Path $PSScriptRoot 'runtime\deps')) {
    $env:PYTHONPATH = "$(Join-Path $PSScriptRoot 'runtime\deps');$previousPythonPath"
}
function Read-PrivateText($prompt) {
    $secure = Read-Host $prompt -AsSecureString
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
}
$env:GROQ_API_KEY = Read-PrivateText 'Paste your Groq API key (input hidden)'
if (-not $env:GROQ_API_KEY) { Write-Host 'No key entered.'; exit 1 }
try { python -m rag_app.run import; if ($LASTEXITCODE -eq 0) { python -m rag_app.run serve --port 8023 } }
finally {
    Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
    $env:PYTHONPATH = $previousPythonPath
}
