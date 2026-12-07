#!/bin/sh
# Regenerates tune.xm from the sources in this directory.
set -e
cd "$(dirname "$0")"
python3 song.py ../tune.xm
