"""Servidor ligero: muestra resultados precalculados, sin entrenar al abrir."""
from pathlib import Path
import os
from flask import Flask,send_from_directory
BASE=Path(__file__).resolve().parent
app=Flask(__name__)
@app.get('/')
def inicio():return app.send_static_file('index.html')
@app.get('/health')
def health():return app.send_static_file('health.json')
@app.get('/descargas/<path:nombre>')
def descargas(nombre):
 permitidos={'Reporte_Sprint_III_PIN.docx','Guion_Exposicion_6_Integrantes.pdf'}
 if nombre not in permitidos:return 'Archivo no disponible',404
 return send_from_directory(BASE/'static'/'descargas',nombre,as_attachment=True)
if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.environ.get('PORT','5000')),debug=False)
