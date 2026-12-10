# Mensajería instantánea con XMPP

**Ingeniería de Servicios · Práctica 6**

**Alumno:** uo293890

**Fecha de ejecución:** 10 de diciembre de 2026

**Repositorio:** https://github.com/uo293890/IS-202627-01

Esta práctica despliega un servidor Prosody, conecta clientes XMPP y estudia los mensajes XML que intercambian. Se completa el Python proporcionado con el guion para construir un bot con eco, notificaciones de escritura y una calculadora. También se realiza el despliegue opcional del bot en Docker.

Las capturas proceden de Pidgin Portable y de los registros reales de las dos cuentas públicas creadas para el laboratorio. Las comprobaciones automáticas abren conexiones XMPP reales; sus resultados y las stanzas recibidas se conservan en `evidencias/`.

| Apartado del guion | Trabajo realizado |
| --- | --- |
| Ejercicio 1 | Prosody 0.10, dominio, volúmenes, certificado y usuarios |
| Ejercicios 2 y 3 | Pidgin, roster, suscripción mutua y chat local |
| Ejercicio 4 | Dos proveedores públicos y chat federado en ambos sentidos |
| Ejercicio 5 y experimentos | Consola XML, presencia, ping, escritura y formato |
| Ejercicios 6 a 9 | Bot inicial, eco, chatstates y calculadora |
| Apartado opcional | Imagen Docker y ejecución del bot en la red pruebas |

Para realizar las pruebas sin depender de un compañero, se utilizan dos cuentas de laboratorio propias. Esta sustitución permite comprobar los dos extremos del protocolo sin atribuir la conversación a otra persona.

## 1. Entorno y arquitectura

El servidor se ejecuta en la VM Ubuntu de VirtualBox. Pidgin está en Windows y se conecta al puerto 5222 publicado por Docker en Ubuntu. El bot en Docker usa la red `pruebas` para llegar al contenedor `prosody`.

| Elemento | Valor utilizado |
| --- | --- |
| VM | IngenieriaServicios, equipo is-99 |
| Sistema de la VM | Ubuntu 24.04.5 LTS |
| IP de Ubuntu durante la práctica | 10.38.6.254 |
| Dominio XMPP local | ingserv99 |
| Docker | 29.10.0, build fdd4b8e |
| Imagen del guion | unclev/prosody-docker-extended:0.10 |
| Prosody observado | 0.10 nightly build 500, revisión 7e053c022782 |
| Python de Ubuntu / Slixmpp | 3.12.3 / 1.8.6 |
| Cliente Windows | Pidgin Portable 2.14.14 |

Un JID identifica una cuenta, por ejemplo `uo293890@ingserv99`. El full JID añade un recurso: `uo293890@ingserv99/windows`. Así se distingue una sesión de Windows de otra sesión de pruebas del mismo usuario. El bare JID no contiene el recurso.

La IP es la dirección de transporte. El dominio del JID sigue siendo `ingserv99` aunque cambie esa IP. Este nombre local no dispone de DNS público y la VM no tiene un servicio XMPP públicamente accesible. Por eso la federación de Internet se comprueba por separado con dos proveedores públicos.

## 2. Despliegue de Prosody

Se descargó la versión 0.10 indicada en el guion y se lanzó un contenedor preliminar sin publicar puertos. De él se extrajo `/etc/prosody` mediante `docker cp`. La configuración original se conserva en `evidencias/prosody_inicial.cfg.lua`.

```bash
docker pull unclev/prosody-docker-extended:0.10
docker run --rm -d --name prosody \
  unclev/prosody-docker-extended:0.10
mkdir -p prosody/etc prosody/data
docker cp prosody:/etc/prosody prosody/etc
```

Tras detener el contenedor preliminar, se cambió una sola directiva de la configuración: `VirtualHost "localhost"` pasó a ser `VirtualHost "ingserv99"`. Se mantuvieron la autenticación `internal_hashed`, el registro público deshabilitado y `c2s_require_encryption = true`.

El despliegue definitivo se realiza con `bash prosody/lanza-prosody.sh`. Su orden principal, ejecutada desde `prosody`, es:

```bash
docker run --rm -d --name prosody --network pruebas \
  -p 5222:5222 \
  -v "$(pwd)/etc/prosody:/etc/prosody" \
  -v "$(pwd)/data:/var/lib/prosody" \
  unclev/prosody-docker-extended:0.10
```

