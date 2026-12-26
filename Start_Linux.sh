#!/usr/bin/env bash
cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || exit 1
if [[ -x .venv/bin/python ]]; then
    runner=.venv/bin/python
else
    runner=python3
fi
"$runner" card_games.py
result=$?
if [[ $result -ne 0 ]]; then
    printf '\nThe game could not start. See README.md for Python/Pygame setup.\n'
    read -r -p 'Press Enter to close...' answer
fi
exit "$result"
