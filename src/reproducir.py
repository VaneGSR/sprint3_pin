"""Ejecutar desde la raíz: python src/reproducir.py"""
import subprocess,sys
from pathlib import Path
base=Path(__file__).resolve().parent
for name in ['preparar.py','analizar.py','test_integridad.py','modelo.py','visualizar.py','complementar.py']:
 subprocess.run([sys.executable,str(base/name)],check=True,cwd=base.parent)
print('Análisis, pruebas, modelo y figuras regenerados. Abrir web: python app.py')
