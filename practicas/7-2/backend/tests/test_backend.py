"""Pruebas aisladas: el transporte FCM esta simulado, no demuestra entrega real."""
import os
os.environ['DATABASE_URI'] = 'sqlite://'
import unittest
from unittest.mock import patch, Mock
from app import create_app, db, fcm
from app.models import Amigo, get_all_devices


class BackendTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app('production')
        self.app.config['TESTING'] = True
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        db.session.add(Amigo(id=1, name='Alumno', lati='43', longi='-5', device='token-prueba'))
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove(); db.drop_all(); self.ctx.pop()

    def test_api_coordenadas_y_notificacion_despues_commit(self):
        def observar(tokens, body):
            self.assertEqual(db.session.get(Amigo, 1).lati, '48.8583')
            self.assertEqual(tokens, ['token-prueba'])
        with patch.object(fcm, 'notificar_amigos', side_effect=observar) as enviar:
            r = self.client.put('/api/amigo/1', json={'lati': '48.8583', 'longi': '2.2944'})
        self.assertEqual(r.status_code, 200); enviar.assert_called_once()

    def test_actualizar_token_no_crea_bucle_de_avisos(self):
        with patch.object(fcm, 'notificar_amigos') as enviar:
            r = self.client.put('/api/amigo/1', json={'device': 'nuevo-token-prueba'})
        self.assertEqual(r.status_code, 200); enviar.assert_not_called()
        self.assertEqual(get_all_devices(), ['nuevo-token-prueba'])

    def test_peticion_invalida_no_escribe_ni_notifica(self):
        with patch.object(fcm, 'notificar_amigos') as enviar:
            r = self.client.put('/api/amigo/1', json={'lati': 48.0})
        self.assertEqual(r.status_code, 422); enviar.assert_not_called()
        self.assertEqual(db.session.get(Amigo, 1).lati, '43')

    def test_alta_baja_y_nombres(self):
        with patch.object(fcm, 'notificar_amigos') as enviar:
            r = self.client.post('/api/amigos', json={'name': 'Ana', 'lati': '48', 'longi': '2'})
            aid = r.json['id']
            self.assertEqual(self.client.get('/api/amigo/byName/Ana').json['id'], aid)
            self.assertEqual(self.client.delete(f'/api/amigo/{aid}').status_code, 204)
        self.assertEqual(enviar.call_count, 2)

    def test_html_conserva_token_oculto_y_notifica(self):
        with patch.object(fcm, 'notificar_amigos') as enviar:
            r = self.client.post('/html/save_amigo', data={'id': '1', 'name': 'Alumno', 'lati': '44', 'longi': '-6', 'device': ''})
        self.assertEqual(r.status_code, 302); enviar.assert_called_once()
        self.assertEqual(db.session.get(Amigo, 1).device, 'token-prueba')
        self.assertNotIn(b'token-prueba', self.client.get('/html/amigos').data)
        self.assertNotIn(b'token-prueba', self.client.get('/html/edit_amigo/1').data)

    def test_tokens_no_vacios_y_sin_duplicados(self):
        db.session.add_all([Amigo(name='A', device=''), Amigo(name='B', device=None),
                            Amigo(name='C', device='token-prueba'), Amigo(name='D', device='  ')])
        db.session.commit()
        self.assertEqual(get_all_devices(), ['token-prueba'])


class FcmTest(unittest.TestCase):
    def test_sin_credenciales_no_se_envia(self):
        with patch.object(fcm, 'cred', None), patch.object(fcm.messaging, 'send_each_for_multicast') as enviar:
            self.assertEqual(fcm.notificar_amigos(['prueba'], 'cambio')['estado'], 'omitido')
            enviar.assert_not_called()

    def test_lotes_500_y_deduplicacion(self):
        def transporte(message, **kwargs):
            return Mock(success_count=len(message.tokens), failure_count=0)
        with patch.object(fcm, 'cred', object()), patch.object(fcm, 'firebase_app', object()), \
             patch.object(fcm.messaging, 'send_each_for_multicast', side_effect=transporte) as enviar:
            result = fcm.notificar_amigos([f't{i}' for i in range(501)] + ['t0', '', None], 'cambio')
        self.assertEqual(result['correctos'], 501)
        self.assertEqual([len(c.args[0].tokens) for c in enviar.call_args_list], [500, 1])

    def test_fallo_fcm_no_rompe_la_funcion(self):
        with patch.object(fcm, 'cred', object()), patch.object(fcm, 'firebase_app', object()), \
             patch.object(fcm.messaging, 'send_each_for_multicast', side_effect=ConnectionError):
            self.assertEqual(fcm.notificar_amigos(['prueba'], 'cambio')['fallidos'], 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