El primer volumen conserva la configuración y los certificados. El segundo conserva las cuentas, el roster y los demás datos del servidor. `--rm` elimina el contenedor al detenerlo, pero no elimina estas carpetas del host.

La imagen descarga módulos comunitarios durante su arranque. Por tanto, que aparezca en `docker ps` no garantiza que ya acepte clientes. El script espera hasta que el servicio escucha en 5222, con un límite de tres minutos y detección de contenedor detenido.

La descarga utilizada quedó identificada por el digest `sha256:4b835061eb5d5d13a1b3da7cda0b1f9573a7e221a0fe5e74b3087271f864a4a2`. El registro de descarga y la versión real están en las evidencias. Se trata de la imagen antigua exigida por el guion, usada aquí para el laboratorio.

## 3. Certificado y conexión cifrada

El certificado se generó dentro del contenedor con `prosodyctl`. La herramienta produjo `ingserv99.crt` y `ingserv99.key` en el directorio de datos; se trasladaron al subdirectorio `certs` de la configuración y se recreó el servidor.

```bash
docker exec -it prosody prosodyctl cert generate ingserv99
mv prosody/data/ingserv99.crt prosody/etc/prosody/certs/
mv prosody/data/ingserv99.key prosody/etc/prosody/certs/
```

El nombre del certificado es `ingserv99`. Se utilizó una clave RSA de 2048 bits y su validez observada va del 10/12/2026 al 10/12/2027. Su huella SHA-256, dividida en dos líneas para facilitar la lectura, es:

```text
93b2a5ad60cfd8c553e8f487f8e67a5c9
d4b8070e68904afdd08b37a01351ffc
```

Pidgin utiliza un perfil exclusivo para esta práctica. Se confía específicamente en el certificado generado, después de comprobar su huella. Los clientes Python cargan ese mismo certificado público con `ssl.create_default_context(cafile=...)`. La clave privada del servidor permanece en Ubuntu y se excluye de Git.

En Slixmpp se mantiene la verificación de la cadena y del nombre del certificado. La identidad esperada es el dominio del JID, `ingserv99`, aunque el transporte use `127.0.0.1` o el nombre Docker `prosody`. Después de `connect`, se establece `cliente.default_domain = cliente.boundjid.domain`; no se usa `CERT_NONE` ni se deshabilita `check_hostname`.

Las tres conexiones locales del verificador negociaron TLSv1.2 con certificado y nombre verificados. Los registros de Prosody confirman el cifrado y la autenticación. Esta es protección del enlace cliente-servidor: no supone cifrado de extremo a extremo entre usuarios.

El programa `preparar_prosody.py` permite generar certificados nuevos a partir del repositorio. Usa un contenedor temporal sin red y se niega a sobrescribir una pareja incompleta de certificado y clave.

## 4. Usuarios y configuración de Pidgin

Se crearon `uo293890@ingserv99`, `companero@ingserv99` y `bot@ingserv99` mediante `prosodyctl adduser`. El programa `crear_usuarios.py` automatiza este paso, genera claves aleatorias y las guarda solo en archivos locales con permisos 600. El bot es una cuenta XMPP normal que será utilizada por un programa.

| Campo de Pidgin | Configuración local |
| --- | --- |
| Protocolo | XMPP |
| Usuario / dominio | uo293890 / ingserv99 |
| Recurso | windows |
| Servidor de conexión | 10.38.6.254 |
| Puerto | 5222 |
| Seguridad | TLS obligatorio |

Se añadieron el bot y la cuenta auxiliar al roster. Al solicitar presencia se envía `subscribe` y el destinatario autoriza con `subscribed`. La suscripción se repite en el otro sentido para que ambos vean la presencia del otro. El estado final `both` se comprobó consultando el roster de las dos cuentas locales.

El cliente portable y su perfil se mantienen fuera del repositorio. El instalador se obtuvo del distribuidor oficial PortableApps y se verificó su SHA-256: `4313949e3bbb7ee834b6625fd5a9ba82bc9bd4959f655fc00b7dcd1a27916502`.

## 5. Conversación y presencia local

Se abrió `companero@ingserv99` desde Pidgin. El segundo extremo es `cliente_companero.py`, conectado a Prosody con esa cuenta y con su certificado verificado. El auxiliar anuncia su presencia, muestra un estado descriptivo y devuelve los mensajes recibidos.

