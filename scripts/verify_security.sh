#!/bin/sh
# Phase 2 checks that were actually run. The live sandbox create is not in
# this script: the gateway refused it with "docker sandboxes require
# launch-scoped gateway authentication".
set -eu
cd "$(dirname "$0")/.."
export PATH="${HOME}/.local/bin:${PATH}"

openshell-prover check policies/clawvault-policy.yaml --boundary policies/clawvault-boundary.yaml
echo "good_rc=$?"

set +e
openshell-prover check policies/clawvault-rogue-candidate.yaml --boundary policies/clawvault-boundary.yaml
rogue_rc=$?
set -e
echo "rogue_rc=${rogue_rc}"
test "${rogue_rc}" -eq 1

echo "prover checks passed"
