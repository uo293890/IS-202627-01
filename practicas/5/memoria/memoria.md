# Práctica 5: contenido multimedia en la Web y servicios de streaming

Ingeniería de Servicios · uo293890

Fecha de realización: 9 de diciembre de 2026.

Se desarrolla desde cero la sesión 5: vídeo HTML5, reproductores JavaScript, instalación de Wowza con Docker, vídeo bajo demanda, emisión en directo desde VLC y reproducción con bitrate adaptativo. Se incluyen resultados medidos, capturas nuevas y registros de ejecución.

El servidor es la máquina Ubuntu `is-99`, ejecutada en VirtualBox. Durante las pruebas tuvo la dirección `10.38.8.100`. Nginx sirve las páginas en el puerto 80; Wowza recibe y distribuye los flujos. El ordenador Windows actúa como cliente y como emisor del directo. Las direcciones de esta memoria corresponden a esa ejecución: si cambia la IP de Ubuntu, hay que usar la nueva.

La memoria editable, el PDF, las capturas y las evidencias se guardan en la propia práctica. Los archivos de vídeo se descargan del origen indicado en el guion y se excluyen del control de versiones.

## 1. Entorno y organización de la práctica

La VM utiliza Ubuntu 24.04.5 LTS, Python 3.12.3 y Docker 29.8.0. Se instala FFmpeg 6.1.1 para consultar los flujos con `ffprobe`. El cliente de escritorio es VLC 3.0.24 para Windows, obtenido de la distribución oficial portable y comprobado con el SHA256 publicado. El análisis del contenido se hace en Ubuntu y las reproducciones se prueban desde Windows y el navegador integrado.

Se crean dos contenedores: `nginx-p5`, con el directorio `html` montado en modo lectura, y `wowza`, con sus directorios de aplicaciones, configuración y contenido persistentes. Se mantiene la imagen exacta propuesta en el guion: `wowzamedia/wowza-streaming-engine-linux:4.8.17`. No se presupone que una imagen más reciente tenga el mismo funcionamiento.

```text
practicas/5/
  html/video5/          HTML5 y descarga progresiva
  html/videojsHLS/      VOD, directo, ABR y comparacion DASH
  wowza/applications/   Directorios de las aplicaciones
  wowza/conf/           Configuraciones de las tres aplicaciones
  wowza/content/        SMIL y archivo de entrada UDP
  memoria/             Markdown, PDF, capturas y resultados
```

`descargar_multimedia.py` recupera los medios y verifica los ZIP. `preparar_wowza.py` obtiene la configuración inicial que falta sin sobrescribir las aplicaciones guardadas. Los scripts de lanzamiento y de verificación permiten repetir el montaje. No se incluyen licencias, contraseñas internas, certificados privados ni binarios descargados.

## 2. Vídeo HTML5: contenedores, códecs y página nativa

Un contenedor organiza las pistas de un archivo; un códec comprime y descomprime el contenido de cada pista. La extensión del fichero no basta para decidir su compatibilidad con el navegador. `ffprobe` identifica estas combinaciones en el material facilitado:

| Archivo | Vídeo | Audio | Resolución |
| --- | --- | --- | --- |
| big_buck_bunny.mp4 | H.264 | AAC | 640 x 360 |
| big_buck_bunny.webm | VP8 | Vorbis | 640 x 360 |
| big_buck_bunny.ogv | Theora | Vorbis | 640 x 360 |

Se descomprime `VideosHTML5.zip` en `html/video5`. La página `index.html` usa `<video controls>` con ancho 640 y alto 360, un póster y tres elementos `<source>`, ordenados MP4, WebM y Ogg. El navegador elige una fuente que pueda utilizar. Los botones permiten probar cada archivo por separado; de este modo se distingue la selección automática de la compatibilidad efectiva de cada formato.

```html
<video width="640" height="360" controls
       poster="big-buck-bunny-poster.png">
  <source src="big_buck_bunny.mp4" type="video/mp4">
  <source src="big_buck_bunny.webm" type="video/webm">
  <source src="big_buck_bunny.ogv" type="video/ogg">
</video>
```

![Figura 1. Reproducción MP4 nativa y avance a la zona de 40 segundos.](capturas/02_html5_mp4.jpg)

## 3. Compatibilidad comprobada y alternativa de descarga

