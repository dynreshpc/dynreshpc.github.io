#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v bundle >/dev/null 2>&1; then
  echo "error: bundler not found. Install Ruby, then run 'gem install bundler'." >&2
  exit 1
fi

if ! bundle check >/dev/null 2>&1; then
  echo "Installing missing gems..."
  bundle install
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "error: python3 not found. It is required to make the local build work from file:// URLs." >&2
  exit 1
fi

rm -rf build

JEKYLL_ENV=production bundle exec jekyll build --destination build

python3 _scripts/relativize_urls.py build "$(grep -E '^url:' _config.yml | head -1 | cut -d'"' -f2)"

if [ "${1:-}" = "--serve" ]; then
  echo "Serving $(pwd)/build on http://localhost:4000"
  exec python3 -m http.server 4000 --directory build
fi

echo "Site generated in $(pwd)/build"
echo "Open $(pwd)/build/index.html in your browser."
