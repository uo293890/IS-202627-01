# Práctica 5: contenido multimedia y streaming

HTML5, Video.js, Wowza 4.8.17, vídeo bajo demanda, emisión UDP en directo y HLS con cuatro calidades. [Memoria](memoria/memoria.md) · [PDF](memoria/memoria.pdf).

Probada el 9 de diciembre de 2026 en la VM Ubuntu `is-99`. En esa ejecución su IP era `10.38.8.100`. Las páginas calculan la dirección de Wowza a partir del servidor que se abre en el navegador.

## Preparación en Ubuntu

Se necesitan Docker, Python 3 y FFmpeg (`ffprobe`). Desde esta carpeta:

```bash
python3 descargar_multimedia.py --tv
python3 preparar_wowza.py
bash lanzar-nginx.sh
bash wowza/lanzar-wowza.sh
```

Espera a que Wowza termine de arrancar (en la VM puede tardar un minuto). Abre `http://IP_VM/` y `http://IP_VM:8088/enginemanager/`. El usuario de laboratorio es `wowza` y la clave de ejemplo del guion es `clavesecreta`; el script admite las variables `WSE_MGR_USER` y `WSE_MGR_PASS`.

Los nombres `nginx-p5` y `wowza`, y los puertos 80, 1935, 8086, 8087, 8088 y 5004-5008/UDP deben estar libres. Los scripts fallan si ya hay un contenedor con ese nombre. Para recrear únicamente estos contenedores, detenlos con `docker stop nginx-p5 wowza` y espera a que desaparezcan de `docker ps -a` antes de lanzarlos otra vez; se eliminan automáticamente mediante `--rm`. Los directorios montados conservan el contenido y la configuración.

`preparar_wowza.py` extrae de la imagen la configuración que falta y conserva las aplicaciones versionadas. La licencia, contraseñas internas y claves quedan locales y excluidas de Git. Se fija la imagen del guion; no se ha probado sustituirla por versiones modernas.

## Reproductores

| Ruta | Prueba |
| --- | --- |
| `/video5/` | Vídeo nativo MP4, WebM, Ogg y avance a 40 s |
| `/video5/videojs.html` | Descarga progresiva con Video.js |
| `/videojsHLS/index.html` | HLS bajo demanda |
| `/videojsHLS/envivo.html` | Directo recibido desde VLC |
| `/videojsHLS/indexABR.html` | ABR automático y selector manual |
| `/videojsHLS/dash.html` | Comparación con dash.js |

`wowza/conf/videodemanda`, `envivo` y `abr` contienen la configuración obtenida al realizar la práctica. `conejo.smil` relaciona las cuatro versiones con sus bitrates medidos. `cam.stream` apunta a UDP 5004 y `StartupStreams.xml` lo conecta automáticamente al arrancar Wowza.

## Emisión desde Windows con VLC

VLC se ejecuta en el ordenador anfitrión; Wowza y Nginx en Ubuntu. Descarga `tv.mp4` desde el origen del guion con `descargar_multimedia.py --tv`, o utiliza una copia del mismo archivo. Desde Windows:

```powershell
python emitir_vlc.py --servidor IP_VM --video .cache/tv.mp4 --vlc 'C:/Program Files/VideoLAN/VLC/vlc.exe' --segundos 600
```

Se emite H.264 + MP3, encapsulado MPEG-TS en RTP/UDP 5004. El script limita la emisión al tiempo indicado y termina VLC al finalizar o al pulsar Ctrl+C. El directo solo tiene vídeo mientras existe una fuente emitiendo; Wowza no reproduce `tv.mp4` por sí solo.

## Comprobaciones

```bash
python3 verificar_practica.py --servidor IP_VM
# Si no hay una fuente VLC emitiendo:
python3 verificar_practica.py --servidor IP_VM --sin-directo
# VLC instalado en el cliente:
python3 verificar_vlc.py --servidor IP_VM --salida .cache/vlc-nueva
```

La primera prueba consulta HTTP Range, códecs, manifiestos y segmentos de las cuatro calidades. La segunda decodifica de verdad HLS, DASH, RTMP y RTSP durante ocho segundos y guarda fotogramas. RTSP utiliza TCP intercalado para funcionar con el puerto publicado por Docker.

Los resultados y limitaciones observados están en la memoria: Ogg solo produjo audio en los dos navegadores probados; DASH ABR presentó errores de segmentos en dash.js y el cliente de referencia HTTPS no pudo cargar el servidor HTTP local. HLS ABR y las cuatro reproducciones VOD de VLC sí funcionaron.

## Archivos locales

Los ZIP, MP4, OGV y WebM, binarios de VLC, cachés y secretos de Wowza no se suben al repositorio. Los medios se recuperan mediante el descargador, que comprueba SHA256. Las capturas son de esta ejecución; `memoria/fotogramas` contiene imágenes decodificadas por VLC, identificadas por separado.

Para regenerar el PDF: instala `reportlab` y `Pillow`, y ejecuta `python memoria/generar_pdf.py`. El Markdown es la fuente editable.
