FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    DISPLAY=:99 \
    PULSE_SERVER=unix:/tmp/pulse/native

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      obs-studio \
      pulseaudio \
      xvfb \
      x11vnc \
      fluxbox \
      novnc \
      websockify \
      ca-certificates \
      curl \
    && rm -rf /var/lib/apt/lists/*

COPY obs/start-obs.sh /usr/local/bin/start-obs.sh
RUN chmod +x /usr/local/bin/start-obs.sh

EXPOSE 4455 5900 6080

CMD ["/usr/local/bin/start-obs.sh"]
