#!/usr/bin/env bash
# Also works with: bash Start_Linux.sh (no executable permission required).
cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || exit 1
if [[ -x .venv/bin/python ]]; then
    runner=.venv/bin/python
else
    runner=python3
fi
"$runner" start_game.py "$@"
result=$?
if [[ $result -ne 0 ]]; then
    printf '\nThe game stopped with an error. Check the error window or last_error.txt.\n'
    printf 'See README.md for Python/Pygame setup.\n'
    if [[ -t 0 ]]; then read -r -p 'Press Enter to close...' answer; fi
fi
exit "$result"