![Figura 1. Lista real de contactos de Pidgin, con el bot conectado y el estado No molestar del alumno.](capturas/09_roster_estado.png) ![Figura 2. Chat real desde Pidgin al cliente auxiliar local. La respuesta confirma que el mensaje llegó al otro extremo.](capturas/14_chat_local_pidgin.png)

El auxiliar emite primero `composing` y después `active` al contestar. Se observó el aviso de escritura en Pidgin antes de recibir la respuesta. Esta cuenta pertenece al laboratorio; no se presenta como la conversación con un compañero externo.

La prueba automática también conecta dos clientes locales independientes, intercambia un mensaje y verifica la recepción de los cinco estados de presencia. En `evidencias/verificacion.json` constan los JID de origen y destino, el cuerpo recibido, la suscripción `both` y el XML de cada cambio de estado.

## 6. Registro de las cuentas públicas

Para el ejercicio 4 se crearon, con autorización, `uo293890_is6@xmpp.jp` y `uo293890_is6@jabber.hot-chilli.net`. Las cuentas tienen claves nuevas y diferentes, guardadas exclusivamente en archivos privados locales. El CAPTCHA del segundo registro lo resolvió el usuario.

![Figura 3. Confirmación real de creación de la cuenta en XMPP.JP.](capturas/11_cuenta_publica_xmppjp.jpg)

![Figura 4. Confirmación real de creación de la cuenta en Hot-Chilli.](capturas/12_cuenta_publica_hotchilli.jpg)

Las dos cuentas son propias y están en dominios distintos. No se utilizaron contactos ajenos para hacer las pruebas. Las confirmaciones de alta también se conservan como texto en `evidencias/registro_xmppjp.txt` y `evidencias/registro_hotchilli.txt`.

## 7. Federación entre dos servidores

La cuenta de XMPP.JP se añadió a Pidgin con el recurso `windows`. El otro extremo se conectó con la cuenta propia de Hot-Chilli. Tras añadir ambas cuentas a sus respectivos rosters y autorizar las suscripciones, se intercambiaron mensajes a través de Internet.

![Figura 5. Conversación real en Pidgin: XMPP.JP envía un mensaje y recibe la respuesta de la cuenta alojada en Hot-Chilli.](capturas/13_chat_federado_pidgin.png)

Además, `verificar_federacion.py` abrió una conexión de cliente a cada proveedor y comprobó los dos sentidos del intercambio. Se recibieron `Hola desde XMPP.JP. Prueba P6 b8411b3c.` y `Respuesta desde Hot-Chilli. Prueba P6 b8411b3c.`. Los dos rosters terminaron con suscripción `both`.

Los registros DNS SRV observados dirigían XMPP.JP a `gw.xmpp.jp:5222` y Hot-Chilli a `jabber.hot-chilli.net:5222`. Ambas conexiones cliente-servidor negociaron TLSv1.3, con cadena y nombre verificados usando las CA del sistema. `evidencias/federacion.json` contiene el resultado `OK` y los mensajes recibidos; `federacion_stanzas.json` conserva el XML.

El paso de mensajes entre estos dos dominios demuestra la federación. No se inspeccionó el enlace interno entre los proveedores, por lo que la versión TLS registrada corresponde solo a las conexiones de los clientes. El Prosody local `ingserv99` no interviene en esta prueba de Internet.

## 8. Consola XMPP y tipos de stanza

Se activó Herramientas → Complementos → XMPP Console en Pidgin y se abrió su consola después de iniciar sesión. Esto permite examinar XML sin capturar el intercambio de autenticación.

![Figura 6. Complemento XMPP Console activado en Pidgin.](capturas/05_complemento_xmpp.png)

Las tres stanzas principales observadas fueron `presence`, para presencia y suscripciones; `message`, para contenido de chat y estados de conversación; e `iq`, para peticiones y respuestas, como el roster o un ping. En la consola de Pidgin el fondo verde identifica envíos y el rojo recepciones.

El ping incluye `<ping xmlns='urn:xmpp:ping'/>` dentro de un `iq` de tipo `get`. La respuesta es otro `iq` de tipo `result` con el mismo identificador. Permite comprobar que el servidor sigue respondiendo. La figura del apartado 10 muestra un intercambio real de ping junto con notificaciones de escritura.

Los prefijos que aparecen al serializar XML, por ejemplo `ns0`, son alias de los espacios de nombres. Lo relevante para interpretar una etiqueta es su nombre y su namespace, no el prefijo concreto elegido por el serializador.

## 9. Estados de presencia y texto de estado

