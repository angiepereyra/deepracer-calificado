#!/usr/bin/env bash
# Empaqueta la entrega del laboratorio calificado.
# Uso: bash herramientas/entregar.sh TU_CODIGO
set -e
COD="$1"
[ -z "$COD" ] && { echo "Uso: bash herramientas/entregar.sh TU_CODIGO"; exit 1; }
cd "$(dirname "$0")/.."
git log --date=iso --pretty=format:'%h %ad %s' > historial_commits.txt 2>/dev/null || true
ZIP="entrega_${COD}.zip"
rm -f "$ZIP"
python3 - "$ZIP" <<'PY'
import os, sys, zipfile
z = zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED)
for raiz in ['src/calificado_deepracer', 'datos']:
    for d, _, fs in os.walk(raiz):
        if '__pycache__' in d:
            continue
        for f in fs:
            z.write(os.path.join(d, f))
for f in ['mis_parametros.json', 'historial_commits.txt',
          'modelos/curva_error.png', 'modelos/modelo_giro.pt']:
    if os.path.exists(f):
        z.write(f)
z.close()
PY
echo "Listo: $ZIP ($(du -h "$ZIP" | cut -f1)). Descargalo y subelo a Paideia junto con tu informe PDF (misma entrega)."
