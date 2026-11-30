"""Carga reproducible de la estación PIN desde los libros originales.
No modifica los XLSX. Conserva vacíos y documenta reglas de calidad.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse, hashlib, json, re, time
from lxml import etree as ET
import numpy as np
import pandas as pd
BASE=Path(__file__).resolve().parents[1]
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
V='{'+NS+'}v'
ROW='{'+NS+'}row'
C='{'+NS+'}c'
VARIABLES=['O3','PM10','PM2.5','CO','NO2','SO2','ET','RH','WS','WD','PP']
def colnum(ref):
    v=0
    for ch in re.match('[A-Z]+',ref).group(): v=v*26+ord(ch)-64
    return v-1
def leer_pin(path):
    with ZipFile(path) as z:
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            for _,e in ET.iterparse(z.open('xl/sharedStrings.xml'),events=['end'],tag='{'+NS+'}si'):
                strings.append(''.join(e.itertext()));e.clear()
        def value(c):
            v=c.findtext(V)
            if c.get('t')=='s':return strings[int(v)] if v is not None else None
            if c.get('t')=='inlineStr':return ''.join(c.itertext())
            return v
        headers=None;rows=[]
        for _,r in ET.iterparse(z.open('xl/worksheets/sheet1.xml'),events=['end'],tag=ROW):
            cells=r.findall(C)
            if headers is None:
                headers={colnum(c.get('r')):str(value(c) or '').strip().upper() for c in cells}
            elif cells and str(value(cells[0]) or '').strip()=='PIN':
                row={headers.get(colnum(c.get('r')),''):value(c) for c in cells}
                rows.append(row)
            r.clear()
            while r.getprevious() is not None:del r.getparent()[0]
    df=pd.DataFrame(rows)
    if df.empty:raise ValueError(f'{path.name}: sin registros PIN')
    serial=pd.to_numeric(df['DATE'],errors='coerce')
    dates=pd.to_datetime(serial,unit='D',origin='1899-12-30',errors='coerce').dt.round('s')
    hours=pd.to_numeric(df['HOUR'],errors='coerce')
    # DATE includes time in these sources; validate against HOUR.
    diff=int((dates.dt.hour.ne(hours)&dates.notna()&hours.notna()).sum())
    out=pd.DataFrame({'Fecha':dates})
    for v in VARIABLES:
        out[v]=pd.to_numeric(df[v].astype(str).str.strip().str.replace(',','.',regex=False),errors='coerce') if v in df else np.nan
    meta={'archivo':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'filas_pin':len(out),'fechas_invalidas':int(out.Fecha.isna().sum()),'hora_difiere':diff,'duplicados':int(out.Fecha.duplicated().sum()),'columnas':list(df.columns)}
    return out,meta
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--origen',default=str(BASE/'data/raw'));args=ap.parse_args()
    frames=[];audit=[]
    for path in sorted(Path(args.origen).glob('BD_*.xlsx')):
        tic=time.perf_counter();df,meta=leer_pin(path)
        frames.append(df);audit.append(meta)
        print(f'{path.name}: {len(df)} filas PIN, {time.perf_counter()-tic:.1f}s',flush=True)
    if not frames:raise ValueError('No se encontraron BD_*.xlsx')
    data=pd.concat(frames,ignore_index=True).sort_values('Fecha')
    if data.Fecha.duplicated().any():raise ValueError('Fechas duplicadas: revisar antes de continuar.')
    data=data.dropna(subset=['Fecha']).set_index('Fecha')
    full=pd.date_range('2014-01-01','2024-12-31 23:00',freq='h',name='Fecha')
    data=data.reindex(full)
    original=data.copy()
    flags={}
    for v in ['O3','PM10','PM2.5','CO','NO2','SO2','WS','PP']:
        bad=data[v]<0;flags['negativos_'+v]=int(bad.sum());data.loc[bad,v]=np.nan
    for v,lo,hi in [('RH',0,100),('WD',0,360),('ET',-40,60)]:
        bad=(data[v]<lo)|(data[v]>hi);flags['fuera_rango_'+v]=int(bad.sum());data.loc[bad,v]=np.nan
    flags['pm25_mayor_pm10']=int((data['PM2.5']>data.PM10).sum())
    flags['bloques_meteo_sospechosos']=[]
    # A sustained annual median above 60 m/s is incompatible with using WS
    # as ordinary local wind speed. This block also shows humidity-like ET,
    # speed-like RH and zero WD. Do not silently relabel columns.
    for year,g in original.groupby(original.index.year):
        if g.WS.median()>60:
            first=g.index[g.WS>60][0]
            block=(data.index>=first)&(data.index.year==year)
            flags['bloques_meteo_sospechosos'].append({'desde':str(first),'hasta':str(g.index.max()),'horas':int(block.sum()),'motivo':'WS con mediana anual >60 m/s y patrones incompatibles entre columnas; posible desalineación sin confirmar.'})
            data.loc[block,['ET','RH','WS','WD','PP']]=np.nan
    bad=data.WS>60
    flags['ws_mayor_60']=int(bad.sum())
    data.loc[bad,'WS']=np.nan
    # Conservative documented sensor flag used by the reference report:
    # only remove the suspect Oct-Dec 2024 WS block if its available values
    # actually meet the stated all-below-1 m/s condition.
    mask=(data.index>=pd.Timestamp('2024-10-01'))
    ws=data.loc[mask,'WS'].dropna()
    suspect=len(ws)>0 and ws.max()<1
    flags['viento_2024_q4_sospechoso']=bool(suspect)
    flags['viento_excluido_n']=len(ws) if suspect else 0
    flags['viento_2024_q4_mediana']=float(ws.median()) if len(ws) else None
    if suspect:data.loc[mask,'WS']=np.nan
    out=BASE/'data/processed';out.mkdir(parents=True,exist_ok=True)
    original.to_csv(out/'pin_original.csv',encoding='utf-8',float_format='%.8g')
    data.to_csv(out/'pin_horario.csv',encoding='utf-8',float_format='%.8g')
    cov=[]
    for y,g in data.groupby(data.index.year):
        for v in VARIABLES:
            o=original.loc[g.index,v]
            cov.append({'anio':int(y),'variable':v,'horas_esperadas':len(g),'horas_validas':int(g[v].count()),'cobertura_pct':round(g[v].count()/len(g)*100,2),'originales_validas':int(o.count())})
    pd.DataFrame(cov).to_csv(out/'cobertura_anual.csv',index=False)
    summary={'archivos':audit,'control_calidad':flags,'horas_esperadas':len(data),'filas_originales':sum(x['filas_pin'] for x in audit),'primera_fecha':str(data.index.min()),'ultima_fecha':str(data.index.max())}
    (out/'auditoria.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(pd.DataFrame(cov).pivot(index='anio',columns='variable',values='cobertura_pct')[['PM10','PM2.5','O3','ET','RH','WS']].to_string(),flush=True)
    print(json.dumps(flags,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