Se enviaron los cinco estados de la tabla del guion desde un cliente local y se comprobó su recepción en el otro. El resultado fue:

| Estado en Pidgin | Valor de show |
| --- | --- |
| Disponible | No aparece el elemento show |
| Hablador | chat |
| Ausente | away |
| Ausencia extendida | xa |
| No molestar | dnd |

El texto libre se delimita mediante `status`. Por tanto, el estado No molestar con el mensaje solicitado se representa mediante `show` igual a `dnd` y `status` igual a `Estoy en clase de practicas`.

![Figura 7. Consola real de Pidgin con una stanza presence que contiene show=dnd y el texto en status.](capturas/08_xml_presence_status.png)

La presencia indica disponibilidad de la sesión. No molestar no equivale a desconectarse: la cuenta continúa autenticada y puede enviar o recibir mensajes. Los valores recibidos y sus stanzas completas están guardados en `evidencias/verificacion.json`.

## 10. Estados de conversación y escritura

Al comenzar a escribir, Pidgin genera un `message` que contiene `composing` en el namespace `http://jabber.org/protocol/chatstates`. Al detener la escritura aparece `paused`. No es necesario que estos mensajes incluyan un `body`: su función es informar sobre la conversación.

![Figura 8. XML real con composing, paused y un intercambio iq de ping y respuesta.](capturas/06_xml_chatstates_ping.png)

La extensión es XEP-0085. `active` indica participación activa; `composing`, escritura; `paused`, pausa durante la escritura; `inactive`, falta de actividad en esa conversación; y `gone`, abandono de la conversación. Son estados del chat, diferentes de la presencia general de la cuenta. Fuente: https://xmpp.org/extensions/xep-0085.html

Se verificaron automáticamente los eventos `active`, `composing`, `paused` e `inactive`. El bot también registra un manejador para `gone`. Para que Pidgin siga enviando estas notificaciones tras recibir el primer eco, las respuestas del bot incluyen `msg['chat_state'] = 'active'`.

Los manejadores muestran `event['from'].bare` para imprimir la cuenta sin recurso. Para responder se utiliza el full JID recibido, de modo que la contestación vuelva a la sesión que escribió el mensaje.

## 11. Mensajes con negrita y cursiva

Se envió desde Pidgin un mensaje con partes en negrita y cursiva. La consola mostró un `body` con el texto sin formato y un segundo contenido `html` del namespace `http://jabber.org/protocol/xhtml-im`.

![Figura 9. XML del mensaje formateado: body de texto, html de XHTML-IM y body XHTML con las marcas de formato.](capturas/10_xml_xhtml_im.png)

Dentro de `html` aparece un `body` del namespace `http://www.w3.org/1999/xhtml`. En la captura, Pidgin representa la negrita con un `span` cuyo estilo incluye `font-weight: bold` y la cursiva con `em`. El verificador también transmitió un mensaje con `strong` y `em`, recibido correctamente por el segundo cliente.

El `body` exterior mantiene una versión legible para clientes que no interpretan el formato. No se envía una página web completa: se trata de contenido enriquecido dentro de una stanza XMPP.

La extensión utilizada por este cliente y por el guion es XEP-0071, XHTML-IM. La especificación está actualmente marcada como deprecated; se estudia aquí porque es el formato que realmente genera Pidgin en este laboratorio. Fuente: https://xmpp.org/extensions/xep-0071.html

## 12. Bot inicial y eco

Se creó el entorno `~/xmppenv` y se instaló `wheel` y `slixmpp==1.8.6`, como pide el guion. El archivo proporcionado `bot_sencillo.py` se completó en `prosody/bot/bot_sencillo.py`, manteniendo una clase derivada de `ClientXMPP` y callbacks asíncronos.

El constructor registra `session_start` y `message`. Al iniciar sesión, el bot anuncia presencia con `send_presence()` y solicita el roster mediante `await get_roster()`. El modo `inicial` imprime el remitente y el cuerpo, sin responder. El verificador confirmó esa ausencia de respuesta.

En modo `eco`, el callback acepta mensajes `chat` con cuerpo, construye `¿mensaje?`, asigna el full JID de origen a `to` y envía la respuesta con `msg.send()`. Esta llamada no lleva `await`, porque no devuelve un objeto awaitable. Los mensajes de otros tipos y los chatstates sin cuerpo se ignoran.

![Figura 10. Pidgin envía Hola y recibe el eco ¿Hola? del bot.](capturas/01_bot_eco.png)

