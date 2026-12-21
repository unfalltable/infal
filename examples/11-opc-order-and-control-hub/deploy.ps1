param(
  [string]$InfalBin = "infal",
  [int]$Port = 4320,
  [string]$BindHost = "127.0.0.1"
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$vaultDir = Join-Path $here ".infal-vault"
$keyPrefix = Join-Path $here "publisher"
$dataDir = Join-Path $here "data"
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null

Write-Host "[1/4] Checking & running built-in full-sentence specs..."
& $InfalBin check (Join-Path $here "main.infal") --no-ai --json | Out-Null
& $InfalBin test (Join-Path $here "main.infal") --no-ai

if (-not (Test-Path "$keyPrefix.key")) {
  Write-Host "[2/4] Generating Ed25519 publisher signing keypair..."
  & $InfalBin keygen -o $keyPrefix
}

Write-Host "[3/4] Initializing & promoting Ed25519-signed Production Vault..."
& $InfalBin vault init (Join-Path $here "main.infal") --vault $vaultDir --key "$keyPrefix.key" --force

Write-Host "[4/4] Starting Infal Production Vault Server on http://${BindHost}:${Port} (Ctrl+C for graceful drain)..."
& $InfalBin serve --vault $vaultDir `
  --pubkey "$keyPrefix.pub" `
  --host $BindHost `
  --port $Port `
  --workers 4 `
  --sandbox $dataDir `
  --web (Join-Path $here "web") `
  --drain-timeout 15 `
  --rollback-on-errors 3 `
  --access-log `
  --record-traffic (Join-Path $dataDir "recorded_traffic.jsonl")
