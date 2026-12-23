# Derive the optional local viewer from the isolated Wine lab. No game inputs.
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS compiler
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    g++ libx11-dev libxext-dev libxtst-dev libjpeg62-turbo-dev
COPY bridge.cpp /src/bridge.cpp
RUN g++ -O2 -Wall -Wextra -Werror -std=c++17 -o /flight-view /src/bridge.cpp -lX11 -lXext -lXtst -ljpeg

FROM tachyon-lab:wine32
USER root
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    pulseaudio pulseaudio-utils libjpeg62-turbo libxtst6 libxext6 \
    && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY --from=compiler /flight-view /usr/local/bin/flight-view
USER pilot
ENV XDG_RUNTIME_DIR=/tmp/flight-pulse
