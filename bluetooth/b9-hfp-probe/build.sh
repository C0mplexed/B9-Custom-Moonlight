#!/bin/sh
set -eu
cd "$(dirname "$0")"
# No modern GLIBC symbol version dependencies; resolve imports in existing service.
if command -v arm-linux-gnueabi-gcc >/dev/null 2>&1; then
 arm-linux-gnueabi-gcc -march=armv7-a -marm -mfloat-abi=soft -std=c11 -O2 -Wall -Wextra -Werror -fPIC -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -nostdlib -shared -Wl,--hash-style=both -o libb9hfp.so probe.c
else
 clang --target=armv7a-linux-gnueabi -marm -mfloat-abi=soft -std=c11 -O2 -Wall -Wextra -Werror -fPIC -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -nostdlib -shared -fuse-ld=lld -Wl,--hash-style=both -o libb9hfp.so probe.c
fi
file libb9hfp.so
readelf -Ws libb9hfp.so | grep UND