Se prueban tanto Google Chrome como el navegador integrado. MP4 y WebM muestran fotogramas y dimensiones de vídeo de 640 x 360. Las duraciones medidas son aproximadamente 60,10 s para MP4 y 61,51 s para WebM. Los archivos no tienen exactamente la misma duración.

En ambos clientes, Ogg avanza en el tiempo y proporciona audio, pero `videoWidth` y `videoHeight` permanecen a cero: no se obtiene imagen Theora. El póster visible no debe confundirse con un fotograma decodificado. La respuesta `maybe` de `canPlayType('video/ogg')` es una indicación general sobre el tipo consultado, no una garantía de que se decodifiquen todas las pistas de ese fichero.

![Figura 2. Chrome reproduce WebM con VP8 y muestra dimensiones y tiempo reales.](capturas/04_chrome_webm.png)

![Figura 3. Ogg en Chrome: el contador avanza, pero las dimensiones de vídeo son cero.](capturas/04_chrome_ogg.png)

Dentro de `<video>` se proporciona una imagen enlazada al MP4 como alternativa para clientes sin soporte del elemento. No se instala Flash. Conviene distinguir este contenido alternativo de los errores de códec: un navegador que entiende `<video>` puede presentar su propio error sin mostrar el contenido interior. Los botones para MP4/WebM permiten comprobar una fuente compatible.

## 4. Descarga progresiva, avance y HTTP Range

La reproducción nativa pide un archivo estático a Nginx. Puede comenzar antes de descargarlo entero, pero no ofrece por sí misma varias calidades ni una fuente en directo. Al avanzar, el cliente puede pedir otra región del fichero si todavía no está en su búfer; si ya la tiene descargada, no necesita una petición nueva.

Se pulsa el botón de avance a 40 segundos y se comprueba que cambia la imagen y la posición. Para verificar de forma reproducible la transferencia parcial, el script realiza además esta petición real:

```http
GET /video5/big_buck_bunny.mp4 HTTP/1.1
Range: bytes=1048576-1049599

HTTP/1.1 206 Partial Content
Content-Range: bytes 1048576-1049599/5510872
```

Se reciben exactamente 1024 bytes. El script los compara con ese mismo intervalo del MP4 local: coinciden. El hash del bloque es `f9f330c270ad0ed824b18bd0567da3ba63395a4d038c492e27f23878f9b65a69`. En esta respuesta 206 no apareció la cabecera `Accept-Ranges`; el propio estado y `Content-Range`, junto con la comparación de bytes, demuestran que se atendió la petición parcial.

Esta evidencia procede de una petición controlada, guardada en `evidencias/verificacion.json`, no de una captura de las herramientas de desarrollador. La página también permite observar la reproducción real sin reconstruir imágenes de terminal.

La variante `video5/videojs.html` usa Video.js 7.21.7 para presentar controles homogéneos sobre los mismos archivos progresivos. Cambiar la interfaz del reproductor no convierte el archivo estático en una emisión en directo.

![Figura 4. Descarga progresiva del MP4 con la interfaz de Video.js.](capturas/03_videojs_progresivo.jpg)

## 5. Instalación de Wowza y configuración persistente

Primero se arranca la imagen con su punto de entrada `/sbin/entrypoint.sh` y el puerto 8088 publicado, y se comprueba el acceso inicial al administrador. Se obtienen de la imagen los directorios de configuración y aplicaciones. A continuación se sustituye ese contenedor inicial por el montaje persistente.

```bash
python3 preparar_wowza.py
bash lanzar-nginx.sh
bash wowza/lanzar-wowza.sh
```

Wowza publica 1935 para los servicios de streaming de esta configuración; 8088 para el administrador y 8086/8087 para los servicios auxiliares del motor. También se publica el intervalo 5004-5008/UDP para la entrada de medios. El puerto de cada URL se indica explícitamente: no se presupone el puerto por defecto del protocolo.

Se usan los valores de laboratorio del guion, `wowza` y `clavesecreta`, a través de `WSE_MGR_USER` y `WSE_MGR_PASS`. Son distintos de las credenciales de Ubuntu. La configuración interna y la licencia suministradas por la imagen permanecen locales, excluidas de Git.

![Figura 5. Administrador de Wowza accesible y aplicación VOD inicial.](capturas/01_wowza_inicial.jpg)

Las aplicaciones `vod` y `live` vienen preparadas. Se añaden `videodemanda` para VOD sencillo, `envivo` para la fuente UDP y `abr` para el grupo de calidades. La configuración de `videodemanda` deriva de `vod/Application.xml`; las aplicaciones de directo y ABR se crean y guardan en el administrador web.

