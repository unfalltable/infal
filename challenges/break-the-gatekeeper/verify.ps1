<#
.SYNOPSIS
  1-command Windows PowerShell runner for the "Break the 943-LOC MIT Gatekeeper" challenge.
.EXAMPLE
  .\verify.ps1
  .\verify.ps1 .\my_attack.ibc.json
#>
param(
  [string]$Candidate = "",
  [string]$Policy = "",
  [string]$Pubkey = ""
)

$ErrorActionPreference = "Stop"
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VerifierDir = Resolve-Path (Join-Path $Dir "..\..\verifier")

if ([string]::IsNullOrWhiteSpace($Candidate)) {
  Write-Host "=== [1/2] Running MIT 943-LOC Verifier unit tests, 15 red-team attacks & 10,000-iter fuzzer ==="
  Push-Location $VerifierDir
  try {
    cargo test --locked --release -- --nocapture
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host ""
    Write-Host "=== [2/2] Auditing official Ed25519-signed target_refund.ibc.json ==="
    cargo run --locked --release --quiet --bin infal-verify -- `
      (Join-Path $Dir "target_refund.ibc.json") `
      --policy (Join-Path $Dir "target_policy.json") `
      --pubkey (Join-Path $Dir "publisher.pub")
    exit $LASTEXITCODE
  } finally {
    Pop-Location
  }
} else {
  $CandPath = (Resolve-Path $Candidate).Path
  $PolPath = if ($Policy) { (Resolve-Path $Policy).Path } else { Join-Path $Dir "target_policy.json" }
  $PubPath = if ($Pubkey) { (Resolve-Path $Pubkey).Path } else { Join-Path $Dir "publisher.pub" }
  Write-Host "=== Testing candidate artifact: $CandPath ==="
  Push-Location $VerifierDir
  try {
    cargo run --locked --release --quiet --bin infal-verify -- $CandPath --policy $PolPath --pubkey $PubPath
    if ($LASTEXITCODE -eq 0) {
      Write-Host "`n>>> CANDIDATE PASSED TCB VERIFICATION (if this bypassed an invariant, open a TCB Challenge Issue!)"
    } else {
      Write-Host "`n>>> CANDIDATE REJECTED BY 943-LOC MIT TCB VERIFIER (defense held)."
    }
  } finally {
    Pop-Location
  }
}
