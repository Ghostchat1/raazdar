#!/usr/bin/env bash
# Minimal security logs for CERT-In's 2022 directions: kept 180 days, about the SERVER, never about users.
#   - server (SSH) logins and failed login attempts
#   - connections the firewall BLOCKED (attack attempts; normal Raazdar traffic is allowed, so never logged)
#   - owner-panel activity (written by Raazdar itself)
# The web server, call relay and Raazdar keep NO logs of users, their IP addresses or messages.
# Download all of it from the owner panel (Security logs) and keep a monthly copy in India.
# Safe to run more than once. Run automatically by update.sh.
set -uo pipefail
[ "$(id -u)" = 0 ] || exit 0
STATE=$(ls -d /var/lib/private/raazdar /var/lib/raazdar 2>/dev/null | head -1); [ -n "$STATE" ] || exit 0
mkdir -p "$STATE/security"
command -v ufw >/dev/null && ufw logging low >/dev/null 2>&1
cat > /etc/cron.daily/raazdar-seclogs <<'CRON'
#!/usr/bin/env bash
STATE=$(ls -d /var/lib/private/raazdar /var/lib/raazdar 2>/dev/null | head -1); [ -n "$STATE" ] || exit 0
D="$STATE/security"; mkdir -p "$D"; DAY=$(date -d yesterday +%F); OUT="$D/system-$DAY.log"
{
  journalctl --since "$DAY 00:00:00" --until "$DAY 23:59:59" -u ssh -u sshd --no-pager -o short-iso 2>/dev/null | grep -E "Accepted|Failed|Invalid user|session opened for user root" || true
  for f in /var/log/auth.log /var/log/auth.log.1; do [ -f "$f" ] && grep -hE "sshd.*(Accepted|Failed|Invalid user)" "$f" | grep "$(date -d yesterday '+%b %e')\|$DAY" ; done 2>/dev/null || true
  for f in /var/log/ufw.log /var/log/ufw.log.1; do [ -f "$f" ] && grep -h "UFW BLOCK" "$f" | grep "$(date -d yesterday '+%b %e')\|$DAY" ; done 2>/dev/null | sed -E 's/ (MAC|LEN|TOS|PREC|TTL|ID|WINDOW|RES|URGP)=[^ ]*//g' | head -20000 || true
} | sort -u > "$OUT"
[ -s "$OUT" ] || echo "$DAY: no server logins or blocked connections recorded" > "$OUT"
chown --reference="$D" "$OUT" 2>/dev/null; chmod 600 "$OUT"
find "$D" -name 'system-*.log' -mtime +180 -delete
CRON
chmod 755 /etc/cron.daily/raazdar-seclogs
chown --reference="$STATE" "$STATE/security" 2>/dev/null; chmod 700 "$STATE/security"
echo "✅ Security logs on (server logins, blocked attacks, owner-panel activity; 180 days; nothing about users)"
