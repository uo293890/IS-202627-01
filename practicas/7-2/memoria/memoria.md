# Sesión 7.2. Integración de servicios sobre móviles

**Ingeniería de Servicios · uo293890**

Fecha de trabajo: 13 de diciembre de 2026. Guion: «Sesión 7.2. Integración de servicios sobre móviles», descargado del campus virtual. El encabezado del guion conserva el curso 2025-2026; las fechas de esta memoria corresponden a la ejecución efectuada.

**Memoria en preparación. No constituye todavía una verificación completa de la práctica.** Ya se han comprobado el mapa con amigos, MVVM, polling, identidad y giro, GPS simulado, Docker/MariaDB en Ubuntu y el registro de un token FCM real. Quedan pendientes el túnel HTTPS público y la recepción real de mensajes desde la consola, Python y el backend.

El alumno ha activado la verificación en dos pasos, creado el proyecto Firebase Amigos y concedido ubicación precisa al emulador. Se ha recuperado la red de Ubuntu cambiando el puente del adaptador Wi-Fi inactivo al Ethernet activo. La generación de la clave privada del servidor espera autorización; ngrok está instalado y espera el inicio de sesión del usuario.

La aplicación integra OpenStreetMap, el servicio REST Amigos de P2.2, el GPS de Android y Firebase Cloud Messaging. MVVM separa la vista, el estado y las llamadas a la API. El objetivo final es que un cambio en el servidor provoque un aviso FCM, seguido de una petición GET y del repintado del mapa.

Los datos de prueba son ficticios: Alumno, Ana, Luis y Marta. Las bases antiguas y los archivos de otras prácticas no se han modificado. No se incluyen claves, tokens de dispositivo ni archivos privados en el repositorio.

## 1. Entorno y mapa: ejercicios 1 y 2

Proyecto Kotlin **Amigos**, paquete `es.uniovi.amigos`, vistas XML y minimum SDK 26. Configuración de P7.1: compile/target SDK 35, Build Tools 36.1.0, JDK 21, AGP 9.2.1 y Gradle 9.4.1. Emulador Pixel 5, Android 15/API 35 e imagen Google Play.

El layout contiene un `org.osmdroid.views.MapView`. Se han añadido osmdroid 6.1.13 y preference-ktx 1.2.1. En una corutina de `lifecycleScope` se carga la configuración en `Dispatchers.IO`; de vuelta en el hilo principal se obtiene el MapView y se configura MAPNIK.

El ejercicio 1 se ejecutó con el zoom predeterminado: el mapa del mundo aparece repetido. En el ejercicio 2 se invoca `centrarMapaEnEuropa()` después de inicializar `map`, con zoom 5.5 y centro `GeoPoint(48.8583, 2.2944)`. Invocarlo antes podría no hacer nada porque `map` todavía es nulo.

![Ejercicio 1: mapa repetido con el zoom inicial, ejecutado en el emulador.](capturas/01-mapa-inicial.png) ![Ejercicio 2: mapa centrado en Europa, ejecutado en el mismo emulador.](capturas/02-mapa-europa.png)

`?.` evita acceder a un receptor nulo; no espera a su creación. Por eso también importa el orden de inicialización.

Caché en almacenamiento privado, sin WRITE_EXTERNAL_STORAGE. La versión final añade atribución a OpenStreetMap y propaga `onResume()`, `onPause()` y `onDetach()` al mapa.

## 2. Modelo, REST y MVVM: ejercicios 3 a 7

`Model.kt` define `Amigo(id, name, lati, longi)`, la interfaz `AmigosApiService` y el singleton `RetrofitClient`. Las coordenadas de la respuesta se interpretan como `Double`, incluso cuando el JSON las contiene entre comillas. El token `device` no se modela para el mapa.

