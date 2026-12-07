from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from scipy.stats import ttest_ind

st.set_page_config(page_title='Life Expectancy | WHO', page_icon='🌐', layout='wide')
LIFE = 'Life expectancy'
GROUPS = {'Developed': 'Desarrollados', 'Developing': 'En desarrollo'}
COLORS = {'Desarrollados': '#2563EB', 'En desarrollo': '#0D9488'}
LABELS = {LIFE: 'Esperanza de vida (años)', 'Schooling': 'Escolaridad (años)',
          'Adult Mortality': 'Mortalidad adulta (por 1.000)',
          'HIV/AIDS': 'VIH/SIDA (indicador original)', 'GDP': 'PIB per cápita (USD)',
          'Year': 'Año', 'Country': 'País', 'Grupo': 'Nivel de desarrollo',
          'Registros': 'Registros país-año'}

@st.cache_data
def load_data(path, modified):
    # Conservar las variables originales; limpiar espacios y valores no finitos.
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    required = {'Country', 'Year', 'Status', LIFE, 'Schooling', 'Adult Mortality', 'HIV/AIDS', 'GDP'}
    if not required.issubset(df.columns):
        raise ValueError(f'Columnas faltantes: {sorted(required - set(df.columns))}')
    for col in df.columns.difference(['Country', 'Status']):
        df[col] = pd.to_numeric(df[col], errors='coerce').replace([np.inf, -np.inf], np.nan)
    for col in ['Country', 'Status']:
        df[col] = df[col].astype('string').str.strip().replace('', pd.NA)
    df = df.drop_duplicates().dropna(subset=['Country', 'Year', 'Status'])
    if df.empty or df.duplicated(['Country', 'Year']).any() or not df.Status.isin(GROUPS).all():
        raise ValueError('Datos vacíos, claves país-año repetidas o categorías desconocidas.')
    if not (df.Year.between(2000, 2015) & df.Year.mod(1).eq(0)).all():
        raise ValueError('Años inválidos: se esperan enteros entre 2000 y 2015.')
    df['Year'] = df.Year.astype(int)
    return df


def fmt(value, digits=2):
    return f'{value:.{digits}f}' if pd.notna(value) and np.isfinite(value) else 'N/D'


def welch(frame):
    a, b = [frame.loc[frame.Status.eq(g), LIFE].dropna() for g in GROUPS]
    if min(len(a), len(b)) < 2 or a.var()/len(a) + b.var()/len(b) <= 0:
        return None
    result = ttest_ind(a, b, equal_var=False)
    if not np.isfinite(result.statistic) or not np.isfinite(result.pvalue):
        return None
    return result, a, b


def p_text(p):
    # Un cero numérico no significa probabilidad exactamente nula.
    return '≈ 0 (demasiado pequeño para representarlo con precisión)' if p == 0 else f'{p:.6e}'


def correlation(frame, indicator):
    if len(frame) > 1 and frame[indicator].nunique() > 1 and frame[LIFE].nunique() > 1:
        return frame[indicator].corr(frame[LIFE])
    return np.nan


def interpret(r):
    if not np.isfinite(r):
        return 'Información insuficiente para calcular la correlación.'
    if abs(r) < .1:
        return 'Asociación lineal prácticamente nula.'
    intensity = 'débil' if abs(r) < .3 else 'moderada' if abs(r) < .7 else 'fuerte'
    direction = 'positiva' if r > 0 else 'negativa'
    return f'Asociación lineal {direction} {intensity} (clasificación orientativa).'


def show(fig):
    fig.update_layout(template='plotly_white', margin=dict(l=20, r=20, t=45, b=20),
                      font=dict(color='#17324D'), paper_bgcolor='white',
                      legend_title_text='Nivel de desarrollo')
    st.plotly_chart(fig, width="stretch", config={'displaylogo': False})


