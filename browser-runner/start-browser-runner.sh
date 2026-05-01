#!/usr/bin/env bash
set -euo pipefail

export DISPLAY="${DISPLAY:-:99}"

Xvfb "$DISPLAY" -screen 0 1280x720x24 -ac >/tmp/browser-xvfb.log 2>&1 &
fluxbox >/tmp/browser-fluxbox.log 2>&1 &
x11vnc -display "$DISPLAY" -forever -shared -nopw -rfbport 5900 >/tmp/browser-x11vnc.log 2>&1 &
websockify --web=/usr/share/novnc/ 6081 localhost:5900 >/tmp/browser-novnc.log 2>&1 &

python runner.py