| Operación | Petición | Uso |
| --- | --- | --- |
| getAmigos | GET api/amigos | Obtener la lista |
| getAmigoByName | GET api/amigo/byName/{name} | Resolver el id |
| updateAmigoPosition | PUT api/amigo/{id} | Enviar lati y longi |
| updateAmigoDeviceToken | PUT api/amigo/{id} | Registrar device |

En los ejercicios 4 y 5, `MainViewModel.getAmigosList()` lanza una corutina, comprueba el estado HTTP y que el cuerpo no sea nulo. Publica el resultado en una MutableLiveData privada y expone únicamente LiveData a la vista. Si falla la red o llega un error HTTP, mantiene la última lista y muestra un estado de error.

En el ejercicio 6, la Activity observa esa LiveData después de inicializar el mapa. De este modo, una respuesta rápida no intenta dibujar sobre un MapView todavía inexistente. Los cambios se publican en el hilo principal con `.value`; el observador activo se ejecuta durante esa publicación, antes del log que se escribe inmediatamente después en el ViewModel. Si la Activity no está activa, recibirá el valor al reactivarse.

El ejercicio 7 se implementa en `paintAmigosList()`: se cierran las ventanas de las chinchetas antiguas, se retiran solo los overlays Marker y se crean otros para la lista actual. Cada marcador tiene nombre, posición y anclaje en su base; finalmente se llama a `invalidate()`. La atribución del mapa no se elimina. Se omiten coordenadas no finitas o fuera de los rangos geográficos.

**Verificación real:** la aplicación ha recibido y pintado cuatro amigos. El logcat muestra `Observer notificado; n=4` antes de `GET amigos OK n=4 ... despues de publicar LiveData`, confirmando el orden explicado. Las pruebas de Retrofit comprueban además el JSON recibido y el PUT enviado.

Con ngrok, cada consulta debe aparecer como `GET /api/amigos 200` en su inspector. Por ahora se ha observado esa petición en los registros de Gunicorn/Nginx de Ubuntu mediante un túnel SSH privado; no se presenta ese acceso como una URL HTTPS pública.

## 2.1. Resultado de la lista observada

![Cuatro amigos reales obtenidos del backend y pintados en el mapa durante la primera prueba local.](capturas/08-mapa-cuatro-amigos.png)

Se distinguen los marcadores de Oviedo, Madrid, Londres y Berlín. Esta captura corresponde a la primera prueba con SQLite de Windows: Ana ya había sido trasladada a Berlín desde el formulario web. La base MariaDB posterior se inicializó de forma independiente, con Ana en París.

Las chinchetas se dibujan en la Activity, en el hilo principal. La consulta y el estado observable pertenecen al ViewModel; el modelo contiene los datos y la interfaz Retrofit. Así, la recepción de una lista nueva activa el mismo mecanismo de repintado tanto en la etapa de polling como en la futura etapa de avisos FCM.

## 3. Backend accesible y polling: ejercicio 8

Se reutiliza el código de P2.2 en una carpeta nueva `backend/`, manteniendo la práctica histórica. La primera verificación se ha hecho en Windows con Flask y una SQLite separada, escuchando solo en `127.0.0.1:8072`. Los registros de la tabla son ficticios.

Después se construyó la imagen y se desplegaron en Ubuntu los tres contenedores aislados: `is72-app-1`, `is72-db-1` e `is72-nginx-1`. MariaDB aparece healthy y las migraciones llegan a `a9d678823200 (head)`. Para las comprobaciones privadas, el puerto 8072 de Windows se reenvía por SSH al 8072 de Ubuntu.

![Tabla del backend Docker/MariaDB de Ubuntu, accesible mediante el túnel SSH privado. El token real aparece oculto.](capturas/14-backend-mariadb-token-registrado.png)

La compilación debug sin configuración privada usa `http://10.0.2.2:8072/`, el puente del emulador hacia el equipo anfitrión. La excepción de tráfico sin cifrar se limita a ese host y existe solo en debug. El resto de destinos y release exigen HTTPS. Para completar el guion debe configurarse la URL HTTPS real de ngrok en `amigos.properties`, con `/` final.

