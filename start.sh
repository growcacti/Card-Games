#!/usr/bin/env bash
# Lowercase alias. Bash reads the main script even if extraction removed its executable bit.
exec bash "$(dirname -- "${BASH_SOURCE[0]}")/Start_Linux.sh" "$@"
