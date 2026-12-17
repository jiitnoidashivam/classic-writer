#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
chmod 755 pkg/DEBIAN pkg/DEBIAN/postinst pkg/usr/bin/classic-writer
package="$PWD/classic-writer_2.0.0-1_all.deb"
dpkg-deb --root-owner-group --build pkg "$package"
dpkg-deb -f "$package" Package Version
sudo apt install "$package"
