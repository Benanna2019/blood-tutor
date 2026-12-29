#!/bin/sh
# blood-tutor installer (macOS arm64, also works on Linux x86_64/arm64).
# Safe to re-run: installs Blood 0.0.19 only if missing, rebuilds, reinstalls the binary.
#
#   ./install.sh
#
# Environment overrides:
#   BLOOD_TUTOR_PREFIX   install dir for blood-tutor (default: $HOME/.local/bin)
#   BLOOD_VERSION_PIN    Blood version to use (default: 0.0.19)
set -eu

BLOOD_PIN="${BLOOD_VERSION_PIN:-0.0.19}"
PREFIX="${BLOOD_TUTOR_PREFIX:-$HOME/.local/bin}"
REPO_DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
BLOOD_ROOT="$HOME/.blood"
PINNED_BLOOD="$BLOOD_ROOT/toolchains/v$BLOOD_PIN/blood"

say() { printf '%s\n' "$*"; }
fail() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }

# 1. Platform and toolchain checks.
os=$(uname -s)
arch=$(uname -m)
case "$os $arch" in
  "Darwin arm64")
    major=$(sw_vers -productVersion | cut -d. -f1)
    if [ "$major" -lt 15 ] 2>/dev/null; then
      fail "Blood $BLOOD_PIN needs macOS 15 or newer (found $(sw_vers -productVersion))."
    fi
    if ! xcode-select -p >/dev/null 2>&1; then
      say "Xcode Command Line Tools are missing. A macOS dialog may open now."
      xcode-select --install >/dev/null 2>&1 || true
      fail "Finish installing the Xcode Command Line Tools (or run: xcode-select --install), then re-run ./install.sh."
    fi
    ;;
  "Linux x86_64"|"Linux aarch64"|"Linux arm64")
    if ! command -v clang >/dev/null 2>&1 && ! command -v cc >/dev/null 2>&1; then
      fail "Blood needs Clang 16+ to link programs. Install clang (for example: sudo apt-get install clang lld), then re-run."
    fi
    ;;
  *)
    fail "unsupported platform: $os $arch (supported: macOS arm64, Linux x86_64, Linux arm64)"
    ;;
esac

command -v curl >/dev/null 2>&1 || fail "curl is required"
command -v tar >/dev/null 2>&1 || fail "tar is required"

# 2. Blood, pinned to $BLOOD_PIN. Never changes an existing default toolchain.
if [ -x "$PINNED_BLOOD" ]; then
  say "Blood $BLOOD_PIN already installed at $PINNED_BLOOD"
else
  say "Installing Blood $BLOOD_PIN from the official installer..."
  tmp=$(mktemp -d)
  curl -fsSL "https://github.com/anomalyco/blood/raw/v$BLOOD_PIN/tools/install/install.sh" -o "$tmp/blood-install.sh" \
    || fail "could not download the Blood installer (check your network)"
  if [ -e "$BLOOD_ROOT/default" ] || [ -L "$BLOOD_ROOT/default" ]; then
    # Keep whatever default Blood the machine already uses.
    sh "$tmp/blood-install.sh" --version "$BLOOD_PIN" --no-default
  else
    sh "$tmp/blood-install.sh" --version "$BLOOD_PIN"
  fi
  rm -rf "$tmp"
  [ -x "$PINNED_BLOOD" ] || fail "Blood $BLOOD_PIN was not installed at $PINNED_BLOOD"
fi
BLOOD="$PINNED_BLOOD"
say "Using $("$BLOOD" --version)"

# 3. Build blood-tutor with the pinned compiler.
say "Building blood-tutor..."
cd "$REPO_DIR"
# Fetch the locked dependencies (pkg/tui, pkg/terminal, ...) on a fresh clone.
"$BLOOD" pkg fetch
"$BLOOD" build blood_tutor.main -o "$REPO_DIR/blood_tutor"

# 4. Install to the prefix.
mkdir -p "$PREFIX"
cp "$REPO_DIR/blood_tutor" "$PREFIX/blood-tutor.new"
chmod 755 "$PREFIX/blood-tutor.new"
mv -f "$PREFIX/blood-tutor.new" "$PREFIX/blood-tutor"
say "Installed $PREFIX/blood-tutor"

# 5. PATH hints (printed only, never edits your shell config).
case ":$PATH:" in
  *":$PREFIX:"*) ;;
  *)
    say ""
    say "$PREFIX is not on your PATH. Add it by running:"
    say "  echo 'export PATH=\"$PREFIX:\$PATH\"' >> ~/.zshrc && source ~/.zshrc"
    ;;
esac
case ":$PATH:" in
  *":$BLOOD_ROOT/bin:"*) ;;
  *)
    say "Optional: put Blood on your PATH too:"
    say "  echo 'export PATH=\"$BLOOD_ROOT/bin:\$PATH\"' >> ~/.zshrc && source ~/.zshrc"
    ;;
esac

# 6. Optional Trinkey LED bridge.
if command -v python3 >/dev/null 2>&1; then
  say "python3 found: optional Trinkey LED feedback is available."
else
  say "python3 not found: blood-tutor still works; only the optional Trinkey LED feedback needs python3."
fi
if ! command -v claude >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/claude" ]; then
  say "Note: the 'claude' CLI was not found. The in-app Ask ('a') and Hint ('h') keys need Claude Code installed and logged in."
fi

# 7. Verify.
say ""
"$PREFIX/blood-tutor" --version
say "Convex track:  blood-tutor --topic convex"
say "Blood cards:   blood-tutor"
