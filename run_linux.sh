#!/usr/bin/env bash
# ShockwaveTR launcher for Linux, macOS and Termux.
# Creates .venv, installs what is missing and starts the tool.
#
# Colour follows NO_COLOR (off) and FORCE_COLOR (on); otherwise it is used only on a terminal.

set -e

banner() {
    local reset="" bold="" muted="" accent="" c1="" c2="" c3="" c4="" colors line index=0

    if { [ -t 1 ] || [ -n "${FORCE_COLOR:-}" ]; } && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-dumb}" != "dumb" ]; then
        reset=$'\033[0m'
        bold=$'\033[1;97m'

        case "${COLORTERM:-}" in
            truecolor|24bit)
                c1=$'\033[38;2;247;37;133m'
                c2=$'\033[38;2;217;70;239m'
                c3=$'\033[38;2;168;85;247m'
                c4=$'\033[38;2;124;58;237m'
                muted=$'\033[38;2;139;139;156m'
                accent=$'\033[38;2;199;125;255m'
                ;;
            *)
                colors=$(tput colors 2>/dev/null || echo 8)

                case "$colors" in
                    ''|*[!0-9]*) colors=8 ;;
                esac

                if [ "$colors" -ge 256 ]; then
                    c1=$'\033[38;5;198m'
                    c2=$'\033[38;5;171m'
                    c3=$'\033[38;5;135m'
                    c4=$'\033[38;5;99m'
                    muted=$'\033[38;5;245m'
                    accent=$'\033[38;5;141m'
                else
                    c1=$'\033[95m'
                    c2=$c1
                    c3=$c1
                    c4=$c1
                    muted=$'\033[90m'
                    accent=$'\033[95m'
                fi
                ;;
        esac
    fi

    colors=("$c1" "$c2" "$c3" "$c4")

    echo

    # The art sits in a quoted heredoc, so |, <, \ and friends are printed literally.
    while IFS= read -r line; do
        printf '%s    %s%s\n' "${colors[$index]}" "$line" "$reset"
        index=$((index + 1))
    done <<'ART'
   ______ ______  _______ ___      _____ _   ______   _________
  / __/ // / __ \/ ___/ //_/ | /| / / _ | | / / __/__/_  __/ _ \
 _\ \/ _  / /_/ / /__/ ,<  | |/ |/ / __ | |/ / _//___// / / , _/
/___/_//_/\____/\___/_/|_| |__/|__/_/ |_|___/___/    /_/ /_/|_|
ART

    echo
    printf '%s%s%s\n' "$muted" "            PUBLIC INFORMATION     NETWORK ANALYSIS     OSINT" "$reset"
    echo
    printf '%s%s%s\n' "$accent" "                           @CODE BY PATPURALU" "$reset"
    echo
    printf '%s%s%s\n' "$bold" "                             LINUX LAUNCHER" "$reset"
    echo
}

main() {
    cd "$(dirname "$0")"

    banner

    if ! command -v python3 >/dev/null 2>&1; then
        echo "[ERROR] Python 3 was not found."
        exit 1
    fi

    if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
        echo "[ERROR] Python 3.9 or newer is required."
        exit 1
    fi

    if ! python3 -m venv --help >/dev/null 2>&1; then
        echo "[ERROR] Python venv support is missing."
        echo "Install it using your system package manager."
        exit 1
    fi

    if [ ! -f ".venv/bin/python" ]; then
        echo "[1/3] Creating virtual environment..."
        python3 -m venv .venv
    else
        echo "[1/3] Virtual environment already exists."
    fi

    local stamp=".venv/.requirements.stamp"

    if [ ! -f "$stamp" ] || ! cmp -s requirements.txt "$stamp"; then
        echo "[2/3] Installing requirements..."
        .venv/bin/python -m pip install --quiet -r requirements.txt
        cp requirements.txt "$stamp"
    else
        echo "[2/3] Requirements are up to date."
    fi

    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            echo "      Created a local .env file (optional settings)."
        else
            echo "[INFO] .env.example not found; using built-in defaults."
        fi
    fi

    echo "[3/3] Starting ShockwaveTR..."
    echo

    exec .venv/bin/python -m shockwavetr "$@"
}

# Run only when executed, so the functions can be loaded (and tested) with `source`.
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
    main "$@"
fi
