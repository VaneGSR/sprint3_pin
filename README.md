# Sprint III · Las Pintas PIN · Equipo 6

Dashboard académico de seis secciones y reporte editable. Fecha de entrega: 30 de noviembre de 2026. Datos históricos 2014–2024; no es una aplicación de monitoreo en tiempo real.

## Abrir en Visual Studio Code (Windows)

1. Descomprime el proyecto y abre la carpeta `sprint3_pin` (la que contiene `app.py`).
2. En la terminal PowerShell de VS Code ejecuta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

3. Abre http://127.0.0.1:5000 en el navegador. Mantén la terminal abierta mientras presentas. Ctrl+C detiene el servidor.

La web ya contiene datos y figuras calculados. Para verla no necesitas ejecutar el análisis, abrir los Excel ni cargar el modelo de 54 MB. Abre la URL del servidor en lugar de abrir el HTML con doble clic: las rutas de datos y descargas necesitan un servidor HTTP.

## Presentación entre seis personas

Usa los seis enlaces superiores o el botón **Modo exposición**. En ese modo, Anterior/Siguiente (o las flechas del teclado, fuera de los filtros) cambian entre las partes. Cada sección muestra su expositor sugerido. El PDF `static/descargas/Guion_Exposicion_6_Integrantes.pdf` contiene el reparto, explicaciones breves de los gráficos y transiciones. Esta asignación es para exponer; no afirma quién realizó el análisis.

## Publicar en Netlify

Conecta el repositorio en Netlify. `netlify.toml` publica únicamente `static/`, sin comando de compilación ni servidor Flask. El dashboard, los datos precalculados, `/health` y las dos descargas se sirven directamente; los datos originales y el modelo quedan fuera del sitio publicado.

## Publicar en Render

1. Crea o usa tu repositorio de GitHub del Sprint III y sube el contenido de esta carpeta. **No subas un ZIP dentro del repositorio**: deben verse `app.py`, `requirements.txt` y `static/` en la raíz.
2. En Render crea un **Web Service**, conecta el repositorio y selecciona el entorno Python.
3. Build Command: `pip install -r requirements.txt`.
4. Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 90`.
5. Root Directory: vacío si `app.py` está en la raíz; `sprint3_pin` si dejaste esa carpeta como primer nivel.
6. Opcional: Render puede leer `render.yaml` mediante un Blueprint. Fija Python 3.12.8 como indica ese archivo. No selecciones Static Site para esta versión Flask.
7. Comparte la URL que Render genere. Comprueba `/health` y las seis secciones antes de la clase. Si el servicio se ha detenido por inactividad, ábrelo con anticipación.

No requiere claves API, base de datos ni servicios externos para las gráficas. Para un repositorio más pequeño de presentación puedes omitir `data/raw/`, `data/processed/` y `models/`: conserva la copia completa local para reproducibilidad. GitHub impone límites por archivo; ninguno de los archivos individuales de esta entrega supera 100 MB.

## Reproducir el análisis completo

Se usó Python 3.12.14, scikit-learn 1.8.0, NumPy 2.3.5 y pandas 2.2.3. Se recomienda Python 3.12 para cargar el modelo. `requirements-analisis.txt` incluye las dependencias adicionales; no son necesarias para servir la web.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-analisis.txt
.\.venv\Scripts\python.exe src\reproducir.py
```

Esto filtra PIN de los once Excel, aplica controles de calidad, genera indicadores y pruebas, entrena dos configuraciones del bosque y regenera resultados y figuras. El entrenamiento puede consumir varios minutos y más memoria que la web. La semilla y la división temporal están fijadas; diferencias entre versiones pueden producir pequeñas variaciones numéricas. El DOCX y el guion se generan con `src/documentos.py` después de reproducir; para renderizar Word se necesita LibreOffice y para generar el PDF del guion se necesita reportlab (ver requirements-documentos.txt).

## Estructura

- `app.py`: servidor Flask ligero y descargas del reporte/guion.
- `static/index.html`: dashboard de seis secciones.
- `static/css/`: estilos (14 px texto, 16 px subtítulos, 18 px títulos).
- `static/js/`: gráficos SVG e interacción sin CDN.
- `static/figuras/`: doce figuras en SVG y PNG.
- `static/datos/`: resultados JSON servidos al navegador.
- `data/raw/`: once archivos Excel originales.
- `data/processed/`: registros PIN originales, datos depurados, indicadores y auditoría SHA-256.
- `data/resultados/`: tablas, métricas y predicciones con horas de origen y objetivo.
- `models/`: modelo Random Forest y metadatos (formato joblib).
- `src/`: preparación, análisis, entrenamiento, visualizaciones, documentos y pruebas.
- `static/descargas/`: reporte DOCX editable y guion PDF.
- `netlify.toml` y `render.yaml`: configuración de despliegue.

## Criterios que deben mantenerse al modificar el proyecto

Los colores verde, amarillo, naranja, rojo y morado normativos solo identifican categorías del índice. Años, modelos y horizontes usan azul/gris y diferencias de trazo. La clasificación es retrospectiva con cortes comunes de 2026; no representa avisos históricos oficiales. El índice conjunto es parcial (PM10, PM2.5 y O3), no el índice oficial completo. Los promedios diarios son resúmenes analíticos con al menos 18 registros; no se confunden con el NowCast horario. El objetivo predictivo es la concentración horaria sin ajustar.

El test de 2024 queda separado de la selección; no se rellenan objetivos ausentes. 2020 no sostiene una comparación anual de PM10. El bloque meteorológico 2017 desde 28/04 a las 12:00 y el viento octubre–diciembre de 2024 se excluyen por incoherencias documentadas; no se han corregido intercambiando columnas sin evidencia.

La norma comunica riesgos para personas, no establece condiciones de bienestar animal. No es posible derivar rutas seguras, riesgo para pollos o cumplimiento del transporte con una única estación ambiental.

## Pendientes de edición por el equipo

Completar a mano las columnas vacías del reporte del líder y su valoración general. Insertar el enlace real del repositorio del Sprint III en el reporte y, si lo desean, en la sección final de la web. El código y los resultados están terminados; estos campos no se inventaron.

Fuentes de despliegue: https://render.com/docs/deploy-flask y https://render.com/docs/python-version.
