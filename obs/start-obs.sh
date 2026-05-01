#!/usr/bin/env bash
set -euo pipefail

export DISPLAY="${DISPLAY:-:99}"

pulseaudio --start --exit-idle-time=-1 || true
mkdir -p /root/.config/obs-studio
mkdir -p /root/.config/obs-studio/basic/profiles/Untitled
cat >/root/.config/obs-studio/global.ini <<EOF
[General]
Pre19Defaults=false

[Basic]
Profile=Untitled
ProfileDir=Untitled
SceneCollection=Untitled
SceneCollectionFile=Untitled

[OBSWebSocket]
FirstLoad=false
ServerEnabled=true
ServerPort=4455
AlertsEnabled=false
AuthRequired=true
ServerPassword=${OBS_WEBSOCKET_PASSWORD:-ai-streamer}
EOF
cat >/root/.config/obs-studio/basic/profiles/Untitled/service.json <<EOF
{
  "settings": {
    "bwtest": false,
    "key": "${TWITCH_STREAM_KEY:-}",
    "protocol": "RTMP",
    "server": "auto",
    "service": "Twitch"
  },
  "type": "rtmp_common"
}
EOF

Xvfb "$DISPLAY" -screen 0 1920x1080x24 &
fluxbox >/tmp/fluxbox.log 2>&1 &
x11vnc -display "$DISPLAY" -forever -shared -rfbport 5900 >/tmp/x11vnc.log 2>&1 &
websockify --web=/usr/share/novnc/ 6080 localhost:5900 >/tmp/novnc.log 2>&1 &

obs \
  --startvirtualcam \
  --websocket_port 4455 \
  --websocket_password "${OBS_WEBSOCKET_PASSWORD:-ai-streamer}" \
  --disable-shutdown-check
