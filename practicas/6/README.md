# Práctica 6: mensajería instantánea con XMPP

Prosody, Pidgin y un bot Python con eco, estados de escritura y calculadora. [Memoria](memoria/memoria.md) · [PDF](memoria/memoria.pdf).

La prueba local usa el dominio XMPP `ingserv99`. La dirección de transporte de la VM durante su realización fue `10.38.6.254`. Los JID mantienen el dominio aunque cambie la IP.

## Preparación en Ubuntu

Desde `practicas/6`, con Docker y Python 3 disponibles:

```bash
python3 preparar_prosody.py
bash prosody/lanza-prosody.sh
python3 crear_usuarios.py
python3 -m venv ~/xmppenv
~/xmppenv/bin/pip install wheel -r prosody/bot/requirements.txt
```

Se utiliza la imagen del guion, `unclev/prosody-docker-extended:0.10`. Se crea la red `pruebas` si falta, se generan certificados locales y se publican las conexiones de clientes en 5222. El nombre `prosody` y ese puerto deben estar libres. Los scripts fallan si ya existe un contenedor con ese nombre. Para recrearlo: `docker stop prosody`, esperar a que desaparezca de `docker ps -a` y volver a ejecutar el script. El arranque espera hasta tres minutos a que Prosody escuche: esta imagen descarga módulos antes de iniciar el servicio.

Las cuentas de prueba son `uo293890@ingserv99`, `companero@ingserv99` y `bot@ingserv99`. Sus claves aleatorias se guardan únicamente en `.cache/usuarios.json` y `.cache/bot.env`, con permisos 600. El creador se niega a sobrescribir unas credenciales existentes. Conserva tanto esa carpeta privada como `prosody/data` si quieres mantener tus cuentas.

## Pidgin

Configura una cuenta XMPP con el usuario `uo293890`, dominio `ingserv99`, recurso `windows` y la clave local. En Avanzadas, selecciona TLS obligatorio, puerto 5222 y «Conectar con el servidor» igual a la IP de Ubuntu. La parte de dominio del JID sigue siendo `ingserv99`.

El certificado autofirmado está en `prosody/etc/prosody/certs/ingserv99.crt`. Solo se debe confiar en el certificado generado para este servidor, tras comprobar su huella. No se desactiva TLS. Pidgin Portable se mantiene fuera del repositorio, con un perfil dedicado a esta práctica.

Añade `companero@ingserv99` y `bot@ingserv99` como contactos y autoriza las suscripciones de presencia. La cuenta `companero` pertenece al mismo laboratorio y puede manejarse con un segundo cliente; no representa a una persona externa. Activa Herramientas → Complementos → XMPP Console y abre la consola para observar las stanzas después de iniciar sesión.

## Bot en Python

```bash
export CLAVEBOT='clave local del bot'
~/xmppenv/bin/python prosody/bot/bot_sencillo.py --modo inicial
~/xmppenv/bin/python prosody/bot/bot_sencillo.py --modo eco
~/xmppenv/bin/python prosody/bot/bot_sencillo.py --modo calculadora
```

Si falta `CLAVEBOT`, el script solicita la clave sin mostrarla. También admite `--jid`, `--servidor`, `--puerto` y `--certificado`. Las contraseñas no se escriben en el código. Finaliza con Ctrl+C.

El modo inicial solo imprime los mensajes. El modo eco devuelve `¿mensaje?`. La calculadora reconoce mensajes que empiezan por `=`, por ejemplo `=2**10`, y utiliza un analizador aritmético limitado. No ejecuta `eval`, nombres, llamadas o atributos. Los mensajes de otros tipos y los chatstates sin cuerpo no generan eco. Las respuestas incluyen `active` y se dirigen al recurso que originó el mensaje.

## Bot en Docker (apartado opcional)

```bash
docker build -t is6-bot:1.0 prosody/bot
bash prosody/lanza-bot.sh
docker logs -f bot-xmpp
```

El bot se conecta al nombre Docker `prosody`, pero valida el dominio XMPP `ingserv99` del certificado. Solo monta el certificado público, en modo lectura; la clave privada del servidor permanece fuera del contenedor del bot. `CLAVEBOT` se obtiene del archivo privado `.cache/bot.env`.

## Pruebas reproducibles

```bash
~/xmppenv/bin/python -m unittest discover -s prosody/bot
~/xmppenv/bin/python verificar_xmpp.py
~/xmppenv/bin/python cliente_companero.py
```

El verificador abre tres conexiones XMPP reales, comprueba TLS, suscripción `both`, presencia, mensajes, chatstates, XHTML-IM y el bot. Registra únicamente stanzas `iq`, `presence` y `message`; excluye la autenticación. Requiere las credenciales locales creadas anteriormente y actualiza las evidencias de la ejecución.

El último programa es un cliente auxiliar local que permite conversar desde Pidgin. Finaliza con Ctrl+C.

## Federación pública

Se crearon dos cuentas propias, `uo293890_is6@xmpp.jp` y `uo293890_is6@jabber.hot-chilli.net`, y se comprobó el intercambio en ambos sentidos, también desde Pidgin. Las conexiones de los dos clientes utilizaron TLSv1.3 con certificado y nombre verificados. Los resultados están en `memoria/evidencias/federacion.json`; las pruebas locales de Prosody se conservan por separado.

Para repetir exclusivamente la prueba de esas cuentas ya registradas:

```bash
~/xmppenv/bin/python verificar_federacion.py
```

Requiere el archivo privado `.cache/cuentas_publicas.json`, un objeto con las claves `xmpp.jp` y `jabber.hot-chilli.net`. Cada entrada contiene `jid` y `clave` de una cuenta propia de ese proveedor. Ese archivo está excluido de Git y debe tener permisos 600. El verificador no crea cuentas y actualiza las evidencias de la federación. No utiliza el certificado autofirmado local: utiliza las CA del sistema.

## Archivos

`prosody/etc/prosody/prosody.cfg.lua` es la configuración del servidor. La configuración inicial se conserva como evidencia para comparar el cambio de `VirtualHost`. `prosody/bot` contiene el programa completado a partir del Python facilitado junto al guion. `memoria` contiene explicaciones, capturas nuevas y resultados reales.

Los datos de cuentas, certificados generados, claves privadas, entornos, paquetes descargados y perfiles de Pidgin se excluyen de Git. Para regenerar el PDF: instala `reportlab` y `Pillow`, y ejecuta `python memoria/generar_pdf.py`.