st.markdown('''<div style="background:#102C46;color:white;padding:24px;border-radius:14px">
<h1 style="color:white;margin:0">Life Expectancy | WHO</h1>
<p style="margin:8px 0 0">Indicadores sanitarios, económicos y sociales · UNAD</p>
</div>''', unsafe_allow_html=True)
st.write('Explora la esperanza de vida entre 2000 y 2015 y su relación con factores sanitarios, económicos y educativos. Utiliza los filtros para comparar países y niveles de desarrollo.')
path = Path(__file__).resolve().parent / 'Life Expectancy Data.csv'
try:
    df = load_data(str(path), path.stat().st_mtime_ns)
except (OSError, ValueError, pd.errors.ParserError) as exc:
    st.error(f'No se pudo cargar el CSV: {exc}')
    st.stop()

# Filtros dependientes y restablecimiento.
lo, hi = int(df.Year.min()), int(df.Year.max())

def reset_filters():
    st.session_state['groups'] = list(GROUPS)
    st.session_state['countries'] = []
    st.session_state['years'] = (lo, hi)
    st.session_state['indicator'] = 'Schooling'

with st.sidebar:
    st.header('Filtros de análisis')
    st.button('Restablecer filtros', on_click=reset_filters)
    groups = st.multiselect('Nivel de desarrollo', list(GROUPS), default=list(GROUPS),
                            format_func=GROUPS.get, key='groups', help='Selecciona los grupos que deseas comparar.')
    options = sorted(df.loc[df.Status.isin(groups), 'Country'].unique())
    if 'countries' in st.session_state:
        st.session_state['countries'] = [x for x in st.session_state['countries'] if x in options]
    countries = st.multiselect('Países (vacío = todos)', options, key='countries',
                               help='Los países disponibles dependen del nivel de desarrollo.')
    years = st.slider('Rango de años', lo, hi, (lo, hi), key='years',
                      help='Selecciona el periodo de análisis.') if lo < hi else (lo, hi)
    st.caption('Fuente: Life Expectancy – WHO. Unidad: país-año.')
mask = df.Status.isin(groups) & df.Year.between(*years)
if countries:
    mask &= df.Country.isin(countries)
f = df.loc[mask].copy()
if f.empty:
    st.warning('No hay registros para esta selección. Modifique los filtros.')
    st.stop()
f['Grupo'] = f.Status.map(GROUPS)
v = f.dropna(subset=[LIFE])
st.caption(f'{len(f):,} registros seleccionados · {len(v):,} con esperanza de vida válida · {years[0]}–{years[1]}')
k = st.columns(4)
k[0].metric('Esperanza de vida media', fmt(v[LIFE].mean()) + ' años' if len(v) else 'N/D')
k[1].metric('Países', f.Country.nunique())
for col, g in zip(k[2:], GROUPS):
    col.metric(GROUPS[g], fmt(v.loc[v.Status.eq(g), LIFE].mean()))
st.caption('Medias en años, sin ponderación poblacional; cada registro válido tiene el mismo peso.')

