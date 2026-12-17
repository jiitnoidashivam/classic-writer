#!/bin/bash
set -eu
src=$(realpath "$(dirname "$0")")
out=$(realpath "$2")
v="$1"
python3 -B "$src/stage.py" "$v"
opts=()
arch=x64
if [ "$v" = 312 ];then opts=(-DMODERN);label=10-11;else label=7-8-8.1;fi
if [ "$v" = x86 ];then opts=(-DX86);arch=x86;fi
makensis -V2 -NOCD "${opts[@]}" -DOUT="$out/ClassicWriter-2.0-Windows-$label-$arch.exe" -DPAYLOAD="$PWD/stage$v" -DREMOVE="$PWD/remove$v.nsh" "$src/setup.nsi"
