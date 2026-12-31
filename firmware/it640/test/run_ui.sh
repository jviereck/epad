#!/bin/sh
# Builds LVGL for the PC once (kept in .pio), then runs the test. Argument: folder for screenshots
cd "$(dirname "$0")/.." || exit 1
L=.pio/libdeps/it640/lvgl; O=.pio/pc; mkdir -p $O
F="-O1 -g -DLV_CONF_INCLUDE_SIMPLE -I. -I$L"
if [ ! -f $O/liblvgl.a ] || [ lv_conf.h -nt $O/liblvgl.a ]; then
  rm -rf $O/o; mkdir -p $O/o
  find $L/src -name '*.c' | xargs -P 6 -I{} sh -c 'gcc '"$F"' -w -c "$1" -o '"$O"'/o/x$(echo "$1" | tr / _).o' _ {} || exit 1
  ar rcs $O/liblvgl.a $O/o/*.o
fi
g++ -std=gnu++17 $F -Wall -Wno-misleading-indentation -fsanitize=address,undefined test/test_ui.cpp $O/liblvgl.a -lm -o $O/test_ui && $O/test_ui "$@"
