# Build this image using only tools/lab as the context. No retail files belong in a layer.
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
RUN dpkg --add-architecture i386 \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        wine wine32:i386 wine64 libgl1-mesa-dri:i386 libgl1:i386 \
        libasound2-plugins:i386 libxrandr2:i386 libxinerama1:i386 libxcursor1:i386 \
        libxi6:i386 libxxf86vm1:i386 xfonts-base fonts-liberation \
        xvfb xdotool x11-utils scrot mesa-utils \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --uid 10001 --create-home pilot
USER pilot
WORKDIR /home/pilot
ENV DISPLAY=:81 WINEARCH=win32 WINEPREFIX=/home/pilot/wine LANG=C.UTF-8 \
    LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=4
