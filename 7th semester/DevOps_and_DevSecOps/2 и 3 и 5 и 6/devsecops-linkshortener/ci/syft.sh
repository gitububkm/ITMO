#!/bin/sh
set -eu

version=1.42.4
case "$(uname -s)/$(uname -m)" in
    Linux/x86_64) platform=linux_amd64; checksum=590650c2743b83f327d1bf9bec64f6f83b7fec504187bb84f500c862bf8f2a0f ;;
    Linux/aarch64|Linux/arm64) platform=linux_arm64; checksum=5029bad1ed372649527b1e443cbceef7f5d6ae1cfe52c16e721559f94267128b ;;
    Darwin/arm64) platform=darwin_arm64; checksum=0797b64cf8841c904682e6007a695f9cd3e72103f064dd286723c0a56a2273e2 ;;
    *) echo "Unsupported Syft platform" >&2; exit 1 ;;
esac

tool_dir=$(mktemp -d "${TMPDIR:-/tmp}/linkshortener-syft.XXXXXXXX")
archive="$tool_dir/syft.tar.gz"
curl --fail --silent --show-error --location --retry 2 --max-time 120 \
    "https://github.com/anchore/syft/releases/download/v${version}/syft_${version}_${platform}.tar.gz" \
    -o "$archive"
if command -v sha256sum >/dev/null 2>&1; then
    printf '%s  %s\n' "$checksum" "$archive" | sha256sum -c -
else
    printf '%s  %s\n' "$checksum" "$archive" | shasum -a 256 -c -
fi
tar -xzf "$archive" -C "$tool_dir" syft
SYFT_CHECK_FOR_APP_UPDATE=false "$tool_dir/syft" "$@"
