"""Figuras, datos ligeros y recursos autocontenidos del dashboard."""
from pathlib import Path
import json,shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from analizar import guardar_json,CATS,COLORS
B=Path(__file__).resolve().parents[1];D=B/'data/resultados';F=B/'static/figuras';F.mkdir(parents=True,exist_ok=True)
blue='#264F73';gray='#737D85';light='#BDCEDB';cmap=LinearSegmentedColormap.from_list('azules',['#F0F3F5','#9DB7CC','#264F73'])
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'axes.titlesize':12.5,'axes.labelsize':10.5,'legend.fontsize':9.5,'xtick.labelsize':9.5,'ytick.labelsize':9.5,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
def save(fig,name):
 fig.tight_layout(pad=1.5);fig.savefig(F/(name+'.png'),dpi=160,facecolor='white');fig.savefig(F/(name+'.svg'),facecolor='white');plt.close(fig)
def main():
 h=json.loads((D/'historico.json').read_text());m=json.loads((D/'modelo_resumen.json').read_text())
 a=pd.DataFrame(h['anual']);mo=pd.DataFrame(h['mensual']);day=pd.read_csv(D/'diario.csv',parse_dates=['Fecha']);pred=pd.read_csv(D/'predicciones_prueba.csv',parse_dates=['origen']);met=pd.read_csv(D/'metricas.csv')
 coverage=pd.read_csv(B/'data/processed/cobertura_anual.csv');print('coverage cols',coverage.columns.tolist())
 # Derive the displayed coverage directly from the cleaned hourly grid.
 hourly=pd.read_csv(B/'data/processed/pin_horario.csv',parse_dates=['Fecha'])
 cov=hourly.groupby(hourly.Fecha.dt.year)[['PM10','PM2.5','O3','ET','RH','WS']].agg(lambda x:x.notna().mean()*100)
 fig,ax=plt.subplots(figsize=(9,4));im=ax.imshow(cov.T,vmin=0,vmax=100,cmap=cmap,aspect='auto');ax.set_xticks(range(11),cov.index);ax.set_yticks(range(6),['PM10','PM2.5','O₃','Temperatura','Humedad','Viento'])
 for i in range(6):
  for j in range(11):ax.text(j,i,f'{cov.iloc[j,i]:.0f}%',ha='center',va='center',color='white' if cov.iloc[j,i]>65 else '#233443',fontsize=9.5)
 fig.colorbar(im,ax=ax,label='Horas con dato utilizable (%)',shrink=.75);save(fig,'cobertura')
 fig,ax=plt.subplots(figsize=(9,3.5));ok=a.comparable
 ax.plot(a.anio,a.PM10_mediana_diaria,'--',color=gray,lw=1,label='Trayectoria descriptiva con registros disponibles')
 ax.scatter(a.loc[ok,'anio'],a.loc[ok,'PM10_mediana_diaria'],color=blue,s=42,label='Año con cobertura suficiente')
 ax.scatter(a.loc[~ok,'anio'],a.loc[~ok,'PM10_mediana_diaria'],facecolors='white',edgecolors=gray,s=50,label='Cobertura insuficiente')
 ax.set(xticks=a.anio,ylabel='Mediana de promedios diarios PM10 (µg/m³)',ylim=(0,125));ax.legend(loc='upper left',ncol=1);ax.grid(axis='y',alpha=.15);save(fig,'tendencia')
 mat=mo.pivot(index='anio',columns='mes',values='PM10_media').copy();eligible=mo.pivot(index='anio',columns='mes',values='PM10_suficiente');mat=mat.where(eligible)
 fig,ax=plt.subplots(figsize=(9,4.6));im=ax.imshow(mat,cmap=cmap,aspect='auto',vmin=0,vmax=180)
 ax.set_xticks(range(12),['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']);ax.set_yticks(range(11),mat.index)
 for i in range(11):
  for j in range(12):
   v=mat.iloc[i,j];ax.text(j,i,'ND' if pd.isna(v) else f'{v:.0f}',ha='center',va='center',fontsize=9,color='white' if pd.notna(v) and v>110 else '#253C50')
 fig.colorbar(im,ax=ax,label='Media de promedios diarios PM10 (µg/m³)',shrink=.8);save(fig,'mensual')
 fig,ax=plt.subplots(figsize=(9,3.6));vals=[day.loc[(day.mes==i)&day.anio.isin(a.loc[ok,'anio']),'ind_PM10'].dropna() for i in range(1,13)]
 bp=ax.boxplot(vals,patch_artist=True,showfliers=False,tick_labels=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'],medianprops={'color':blue,'linewidth':1.6})
 for p in bp['boxes']:p.set(facecolor='#DCE5EB',edgecolor=gray)
 ax.set_ylabel('Promedio diario PM10 (µg/m³)');ax.grid(axis='y',alpha=.15);save(fig,'estacional')
 fig,ax=plt.subplots(figsize=(9,3.6));left=np.zeros(len(a))
 for k,(cat,color) in enumerate(zip(CATS,COLORS)):
  v=np.array([x[k]/days*100 for x,days in zip(a.categorias_PM10,a.dias)]);ax.barh(a.anio,v,left=left,color=color,edgecolor='white',height=.7,label=cat);left+=v
 ax.barh(a.anio,100-left,left=left,color='#E5E8EB',hatch='//',height=.7,label='Sin promedio diario suficiente');ax.set(xlim=(0,100),xlabel='Porcentaje de días del calendario',yticks=a.anio);ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.19),frameon=False);save(fig,'categorias')
 fig,axes=plt.subplots(1,2,figsize=(9,3.4));profiles=pd.DataFrame(h['perfiles_horarios'])
 for y,col,style in [(2023,gray,'--'),(2024,blue,'-')]:
  q=mo[mo.anio==y];axes[0].plot(q.mes,q.PM10_media,style,color=col,marker='o',ms=3,label=str(y))
  q=profiles[profiles.anio==y];axes[1].plot(q.hora,q.PM10,style,color=col,label=str(y))
 axes[0].set(xlabel='Mes',ylabel='Media de promedios diarios PM10 (µg/m³)',xticks=range(1,13));axes[1].set(xlabel='Hora registrada',ylabel='Media horaria PM10 (µg/m³)',xticks=range(0,24,3))
 for ax in axes:ax.legend();ax.grid(alpha=.15)
 save(fig,'comparacion')
 c=pd.DataFrame(h['correlaciones']);matc=c.pivot(index='variable',columns='anio',values='rho').reindex(['ET','RH','WS'])
 fig,ax=plt.subplots(figsize=(9,3));im=ax.imshow(matc,cmap=cmap,aspect='auto',vmin=-1,vmax=1);ax.set_xticks(range(11),matc.columns);ax.set_yticks(range(3),['Temperatura','Humedad','Viento'])
 for i,v in enumerate(matc.index):
  for j,y in enumerate(matc.columns):
   row=c[(c.variable==v)&(c.anio==y)].iloc[0];rho=row.rho;ax.text(j,i,('ND' if pd.isna(rho) else f'{rho:.2f}')+f'\nn={row.n}',ha='center',va='center',fontsize=8.5,color='white' if pd.notna(rho) and rho>.3 else '#263949')
 fig.colorbar(im,ax=ax,label='Correlación de Spearman',shrink=.8);save(fig,'meteorologia')
 fig,axes=plt.subplots(1,3,figsize=(9,3.2))
 for ax,key,label in zip(axes,['MAE','RMSE','R2'],['MAE (µg/m³)','RMSE (µg/m³)','R²']):
  for name,col,style in [('Random Forest',blue,'-'),('Persistencia',gray,'--')]:
   z=met[met.modelo==name];ax.plot(z.horizonte,z[key],style,marker='o',color=col,label=name)
  ax.set(xlabel='Horizonte (horas)',ylabel=label,xticks=[1,2,3]);ax.grid(alpha=.15)
 axes[0].legend();save(fig,'metricas')
 fig,axes=plt.subplots(1,3,figsize=(9,3.2))
 for i,ax in enumerate(axes,1):
  ax.hexbin(pred[f'observado_{i}'],pred[f'predicho_{i}'],gridsize=30,cmap=cmap,mincnt=1,extent=(0,750,0,750));ax.plot([0,750],[0,750],'--',color=gray,lw=1);ax.set(xlabel='Observado (µg/m³)',ylabel='Predicho (µg/m³)',title=f'+{i} hora'+('s' if i>1 else ''),xlim=(0,750),ylim=(0,750))
 save(fig,'observado_predicho')
 fig,axes=plt.subplots(1,2,figsize=(9,3.3));bp=axes[0].boxplot([pred[f'error_{i}'] for i in [1,2,3]],showfliers=False,patch_artist=True,tick_labels=['+1 h','+2 h','+3 h'],medianprops={'color':blue})
 for p in bp['boxes']:p.set(facecolor='#DCE5EB',edgecolor=gray)
 axes[0].axhline(0,color=gray,ls='--');axes[0].set_ylabel('Error predicho − observado (µg/m³)')
 detail=pd.DataFrame(m['errores_por_nivel'])
 for group,col,style in [('PM10 observado >=132',blue,'-'),('PM10 observado <132',gray,'--')]:
  z=detail[detail.grupo==group];axes[1].plot(z.horizonte,z.MAE,style,marker='o',color=col,label=group.replace('PM10 observado','PM10'))
 axes[1].set(xlabel='Horizonte (horas)',ylabel='MAE (µg/m³)',xticks=[1,2,3]);axes[1].legend(fontsize=8.5);save(fig,'errores')
 # Selected by transparent rules: median-error day and largest-error day at +3h, min18 origins.
 gg=pred.assign(dia=pred.origen.dt.floor('D'),abs_error=pred.error_3.abs()).groupby('dia').agg(mae=('abs_error','mean'),n=('abs_error','size'));gg=gg[gg.n>=18].sort_values('mae');chosen=[gg.index[len(gg)//2],gg.mae.idxmax()]
 fig,axes=plt.subplots(2,1,figsize=(9,5.2));windows=[]
 for ax,date in zip(axes,chosen):
  z=pred[pred.origen.dt.floor('D')==date]
  for i,style in [(1,'-'),(2,'--'),(3,':')]:
   t=pd.to_datetime(z[f'fecha_{i}']);ax.plot(t,z[f'predicho_{i}'],style,color=blue,alpha=1 if i==1 else .7,label=f'Predicción +{i} h')
  obs=pd.concat([z[[f'fecha_{i}',f'observado_{i}']].rename(columns={f'fecha_{i}':'fecha',f'observado_{i}':'valor'}) for i in [1,2,3]]).drop_duplicates('fecha').sort_values('fecha');ax.plot(pd.to_datetime(obs.fecha),obs.valor,color=gray,lw=1.5,label='Observado');ax.set(title=f'{date:%d/%m/%Y} · '+('día próximo a la mediana del error' if date==chosen[0] else 'mayor MAE diario a +3 h'),ylabel='PM10 (µg/m³)');ax.legend(ncol=4,fontsize=8.5);ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter('%H:%M'));windows.append(str(date.date()))
 save(fig,'episodios')
 static=B/'static/datos';static.mkdir(exist_ok=True)
 for name in ['historico.json','modelo_resumen.json','predicciones_web.json']:shutil.copyfile(D/name,static/name)
 keep=['Fecha','ind_PM10','ind_PM2.5','ind_O3','k_global','anio','mes']
 guardar_json(day[keep].to_dict('records'),static/'diario.json');guardar_json({'ventanas_evaluacion':windows,'cobertura':cov.reset_index().to_dict('records')},static/'visualizaciones.json')
 print('Figuras listas. Ventanas',windows)
if __name__=='__main__':main()
