from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title='EcoMap Analytics', page_icon='🐦', layout='wide')
BLUE, GRAY = '#1C4C9A', '#B9C3D1'
st.title('EcoMap Analytics | Aves de Querétaro')
st.caption('Registros de ciencia ciudadana · eBird · Últimos 30 días completos')
try:
    TOKEN = st.secrets['mi_token'].strip()
except (KeyError, FileNotFoundError):
    st.error('Falta configurar mi_token en Secrets.')
    st.stop()
if not TOKEN or TOKEN == 'AQUI_VA_TU_TOKEN':
    st.error('Configura una llave válida de eBird en Secrets.')
    st.stop()

@st.cache_data(ttl=86400, show_spinner='Consultando eBird…')
def cargar_datos(_token, fin):
    registros = []
    with requests.Session() as sesion:
        sesion.headers['X-eBirdApiToken'] = _token
        for i in range(30):
            dia = fin - timedelta(days=i)
            url = f'https://api.ebird.org/v2/data/obs/MX-QUE/historic/{dia.year}/{dia.month}/{dia.day}'
            r = sesion.get(url, params={'maxResults': 10000, 'sppLocale': 'es_MX', 'cat': 'species'}, timeout=25)
            r.raise_for_status()
            datos = r.json()
            if not isinstance(datos, list):
                raise ValueError('Respuesta inesperada')
            registros.extend(datos)
    df = pd.DataFrame(registros)
    if df.empty:
        return df
    columnas = ['speciesCode','comName','locId','locName','obsDt','howMany','lat','lng','subId']
    df = df.reindex(columns=columnas)
    df['obsDt'] = pd.to_datetime(df['obsDt'], errors='coerce', format='mixed')
    for c in ['howMany','lat','lng']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df.dropna(subset=['speciesCode','comName','locId','obsDt'])
    df = df.drop_duplicates(subset=['speciesCode','locId','obsDt','subId'])
    df.loc[df['howMany'] <= 0, 'howMany'] = float('nan')
    df['fecha'] = df['obsDt'].dt.date
    df['locName'] = df['locName'].fillna(df['locId'])
    return df

fin = datetime.now(ZoneInfo('America/Mexico_City')).date() - timedelta(days=1)
try:
    df = cargar_datos(TOKEN, fin)
except (requests.RequestException, ValueError, TypeError):
    st.error('No fue posible consultar eBird. Revisa la llave o intenta más tarde.')
    st.stop()
if df.empty:
    st.warning('La API no devolvió registros utilizables.')
    st.stop()
st.caption(f'Base limpia: {len(df):,} registros · {df.howMany.notna().sum():,} con conteo de individuos')
if len(df) < 200:
    st.warning('La base aún no alcanza los 200 registros exigidos por la evaluación.')
st.sidebar.header('Filtros')
rango = st.sidebar.date_input('Fechas de observación', value=(df.fecha.min(), df.fecha.max()), min_value=df.fecha.min(), max_value=df.fecha.max())
especies = st.sidebar.multiselect('Especies (vacío = todas)', sorted(df.comName.unique()))
localidades = st.sidebar.multiselect('Localidades (vacío = todas)', sorted(df.locName.unique()))
if len(rango) != 2:
    st.info('Selecciona ambas fechas.')
    st.stop()
f = df[df.fecha.between(*rango)].copy()
if especies: f = f[f.comName.isin(especies)]
if localidades: f = f[f.locName.isin(localidades)]
if f.empty:
    st.warning('No hay datos para los filtros elegidos.')
    st.stop()
a,b,c,d = st.columns(4)
a.metric('Registros', f'{len(f):,}')
b.metric('Especies', f.speciesCode.nunique())
c.metric('Localidades', f.locId.nunique())
d.metric('Individuos reportados', f'{f.howMany.sum():,.0f}' if f.howMany.notna().any() else 'Sin conteo')

def mostrar(fig):
    fig.update_layout(showlegend=False, margin=dict(l=15,r=15,t=65,b=15), title=dict(font=dict(size=17)))
    st.plotly_chart(fig, use_container_width=True)

izq, der = st.columns(2)
with izq:
    top = f.groupby('comName').size().nlargest(10).sort_values().rename('registros').reset_index()
    fig = px.bar(top, x='registros', y='comName', orientation='h', title=f'{top.iloc[-1].comName} lidera los registros', labels={'registros':'Registros (n)','comName':'Especie'})
    fig.update_traces(marker_color=[GRAY]*(len(top)-1)+[BLUE])
    mostrar(fig)
with der:
    diario = f.groupby('fecha').size().rename('registros').reset_index()
    pico = diario.loc[diario.registros.idxmax()]
    fig = px.line(diario, x='fecha', y='registros', markers=True, title=f'El {pico.fecha:%d/%m} tiene más registros ({pico.registros})', labels={'fecha':'Fecha','registros':'Registros (n)'})
    fig.update_traces(line_color=BLUE)
    mostrar(fig)
izq, der = st.columns(2)
with izq:
    conteos = f.dropna(subset=['howMany'])
    if conteos.empty:
        st.info('No hay conteos de individuos disponibles para la distribución.')
    else:
        med = conteos.howMany.median()
        fig = px.histogram(conteos, x='howMany', title=f'La mediana es de {med:g} individuos por registro', labels={'howMany':'Individuos por registro (n)'}, color_discrete_sequence=[BLUE])
        fig.update_yaxes(title='Frecuencia (registros)')
        mostrar(fig)
with der:
    loc = f.groupby('locId').agg(localidad=('locName','first'), registros=('speciesCode','size'), diversidad=('speciesCode','nunique')).reset_index()
    r = loc.registros.corr(loc.diversidad)
    titulo = f'Asociación entre registros y riqueza: r = {r:.2f}' if pd.notna(r) else 'No hay variación suficiente para calcular la correlación'
    fig = px.scatter(loc, x='registros', y='diversidad', hover_name='localidad', title=titulo, labels={'registros':'Registros por localidad (n)','diversidad':'Especies por localidad (n)'}, color_discrete_sequence=[BLUE])
    mostrar(fig)
st.subheader('Distribución geográfica de los registros')
geo = f.dropna(subset=['lat','lng']).groupby(['lat','lng']).size().rename('registros').reset_index()
if not geo.empty:
    st.map(geo, latitude='lat', longitude='lng', size='registros', color='#1C4C9A')
else:
    st.info('No hay coordenadas disponibles.')
st.caption('Los registros de eBird son una muestra de observaciones reportadas, no un censo. La API histórica usa resultados resumidos; los conteos no equivalen a una población total. La correlación puede reflejar el esfuerzo de observación. Los registros sin cantidad se conservan como presencia, no como cero.')