La clave se obtiene de `CLAVEBOT` o se solicita con `getpass`; no aparece en el código. Los modos se seleccionan con `--modo inicial`, `--modo eco` o `--modo calculadora`. Las respuestas normales también incluyen `active` para conservar las notificaciones de escritura.

## 13. Calculadora y manejo de errores

En modo `calculadora`, los mensajes que comienzan por `=` se interpretan como expresiones aritméticas. Los demás mantienen el comportamiento de eco. La función `calcular` devuelve un número que se convierte a texto para incluirlo en `body`.

Se comprobaron también la precedencia de operadores con `=2+3*4`, cuyo resultado fue `14`, y expresiones con paréntesis, signos, división entera y módulo. La división por cero genera una respuesta de error y no termina la sesión del bot.

![Figura 11. =2**10 recibe 1024.](capturas/02_bot_calculadora.png) ![Figura 12. División por cero: error controlado.](capturas/03_bot_error.png)

Los resultados de las pruebas, incluidas las entradas rechazadas, aparecen en `evidencias/verificacion.json`. Las pruebas unitarias separan el cálculo correcto de los casos de ejecución de código y consumo excesivo de recursos.

## 14. Riesgo de eval y protección aplicada

La pregunta final del guion plantea cómo obtener la contraseña del bot a través de una expresión. Si se ejecutara un `eval` sin restricciones, una llamada como `__import__('os').environ.get('CLAVEBOT')` podría acceder a la variable de entorno que contiene la clave. Además de robar información, una expresión podría agotar memoria o CPU.

Se envió esa entrada al bot real para comprobar su rechazo. El resultado muestra únicamente el error; no se ejecutó el acceso a la variable de entorno.

![Figura 13. Intento de ejecutar una llamada Python rechazado por la calculadora.](capturas/04_bot_rechaza_codigo.png)

La solución utiliza `ast.parse(..., mode='eval')` para obtener un árbol, y recorre solo números y operadores aritméticos permitidos. No interpreta nombres, atributos, llamadas, listas ni otras construcciones Python. Por tanto, analizar el texto no implica ejecutarlo.

Se limita la entrada a 256 caracteres, la profundidad a 20, los enteros resultantes a 4096 bits y el valor absoluto del exponente a 1000. También se comprueba el tamaño previsto de las potencias y se rechazan resultados no reales o no finitos. La entrada `=2**1000000` devuelve `Error: potencia demasiado grande`.

Estas restricciones mantienen la funcionalidad aritmética que solicita el ejercicio y evitan introducir `eval` en un servicio que recibe texto de otros clientes.

## 15. Bot dentro de Docker

Se completó también el apartado opcional. El Dockerfile parte de `python:3.12-slim`, instala `wheel` y Slixmpp 1.8.6, y copia el bot y la calculadora. No incorpora contraseñas a la imagen.

Desde la carpeta de la práctica se construye con:

```bash
docker build -t is6-bot:1.0 prosody/bot
```

El script `prosody/lanza-bot.sh` ejecuta la siguiente orden desde `prosody`:

```bash
docker run --rm -d --name bot-xmpp --network pruebas \
  --env-file ../.cache/bot.env \
  -e BOT_JID=bot@ingserv99/docker \
  -v "$(pwd)/etc/prosody/certs/ingserv99.crt:/certs/ingserv99.crt:ro" \
  is6-bot:1.0
```

El archivo de entorno privado proporciona `CLAVEBOT`. El servidor de transporte es `prosody`, resuelto por Docker dentro de `pruebas`. El certificado se monta en modo lectura y solo contiene la parte pública. No se monta la clave privada del servidor.

![Figura 14. Stanza real enviada desde Pidgin con =2+3*4 y respuesta 14 del bot, que incluye active.](capturas/07_xml_mensaje_respuesta.png)

Las capturas de las pruebas de Pidgin se obtuvieron con el bot en este contenedor. `docker logs bot-xmpp` mostró la sesión `bot@ingserv99/docker`, los mensajes y las respuestas; se conserva una copia en `evidencias/bot_docker_log.txt`.

## 16. Verificaciones y persistencia

Las comprobaciones de integración usan tres clientes conectados a Prosody. No simulan el servidor. Se consulta el roster, se comprueba el TLS negociado y se espera a recibir realmente cada mensaje antes de dar la prueba por correcta.

