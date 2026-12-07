# Life Expectancy | WHO
Dashboard académico — UNAD, Especialización en Ciencia de Datos y Analítica.

## Ejecución local
Python 3.11 recomendado. Extraiga el ZIP y abra una terminal en la carpeta que contiene app.py y el CSV.

```bash
python -m venv .venv
```
Windows PowerShell: `.venv\Scripts\Activate.ps1`. macOS/Linux: `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Abra http://localhost:8501 si no se abre automáticamente.

## GitHub y Streamlit Community Cloud
1. Cree un repositorio en GitHub. Suba app.py, requirements.txt, README.md y Life Expectancy Data.csv en su raíz (no suba .venv ni el notebook con datos personales).
2. Ingrese a https://share.streamlit.io/ y conecte su cuenta GitHub.
3. Cree una aplicación, seleccione repositorio, rama y app.py como archivo principal. Seleccione Python 3.11 si está disponible y despliegue.
4. Revise los logs si falla la instalación y pruebe los filtros antes de compartir el enlace. Verifique los permisos de publicación del dataset.

## Metodología y validación
Fuente exclusiva: CSV y notebook Tarea 3. Se conserva el archivo CSV original, renombrado para coincidir con el nombre requerido. Se recortan espacios de encabezados en memoria. No se imputan valores ni se eliminan atípicos. Las medias no se ponderan por población. Cada gráfico excluye únicamente los nulos necesarios. El gráfico de barras cuenta registros, no países. El boxplot agrupa por Status (apartado 1.4.1); la dispersión permite elegir indicadores, por defecto Schooling. El combinado reproduce el apartado 3.8 mediante color por Status.

Resultados recalculados: 2938 filas, 193 países, 22 columnas, 2000–2015; 2928 esperanzas de vida válidas. Media 69.22493; Developed 79.19785 (512), Developing 67.11147 (2416). Pearson: Schooling 0.751975, Adult Mortality -0.696359, HIV/AIDS -0.556556, GDP 0.461455. Media anual 2000: 66.750273; 2015: 71.616940. Welch bilateral t=47.868406; notebook p=1.976263e-323, SciPy del entorno de validación p=0 por subdesbordamiento. No es una probabilidad exactamente cero.

La dependencia de observaciones país-año limita la inferencia de Welch. Los resultados son asociaciones descriptivas, no causales. Los faltantes y la cobertura desigual pueden sesgar comparaciones. Las unidades de VIH/SIDA se dejan como indicador original porque no se verificó un diccionario de datos externo.

Validación: cálculos contrastados con el CSV y notebook; sintaxis de Python comprobada. No se ejecutó la interfaz Streamlit en el entorno de generación porque la biblioteca no estaba instalada. El despliegue no se ha realizado.
