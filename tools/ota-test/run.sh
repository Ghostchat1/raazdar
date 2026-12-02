#!/bin/sh
# Tests Android's Ota.kt on a plain JVM (17 checks): signatures, file fingerprints, no downgrades,
# tampering on the phone, and the "didn't start twice, go back" safety net. Uses a throwaway key.
# Needs kotlinc and openssl. Run from the repo root:  sh tools/ota-test/run.sh
set -e
T=$(mktemp -d)
openssl ecparam -name prime256v1 -genkey -noout -out "$T/k.pem" 2>/dev/null
PUB=$(openssl pkey -in "$T/k.pem" -pubout -outform DER | base64 -w0)
python3 tools/ota-sign.py "$T/k.pem" >/dev/null
sed "s|const val PUB_KEY = \"[^\"]*\"|const val PUB_KEY = \"$PUB\"|" android/app/src/main/java/net/ghostchat/app/Ota.kt > "$T/Ota.kt"
kotlinc tools/ota-test/stubs.kt tools/ota-test/stubs2.kt tools/ota-test/json.kt "$T/Ota.kt" tools/ota-test/test.kt -include-runtime -d "$T/t.jar" 2>/dev/null
java -jar "$T/t.jar"
git checkout -q -- public/ota 2>/dev/null || rm -rf public/ota
rm -rf "$T"
