#!/usr/bin/env bash
# Prepara las escenas del armero: geometría «alta» de los fusiles que van en las paredes y lo de Poly Haven. Uso: armero.sh <blender> <geo> <tex>
set -e
B="$1"; G="$2"; T="$3"; mkdir -p "$G" "$T"
for m in comun rpr awm mrad trg42 svd m200 m24 psg1 m82 ssg08 axsr srs; do
  "$B" -b -P prerender/fusiles/rifle_builder/build.py -- $m /tmp/x "$G" --modo alta </dev/null 2>&1 | grep -E "ALTA|Error|Traceback"
done
python3 pruebas/arte/fusiles/modelos.py "$T"