## 3.1. Polling, altas y bajas: resultado del ejercicio 8

La etapa intermedia se reproduce con:

```powershell
./gradlew.bat :app:assembleDebug -PlabPolling=true
```

En esa etapa un bucle en `viewModelScope` consulta la lista cada 5000 ms, solo mientras la Activity está en primer plano. Se evita arrancar dos bucles y se detiene el trabajo al pausar. Sustituir los Marker al repintar evita tanto los duplicados de posición como mantener amigos que ya no están en la lista.

La compilación final se realiza **sin** esa propiedad y no inicia polling. Conserva el método de la etapa intermedia para poder reproducir el ejercicio, protegido por `BuildConfig.DEBUG` y `BuildConfig.LAB_POLLING`.

**Resultado real:** el logcat registra GET a las 17:48:09, 17:48:14, 17:48:19 y siguientes, aproximadamente cada cinco segundos. Se creó el amigo temporal `Roma72_0de0dc4e`, id 6, en 41.9028, 12.4964. La lista y el mapa pasaron de cuatro a cinco amigos. Después se comprobó su id y nombre y se borró solo ese registro, con respuesta 204; el siguiente polling dejó de nuevo cuatro marcadores.

![Alta temporal: cinco amigos, polling cada cinco segundos y token FCM ya registrado.](capturas/12-polling-cinco-amigos-fcm-registrado.png) ![Tras la baja: cuatro amigos y desaparición del marcador de Roma, sin duplicados.](capturas/13-polling-baja-sin-duplicados.png)

Las múltiples actualizaciones no acumulan chinchetas: cada lista sustituye los Marker anteriores. El registro completo se conserva en `evidencias/android-polling-fcm-registro.txt`; los accesos del servidor coinciden con la cadencia del cliente. El registro FCM mostrado en estas capturas acredita la obtención y almacenamiento del token, no la recepción de un aviso.

## 4. GPS y actualización de posición: ejercicios 9 y 10

`LocationFlow.kt` expone un `Flow<LocationResult>`. Distingue `NewLocation`, `PermissionDenied` y `ProviderDisabled`. Usa `callbackFlow` para adaptar LocationListener y devuelve los eventos con `trySend()`.

Se piden actualizaciones al GPS con intervalo de 5000 ms y distancia mínima de 10 m. El callback se entrega en el Looper principal. `awaitClose` retira el listener cuando se cancela la colección. Se comprueba el permiso preciso y se trata también una posible SecurityException. El contexto utilizado es el de la aplicación, nunca una Activity conservada dentro del ViewModel.

`MainViewModel` deriva de AndroidViewModel. La Activity inicia la colección después del permiso y la detiene al pasar a segundo plano. Si se deniega el permiso o se desactiva el proveedor, la parte del mapa continúa disponible.

Al llegar una posición se prepara `LocationPayload(lati, longi)` y se hace un PUT a `api/amigo/{id}`. Los campos se envían como **cadenas**, porque la validación del backend de P2.2 rechaza números JSON en esos campos. Esto se ha comprobado con una prueba de Retrofit y con HTTP real.

En la prueba HTTP aislada se creó un amigo temporal, se cambió su posición a 52.5200, 13.4050, se volvió a consultar y se verificó el cambio. Una petición con `lati` numérica devolvió 422 sin modificar el dato anterior. Después se borró únicamente el amigo temporal. El registro está en `evidencias/http-local.json`.

## 4.1. Ruta GPS simulada: resultado real

El alumno concedió ubicación precisa. Se importó desde los controles Location del emulador la ruta reproducible `pruebas/ruta-oviedo.gpx`, con dos posiciones ficticias: 43.3623, -5.8494 y 43.3700, -5.8500, separadas por unos 850 m y veinte segundos. Se pulsó PLAY ROUTE y se observaron varias actualizaciones GPS y respuestas PUT correctas, espaciadas unos cinco segundos.

