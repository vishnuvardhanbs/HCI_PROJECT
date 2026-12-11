#!/bin/zsh
cd -- "${0:A:h}" || exit 1
if [[ ! -x .web-venv/bin/python ]]; then
  print 'Install the web dependencies using the Local web interface section in README.md.'
  read -r '?Press Return to close.'
  exit 1
fi
print 'Open http://127.0.0.1:8766 in your browser. Press Control-C to stop the server.'
exec .web-venv/bin/python web/app.py