## 6. Vídeo bajo demanda: aplicación y cuatro direcciones

Se crea el directorio de aplicación `videodemanda` y su configuración con `StreamType` igual a `default`. En el contenido persistente se coloca `sample.mp4`, copia del MP4 de Big Buck Bunny descargado al principio. Wowza lo procesa al recibir peticiones; no hace falta emitirlo desde VLC.

Las direcciones utilizadas son las siguientes:

```text
HLS:
http://10.38.8.100:1935/videodemanda/mp4:sample.mp4/playlist.m3u8
MPEG-DASH:
http://10.38.8.100:1935/videodemanda/mp4:sample.mp4/manifest.mpd
RTMP:
rtmp://10.38.8.100:1935/videodemanda/mp4:sample.mp4
RTSP:
rtsp://10.38.8.100:1935/videodemanda/mp4:sample.mp4
```

En HLS y DASH, HTTP transporta primero una descripción y después los fragmentos. RTMP emplea una conexión de streaming específica. RTSP sirve para controlar la sesión y puede transportar los medios mediante RTP; en la prueba de VLC se utiliza RTP intercalado sobre la conexión TCP para trabajar con el puerto publicado por Docker.

Los cuatro accesos se verifican con reproducción y decodificación real en VLC. La tabla resume la ejecución del script entregado, con ocho segundos de reproducción por protocolo:

| Protocolo | Código de salida | Fotogramas guardados |
| --- | --- | --- |
| HLS | 0 | 5 |
| DASH | 0 | 5 |
| RTMP | 0 | 5 |
| RTSP | 0 | 4 |

Los fotogramas se obtienen mediante el filtro `scene`, con la decodificación por hardware desactivada. No son capturas de la interfaz gráfica de VLC: son imágenes realmente decodificadas del flujo. Los logs y `vlc_resultados.json` permiten revisar esta prueba.

![Figura 6. Montaje de un fotograma decodificado por VLC para cada uno de los cuatro protocolos.](fotogramas/vlc_cuatro_protocolos.jpg)

## 7. Manifiestos, navegador y reproducción HLS

`playlist.m3u8` es texto con directivas HLS; `manifest.mpd` es un documento XML MPEG-DASH. No son archivos MP4. Los originales obtenidos de Wowza se guardan en `evidencias/vod.m3u8` y `vod.mpd`. Las listas HLS remiten a listas de segmentos, y el MPD describe representaciones y plantillas de recursos.

Por ejemplo, la lista maestra VOD anuncia H.264/AAC y resolución 640 x 360, y apunta a una lista secundaria `chunklist_w...m3u8`. El identificador de sesión cambia entre peticiones, por lo que las pruebas resuelven las referencias recibidas en lugar de fijar sus nombres.

La apertura directa del MPD en el navegador integrado no produjo una página de reproducción: su capa de descargas devolvió `ERR_BLOCKED_BY_CLIENT`. No se afirma que todos los navegadores descarguen siempre esos manifiestos; algunos incorporan soporte nativo para determinados formatos. La navegación a `rtmp://` y `rtsp://` fue rechazada por la política de la interfaz de automatización, por lo que esa comprobación no proporciona un resultado sobre la interfaz nativa de Chrome. Sí se verificó la reproducción de ambos en VLC.

Para disponer de una página web funcional se crea `html/videojsHLS/index.html`, con Video.js y el tipo `application/x-mpegURL`. Su JavaScript calcula el servidor desde `location.hostname`, añade el puerto 1935 y utiliza la ruta de `videodemanda`. Se comprueba que avanza el tiempo y aparecen fragmentos `media_...ts` solicitados realmente por el navegador.

![Figura 7. HLS VOD reproducido mediante Video.js desde la página servida por Nginx.](capturas/05_hls_vod.jpg)

## 8. MPEG-DASH: cliente de referencia y contraste local

Se prueba el cliente de referencia DASH-IF, que en esta sesión muestra la versión 5.3.0. Se introduce el MPD de la VM. Desde la página HTTPS externa aparecen advertencias de tiempo de espera al intentar cargar el servidor HTTP local. En la prueba ABR termina mostrando el error 25, recurso no disponible. Se conserva la captura y el texto de las notificaciones.

