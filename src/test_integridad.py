"""Pruebas de integridad normativa y prevención de fuga temporal."""
import unittest
import numpy as np
import pandas as pd
from analizar import redondear,categoria,nowcast
from modelo import crear_variables
class Integridad(unittest.TestCase):
 def test_redondeo(self):
  self.assertEqual(redondear(78.5),79);self.assertEqual(redondear(.0955,3),.096)
 def test_cortes(self):
  np.testing.assert_array_equal(categoria([45,50,51],'PM10'),[0,1,2])
 def test_nowcast_constante(self):self.assertEqual(nowcast([100]*12,.714)[-1],71)
 def test_nowcast_ausencias(self):
  self.assertEqual(nowcast([60,np.nan,120],.714)[-1],77)
  self.assertTrue(np.isnan(nowcast([np.nan,np.nan,120],.714)[-1]))
 def test_no_fuga(self):
  h=pd.DataFrame({'PM10':np.arange(300.)},index=pd.date_range('2020-01-01',periods=300,freq='h'))
  a=crear_variables(h,[]);h.iloc[201:]=9999;b=crear_variables(h,[])
  pd.testing.assert_frame_equal(a.iloc[:201],b.iloc[:201])
 def test_malla(self):
  h=pd.DataFrame({'PM10':[1.,2.]},index=pd.to_datetime(['2020-01-01','2020-01-03']))
  with self.assertRaises(ValueError):crear_variables(h,[])
if __name__=='__main__':unittest.main()
