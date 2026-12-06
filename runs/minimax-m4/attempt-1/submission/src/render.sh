#!/bin/sh
# usage: render.sh in.xm out.wav [loops]
IN=$1; OUT=$2; LOOPS=${3:-0}
ft2 call module_load "{\"path\":\"$IN\"}" >/dev/null || exit 1
ft2 call module_render "{\"path\":\"$OUT\",\"rate\":44100,\"bits\":16,\"loops\":$LOOPS}" || exit 1