El guion admite que esta prueba falle por las restricciones del navegador al acceder desde HTTPS a contenido HTTP local. En esta ejecución las notificaciones muestran tiempos de espera y recurso no disponible; no se atribuye el fallo a una cabecera CORS concreta sin haber observado ese diagnóstico. No se modifican las protecciones del navegador.

![Figura 8. Cliente de referencia DASH-IF utilizado con el servidor local; registro de la carga fallida.](capturas/06_dash_referencia.jpg)

Como contraste se incluye `videojsHLS/dash.html`, servido desde la propia VM, con dash.js 4.7.4. Al cargar el MPD del vídeo sencillo se obtiene imagen y avance temporal: se registran 640 x 360 y una representación de vídeo de 612178 bit/s en los datos del manifiesto. Este valor del MPD no debe confundirse con la suma de audio y vídeo.

![Figura 9. Vídeo sencillo reproducido mediante dash.js desde una página local.](capturas/05_dash_vod.jpg)

La prueba opcional con un teléfono no se realiza. Los resultados descritos corresponden a los clientes efectivamente utilizados, no a una validación de iOS o Android.

## 9. Directo: VLC como emisor y Wowza como receptor

El archivo `tv.mp4` sirve como fuente de una emisión continua. Se ejecuta VLC en Windows, que lee el archivo, transcodifica el vídeo a H.264 y el audio a MP3, y envía MPEG-TS mediante RTP al puerto UDP 5004 de Ubuntu. No se usa la cámara ni el micrófono del ordenador.

```text
#transcode{vcodec=h264,vb=1100,fps=25,acodec=mp3,
ab=128,channels=2,samplerate=44100}:
rtp{dst=10.38.8.100,port=5004,mux=ts}
```

El argumento completo se construye en una sola cadena en `emitir_vlc.py`; los saltos anteriores solo facilitan su lectura. El script acepta la IP, la ruta de VLC, el vídeo y el tiempo máximo de emisión.

En el administrador de Wowza se crea la aplicación `envivo`. En Stream Files se añade `cam.stream` con la URI `udp://0.0.0.0:5004`. El comodín `0.0.0.0` indica escucha local y no es una dirección que deba abrir el cliente.

![Figura 10. Stream File cam.stream y URI de la entrada UDP configurados en Wowza.](capturas/07_stream_udp_configurado.jpg)

Se conecta el archivo a la instancia `_definst_` con MediaCaster `rtp`. Esta opción es la prevista para fuentes RTP y codificadores MPEG-TS. También se añade a Startup Streams para recuperar la conexión al reiniciar el motor.

## 10. Directo: recepción y reproducción verificadas

Incoming Streams muestra `cam.stream` como `Active`, con la URI UDP configurada. La página `videojsHLS/envivo.html` reproduce su salida HLS:

```text
http://10.38.8.100:1935/envivo/cam.stream/playlist.m3u8
```

![Figura 11. Wowza confirma que cam.stream está activo en la aplicación envivo.](capturas/08_directo_activo.jpg)

La página muestra imagen y un tiempo que avanza. Las dimensiones decodificadas son 720 x 404. La comprobación de un segmento HLS real, descargado y analizado mediante `ffprobe`, identifica H.264, audio MP3 de 128000 bit/s y una duración de segmento de 10,32 s. La respuesta del manifiesto y del segmento es HTTP 200.

![Figura 12. Reproducción web del directo recibido desde el ordenador Windows.](capturas/09_directo_reproduciendo.jpg)

En VOD el cliente puede pedir posiciones de un archivo completo que ya existe. En este directo, Wowza recibe nuevos paquetes del emisor y genera segmentos mientras llegan. No se presupone la posibilidad de avanzar a contenido que todavía no se ha emitido, ni de retroceder indefinidamente sin una configuración de grabación o DVR.

La emisión de prueba es temporal y termina al alcanzar el límite indicado. Los contenedores pueden permanecer activos, pero para volver a ver el directo hay que ejecutar de nuevo VLC como fuente. No se presenta la ausencia posterior de emisor como un fallo del montaje.

## 11. ABR: análisis de los archivos y creación del SMIL

Se descomprime `VideosABR.zip` dentro de `wowza/content`. En el administrador web se crea una nueva aplicación VOD `abr`, se añade `conejo.smil` y se introducen cuatro flujos de tipo `video`, uno por archivo. Para cada uno se consultan los bitrates reales de vídeo y audio con `ffprobe`:

```bash
ffprobe -v error -show_entries stream=codec_type,codec_name,bit_rate,width,height \
        -of json wowza/content/conejo_750.mp4
```

