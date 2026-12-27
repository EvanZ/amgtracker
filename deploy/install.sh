#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mode="${1:-site}"
case "$mode" in site|orchestration) ;; *) echo 'Usage: install.sh [site|orchestration]' >&2; exit 2;; esac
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
if [[ "$mode" == orchestration ]]; then
  # Avoid interrupting existing workers when updating their own code.
  if sudo systemctl is-active --quiet amgtracker-dagster; then
    /opt/amgtracker/venv/bin/python - <<'CHECK'
import requests
q='{ runsOrError(filter:{statuses:[STARTING,STARTED,CANCELING]},limit:1) { __typename ... on Runs { results { runId } } } }'
r=requests.post('http://127.0.0.1:3016/graphql',json={'query':q},timeout=10)
r.raise_for_status()
result=r.json()['data']['runsOrError']
if result.get('__typename') != 'Runs' or result['results']:
    raise SystemExit('Wait for active jobs to finish before deploying orchestration.')
CHECK
  fi
  sudo install -o amgtracker -g amgtracker -m 700 -d /var/lib/amgtracker-dagster
  sudo ln -sfn "$target" /opt/amgtracker/.next-orchestration
  sudo mv -Tf /opt/amgtracker/.next-orchestration /opt/amgtracker/orchestration
  sudo install -m 644 deploy/amgtracker-dagster.service deploy/amgtracker-dagster-web.service /etc/systemd/system/
  sudo install -o amgtracker -g amgtracker -m 600 deploy/dagster.yaml /var/lib/amgtracker-dagster/dagster.yaml
  sudo systemctl daemon-reload
  sudo systemctl enable amgtracker-dagster amgtracker-dagster-web
  sudo systemctl restart amgtracker-dagster amgtracker-dagster-web
  exit 0
fi
previous="$(readlink /opt/amgtracker/current || true)"
sudo ln -sfn "$target" /opt/amgtracker/.next
sudo mv -Tf /opt/amgtracker/.next /opt/amgtracker/current
sudo install -m 644 deploy/amgtracker.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable amgtracker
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
sudo install -m 644 deploy/amgtracker-limits.conf /etc/nginx/conf.d/amgtracker-limits.conf
if ! sudo test -e /etc/nginx/sites-available/amgtracker; then
  sudo install -m 644 deploy/amgtracker.nginx.conf /etc/nginx/sites-available/amgtracker
  sudo ln -s /etc/nginx/sites-available/amgtracker /etc/nginx/sites-enabled/amgtracker
fi
sudo nginx -t
sudo systemctl reload nginx
