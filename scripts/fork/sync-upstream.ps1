param(
    [string]$Branch = "dev",
    [string]$UpstreamBranch = "dev",
    [switch]$Push,
    [switch]$AbortOnConflict
)

$ErrorActionPreference = "Stop"
$scriptPath = Join-Path $PSScriptRoot "sync_upstream.py"

$pyArgs = @("-B", $scriptPath, "--branch", $Branch, "--upstream-branch", $UpstreamBranch)
if ($Push) { $pyArgs += "--push" }
if ($AbortOnConflict) { $pyArgs += "--abort-on-conflict" }

python @pyArgs
exit $LASTEXITCODE
