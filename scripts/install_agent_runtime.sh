#!/bin/sh
set -eu

script_dir=$(CDPATH= cd "$(dirname "$0")" && pwd)
cd "$script_dir/.."

if [ "$(id -u)" -ne 0 ]; then
    echo "install-agent-runtime must run as root" >&2
    exit 1
fi

: "${UV:=uv}"
: "${PYTHON:=python3}"
: "${BLENDER:=/opt/blender/blender}"
UV=$(command -v "$UV") || { echo "uv executable not found: $UV" >&2; exit 1; }
PYTHON=$(command -v "$PYTHON") || { echo "Python interpreter not found: $PYTHON" >&2; exit 1; }
: "${AGENT_ENV:=/opt/agent-env}"
: "${AGENT_SKILLS_DIR:=/tmp/agent-skills}"
: "${AGENT_UV_CACHE:=/var/cache/blender-universe/uv}"

case "$AGENT_ENV" in /opt/*) ;; *) echo "AGENT_ENV must be under /opt" >&2; exit 1 ;; esac
case "$AGENT_SKILLS_DIR" in
    /tmp/*) ;;
    *) echo "AGENT_SKILLS_DIR must be under /tmp" >&2; exit 1 ;;
esac
case "$AGENT_UV_CACHE" in
    /var/cache/*) ;;
    *) echo "AGENT_UV_CACHE must be under /var/cache" >&2; exit 1 ;;
esac
umask 022
install -d -m 0700 "$AGENT_UV_CACHE"
runtime_uid=$(stat -c %u .)
runtime_gid=$(stat -c %g .)
if [ "$runtime_uid" -eq 0 ]; then
    echo "the Pipeline checkout must be owned by the runtime user" >&2
    exit 1
fi

UV_CACHE_DIR="$AGENT_UV_CACHE" UV_PYTHON_DOWNLOADS=never \
UV_PROJECT_ENVIRONMENT="$AGENT_ENV" "$UV" sync --project . --only-group agent \
    --no-install-project --locked --link-mode copy --python "$PYTHON"
"$AGENT_ENV/bin/python" scripts/smoke_agent_env.py "$AGENT_ENV" "$PYTHON"
env -u PYTHONPATH -u VIRTUAL_ENV PYTHONNOUSERSITE=1 \
    "$BLENDER" --background --factory-startup --python-exit-code 1 \
    --python scripts/smoke_blender_python.py
"$PYTHON" scripts/install_agent_skills.py \
    src/blender_universe/skills "$AGENT_SKILLS_DIR"

chown -R root:root "$AGENT_ENV" "$AGENT_UV_CACHE"
chmod -R u=rwX,go=rX "$AGENT_ENV"
chmod -R u=rwX,go= "$AGENT_UV_CACHE"
chown -R "$runtime_uid:$runtime_gid" "$AGENT_SKILLS_DIR"
chmod -R u=rwX,go=rX "$AGENT_SKILLS_DIR"

echo "Agent runtime installed in $AGENT_ENV"
