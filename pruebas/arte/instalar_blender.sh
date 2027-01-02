#!/usr/bin/env bash
# Blender para los flujos de Actions, con caché en ~/blender y espejos. Uso: instalar_blender.sh <versión>
set -e
V="$1"; C="${V%.*}"
sudo apt-get update -qq && sudo apt-get install -y -qq libxi6 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libxxf86vm1 libegl1 >/dev/null
[ -x "$HOME/blender/blender" ] && exit 0
ok=0
for i in 1 2 3 4 5 6; do
  for B in https://download.blender.org/release https://mirror.clarkson.edu/blender/release https://ftp.nluug.nl/pub/graphics/blender/release; do
    curl -sSL --retry 3 -o /tmp/b.tar.xz "$B/Blender$C/blender-$V-linux-x64.tar.xz" && xz -t /tmp/b.tar.xz 2>/dev/null && ok=1 && break
  done
  [ $ok = 1 ] && break
  sleep $((RANDOM % 20 + 10))
done
[ $ok = 1 ] || { echo "::error::no se pudo bajar Blender"; exit 1; }
tar -xJ -C "$HOME" -f /tmp/b.tar.xz && mv "$HOME/blender-$V-linux-x64" "$HOME/blender"
