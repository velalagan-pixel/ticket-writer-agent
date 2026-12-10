# Runs the ticket writer once with Future AGI tracing on (dev site).
# Tickets go to the agent's own local tracker file, not to any real tracker.
# Asks for the keys (hidden as you paste) and keeps them only for this run.
Set-Location $PSScriptRoot

function Read-Secret($label) {
    $s = Read-Host -AsSecureString $label
    [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
}

$env:ANTHROPIC_API_KEY = Read-Secret "Paste your Claude key (sk-ant-...)"
$env:FI_API_KEY = Read-Secret "Paste your Future AGI API key"
$env:FI_SECRET_KEY = Read-Secret "Paste your Future AGI secret key"
$env:FI_PROJECT_NAME = "ticket-writer-agent"
$env:FI_BASE_URL = "https://dev.api.futureagi.com"   # dev site; without this, traces go to the live site
$env:PYTHONIOENCODING = "utf-8"

$thread = "Jaya: runs that time out show as Failed in the run list. Users can't tell a platform timeout from a real agent failure. Seen on run 4812 yesterday. Can Tanmay pick this up?"
Write-Host "`nRunning the ticket writer once (takes about a minute)...`n"
& .\.venv\Scripts\fi-instrument.exe .\.venv\Scripts\python.exe graph.py $thread
Write-Host "`nDone. Open Future AGI > Tracing > ticket-writer-agent to see the trace."