| Archivo | Resolución | Vídeo bit/s | Audio bit/s | Suma bit/s |
| --- | --- | --- | --- | --- |
| conejo_300.mp4 | 212 x 120 | 170819 | 131804 | 302623 |
| conejo_450.mp4 | 320 x 180 | 344453 | 131804 | 476257 |
| conejo_750.mp4 | 476 x 268 | 644274 | 131804 | 776078 |
| conejo_1100.mp4 | 640 x 360 | 993719 | 131804 | 1125523 |

El nombre de cada archivo es orientativo: se usan los valores medidos, no 300000, 450000, 750000 y 1100000 como supuestos bitrates exactos. El ejemplo numérico del guion para el archivo 750 difiere en un bit/s del audio observado; en estos archivos la suma comprobada es 776078.

![Figura 13. conejo.smil creado desde el administrador con sus cuatro flujos.](capturas/10_smil_cuatro_calidades.jpg)

El SMIL contiene `mp4:conejo_...mp4`, sus dimensiones y parámetros `videoBitrate` y `audioBitrate`. Wowza produce una lista HLS maestra con las cuatro sumas como `BANDWIDTH`. El script descarga una lista secundaria y un segmento de cada variante: todos responden 200 y sus imágenes tienen, respectivamente, 212 x 120, 320 x 180, 476 x 268 y 640 x 360. Se verifica así la relación entre el anuncio y los medios servidos.

## 12. ABR con Video.js: decisión automática y pantalla completa

Se crea `videojsHLS/indexABR.html` a partir del reproductor HLS. El recurso cambia al grupo SMIL:

```text
http://10.38.8.100:1935/abr/smil:conejo.smil/playlist.m3u8
```

La página muestra el tiempo, las dimensiones, los niveles anunciados y el índice seleccionado. Además presenta los últimos recursos multimedia observados mediante Resource Timing. Son las direcciones solicitadas por el navegador, no nombres inventados a partir de la selección del menú. Se conserva el texto visible junto a las capturas.

En modo automático se elige el nivel 3, 640 x 360 y 1125523 bit/s. Aparecen recursos con el componente `_b1125523_`. Esto identifica `conejo_1100.mp4`, porque 993719 + 131804 = 1125523.

![Figura 14. Video.js detecta las cuatro calidades y comienza con la representación de mayor bitrate.](capturas/11_abr_automatico.jpg)

La pantalla completa se comprueba en Chrome. Antes de entrar se está usando la representación máxima. Tras permanecer reproduciendo en pantalla completa y volver a la página, alrededor del segundo 26,75, sigue seleccionado el nivel 3 y continúan las solicitudes `_b1125523_`. No se produce un cambio de archivo en esa prueba. Ampliar el reproductor no obliga a cambiar de calidad: ya se utilizaba la mayor disponible.

![Figura 15. Prueba real de reproducción ABR en pantalla completa en Chrome.](capturas/12_abr_pantalla_completa.png)

En ABR por HTTP el cliente decide qué representación solicitar según su algoritmo y las condiciones observadas. El servidor necesita tener las versiones codificadas y compatibles para poder entregarlas. La selección manual se comprueba a continuación; no se ha simulado aquí una limitación de ancho de banda para atribuir un descenso automático a congestión de red.

## 13. Selector manual y cambio efectivo de fragmentos

Se añaden `videojs-contrib-quality-levels` 2.2.1 y `videojs-hls-quality-selector` 1.1.4, compatibles con Video.js 7.21.7, y se inicializa `player.hlsQualitySelector({displayCurrentQuality:true})`. Se fijan versiones en las URL para que el resultado no dependa de la última publicación de cada librería.

Al seleccionar 120p el índice cambia a cero y aparecen peticiones `_b302623_`. Tras consumir el contenido que ya estaba en el búfer, el vídeo decodificado pasa a 212 x 120. Esto corresponde a `conejo_300.mp4`: 170819 + 131804 = 302623.

![Figura 16. Selección de la calidad mínima y reproducción de vídeo de 212 x 120.](capturas/13_abr_baja.jpg)

Al volver a 360p, el índice cambia a tres y se solicitan segmentos `_b1125523_`. Posteriormente las dimensiones vuelven a 640 x 360. Los registros `abr_baja_navegador.txt` y `abr_alta_navegador.txt` contienen tanto el estado como las direcciones efectivas de los últimos fragmentos. La espera es relevante: cambiar el menú no borra instantáneamente todo lo almacenado en el búfer.

