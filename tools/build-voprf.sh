#!/usr/bin/env bash
# Rebuilds public/rzvoprf.js: the browser copy of lib/voprf-core.js plus the P-384 library it uses.
set -e; cd "$(dirname "$0")/.."
npx --yes esbuild@0.24.0 tools/rzvoprf-entry.js --bundle --minify --format=iife --platform=browser --target=es2020 \
  --outfile=public/rzvoprf.js --banner:js="/* Raazdar blind codes (VOPRF, P-384) + @noble/curves and @noble/hashes (MIT, Paul Miller). Source: lib/voprf-core.js; rebuild: tools/build-voprf.sh */"