a, b, c = st.tabs(['Panorama', 'Asociaciones', 'Prueba estadística y calidad'])
with a:
    left, right = st.columns(2)
    with left:
        counts = f.groupby('Grupo').size().reset_index(name='Registros')
        counts['Porcentaje'] = 100 * counts.Registros / len(f)
        counts['Etiqueta'] = counts.apply(lambda x: f"{x.Registros} ({x.Porcentaje:.1f}%)", axis=1)
        show(px.bar(counts, x='Grupo', y='Registros', color='Grupo', text='Etiqueta',
                    color_discrete_map=COLORS, labels=LABELS, title='1. Registros por nivel de desarrollo'))
        st.caption('Cada registro representa un país en un año, no un país único.')
    with right:
        if v.empty:
            st.info('Sin esperanza de vida válida para el boxplot.')
        else:
            show(px.box(v, x='Grupo', y=LIFE, color='Grupo', points='outliers',
                        color_discrete_map=COLORS, labels=LABELS, hover_data=['Country','Year'],
                        title='2. Distribución de la esperanza de vida'))
            st.caption('La línea central es la mediana; la caja contiene el 50 % central de los datos. Los puntos externos son valores atípicos.')
    if not v.empty:
        temporal = v.groupby(['Year','Grupo'])[LIFE].agg(['mean','count']).reset_index().rename(columns={'mean': LIFE, 'count':'Registros'})
        show(px.line(temporal, x='Year', y=LIFE, color='Grupo', markers=True, hover_data=['Registros'],
                     color_discrete_map=COLORS, labels=LABELS, title='3. Evolución temporal de la esperanza de vida media'))
        annual = v.groupby('Year')[LIFE].mean()
        if len(annual) > 1:
            st.write(f'La media de los registros pasó de {annual.iloc[0]:.2f} años ({annual.index[0]}) a {annual.iloc[-1]:.2f} ({annual.index[-1]}). Cambio: {annual.iloc[-1]-annual.iloc[0]:+.2f} años. La composición de países puede variar entre años.')
        means = v.groupby('Grupo')[LIFE].mean()
        if len(means) == 2:
            st.write(f'Diferencia promedio (desarrollados menos en desarrollo): {means[GROUPS["Developed"]]-means[GROUPS["Developing"]]:.2f} años.')
    else:
        st.info('Sin valores válidos para la tendencia temporal.')
with b:
    indicator = st.selectbox('Factor que deseas analizar', ['Schooling','Adult Mortality','HIV/AIDS','GDP'], format_func=LABELS.get, key='indicator', help='Selecciona el factor cuya asociación con la esperanza de vida deseas explorar.')
    pairs = f.dropna(subset=[indicator, LIFE])
    if pairs.empty:
        st.info('No hay pares válidos para la dispersión.')
    else:
        fig = px.scatter(pairs, x=indicator, y=LIFE, opacity=.6,
                         hover_data=['Country','Year','Grupo'], labels=LABELS,
                         color_discrete_sequence=['#2563EB'], title='4. Asociación con la esperanza de vida')
        r = correlation(pairs, indicator)
        if np.isfinite(r):
            x = np.array([pairs[indicator].min(), pairs[indicator].max()])
            slope, intercept = np.polyfit(pairs[indicator], pairs[LIFE], 1)
            fig.add_scatter(x=x, y=slope*x+intercept, mode='lines', name='Tendencia lineal')
        show(fig)
        st.write(f'Coeficiente de correlación de Pearson: {fmt(r,3)} · {len(pairs)} registros con ambas variables. {interpret(r)}')
    combined = f.dropna(subset=['Schooling', LIFE])
    if combined.empty:
        st.info('Sin pares válidos para el gráfico combinado.')
    else:
        show(px.scatter(combined, x='Schooling', y=LIFE, color='Grupo', opacity=.65,
                        hover_data=['Country','Year','GDP','Adult Mortality'], labels=LABELS,
                        color_discrete_map=COLORS, title='5. Escolaridad, esperanza de vida y desarrollo'))
    if not combined.empty:
        st.caption('Este gráfico compara específicamente la escolaridad entre niveles de desarrollo; el anterior explora la asociación global del factor elegido.')
        for group, subset in combined.groupby('Grupo'):
            st.write(f'{group}: correlación escolaridad–esperanza de vida = {fmt(correlation(subset, "Schooling"),3)}.')
    st.markdown('**Lectura analítica:** las asociaciones bivariadas no controlan factores de confusión ni demuestran causalidad. Los indicadores adicionales son exploratorios.')
