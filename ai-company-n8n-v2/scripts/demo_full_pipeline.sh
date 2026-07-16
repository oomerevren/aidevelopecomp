#!/usr/bin/env bash
# Local olarak tum pipeline zincirini CLI uzerinden simule eder
# (LLM cagirmadan, sadece akis gosterimi)
set -e
cd "$(dirname "$0")/.."
node scripts/cli_demo.js "$@"
