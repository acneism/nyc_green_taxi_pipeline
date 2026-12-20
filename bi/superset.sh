#!/usr/bin/env bash
# Run from the repository root in Linux or WSL2, as the current user.
set -euo pipefail
umask 077
export SUPERSET_HOME="$HOME/.local/share/nyc-green-taxi"
export SUPERSET_CONFIG_PATH="$PWD/bi/superset_config.py"
export FLASK_APP=superset
export PATH="$SUPERSET_HOME/venv/bin:$PATH"
unit=nyc-green-taxi-superset.service
mkdir -p "$SUPERSET_HOME"
chmod 700 "$SUPERSET_HOME"

case "${1:-}" in
  install)
    uv_bin=uv
    if [[ -x data/uv-linux/bin/uv ]]; then uv_bin=data/uv-linux/bin/uv; fi
    if [[ ! -x "$SUPERSET_HOME/venv/bin/python" ]]; then
      "$uv_bin" venv --no-project --python 3.12 "$SUPERSET_HOME/venv"
    fi
    "$uv_bin" pip sync --python "$SUPERSET_HOME/venv/bin/python" bi/requirements.txt
    ;;
  init)
    if [[ ! -e "$SUPERSET_HOME/secret_key" ]]; then
      python -c 'import secrets; print(secrets.token_urlsafe(64))' > "$SUPERSET_HOME/secret_key"
    fi
    superset db upgrade
    superset init
    ;;
  refresh)
    cp data/marts.duckdb "$SUPERSET_HOME/marts.next"
    python -c 'import duckdb,os; c=duckdb.connect(os.environ["SUPERSET_HOME"]+"/marts.next",read_only=True); print(c.sql("select sum(trips), sum(revenue) from mart_kpi_daily").fetchone())'
    mv -f "$SUPERSET_HOME/marts.next" "$SUPERSET_HOME/marts.duckdb"
    python bi/bootstrap.py
    if systemctl --user is-active --quiet "$unit"; then
      systemctl --user restart "$unit"
    fi
    ;;
  start)
    if ! systemctl --user is-active --quiet "$unit"; then
      systemd-run --user --collect --unit="$unit" --working-directory="$SUPERSET_HOME" \
        --setenv=SUPERSET_HOME --setenv=SUPERSET_CONFIG_PATH \
        "$SUPERSET_HOME/venv/bin/gunicorn" --bind 127.0.0.1:8088 --workers 1 --threads 4 \
        --timeout 120 'superset.app:create_app()'
    fi
    curl -fsS --retry 30 --retry-delay 2 --retry-connrefused --max-time 10 http://127.0.0.1:8088/health
    echo ' http://127.0.0.1:8088/superset/dashboard/nyc-green-taxi/'
    ;;
  hold)
    # WSL ends the user manager after its last client exits. Keep exactly one
    # client connected until this service stops (including after a refresh).
    exec 9>"$SUPERSET_HOME/session.lock"
    flock -n 9 || exit 0
    while systemctl --user is-active --quiet "$unit"; do sleep 5; done
    ;;
  stop) systemctl --user stop "$unit" ;;
  *) echo 'Usage: bash bi/superset.sh install|init|refresh|start|stop' >&2; exit 2 ;;
esac