with c:
    st.subheader('Prueba t de Welch bilateral')
    with st.expander('¿Cómo interpretar la prueba estadística?'):
        st.write('Compara las medias de dos grupos. Un valor p inferior a 0,05 aporta evidencia contra la igualdad de medias bajo los supuestos de la prueba; no demuestra causalidad ni importancia práctica.')
    st.markdown('H₀: las medias de esperanza de vida son iguales.  \nH₁: las medias son diferentes.  \nα = 0,05. Welch no exige igualdad de varianzas.')
    for title, frame in [('Referencia: dataset completo (Tarea 3)', df), ('Selección actual', f)]:
        st.markdown(f'**{title}**')
        result = welch(frame)
        if result is None:
            st.info('Se requieren dos grupos con al menos dos valores válidos cada uno y variabilidad suficiente.')
            continue
        test, dev, developing = result
        st.write(f'Desarrollados: n={len(dev)}, media={dev.mean():.2f}; en desarrollo: n={len(developing)}, media={developing.mean():.2f} años.')
        st.metric('Diferencia promedio entre grupos', f'{dev.mean()-developing.mean():.2f} años')
        st.write(f't = {test.statistic:.4f} · p = {p_text(test.pvalue)}')
        st.write('Se rechaza H₀ bajo los supuestos de la prueba.' if test.pvalue < .05 else 'No existe evidencia suficiente para afirmar que las medias son diferentes; esto no demuestra igualdad.')
    st.warning('Los registros del mismo país en distintos años pueden estar correlacionados. La independencia no está garantizada; el valor p puede ser demasiado pequeño. El contraste es exploratorio y no demuestra causalidad. El notebook registró p = 1.976263e-323; distintas versiones de SciPy pueden devolver cero por subdesbordamiento numérico.')
    st.subheader('Calidad de los datos seleccionados')
    missing = f[df.columns].isna().sum()
    st.dataframe(pd.DataFrame({'Nulos': missing, 'Porcentaje (%)': (100*missing/len(f)).round(2)}), width="stretch")
    st.caption('Sin imputación ni eliminación global de filas por nulos. Cada análisis usa los valores necesarios. Se conservan los atípicos y ceros originales; no se ha verificado su calidad externa.')
    st.download_button('Descargar selección CSV', f[df.columns].to_csv(index=False).encode('utf-8'), 'seleccion.csv', 'text/csv')
st.divider()
st.subheader('Hallazgo general: escolaridad y esperanza de vida')

st.markdown("""
Los datos de 2000 a 2015 muestran que los países con más años de
escolaridad tienden a presentar una mayor esperanza de vida.
Esta relación es fuerte, con un coeficiente de correlación de 0,752,
calculado a partir de 2.768 registros con información disponible
para ambas variables.

El resultado no demuestra que aumentar la escolaridad produzca
directamente una mayor esperanza de vida. Para orientar la toma
de decisiones, se recomienda analizar conjuntamente los indicadores
educativos, económicos y sanitarios.
""")

st.caption('Hallazgo del conjunto completo de datos, independiente de los filtros seleccionados.')

st.subheader('Principales hallazgos de la selección')
if v.empty:
    st.info('No hay esperanza de vida válida para resumir.')
else:
    st.write(f'La esperanza de vida media es {fmt(v[LIFE].mean())} años en {v.Country.nunique()} países con datos válidos.')
    means = v.groupby('Status')[LIFE].mean()
    if all(g in means for g in GROUPS):
        st.write(f'Diferencia entre desarrollados y en desarrollo: {means["Developed"]-means["Developing"]:.2f} años.')
    annual = v.groupby('Year')[LIFE].mean()
    if len(annual) > 1:
        st.write(f'Entre {annual.index[0]} y {annual.index[-1]}, la media cambió {annual.iloc[-1]-annual.iloc[0]:+.2f} años; la composición de países puede variar.')
    st.write(f'{LABELS[indicator]}: {interpret(correlation(pairs, indicator))} La asociación no implica causalidad.')
st.caption('N/D: información no disponible.')
st.caption('Fuente exclusiva: Life Expectancy Data.csv y notebook Tarea 3. Análisis histórico, no estimaciones actuales.')