![Ruta GPX ficticia cargada en los controles oficiales del emulador, antes de reproducirla.](capturas/11-ruta-gps-simulada.png)

La posición final consultada en la API fue 43.369998333333335, -5.849998333333334, la pequeña cuantización del GPS emulado. También se guardó esa posición en MariaDB al ejecutar la aplicación contra Ubuntu. No se ha leído ni transmitido la ubicación real del anfitrión. Las evidencias son `android-gps-identidad-giro.txt` y `mariadb-estado-sin-tokens.json`.

## 5. Identidad, nulos y carreras: ejercicios 11 a 14

Se añade `id` a Amigo y la consulta `getAmigoByName()`. La Activity muestra un AlertDialog con EditText; el nombre pasa a `setUserName()` del ViewModel. Allí se hace la consulta asíncrona y se conserva el identificador de la respuesta. Un 404 no habilita actualizaciones sobre otro usuario.

Al introducir `Alumno`, la consulta devolvió id 1 y el logcat confirmó `Identidad resuelta id=1`. La posición GPS que ya había llegado se envió entonces con `PUT posicion OK id=1`. Las pruebas unitarias utilizan además id 7 para comprobar que la implementación no depende de un id fijo.

En la versión ingenua del guion, girar la pantalla vuelve a pedir el nombre porque se ejecuta otra vez `onCreate()`. El id del ViewModel, en cambio, se conserva durante una recreación por configuración. Se muestra el diálogo inicial solo cuando `userName` está vacío y el ViewModel no conserva referencias a la Activity. En la prueba real cambiaron los identificadores de las Activity, pero el ViewModel siguió siendo el mismo, con id 1; no se volvió a pedir el nombre. Un reinicio completo del proceso sí puede volver a solicitar identidad.

![Pantalla girada: Alumno, id 1 y el estado GPS se conservan sin volver a abrir el diálogo.](capturas/10-giro-identidad-conservada.png)

El id es `Int?`. No puede pasarse directamente a una función que exige Int. Se toma una copia no nula mediante:

```kotlin
userId?.let { idNoNulo ->
    api.updateAmigoPosition(idNoNulo, payload)
}
```

El smart cast de una propiedad mutable no puede garantizar que el valor siga siendo el mismo entre comprobación y uso. Una variable local `val` o el parámetro de `let` resuelve ese problema. Esto no significa que la aplicación esté modificando necesariamente el id desde varios hilos.

También se resuelve la carrera GPS/id: si la posición llega primero, se guarda en `latestLocation`. Al obtener el id se envía esa posición, sin exigir un nuevo movimiento. La prueba `gpsAntesDelIdSeEnviaAlResolverLaIdentidad` retrasa deliberadamente la respuesta de identidad y comprueba que no hay PUT antes del id y que después se utiliza el id correcto, 7 en ese caso de prueba.

## 6. Cliente Firebase: ejercicios 15 a 19

Se han añadido Firebase Messaging con BoM 33.7.0 y coroutines-play-services 1.8.1, fijadas para el SDK comprobado. La app `es.uniovi.amigos`, alias Amigos IS 7.2, se ha registrado en el proyecto `amigos-802b7`. El archivo cliente se ha validado y copiado a `app/google-services.json`, excluido de Git. No se ha añadido el SDK de Analytics. El plugin google-services se aplica al existir ese archivo; sin él siguen compilando mapa, REST y GPS.

`MyFirebaseMessagingService`, declarado como servicio no exportado, implementa `onNewToken()` y `onMessageReceived()`. Los logs registran el evento sin imprimir el token. Después de resolver el id, el ViewModel espera el token con `.token.await()` y lo guarda mediante PUT en `device` del usuario. Si cambia un token en segundo plano, se registra el token actual al reanudar la aplicación.

En el ejercicio 18, al llegar un mensaje el servicio envía un Intent con la acción `es.uniovi.amigos.updateFromServer`, limitado al propio paquete con `setPackage()`. La Activity registra en `onResume()` un BroadcastReceiver con `RECEIVER_NOT_EXPORTED` y lo desregistra en `onPause()`. Se usa ContextCompat para mantener compatibilidad desde la API 26.

