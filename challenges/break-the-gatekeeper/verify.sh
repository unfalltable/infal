#!/usr/bin/env bash
# 1-command local runner for the "Break the 943-LOC MIT Gatekeeper" challenge.
# Usage:
#   ./verify.sh                            # Run baseline 10,000-iter fuzzer + verify official target_refund.ibc.json
#   ./verify.sh my_attack.ibc.json         # Test your crafted attack artifact against target_policy.json + publisher.pub
#   ./verify.sh my_attack.ibc.json my_pol.json [my_pub.pub]
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
VERIFIER_DIR="$(cd "$DIR/../../verifier" && pwd)"

if [ "$#" -eq 0 ]; then
  echo "=== [1/2] Running MIT 943-LOC Verifier unit tests, 15 red-team attacks & 10,000-iter fuzzer ==="
  (cd "$VERIFIER_DIR" && cargo test --locked --release -- --nocapture)
  echo ""
  echo "=== [2/2] Auditing official Ed25519-signed target_refund.ibc.json ==="
  (cd "$VERIFIER_DIR" && cargo run --locked --release --quiet --bin infal-verify -- \
    "$DIR/target_refund.ibc.json" \
    --policy "$DIR/target_policy.json" \
    --pubkey "$DIR/publisher.pub")
else
  CAND="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
  POL="${2:-$DIR/target_policy.json}"
  PUB="${3:-$DIR/publisher.pub}"
  echo "=== Testing candidate artifact: $CAND ==="
  if (cd "$VERIFIER_DIR" && cargo run --locked --release --quiet --bin infal-verify -- \
    "$CAND" --policy "$POL" --pubkey "$PUB"); then
    echo ""
    echo ">>> CANDIDATE PASSED TCB VERIFICATION (if this bypassed an invariant, open a TCB Challenge Issue!)"
  else
    echo ""
    echo ">>> CANDIDATE REJECTED BY 943-LOC MIT TCB VERIFIER (defense held)."
  fi
fi
