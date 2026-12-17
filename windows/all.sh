#!/bin/bash
set -euo pipefail
src=$(realpath "$(dirname "$0")")
mkdir -p output
if [[ ! -e .downloaded ]];then
    bash "$src/get.sh"
    touch .downloaded
fi
sha256sum -c "$src/inputs.sha256"
sha256sum -c "$src/x86.sha256"
for target in 312 38 x86;do
    python3 -B "$src/stage.py" "$target"
done
setup="$PWD/output/ClassicWriter-2.0-Setup.exe"
python3 "$src/universal.py" "$setup"
python3 "$src/audit_setup.py" "$setup"
7z t "$setup"
if [[ "${CW_BUILD_LINUX:-0}" = 1 ]];then
    CW_ASSETS="$PWD/stage312" python3 "$src/../linux/build.py" "$PWD/linux-build"
    cp linux-build/*.deb output/
fi
(cd output && sha256sum ClassicWriter-*.exe $(find . -name '*.deb') > SHA256SUMS.txt)