En el ejercicio 19, ese receptor llama a `getAmigosList("aviso FCM")`. La lista publicada activa el observador y repinta las chinchetas. La compilación final no arranca el bucle periódico. También se hace una consulta al reanudar para recuperar cambios cuyo aviso llegó mientras la Activity no estaba escuchando.

**Ejercicios 15 a 17 comprobados:** Firebase generó un token real de 142 caracteres y la app lo registró mediante PUT, HTTP 200, en el amigo id 1 de MariaDB. La pantalla muestra FCM registrado y la web confirma el campo sin revelar el valor. Los logs también lo mantienen oculto. Los tokens ficticios quedan limitados a los casos unitarios.

**Ejercicios 18 y 19 pendientes de prueba real:** se ha compilado el receptor, pero falta enviar una notificación desde la consola o el backend y verificar su recepción y el GET resultante sin polling. No se ha inyectado un Intent local para presentarlo como un aviso recibido de Google.

Las notificaciones de tipo `notification` se procesan con `onMessageReceived()` en primer plano. En segundo plano su comportamiento es distinto y su visualización requiere los permisos correspondientes. Las pruebas previstas se realizarán con Amigos visible; no se atribuye al código una sincronización garantizada con la aplicación cerrada.

## 6.1. Comprobación de la retirada del polling

Se instaló la compilación sin `-PlabPolling=true`, con `BuildConfig.LAB_POLLING = false`. Después de la carga inicial y el registro del usuario se observó el proceso Android durante veinte segundos, sin provocar cambios ni avisos.

![Versión sin polling, identificada y con token FCM registrado. La carga inicial tiene motivo reanudar.](capturas/15-version-sin-polling.png)

El proceso 8570 tenía un GET de amigos al empezar y seguía teniendo uno al terminar: cero GET nuevos en veinte segundos. Tampoco aparecieron mensajes `motivo=polling` en ese proceso. Los resultados están en `evidencias/sin-polling.json` y `android-sin-polling.txt`. Esta prueba acredita la ausencia de consultas periódicas; todavía no acredita una recepción real de FCM.

## 7. Configuración de Firebase y archivos privados

El acceso inicial exigía activar la verificación en dos pasos; el alumno lo completó y creó el proyecto Amigos. Se comprobó que aparece en el plan Spark, sin facturación de pago. La configuración Android ya está instalada y el registro del dispositivo funciona.

Para el servidor hace falta la clave privada de la cuenta de servicio del proyecto. Su generación está preparada y espera la autorización específica del titular. No se presupone que una sesión iniciada autorice crear credenciales persistentes. La aplicación no incorpora la dependencia de Analytics ni se han modificado opciones de privacidad de la cuenta.

![Proyecto Amigos y cuenta de servicio disponibles; la generación de la clave privada aún espera autorización.](capturas/16-firebase-proyecto-cuenta-servicio.png)

| Archivo | Destino local | Función |
| --- | --- | --- |
| google-services.json | amigos/app/ | Configuración del cliente Android |
| serviceAccount.json | secrets/ | Credencial privada del backend |
| amigos.properties | amigos/ | URL HTTPS actual del backend |
| .env | Raíz de P7.2 | Claves locales de la base aislada |

Estos archivos se excluyen de Git desde el comienzo. La clave del servidor se monta de solo lectura y no se copia a la imagen Docker ni al APK. Los formularios HTML no muestran el token actual: dejar el campo vacío conserva el valor y una casilla explícita permite borrarlo. Los resultados públicos de las pruebas tampoco contienen tokens reales.

## 8. Backend FCM: ejercicio 20

Se amplía el backend de P2.2 dentro de P7.2. `app/fcm.py` carga la credencial desde GOOGLE_APPLICATION_CREDENTIALS o, como alternativa local, desde el directorio del propio módulo. Si falta o es inválida, deja FCM desactivado sin impedir el arranque HTTP.

