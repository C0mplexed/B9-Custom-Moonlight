#!/usr/bin/env bash
# Build only FFmpeg's fixed-point AC3 encoder and utility library with the B9 SDK.
set -Eeuo pipefail
SDK="$1"
WORK="$2"
OUT="$3"
REV=f46e514491172d15bd74b4abb1814cd2f05a763e
SRC="$WORK/b9-ffmpeg-src"
BUILD="$WORK/b9-ffmpeg-build"
PREFIX="$WORK/b9-ffmpeg-install"
CROSS="$SDK/bin/arm-webos-linux-gnueabi-"
test -x "$SDK/bin/arm-webos-linux-gnueabi-gcc"
if [[ ! -d "$SRC/.git" ]]; then
    git init "$SRC"
    git -C "$SRC" remote add origin https://github.com/FFmpeg/FFmpeg.git
    git -C "$SRC" fetch --depth 1 origin "$REV"
    git -C "$SRC" checkout --detach FETCH_HEAD
fi
test "$(git -C "$SRC" rev-parse HEAD)" = "$REV"
test -z "$(git -C "$SRC" status --porcelain --untracked-files=no)"
mkdir -p "$BUILD" "$PREFIX" "$OUT"
cd "$BUILD"
"$SRC/configure" --prefix="$PREFIX" --enable-cross-compile --cross-prefix="$CROSS" \
    --arch=arm --target-os=linux --disable-autodetect --disable-everything \
    --enable-encoder=ac3_fixed --enable-avcodec --enable-avutil \
    --disable-programs --disable-doc --disable-network --disable-debug \
    --disable-avformat --disable-avdevice --disable-avfilter --disable-swscale \
    --disable-swresample --disable-postproc --disable-shared --enable-static \
    --enable-pic --enable-version3
make -j"$(nproc)"
make install
test -s "$PREFIX/lib/libavcodec.a"
test -s "$PREFIX/lib/libavutil.a"
printf '%s\n' "$REV" > "$OUT/ffmpeg-commit.txt"
git -C "$SRC" archive --format=tar.gz --prefix=ffmpeg-7.1.3/ HEAD > "$OUT/ffmpeg-corresponding-source.tar.gz"
cp "$SRC/COPYING.LGPLv3" "$OUT/FFmpeg-COPYING.LGPLv3"
