import unittest
from calculadora import calcular

class PruebasCalculadora(unittest.TestCase):
    def test_operaciones_y_precedencia(self):
        for entrada,esperado in [('2**10',1024),('2+3*4',14),('-(3+4)/2',-3.5),('9//2',4),('7%3',1)]:
            with self.subTest(entrada=entrada):self.assertEqual(calcular(entrada),esperado)
    def test_sin_ejecucion_de_codigo_y_con_limites(self):
        for entrada in ["__import__('os').environ",'2**1000000','[0]*10000000','1/0','9**9**9','1e309','True','(1).__class__','2**(3+1000)']:
            with self.subTest(entrada=entrada),self.assertRaises(ValueError):calcular(entrada)

if __name__=='__main__':unittest.main()
