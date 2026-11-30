"""Predicción directa multi-salida de PM10 a +1/+2/+3 h.
No usa mediciones futuras como entradas ni división aleatoria.
"""
from pathlib import Path
import json,time,platform
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
import sklearn,joblib
from analizar import guardar_json
BASE=Path(__file__).resolve().parents[1]
def crear_variables(h,meteo):
    if not h.index.is_unique or not h.index.to_series().diff().dropna().eq(pd.Timedelta('1h')).all():raise ValueError('Se requiere malla horaria continua.')
    f=pd.DataFrame(index=h.index)
    for lag in [0,1,2,3,4,5,6,12,24,48,72,168]:
        f[f'PM10_t_menos_{lag}']=h.PM10.shift(lag)
    for win in [3,6,12,24,168]:
        roll=h.PM10.rolling(win,min_periods=max(2,win//2))
        f[f'PM10_media_{win}h']=roll.mean()
        f[f'PM10_std_{win}h']=roll.std()
        f[f'PM10_cob_{win}h']=h.PM10.rolling(win,min_periods=1).count()/win
    f['PM10_cambio_1h']=h.PM10.diff()
    for var,period in [('hora',24),('dia_semana',7),('dia_anio',366)]:
        v={'hora':h.index.hour,'dia_semana':h.index.dayofweek,'dia_anio':h.index.dayofyear}[var]
        f[var+'_sen']=np.sin(2*np.pi*v/period);f[var+'_cos']=np.cos(2*np.pi*v/period)
    for v in meteo:
        f[v+'_actual']=h[v]
        f[v+'_media_3h']=h[v].rolling(3,min_periods=2).mean()
    return f
def metricas(obs,pred,name):
    res=[]
    for i in range(3):
        err=pred[:,i]-obs[:,i]
        res.append({'modelo':name,'horizonte':i+1,'n':len(obs),'MAE':mean_absolute_error(obs[:,i],pred[:,i]),
                    'RMSE':float(np.sqrt(mean_squared_error(obs[:,i],pred[:,i]))),'R2':r2_score(obs[:,i],pred[:,i]),
                    'sesgo':float(err.mean()),'sobreestimacion_pct':float((err>0).mean()*100),'subestimacion_pct':float((err<0).mean()*100)})
    return res
def main():
    out=BASE/'data/resultados';out.mkdir(exist_ok=True,parents=True)
    h=pd.read_csv(BASE/'data/processed/pin_horario.csv',parse_dates=['Fecha']).set_index('Fecha')
    before=h[h.index<'2022-01-01']
    meteo=[v for v in ['ET','RH','WS'] if before[v].notna().mean()>=.75]
    features=crear_variables(h,meteo)
    target=pd.concat({f'y_{i}':h.PM10.shift(-i) for i in [1,2,3]},axis=1)
    known=h.PM10.notna()&h.PM10.rolling(3,min_periods=1).count().ge(2)
    valid=known&target.notna().all(axis=1)
    last_target=h.index+pd.Timedelta('3h')
    train=valid&(last_target<pd.Timestamp('2022-01-01'))
    val=valid&(h.index>=pd.Timestamp('2022-01-01'))&(last_target<pd.Timestamp('2024-01-01'))
    test=valid&(h.index>=pd.Timestamp('2024-01-01'))&(last_target<=pd.Timestamp('2024-12-31 23:00'))
    configs=[{'n_estimators':160,'max_depth':14,'min_samples_leaf':3,'max_features':.8,'max_samples':.85},
             {'n_estimators':160,'max_depth':20,'min_samples_leaf':4,'max_features':.8,'max_samples':.85}]
    comparison=[];models=[]
    print('Muestras',int(train.sum()),int(val.sum()),int(test.sum()),'meteo',meteo,'features',len(features.columns),flush=True)
    for ix,params in enumerate(configs):
        tic=time.perf_counter()
        model=Pipeline([('imputar',SimpleImputer(strategy='median',add_indicator=True)),
                        ('bosque',RandomForestRegressor(**params,random_state=42,n_jobs=4))])
        model.fit(features.loc[train],target.loc[train])
        pv=model.predict(features.loc[val])
        met=metricas(target.loc[val].values,pv,f'RF_config_{ix+1}')
        avg=float(np.mean([m['RMSE'] for m in met]))
        comparison.append({'config':ix+1,'parametros':params,'RMSE_promedio_validacion':avg,'metricas':met,'segundos':time.perf_counter()-tic})
        models.append((model,pv))
        print('Validación',ix+1,avg,comparison[-1]['segundos'],flush=True)
    best=min(range(len(configs)),key=lambda i:comparison[i]['RMSE_promedio_validacion'])
    pv=models[best][1]
    # Empirical error widths from the old validation period, not from test.
    q=np.quantile(np.abs(pv-target.loc[val].values),.9,axis=0)
    del models
    final=Pipeline([('imputar',SimpleImputer(strategy='median',add_indicator=True)),
                    ('bosque',RandomForestRegressor(**configs[best],random_state=42,n_jobs=4))])
    development=train|val
    # Boundary-origin labels that cross 2022 remain excluded in this final
    # refit too, so reported sample definitions remain exactly reproducible.
    tic=time.perf_counter();final.fit(features.loc[development],target.loc[development])
    pred=final.predict(features.loc[test]);truth=target.loc[test].values
    persistence=np.repeat(h.loc[test,'PM10'].values[:,None],3,axis=1)
    metrics=metricas(truth,pred,'Random Forest')+metricas(truth,persistence,'Persistencia')
    pd.DataFrame(metrics).to_csv(out/'metricas.csv',index=False)
    forecasts=[]
    for j,t in enumerate(h.index[test]):
        row={'origen':str(t),'actual':float(h.loc[t,'PM10'])}
        for k in range(3):
            row[f'fecha_{k+1}']=str(t+pd.Timedelta(hours=k+1))
            row[f'observado_{k+1}']=float(truth[j,k]);row[f'predicho_{k+1}']=float(pred[j,k])
            row[f'persistencia_{k+1}']=float(persistence[j,k]);row[f'error_{k+1}']=float(pred[j,k]-truth[j,k])
        forecasts.append(row)
    pd.DataFrame(forecasts).to_csv(out/'predicciones_prueba.csv',index=False,float_format='%.6f')
    # Prospective demo at the last real available origin, with no truth claim.
    last=h.index[known][-1]
    future=final.predict(features.loc[[last]])[0]
    future_rows=[{'horizonte':i+1,'fecha':str(last+pd.Timedelta(hours=i+1)),'prediccion':float(future[i]),
                 'banda_inferior':float(max(0,future[i]-q[i])),'banda_superior':float(future[i]+q[i])} for i in range(3)]
    fi=final.named_steps['bosque'].feature_importances_
    fn=final.named_steps['imputar'].get_feature_names_out(features.columns)
    importance=sorted([{'variable':str(n),'importancia':float(v)} for n,v in zip(fn,fi)],key=lambda z:z['importancia'],reverse=True)
    details=[]
    for i in range(3):
        err=pred[:,i]-truth[:,i]
        for name,mask in [('Todas',np.ones(len(truth),bool)),('PM10 observado >=132',truth[:,i]>=132),('PM10 observado <132',truth[:,i]<132)]:
            if mask.sum()<2:continue
            details.append({'horizonte':i+1,'grupo':name,'n':int(mask.sum()),'MAE':float(np.abs(err[mask]).mean()),
                            'RMSE':float(np.sqrt((err[mask]**2).mean())),'sesgo':float(err[mask].mean())})
    pd.DataFrame(details).to_csv(out/'errores_por_nivel.csv',index=False)
    improvement=[100*(metrics[i+3]['RMSE']-metrics[i]['RMSE'])/metrics[i+3]['RMSE'] for i in range(3)]
    summary={'contaminante':'PM10','unidad':'µg/m³','tipo_objetivo':'Concentración horaria observada sin redondear; no es NowCast.',
             'modelo':'Random Forest de regresión multi-salida','configuracion_seleccionada':configs[best],
             'seleccion':'Menor media de RMSE de los tres horizontes en 2022–2023, sin consultar 2024.',
             'periodos':{'entrenamiento_inicial':'2014–2021','validacion':'2022–2023','reentrenamiento_final':'2014–2023','prueba':'2024'},
             'muestras':{'entrenamiento':int(train.sum()),'validacion':int(val.sum()),'reentrenamiento':int(development.sum()),'prueba':int(test.sum())},
             'n_variables':len(features.columns),'variables':list(features.columns),'meteorologia':meteo,
             'seleccion_meteorologia':'Cobertura >=75% en entrenamiento 2014–2021, tras control de calidad.',
             'evaluacion':'Orígenes con PM10 actual, al menos 2 de las últimas 3 horas y tres objetivos horarios observados. Mismos casos para ambos modelos.',
             'estrategia':'Tres salidas directas desde el mismo origen; en prueba se incorporan observaciones reales solo cuando ya son pasado de un nuevo origen.',
             'configuraciones_validacion':comparison,'metricas':metrics,'mejora_RMSE_pct':improvement,
             'importancias':importance[:15],'errores_por_nivel':details,'banda_error_90_validacion':q.tolist(),
             'cobertura_banda_prueba_pct':[float((np.abs(pred[:,i]-truth[:,i])<=q[i]).mean()*100) for i in range(3)],
             'banda_nota':'Rango empírico de error absoluto percentil 90 de validación; no es garantía probabilística.',
             'ultima_proyeccion':{'origen':str(last),'PM10_observado':float(h.loc[last,'PM10']),'predicciones':future_rows,
                                 'nota':'Demostración retrospectiva desde el último dato de 2024. No es pronóstico del día actual; todavía sin valores observados en el archivo para estas horas.'},
             'versiones':{'python':platform.python_version(),'sklearn':sklearn.__version__,'numpy':np.__version__,'pandas':pd.__version__},
             'tiempo_reentrenamiento_s':time.perf_counter()-tic}
    guardar_json(summary,out/'modelo_resumen.json')
    guardar_json(forecasts,out/'predicciones_web.json')
    joblib.dump({'pipeline':final,'variables':list(features.columns),'meteorologia':meteo,'entrenado_hasta':'2023-12-31','resumen':summary},BASE/'models/pm10_random_forest.joblib',compress=3)
    print(pd.DataFrame(metrics).to_string(index=False),flush=True)
    print('Mejora RMSE %',improvement,flush=True)
    print('Proyección',summary['ultima_proyeccion'],flush=True)
if __name__=='__main__':main()