| Comprobación | Resultado observado |
| --- | --- |
| Conexión de las tres cuentas locales | TLSv1.2; certificado y nombre verificados |
| Suscripción local | both en los dos extremos |
| Presencia | Disponible, chat, away, xa y dnd recibidos |
| Mensaje y XHTML-IM | Recepción del cuerpo y de las marcas de formato |
| Bot inicial | Recibe y muestra; no responde |
| Eco | ¿Hola?, dirigido al recurso de origen, con active |
| Calculadora | 1024 y 14; errores controlados para entradas inválidas |
| Chatstates | active, composing, paused e inactive recibidos |
| Tipos ignorados | normal y notificaciones sin cuerpo no generan eco |
| Federación pública | Mensajes en ambos sentidos; TLSv1.3 en ambos clientes |
| Pruebas aritméticas | Operaciones correctas y rechazo de código y excesos |
| Preparación desde otra carpeta | Certificado nuevo generado correctamente |
| Recreación de contenedores | Datos conservados y nueva integración correcta |

Para comprobar la persistencia se detuvieron y eliminaron, mediante `--rm`, los contenedores `prosody` y `bot-xmpp`. Se lanzaron otros nuevos usando los mismos volúmenes. Antes de volver a conectar clientes se comparó el contenido de configuración, certificado, cuentas y rosters con las huellas previas: permaneció idéntico. Después se autenticaron de nuevo los usuarios y se repitió la integración completa.

El resultado queda en `evidencias/persistencia.json`. Los archivos privados se compararon localmente; su contenido y sus hashes no se publican. La prueba de regeneración desde una carpeta independiente figura en `evidencias/reproducibilidad.json`.

Se registran únicamente las stanzas `iq`, `presence` y `message`, excluyendo autenticación y contraseñas. Las 142 stanzas de la integración inicial se mantienen en `evidencias/stanzas.json` para que la documentación siga vinculada a esa ejecución, aunque se hayan repetido las comprobaciones.

## 17. Reproducción y archivos entregados

El README de la práctica contiene el orden de preparación, arranque, creación de usuarios, instalación del entorno Python, configuración de Pidgin y construcción del bot. Las rutas se ejecutan desde `practicas/6`.

```bash
python3 preparar_prosody.py
bash prosody/lanza-prosody.sh
python3 crear_usuarios.py
python3 -m venv ~/xmppenv
~/xmppenv/bin/pip install wheel -r prosody/bot/requirements.txt
docker build -t is6-bot:1.0 prosody/bot
bash prosody/lanza-bot.sh
~/xmppenv/bin/python -m unittest discover -s prosody/bot
~/xmppenv/bin/python verificar_xmpp.py
```

La prueba pública se ejecuta con `~/xmppenv/bin/python verificar_federacion.py` y requiere las dos cuentas propias ya registradas y el archivo privado `.cache/cuentas_publicas.json`. El programa no crea nuevas cuentas. Los proveedores y sus condiciones pueden cambiar con el tiempo.

`prosody/etc/prosody/prosody.cfg.lua` contiene la configuración entregada. `prosody/bot` reúne el Python completado, la calculadora, sus pruebas, las dependencias y el Dockerfile. Los scripts de preparación y arranque permiten repetir el despliegue sin incluir datos privados en Git.

`memoria.md` es la versión editable de esta memoria. `memoria.pdf` se genera con `generar_pdf.py`. Las 14 capturas son nuevas y los registros están en `evidencias/`. Se excluyen cuentas del servidor, claves, archivos de entorno, credenciales públicas, certificados generados, perfiles de Pidgin, entornos virtuales y descargas.

## 18. Fuentes

Guion y plantilla proporcionados para la sesión: «Sesión 6. Servicios de Mensajería Instantánea con XMPP» y `bot_sencillo.py`. El encabezado del guion indica 2025-2026; la fecha de ejecución de esta memoria es 10/12/2026.

Imagen y documentación de su autor: https://github.com/unclev/prosody-docker-extended

Certificados en Prosody: https://prosody.im/doc/certificates

Distribución oficial de Pidgin Portable: https://portableapps.com/apps/internet/pidgin_portable

Versión de Slixmpp utilizada: https://pypi.org/project/slixmpp/1.8.6/

XEP-0085, Chat State Notifications: https://xmpp.org/extensions/xep-0085.html

XEP-0071, XHTML-IM: https://xmpp.org/extensions/xep-0071.html

Registro de XMPP.JP: https://www.xmpp.jp/signup

Registro de Hot-Chilli: https://jabber.hot-chilli.net/forms/create/
