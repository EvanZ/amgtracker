#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
release="$(git rev-parse --short=12 HEAD)"
if [[ -n "$(git status --porcelain)" ]]; then
  echo 'Commit the tested release before deploying.' >&2
  exit 1
fi
target="/opt/amgtracker/releases/$release"
sudo install -d -m 755 /opt/amgtracker/releases
if ! sudo test -d "$target"; then
  sudo install -d -m 755 "$target"
  git archive HEAD | sudo tar -x -C "$target"
  sudo cp -a frontend/dist "$target/frontend/dist"
  sudo cp -a /home/ubuntu/.duckdb/extensions "$target/extensions"
  sudo chown -R root:root "$target"
  sudo chmod -R a+rX "$target"
fi
# The runtime is locked separately in requirements.lock. Initial provisioning
# creates /opt/amgtracker/venv; upgrade it only with a new reviewed lock file.
previous="$(readlink /opt/amgtracker/current || true)"
sudo ln -sfn "$target" /opt/amgtracker/.next
sudo mv -Tf /opt/amgtracker/.next /opt/amgtracker/current
sudo install -m 644 deploy/amgtracker*.service /etc/systemd/system/
sudo install -o amgtracker -g amgtracker -m 600 deploy/dagster.yaml /var/lib/amgtracker-dagster/dagster.yaml
sudo systemctl daemon-reload
sudo systemctl enable amgtracker amgtracker-dagster amgtracker-dagster-web
sudo systemctl restart amgtracker
healthy=false
for attempt in {1..20}; do
  if curl -fsS --max-time 5 http://127.0.0.1:8016/health >/dev/null; then healthy=true; break; fi
  sleep 1
done
if ! "$healthy"; then
  if [[ -n "$previous" ]]; then
    sudo ln -sfn "$previous" /opt/amgtracker/.next
    sudo mv -Tf /opt/amgtracker/.next /opt/amgtracker/current
    sudo systemctl restart amgtracker
  fi
  exit 1
fi
sudo systemctl restart amgtracker-dagster amgtracker-dagster-web
sudo install -m 644 deploy/amgtracker-limits.conf /etc/nginx/conf.d/amgtracker-limits.conf
if ! sudo test -e /etc/nginx/sites-available/amgtracker; then
  sudo install -m 644 deploy/amgtracker.nginx.conf /etc/nginx/sites-available/amgtracker
  sudo ln -s /etc/nginx/sites-available/amgtracker /etc/nginx/sites-enabled/amgtracker
fi
sudo nginx -t
sudo systemctl reload nginx
