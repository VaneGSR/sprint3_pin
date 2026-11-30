"""Indicadores históricos y categorías comunes de la NOM-172.
Los colores se reservan a las categorías; los años usan azul/gris.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats
BASE=Path(__file__).resolve().parents[1]
CATS=['Buena','Aceptable','Mala','Muy mala','Extremadamente mala']
COLORS=['#00E400','#FFFF00','#FF7E00','#FF0000','#8F3F97']
LIMITS={'PM10':[45,50,132,213],'PM2.5':[15,25,79,130],'O3':[.058,.090,.135,.175]}
def redondear(x,dec=0):
    a=np.asarray(x,dtype=float);m=10**dec
    result=np.floor(a*m+.5+1e-10)/m
    return float(result) if result.ndim==0 else result
def categoria(a,p):
    arr=np.asarray(a,float);out=np.searchsorted(LIMITS[p],arr,side='left').astype(float)
    out[~np.isfinite(arr)]=np.nan
    return out
def nowcast(values,factor):
    a=np.asarray(values,float)
    out=np.full(len(a),np.nan)
    for i in range(1,len(a)):
        v=a[max(0,i-11):i+1][::-1]
        valid=np.isfinite(v)
        if valid[:3].sum()<2:continue
        mx=np.max(v[valid]);mn=np.min(v[valid])
        w=max(.5,redondear(1-(mx-mn)/mx,2)) if mx>0 else 1.
        powers=w**np.arange(len(v))
        # No intermediate integer rounding: adjustment before final rounding.
        out[i]=redondear(np.sum(v[valid]*powers[valid])/powers[valid].sum()*factor)
    return out
def records(df):return df.reset_index().to_dict('records')
def clean(o):
    if isinstance(o,dict):return {str(k):clean(v) for k,v in o.items()}
    if isinstance(o,list):return [clean(v) for v in o]
    if isinstance(o,(np.integer,)):return int(o)
    if isinstance(o,(np.floating,float)):return None if not np.isfinite(o) else float(o)
    if isinstance(o,(pd.Timestamp,np.datetime64)):return str(o)
    if isinstance(o,(np.bool_,)):return bool(o)
    return o
def guardar_json(obj,path):
    Path(path).write_text(json.dumps(clean(obj),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def main():
    out=BASE/'data/resultados';out.mkdir(parents=True,exist_ok=True)
    h=pd.read_csv(BASE/'data/processed/pin_horario.csv',parse_dates=['Fecha']).set_index('Fecha')
    h['NC_PM10']=nowcast(h.PM10,.714)
    h['NC_PM2.5']=nowcast(h['PM2.5'],.694)
    for p in ['PM10','PM2.5','O3']:
        vals=redondear(h[p],3) if p=='O3' else h['NC_'+p]
        h['k_'+p]=categoria(vals,p)
    h['k_global']=h[['k_PM10','k_PM2.5','k_O3']].max(axis=1)
    d=pd.DataFrame(index=h.resample('D').size().index)
    for p in ['PM10','PM2.5','O3']:
        n=h[p].resample('D').count();d['n_'+p]=n
        val=h[p].resample('D').max() if p=='O3' else h[p].resample('D').mean()
        d['ind_'+p]=redondear(val,3 if p=='O3' else 0)
        d.loc[n<18,'ind_'+p]=np.nan
        d['k_'+p]=categoria(d['ind_'+p],p)
    d['k_global']=d[['k_PM10','k_PM2.5','k_O3']].max(axis=1)
    d['dominante']=d.apply(lambda r:'/'.join(p for p in LIMITS if pd.notna(r['k_'+p]) and r['k_'+p]==r.k_global) or 'ND',axis=1)
    for v in ['ET','RH','WS','WD','PP']:
        n=h[v].resample('D').count()
        d['n_'+v]=n
        val=h[v].resample('D').sum(min_count=1) if v=='PP' else h[v].resample('D').mean()
        d[v]=val.where(n>=18)
    d['max_NC_PM10']=h.NC_PM10.resample('D').max()
    d['horas_extremas']=h.k_global.eq(4).resample('D').sum()
    d['anio']=d.index.year;d['mes']=d.index.month
    annual=[];monthly=[]
    for y,g in h.groupby(h.index.year):
        dy=d[d.anio==y]
        row={'anio':int(y),'horas':len(g),'PM10_cobertura':g.PM10.count()/len(g)*100,
             'PM25_cobertura':g['PM2.5'].count()/len(g)*100,'O3_cobertura':g.O3.count()/len(g)*100,
             'PM10_media_horaria':g.PM10.mean(),'PM10_mediana_horaria':g.PM10.median(),
             'PM10_media_diaria':dy.ind_PM10.mean(),'PM10_mediana_diaria':dy.ind_PM10.median(),
             'PM25_media_diaria':dy['ind_PM2.5'].mean(),'O3_media_max_diario':dy.ind_O3.mean(),
             'PM10_dias_validos':int(dy.ind_PM10.count()),'PM25_dias_validos':int(dy['ind_PM2.5'].count()),
             'dias':len(dy),'dias_global_validos':int(dy.k_global.count()),'dias_sin_categoria':int(dy.k_global.isna().sum()),
             'dias_favorables':int(dy.k_global.le(1).sum()),'dias_muy_o_peor':int(dy.k_global.ge(3).sum()),
             'horas_extremas':int(g.k_global.eq(4).sum()),'PM10_max':g.PM10.max()}
        month_ok=0
        for mo,gm in g.groupby(g.index.month):
            dm=dy[dy.mes==mo];days=len(dm)
            sufficient=int(dm.ind_PM10.count())>=int(np.ceil(.75*days))
            month_ok+=int(sufficient)
            mr={'anio':int(y),'mes':int(mo),'dias':days,'PM10_n':int(dm.ind_PM10.count()),
                'PM10_suficiente':bool(sufficient),'PM10_media':dm.ind_PM10.mean(),'PM10_mediana':dm.ind_PM10.median(),
                'PM25_media':dm['ind_PM2.5'].mean(),'PM25_n':int(dm['ind_PM2.5'].count()),'O3_media':dm.ind_O3.mean(),
                'horas_extremas':int(gm.k_global.eq(4).sum()),'dias_favorables':int(dm.k_global.le(1).sum())}
            for v in ['PM10','PM2.5','O3','ET','RH','WS']:
                mr['cob_'+v]=gm[v].count()/len(gm)*100
            monthly.append(mr)
        row['meses_suficientes']=month_ok
        row['comparable']=row['PM10_cobertura']>=75 and month_ok>=9
        row['categorias_dias']=[int(dy.k_global.eq(k).sum()) for k in range(5)]
        row['categorias_PM10']=[int(dy.k_PM10.eq(k).sum()) for k in range(5)]
        annual.append(row)
    ann=pd.DataFrame(annual);mm=pd.DataFrame(monthly)
    comparable=ann[ann.comparable]
    trend=None
    if len(comparable)>=5:
        slope,intercept,lo,hi=stats.theilslopes(comparable.PM10_mediana_diaria,comparable.anio,.95)
        trend={'metrica':'Mediana anual de los promedios diarios PM10','pendiente_por_anio':slope,
               'anios_incluidos':comparable.anio.tolist(),'n':len(comparable),
               'nota':'Pendiente descriptiva robusta de Theil-Sen; no demuestra causalidad ni una tendencia monótona.'}
    # Matched-day Spearman association per year (both daily variables ≥18 records).
    corr=[]
    for y,dy in d.groupby('anio'):
        for v in ['ET','RH','WS']:
            joint=dy[['ind_PM10',v]].dropna()
            rho=stats.spearmanr(joint.ind_PM10,joint[v]).statistic if len(joint)>=30 and joint[v].nunique()>1 else None
            corr.append({'anio':int(y),'variable':v,'n':len(joint),'rho':rho})
    # Common meteorology coverage and matched hours; no causal identification.
    profiles=[]
    for (y,hour),g in h.groupby([h.index.year,h.index.hour]):
        profiles.append({'anio':int(y),'hora':int(hour),'PM10':g.PM10.mean(),'PM25':g['PM2.5'].mean(),'O3':g.O3.mean(),'n_PM10':int(g.PM10.count())})
    # Descriptive season summary, requiring sufficient monthly coverage.
    seasons=[]
    for y in sorted(d.anio.unique()):
        for name,mo in [('Seca',[11,12,1,2,3,4,5]),('Lluvias',[6,7,8,9,10])]:
            dy=d[(d.anio==y)&d.mes.isin(mo)]
            seasons.append({'anio':int(y),'temporada':name,'PM10_media':dy.ind_PM10.mean(),'n':int(dy.ind_PM10.count()),'dias':len(dy)})
    # Longest raw PM10 gap (an empty record is not a zero).
    missing=h.PM10.isna()
    groups=missing.ne(missing.shift()).cumsum()
    gaps=[]
    for _,g in h[missing].groupby(groups[missing]):
        gaps.append({'desde':str(g.index.min()),'hasta':str(g.index.max()),'horas':len(g)})
    gaps=sorted(gaps,key=lambda x:x['horas'],reverse=True)[:10]
    top=d[['ind_PM10','ind_PM2.5','ind_O3','k_global','horas_extremas']].sort_values('ind_PM10',ascending=False).head(12)
    # Fully documented reduced-scope global index: PM10/PM2.5/O3 only.
    summary={'periodo':'2014–2024','estacion':'PIN','categorias':CATS,'colores_norma':COLORS,
             'cortes_comunes':LIMITS,'anual':annual,'mensual':monthly,'tendencia':trend,
             'correlaciones':corr,'perfiles_horarios':profiles,'temporadas':seasons,
             'mayores_huecos_PM10':gaps,'dias_mayor_PM10':records(top),
             'alcance_global':'Peor categoría disponible entre PM10, PM2.5 y O3; índice parcial, no oficial completo.',
             'metodo':'Cortes de 2026 comunes a todos los años; comparación retrospectiva. Redondeo final convencional, no bancario.'}
    mar=d.loc['2024-03']
    summary['sprint1_recalculado']={'dias_mala':int(mar.k_global.eq(2).sum()),'dias_muy_mala':int(mar.k_global.eq(3).sum()),'horas_extremas':int(h.loc['2024-03'].k_global.eq(4).sum()),'dias_PM25_validos':int(mar['ind_PM2.5'].count())}
    h.to_csv(BASE/'data/processed/pin_indicadores.csv',encoding='utf-8',float_format='%.8g')
    d.to_csv(out/'diario.csv',encoding='utf-8',float_format='%.8g')
    ann.to_csv(out/'anual.csv',index=False)
    mm.to_csv(out/'mensual.csv',index=False)
    pd.DataFrame(corr).to_csv(out/'correlaciones.csv',index=False)
    guardar_json(summary,out/'historico.json')
    print(ann[['anio','PM10_cobertura','PM10_media_horaria','PM10_mediana_diaria','comparable','meses_suficientes']].to_string(index=False),flush=True)
    print('Tendencia',trend,flush=True);print('Marzo',summary['sprint1_recalculado'],flush=True)
if __name__=='__main__':main()
