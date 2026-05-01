FROM mcr.microsoft.com/playwright/python:v1.49.1-jammy

ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    TZ=Etc/UTC
WORKDIR /runner

RUN apt-get update \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone \
    && apt-get install -y --no-install-recommends \
      fluxbox \
      novnc \
      websockify \
      x11vnc \
    && rm -rf /var/lib/apt/lists/*

COPY browser-runner/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY browser-runner/runner.py /runner/runner.py
COPY browser-runner/start-browser-runner.sh /runner/start-browser-runner.sh
RUN chmod +x /runner/start-browser-runner.sh

CMD ["/runner/start-browser-runner.sh"]
