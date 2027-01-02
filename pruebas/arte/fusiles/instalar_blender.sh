#!/usr/bin/env bash
# Blender para las máquinas de Actions (queda en ~/blender, que se guarda en la caché del flujo).
set -e
V="${BLENDER_VERSION:-4.2.3}"
sudo apt-get update -qq && sudo apt-get install -y -qq libxi6 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libxxf86vm1 libegl1 >/dev/null
[ -x "$HOME/blender/blender" ] && exit 0
for i in 1 2 3 4 5 6; do
  for U in "https://download.blender.org/release/Blender4.2/blender-$V-linux-x64.tar.xz" \
           "https://mirror.clarkson.edu/blender/release/Blender4.2/blender-$V-linux-x64.tar.xz" \
           "https://ftp.nluug.nl/pub/graphics/blender/release/Blender4.2/blender-$V-linux-x64.tar.xz"; do
    if curl -sSL --retry 3 -o /tmp/b.tar.xz "$U" && xz -t /tmp/b.tar.xz 2>/dev/null; then
      tar -xJ -C "$HOME" -f /tmp/b.tar.xz && mv "$HOME/blender-$V-linux-x64" "$HOME/blender" && exit 0
    fi
  done
  sleep $((RANDOM % 20 + 10))
done
echo "::error::no se pudo bajar Blender"; exit 1