`models.get_all_devices()` obtiene tokens no vacíos y sin duplicados. `notificar_amigos(tokens, body)` retorna sin enviar si no tiene credenciales o destinos. En caso contrario crea MulticastMessage y usa `send_each_for_multicast()`; divide la lista en lotes de hasta 500 y cuenta éxitos y fallos. Las excepciones de transporte se registran sin imprimir credenciales ni tokens.

Las vistas API y HTML invocan la notificación **después** del commit al dar de alta, borrar o modificar un amigo. El PUT que solo registra `device` no avisa: evita un aviso de cambio de posiciones al registrar el token. El fallo de FCM no revierte un cambio ya guardado.

![Edición real de Ana en el formulario web: latitud 52.5200 y longitud 13.4050.](capturas/06-edicion-web.png) ![Resultado real después del POST: la tabla conserva las nuevas coordenadas.](capturas/07-tabla-modificada.png)

Esta edición se ha realizado sobre la SQLite de pruebas de Windows. Demuestra la escritura desde HTML, **no** que una notificación haya llegado al teléfono. En ese momento no había credenciales FCM ni dispositivos registrados.

El Dockerfile utiliza Python 3.12 y las dependencias de `requirements.txt`, incluida firebase-admin 7.8.0. La imagen `ing_serv_amigos_fcm:7.2` ya se ha construido y ejecutado en Ubuntu mediante Compose. El arranque HTTP es correcto; FCM permanece desactivado hasta montar la clave autorizada. El script `enviar_mensaje.py` permite la prueba real de Python con entrada oculta del token y devuelve error si falta la credencial o no se confirma un envío.

## 9. Despliegue e historial Git

`compose.yaml` define tres servicios: MariaDB, Gunicorn/Flask y Nginx. Utiliza el volumen nuevo `is72_datos72` y nombres de servicio propios. Solo Nginx publica `127.0.0.1:8072` de Ubuntu. MariaDB tiene un healthcheck y el arranque de Flask espera a que esté disponible.

`preparar-entorno.sh` genera claves locales en `.env` con umask 077. Construye la imagen y llama a `preparar_demo.py`, que **rechaza una base con tablas**. En una base nueva aplica las dos migraciones de P2.2 e inserta los cuatro amigos ficticios. Se ha ejecutado tanto la prueba de esquema en SQLite como el despliegue real en MariaDB, donde `flask db current` confirma `a9d678823200 (head)`.

Versiones observadas en los contenedores: MariaDB 11.4.14, Nginx 1.30.9, Python 3.12.16 y Gunicorn 27.0.1. `docker compose config --quiet` valida la configuración; `docker-estado.json` registra los tres servicios running y la base healthy.

La VM no tenía conectividad porque seguía usando como puente un adaptador Wi-Fi apagado. Se conectó al adaptador Ethernet activo y obtuvo 192.168.0.44, tras lo que funcionó SSH. El clon se actualizó con pull --ff-only. Los dos archivos ajenos conservan exactamente sus hashes previos; no se han reinicializado ni borrado datos de otras sesiones.

```bash
cd ~/repositorio_practicas/practicas/7-2
bash preparar-entorno.sh           # Solo primera inicializacion
docker compose ps
curl http://127.0.0.1:8072/api/amigos
ngrok http 8072                   # Con cuenta ya configurada
```

La exposición pública por HTTPS es temporal y utiliza datos de laboratorio. Al disponer de la URL se copiará a la configuración privada Android. Para reinicios normales se usa `docker compose up -d`, sin repetir la inicialización de la base.

El proyecto Android se desarrolló en un repositorio local independiente y se integró sin squash mediante subtree en `practicas/7-2/amigos`. El historial integrado incluye `ffa6559` (mapa), `b03739c` (MVVM, GPS, FCM y pruebas) y `a8a92ee` (configuración y estado). La integración en el principal corresponde a `c16f5c8`.

