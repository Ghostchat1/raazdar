#!/usr/bin/env bash
# Connects Razorpay so buyers get their Raazdar code automatically after paying.
# Run on the server:  bash /root/ghostchat/deploy/setup-payments.sh
set -e
echo "Razorpay → Account & Settings → API Keys → Generate Key (use LIVE keys when you're ready to sell)."
read -rp "Key ID (starts with rzp_): " KID
read -rsp "Key Secret (hidden): " KSEC; echo
[[ "$KID" == rzp_* && ${#KSEC} -ge 10 ]] || { echo "❌ That doesn't look right. Nothing changed."; exit 1; }
read -rp "Prices in ₹ — Plus 1 month [79]: " P1; read -rp "Plus 1 year [699]: " P12; read -rp "Work per colleague, 1 month [249]: " W1; read -rp "Work per colleague, 1 year [2399]: " W12
mkdir -p /etc/systemd/system/ghostchat.service.d
umask 077
cat > /etc/systemd/system/ghostchat.service.d/payments.conf <<UNIT
[Service]
Environment=RAZORPAY_KEY_ID=$KID
Environment=RAZORPAY_KEY_SECRET=$KSEC
Environment=PRICE_PLUS_1=${P1:-79} PRICE_PLUS_12=${P12:-699} PRICE_WORK_1=${W1:-249} PRICE_WORK_12=${W12:-2399}
UNIT
chmod 600 /etc/systemd/system/ghostchat.service.d/payments.conf
systemctl daemon-reload && systemctl restart ghostchat && sleep 2
systemctl is-active --quiet ghostchat && echo "✅ Payments connected. Try it: https://raazdar.app/plus → Buy" || echo "❌ Raazdar didn't restart; send a screenshot of: journalctl -u ghostchat -n 20"
echo "To switch off: rm /etc/systemd/system/ghostchat.service.d/payments.conf && systemctl daemon-reload && systemctl restart ghostchat"
