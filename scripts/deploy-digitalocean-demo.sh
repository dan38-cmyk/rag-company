#!/usr/bin/env bash
# Install a separate, fictional-data demo alongside the existing portfolio.
# Usage: sudo bash deploy-digitalocean-demo.sh FULL_GIT_COMMIT
set -Eeuo pipefail
commit=${1:-}
[[ $commit =~ ^[0-9a-f]{40}$ ]] || { echo 'Supply a full 40-character commit.' >&2; exit 2; }
[[ $(id -u) == 0 ]] || { echo 'Run as root.' >&2; exit 2; }
app=/opt/northline-demo
runtime=/var/lib/northline-demo
conf=/etc/nginx/sites-enabled/is373-portfolio
limit_conf=/etc/nginx/conf.d/northline-demo-rate.conf
unit=/etc/systemd/system/northline-demo.service
[[ ! -e $app && ! -e $unit && ! -e $limit_conf ]] || { echo 'A Northline installation already exists; refusing to overwrite it.' >&2; exit 2; }
[[ -f /etc/is373-portfolio.env && -f $conf ]] || { echo 'Expected portfolio configuration is missing.' >&2; exit 2; }
grep -q '^GROQ_API_KEY=' /etc/is373-portfolio.env || { echo 'No Groq key found in the existing portfolio environment.' >&2; exit 2; }
! grep -q 'location /northline/' "$conf" || { echo 'Northline route already exists.' >&2; exit 2; }
work=$(mktemp -d /tmp/northline-install.XXXXXXXX)
backup=$(mktemp /etc/nginx/is373-portfolio.before-northline.XXXXXXXX)
cp -a "$conf" "$backup"
route_applied=0
rollback() {
  echo 'Installation failed; restoring the previous portfolio routing.' >&2
  if [[ $route_applied == 1 ]]; then cp -a "$backup" "$conf"; fi
  if [[ -f $limit_conf ]]; then mv "$limit_conf" "$work/northline-rate.disabled"; fi
  nginx -t && systemctl reload nginx || true
  systemctl disable --now northline-demo 2>/dev/null || true
}
trap rollback ERR
curl --fail --location --silent --show-error "https://github.com/dan38-cmyk/rag-company/archive/$commit.tar.gz" -o "$work/source.tar.gz"
tar -xzf "$work/source.tar.gz" -C "$work"
source_dir=$(find "$work" -maxdepth 1 -type d -name 'rag-company-*' -print -quit)
test -f "$source_dir/rag_app/run.py"
mkdir -p "$app" "$runtime"
cp -a "$source_dir/." "$app/"
python3 -m venv "$app/.venv"
"$app/.venv/bin/python" -m pip install -r "$app/requirements.txt"
chown -R www-data:www-data "$runtime"
cd "$app"
sudo -u www-data env RAG_RUNTIME="$runtime" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 "$app/.venv/bin/python" -m rag_app.setup_model
sudo -u www-data env RAG_RUNTIME="$runtime" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 "$app/.venv/bin/python" -m rag_app.run import
cat > "$unit" <<'EOF'
[Unit]
Description=Northline fictional classroom demo
After=network-online.target

[Service]
User=www-data
WorkingDirectory=/opt/northline-demo
EnvironmentFile=/etc/is373-portfolio.env
Environment=RAG_RUNTIME=/var/lib/northline-demo
Environment=NORTHLINE_BASE_PATH=/northline
Environment=OPENBLAS_NUM_THREADS=1
Environment=OMP_NUM_THREADS=1
ExecStart=/opt/northline-demo/.venv/bin/python -m rag_app.run serve --port 8023
Restart=on-failure
MemoryMax=300M
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now northline-demo
curl --fail --silent --show-error --retry 10 --retry-delay 1 --retry-connrefused http://127.0.0.1:8023/health -o "$work/health.json"
python3 - "$conf" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
marker = '    server_name dan38.duckdns.org;'
if marker not in text or 'location /northline/' in text:
    raise SystemExit('Unexpected nginx configuration; route not changed.')
addition = '''
    location = /northline { return 301 /northline/; }
    location /northline/ {
        limit_req zone=northline_demo burst=15 nodelay;
        proxy_pass http://127.0.0.1:8023/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
'''
path.write_text(text.replace(marker, marker + '\n' + addition, 1))
PY
route_applied=1
printf '%s\n' 'limit_req_zone $binary_remote_addr zone=northline_demo:1m rate=30r/m;' > "$limit_conf"
nginx -t
systemctl reload nginx
curl --fail --silent --show-error --retry 8 --retry-delay 1 https://dan38.duckdns.org/northline/ -o "$work/public.html"
grep -qi 'northline' "$work/public.html"
curl --fail --silent --show-error https://dan38.duckdns.org/northline/health -o "$work/public-health.json"
python3 - "$work/public-health.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
if data.get('status') != 'ok' or not data.get('stored_chunks') or not data.get('model_configured'):
    raise SystemExit('Northline health check did not pass.')
PY
trap - ERR
echo "Northline demo deployed at https://dan38.duckdns.org/northline/; nginx backup: $backup"
