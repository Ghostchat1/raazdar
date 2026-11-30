#!/bin/bash
# Tells Bing (which powers ChatGPT search and Copilot), Yandex, Seznam and Naver that the
# Raazdar pages changed, so they re-read them within hours instead of weeks (IndexNow protocol).
# Run automatically by update.sh. Sends only public page addresses; nothing about users.
APP=${APP:-/opt/ghostchat}
KEYFILE=$(ls "$APP"/public/*.txt 2>/dev/null | grep -E '/[0-9a-f]{32}\.txt$' | head -1)
[ -z "$KEYFILE" ] && exit 0
KEY=$(basename "$KEYFILE" .txt)
URLS=$(grep -oE '<loc>[^<]+' "$APP/public/sitemap.xml" | sed 's/<loc>//' | python3 -c 'import sys,json;print(json.dumps([l.strip() for l in sys.stdin if l.strip()]))')
[ -z "$URLS" ] && exit 0
code=$(curl -s -o /dev/null -w '%{http_code}' -m 20 -X POST https://api.indexnow.org/indexnow \
  -H 'Content-Type: application/json; charset=utf-8' \
  -d "{\"host\":\"raazdar.app\",\"key\":\"$KEY\",\"keyLocation\":\"https://raazdar.app/$KEY.txt\",\"urlList\":$URLS}")
case "$code" in 200|202) echo "✅ Search engines told about the updated pages (IndexNow)";; *) echo "ℹ️  IndexNow ping skipped ($code)";; esac
exit 0
