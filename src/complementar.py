"""Relaciones entre contaminantes y resumen anual de PM2.5 y O3."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from scipy.stats import spearmanr
from visualizar import save,blue,gray
from analizar import guardar_json
import matplotlib.pyplot as plt
B=Path(__file__).resolve().parents[1];D=B/'data/resultados'
def main():
 h=json.loads((D/'historico.json').read_text());a=pd.DataFrame(h['anual']);d=pd.read_csv(D/'diario.csv')
 rows=[]
 for period,g in [('2014–2024',d),('2023–2024',d[d.anio>=2023])]:
  for x,y in [('PM10','PM2.5'),('PM10','O3'),('PM2.5','O3')]:
   z=g[['ind_'+x,'ind_'+y]].dropna();rho=float(spearmanr(z.iloc[:,0],z.iloc[:,1]).statistic) if len(z)>=30 else None
   rows.append({'periodo':period,'x':x,'y':y,'n':len(z),'rho':rho})
 guardar_json(rows,D/'correlaciones_contaminantes.json');guardar_json(rows,B/'static/datos/correlaciones_contaminantes.json')
 fig,axes=plt.subplots(1,2,figsize=(9,3.5))
 for ax,field,cover,label in [(axes[0],'PM25_media_diaria','PM25_cobertura','Media diaria PM2.5 (µg/m³)'),(axes[1],'O3_media_max_diario','O3_cobertura','Media de máximos diarios O₃ (ppm)')]:
  ax.plot(a.anio,a[field],'--',color=gray,lw=1);ok=a[cover]>=75
  ax.scatter(a.loc[ok,'anio'],a.loc[ok,field],color=blue,s=30,label='Cobertura horaria ≥75 %')
  ax.scatter(a.loc[~ok,'anio'],a.loc[~ok,field],facecolors='white',edgecolors=gray,s=35,label='Cobertura horaria <75 %')
  ax.set(ylabel=label,xticks=[2014,2016,2018,2020,2022,2024]);ax.grid(axis='y',alpha=.15)
 axes[0].legend(fontsize=8.5);save(fig,'otros_contaminantes');print(rows)
if __name__=='__main__':main()
