#!/usr/bin/env bash
# Download and configure Computer Modern fonts for asciidoctor-mathematical
# These fonts are required for rendering mathematical expressions
set -euo pipefail

FONT_DIR="${HOME}/.local/share/fonts/computer-modern"
FONTCONFIG_DIR="${HOME}/.config/fontconfig/conf.d"

# Create directories
mkdir -p "$FONT_DIR"
mkdir -p "$FONTCONFIG_DIR"

# Check if fonts already exist
if [ -f "$FONT_DIR/cmr10.ttf" ] && [ -f "$FONT_DIR/cmmi10.ttf" ] && \
   [ -f "$FONT_DIR/cmex10.ttf" ] && [ -f "$FONT_DIR/cmsy10.ttf" ]; then
  echo "Computer Modern fonts already installed in $FONT_DIR"
else
  echo "Downloading Computer Modern fonts from CTAN..."
  cd "$FONT_DIR"
  
  # Download BaKoMa TrueType fonts from CTAN
  # These are the fonts required by asciidoctor-mathematical
  CTAN_BASE="http://mirrors.ctan.org/fonts/cm/ps-type1/bakoma/ttf"
  
  for font in cmr10 cmmi10 cmex10 cmsy10 eufm10 msam10 msbm10 esint10; do
    if [ ! -f "${font}.ttf" ]; then
      echo "  Downloading ${font}.ttf..."
      curl -sLO "${CTAN_BASE}/${font}.ttf" || {
        echo "Warning: Failed to download ${font}.ttf"
      }
    fi
  done
  
  echo "Fonts downloaded to $FONT_DIR"
fi

# Create fontconfig configuration to include our font directory
FONTCONFIG_FILE="$FONTCONFIG_DIR/99-computer-modern.conf"
if [ ! -f "$FONTCONFIG_FILE" ]; then
  echo "Creating fontconfig configuration..."
  cat > "$FONTCONFIG_FILE" << EOF
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>$FONT_DIR</dir>
</fontconfig>
EOF
  echo "Fontconfig configuration created at $FONTCONFIG_FILE"
fi

# Update font cache
echo "Updating font cache..."
if command -v fc-cache >/dev/null 2>&1; then
  fc-cache -f "$FONT_DIR"
  echo "Font cache updated"
else
  echo "Warning: fc-cache not found. Font cache not updated."
  echo "The fonts should still work, but you may need to restart applications."
fi

# Verify fonts are available
echo ""
echo "Verifying font installation..."
if command -v fc-list >/dev/null 2>&1; then
  FOUND_FONTS=$(fc-list | grep -c "cmr10\|cmmi10\|cmex10\|cmsy10" || true)
  if [ "$FOUND_FONTS" -ge 4 ]; then
    echo "✓ Computer Modern fonts are available (found $FOUND_FONTS font files)"
  else
    echo "⚠ Some Computer Modern fonts may be missing (found $FOUND_FONTS of 4 required)"
  fi
else
  echo "Note: fc-list not available, cannot verify font installation"
fi

echo ""
echo "Math font setup complete!"