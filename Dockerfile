FROM debian:trixie-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends gcc binutils nsis 7zip python3 python3-pip ca-certificates curl fonts-liberation hunspell-en-us python3-pyqt5 python3-pyqt5.qtsvg qt5-image-formats-plugins python3-pil libhunspell-1.7-0 poppler-utils pandoc antiword util-linux tesseract-ocr tesseract-ocr-eng fonts-noto-core && rm -rf /var/lib/apt/lists/*
WORKDIR /work
COPY windows/ /src/windows/
RUN bash /src/windows/get.sh && touch .downloaded
COPY editor/pkg/ /src/editor/pkg/
COPY linux/ /src/linux/
ARG CW_BUILD_LINUX=1
RUN if [ "$CW_BUILD_LINUX" = 1 ]; then apt-get update && apt-get install -y --no-install-recommends libc6-dev && rm -rf /var/lib/apt/lists/* && gcc -O2 -s /src/linux/launcher.c -o /tmp/check-launcher && rm /tmp/check-launcher; fi
RUN CW_BUILD_LINUX="$CW_BUILD_LINUX" bash /src/windows/all.sh
FROM scratch
COPY --from=build /work/output/ /