La copia remota del código y del historial se guarda en el repositorio principal solicitado por el alumno. El clon Ubuntu se sincroniza sin conflictos. Se incorpora también este avance de la memoria, con las evidencias disponibles y las comprobaciones restantes señaladas.

## 10. Evidencias verificadas y pruebas restantes

| Comprobación | Resultado observado |
| --- | --- |
| Mapa predeterminado y centrado | Ejecutados, capturas 01 y 02 |
| Lista, LiveData y marcadores | Cuatro amigos pintados y orden del observador registrado |
| Polling intermedio | GET cada 5 s; alta 4 -> 5 y baja 5 -> 4 sin duplicados |
| Identidad y giro | Alumno id 1; mismo ViewModel tras recrear la Activity |
| GPS simulado | Ruta GPX, PUT correctos y posición guardada |
| Registro cliente FCM | Token real registrado, HTTP 200; valor oculto |
| Compilación sin polling | 20 s observados: cero GET nuevos sin avisos |
| Compilación debug y release | Correcta, también desde la carpeta integrada |
| Pruebas Android | 8 correctas; 0 fallos y 0 omitidas |
| Lint debug | 0 errores; 39 avisos |
| Pruebas backend | 9 correctas; transporte FCM simulado |
| HTTP local real | 9 intercambios correctos, incluidos 404 y 422 esperados |
| HTTP contra MariaDB real | Otros 9 intercambios correctos por SSH |
| Migraciones en SQLite nueva | Dos revisiones aplicadas; reinicialización rechazada |
| Docker/MariaDB Ubuntu | Tres servicios running; MariaDB healthy y esquema al día |
| Edición HTML | Coordenadas de Ana guardadas y consultadas |

## 10.1. Alcance y comprobaciones pendientes

Los avisos de lint incluyen versiones posteriores de librerías y mejoras de presentación/localización; no se afirma que la app se haya validado contra esos SDK más recientes. Firebase Admin también avisa de la futura sustitución de tokens por FIDs en su API nueva. Esta implementación conserva el contrato de tokens del guion.

Los registros están en `evidencias/`: resultados unitarios Android y Python; builds inicial e integrado y `gradle-firebase.txt`; pruebas HTTP local y MariaDB; migraciones; estado de Docker y trazas Android de GPS, giro, polling y registro FCM. `mariadb-estado-sin-tokens.json` documenta los datos sin revelar el token. Las capturas son de esta ejecución.

Para cerrar la práctica falta HTTPS/ngrok, el envío desde la consola y Python y el circuito completo web/API o GPS -> backend -> FCM -> nuevo GET -> mapa actualizado. La ausencia de consultas periódicas ya se ha comprobado en la versión sin polling. La clave del servidor y el acceso a ngrok siguen pendientes del titular.

La secuencia pendiente se realizará con Amigos en primer plano, conservando el logcat y los registros de Nginx/Flask para relacionar el cambio, el mensaje y el GET. Se añadirán capturas del antes y después y se actualizará esta memoria para señalar qué resultados se han observado realmente.

### 11. Referencias

Guion de laboratorio «Sesión 7.2. Integración de servicios sobre móviles», copia HTML facilitada en la carpeta de la asignatura.

Código de la aplicación Amigos de P2.2 y configuración Android comprobada en P7.1, conservados en este repositorio.

Configuración oficial de Firebase para Android: https://firebase.google.com/docs/android/setup

Recepción de mensajes Android y diferencia entre primer y segundo plano: https://firebase.google.com/docs/cloud-messaging/android/receive-messages

Configuración del SDK Admin en el servidor: https://firebase.google.com/docs/admin/setup

Instalación y configuración de ngrok: https://ngrok.com/download/linux

La documentación se consultó para preparar la integración. Las pruebas descritas acreditan el registro del cliente Firebase; la consulta de documentación no acredita una entrega real de notificaciones.
