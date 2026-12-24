#!/bin/sh
# Checks for one exact Blood version, and installs it with --install. Changes no shell profile.
#   toolchain.sh [VERSION]             says what is here; exit 3 when that version is missing
#   toolchain.sh [VERSION] --install   gets the version's own source tag and runs its installer (it checks SHA-256)
# Blood releases often (0.0.19 to 0.0.22 took 33 hours) and promises no compatibility before 1.0, so the version is a pin.
set -eu
ver=0.0.22 install=
for a in "$@"; do case "$a" in --install) install=1 ;; *) ver=${a#v} ;; esac; done
root=${BLOOD_HOME:-$HOME/.blood}; bin=$root/toolchains/v$ver
case "$(uname -sm)" in
  "Darwin arm64"|"Linux x86_64"|"Linux aarch64") ;;
  *) echo "no prebuilt Blood for $(uname -sm)" >&2; exit 1 ;;
esac
command -v clang >/dev/null || { echo "Blood needs Clang 16+ (macOS: xcode-select --install)" >&2; exit 1; }
if [ ! -x "$bin/blood" ]; then
  [ -n "$install" ] || { echo "Blood $ver is not installed. Run: $0 $ver --install" >&2; exit 3; }
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  git clone -q --depth 1 -b "v$ver" https://github.com/anomalyco/blood "$tmp/blood"
  # Another version may be the default for other work: leave it, and use this one by its path.
  if [ -e "$root/default" ]; then sh "$tmp/blood/tools/install/install.sh" --version "$ver" --no-default
  else sh "$tmp/blood/tools/install/install.sh" --version "$ver"; fi
fi
"$bin/blood" --version
clang --version | head -1
command -v wasm-ld >/dev/null || echo "wasm-ld: missing (needed only for WebAssembly: brew install lld)"
echo "export PATH=$bin:\$PATH"
