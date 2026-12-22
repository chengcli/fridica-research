#!/usr/bin/env bash
# One bounded wake. Scheduling, credentials and policy stay outside the shell.
set -euo pipefail
umask 077
if [[ $# != 2 || $1 != /* || $2 != /* ]]; then
    echo 'usage: wake.sh /absolute/path/to/fridica-research /absolute/path/to/project.toml' >&2
    exit 64
fi
# Preserve a virtual environment shared by the supervisor and the daemon CLI.
export PATH="${1%/*}:${PATH:-/usr/local/bin:/usr/bin:/bin}"
exec "$1" sprint -p "$2" wake --dispatch
