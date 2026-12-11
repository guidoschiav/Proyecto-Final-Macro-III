# ¿Cuánto del riesgo país llega a las empresas argentinas?

Guido M. Schiavi · UCEMA · MAE · Macroeconomía III · Diciembre de 2026

[Leer el paper en PDF](Riesgo_soberano_y_ON.pdf) · [Datos semanales](semanas.csv) · [Promedios por tramo](resumen_sector.csv) · [Estimaciones](estimaciones.csv)

Entre agosto de 2024 y diciembre de 2026, una suba de 100 puntos básicos del riesgo país se asoció con una suba de 23,6 puntos del riesgo corporativo argentino. Ante una baja equivalente, la caída estimada fue de 18,0 puntos. Los datos también son compatibles con una respuesta de igual magnitud en ambas direcciones.

## Cómo replicar el análisis

Descargá el repositorio completo y abrí una terminal en la carpeta principal. La réplica se probó con Python 3.14.3. Los datos están incluidos y los programas se ejecutan sin credenciales de Alphacast.

```sh
python -m pip install -r requirements.txt
python analisis.py
python estimacion.py
```

El primer programa identifica los cierres semanales, calcula las variaciones y agrupa las semanas por dirección y tamaño del cambio del riesgo país. El segundo estima las pendientes para subas y bajas, compara los sectores y repite las estimaciones de robustez.

## Cómo leer los resultados

| Archivo | Contenido |
| --- | --- |
| [semanas.csv](semanas.csv) | 123 cierres entre el 2 de agosto de 2024 y el 4 de diciembre de 2026. De ellos surgen 122 cambios semanales. |
| [semanas_sector.csv](semanas_sector.csv) | Composición, duración y concentración por sector y fecha. |
| [resumen_sector.csv](resumen_sector.csv) | Tabla I del paper. Promedios simples por tramo para las 100 semanas comunes a los tres sectores. |
| [resumen.csv](resumen.csv) | Los mismos promedios para el agregado en las 122 semanas. |
| [estimaciones.csv](estimaciones.csv) | Tabla II. Respuestas estimadas en puntos básicos ante una suba o baja de 100 puntos del riesgo país, brecha e intervalos de confianza del 95 %. |

El período común empieza con el cierre del 3 de enero de 2025, cuando se incorpora la serie de Bancos. Los intervalos usan errores estándar de Newey y West con dos rezagos. En la prueba que excluye las semanas del 12 de septiembre de 2025 y del 20 de noviembre de 2026 se retiran las dos variaciones después de calcularlas, para preservar las semanas siguientes.

Los programas generan las figuras en PDF dentro de `figuras/` y en PNG en la carpeta principal. Para recompilar el artículo después de ejecutar ambos scripts, usá `tectonic Riesgo_soberano_y_ON.tex` o XeLaTeX. Los valores de las tablas se transcribieron de los CSV redondeados a un decimal.

## Fuentes y preparación de los datos

La carpeta [datos](datos) contiene extractos de las series de Alphacast para las semanas analizadas, desde el lunes 29 de julio de 2024 hasta el viernes 4 de diciembre de 2026.

- [Riesgo corporativo argentino, serie 51144](https://www.alphacast.io/datasets/51144). En `indices_51144.csv` se conserva la medida de riesgo ponderada por valor de mercado (`z_mvtrue_bps`) para General, Energía, Bancos y Otros, junto con las métricas de composición y calidad. Se usa la ponderación publicada por Alphacast.
- [EMBI Global Diversified de J.P. Morgan, serie 5293](https://www.alphacast.io/datasets/5293). En `embi_5293.csv` se incluyen solo las observaciones de Argentina. El código multiplica la serie por 100 para expresarla en puntos básicos.
- [Operaciones de renta fija, serie 41886](https://www.alphacast.io/datasets/41886). En `operaciones_41886.csv.gz` se conserva el máximo de `volume` por fecha. Un máximo positivo indica que hubo al menos una operación con volumen positivo ese día. El código usa esa condición para elegir la última rueda local de cada semana. No se estima el volumen total negociado.
