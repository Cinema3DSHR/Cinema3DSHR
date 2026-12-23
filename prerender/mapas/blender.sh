#!/bin/bash
# Deja Blender en ~/blender (usa la caché de Actions si está).
[ -x "$HOME/blender/blender" ] && exit 0
V="${BLENDER_VERSION:-4.2.3}"
for i in 1 2 3 4 5 6; do
  for U in https://download.blender.org/release https://mirror.clarkson.edu/blender/release https://ftp.nluug.nl/pub/graphics/blender/release; do
    curl -sSL --retry 3 -o /tmp/b.tar.xz "$U/Blender${V%.*}/blender-$V-linux-x64.tar.xz" && xz -t /tmp/b.tar.xz 2>/dev/null && { tar -xJ -C "$HOME" -f /tmp/b.tar.xz && mv "$HOME/blender-$V-linux-x64" "$HOME/blender" && exit 0; }
  done; sleep $((RANDOM % 20 + 10))
done
echo "::error::no se pudo bajar Blender"; exit 1