![Figura 17. Recuperación de la calidad máxima, con índice 3 y dimensiones 640 x 360.](capturas/14_abr_alta.jpg)

Los archivos `media_w..._b...ts` se generan a petición por Wowza. No existen como un conjunto de archivos estáticos dentro de `content`: se obtienen del MP4 correspondiente. Con un servidor HTTP estático habría que preparar previamente los manifiestos y segmentos, o utilizar un proceso de empaquetado que los produzca.

## 14. Resultado de DASH ABR y persistencia

El grupo adaptativo también se prueba con dash.js desde la página local. El manifiesto declara las cuatro representaciones de vídeo, pero el reproductor termina mostrando un error 27 al pedir un segmento, por ejemplo `segment_ctvideo_ridp0va0br993719_cs900000_...mpd.m4s`. Se guarda el objeto de error completo en `dash_abr_error.json`.

![Figura 18. Error real al solicitar un segmento del grupo ABR mediante dash.js.](capturas/06_dash_abr_incompatibilidad.jpg)

Este resultado coincide con la posible incompatibilidad de reproducción DASH ABR que advierte el guion. No se concluye que el MPD esté ausente: su descarga directa con el verificador responde HTTP 200. Tampoco se confunde el error local de segmentos con los tiempos de espera de la página de referencia HTTPS externa. La alternativa HLS ABR reproduce y cambia de calidad correctamente.

Se comprueba también la persistencia deteniendo Wowza y creando de nuevo el contenedor con los mismos montajes. Hay que esperar a que Docker termine de eliminar el contenedor anterior con `--rm`; de lo contrario puede aparecer temporalmente un conflicto con el nombre `wowza`. Tras arrancar el nuevo motor se repiten las comprobaciones: VOD y ABR responden 200, y el directo vuelve a servir segmentos mientras VLC continúa emitiendo. `StartupStreams.xml` recupera `cam.stream` con MediaCaster `rtp`.

Se comparan las configuraciones guardadas con las recuperadas y se registran sus hashes en `persistencia.json`. El estado depende de los directorios montados, no del identificador efímero del contenedor. Los archivos de otras prácticas presentes en la VM se comprueban mediante SHA256 y se conservan sin cambios.

## 15. Repetición de las pruebas, evidencias y fuentes

Para repetir el montaje se siguen las órdenes del README de esta práctica. Las comprobaciones principales son:

```bash
python3 verificar_practica.py --servidor IP_VM
# Cuando no hay VLC emitiendo el directo:
python3 verificar_practica.py --servidor IP_VM --sin-directo
python3 verificar_vlc.py --servidor IP_VM --salida .cache/vlc-nueva
```

`verificacion.json` y `verificacion.txt` guardan entorno, HTTP Range, códecs, manifiestos, descarga y análisis de segmentos, y configuración de las aplicaciones. `ffprobe.json` conserva el análisis de los archivos originales. Las listas `.m3u8` y los `.mpd` son respuestas reales; sus identificadores de sesión pueden caducar y no deben copiarse como enlaces permanentes.

`vlc_resultados.json`, los cuatro logs de VLC y los fotogramas permiten revisar la decodificación VOD. Los textos del navegador documentan bitrate seleccionado, fragmentos solicitados y resultado de pantalla completa. Las capturas proceden de esta ejecución. No se utilizan las imágenes antiguas archivadas en el repositorio.

El material de entrada procede de las direcciones del guion: http://www.atc.uniovi.es/grado/4is/VideosHTML5.zip, http://www.atc.uniovi.es/grado/4is/VideosABR.zip y http://www.atc.uniovi.es/grado/4is/tv.mp4. Los SHA256 de ambos ZIP se guardan en `descargas.json` y se comprueban antes de extraerlos.

Documentación y distribuciones utilizadas: https://www.wowza.com/docs/deploy-wse-with-docker, https://github.com/videojs/video.js/tree/v7.21.7, https://github.com/chrisboustead/videojs-hls-quality-selector, https://reference.dashif.org/dash.js/latest/samples/dash-if-reference-player/index.html y https://download.videolan.org/pub/videolan/vlc/last/win64/.

Se utiliza la configuración de laboratorio del guion. El repositorio conserva el código, las configuraciones necesarias y la documentación; los ficheros de vídeo voluminosos y la configuración privada de Wowza se mantienen fuera de Git.
