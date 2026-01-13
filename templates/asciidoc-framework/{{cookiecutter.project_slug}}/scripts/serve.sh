#!/usr/bin/env bash
# Serve generated HTML locally for {{ cookiecutter.project_title }}
# - Serves from build/html on http://127.0.0.1:8000
# - Fully offline preview
set -euo pipefail

OUT_DIR="build/html"
PORT="${PORT:-8000}"
HOST="${HOST:-127.0.0.1}"

if [ ! -d "${OUT_DIR}" ]; then
  echo "HTML output not found at ${OUT_DIR}. Building HTML first..."
  bash ./scripts/build-html.sh
fi

cd "${OUT_DIR}"

# Prefer Python's http.server (ubiquitous)
if command -v python3 >/dev/null 2>&1; then
  echo "Serving ${OUT_DIR} at http://${HOST}:${PORT}"
  # Using exec so Ctrl-C stops the server cleanly
  exec python3 -m http.server "${PORT}" --bind "${HOST}"
fi

# Fallback: Ruby webrick if available
if command -v ruby >/dev/null 2>&1; then
  cat > _serve.rb <<'RUBY'
require 'webrick'
port = (ENV['PORT'] || '8000').to_i
root = Dir.pwd
server = WEBrick::HTTPServer.new(Port: port, DocumentRoot: root, BindAddress: ENV['HOST'] || '127.0.0.1')
trap('INT') { server.shutdown }
server.start
RUBY
  echo "Serving ${OUT_DIR} at http://${HOST}:${PORT} (Ruby WEBrick)"
  HOST="${HOST}" PORT="${PORT}" exec ruby _serve.rb
fi

echo "No supported static server found (python3 or ruby). Please install Python 3."
exit 1
