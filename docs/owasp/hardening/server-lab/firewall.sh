#!/bin/bash
set -euo pipefail

echo "=== BRASALAND FIREWALL POLICY ==="

echo "Default inbound policy: DENY"
ufw --dry-run default deny incoming

echo "Default outbound policy: ALLOW"
ufw --dry-run default allow outgoing

echo "HTTPS access"
ufw --dry-run allow 443/tcp

echo "SSH restricted to example administration network"
ufw --dry-run allow from 192.0.2.0/24 to any port 22 proto tcp

echo "PASS: Firewall policy dry-run completed"
