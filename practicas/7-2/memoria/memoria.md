# Sesión 7.2. Integración de servicios sobre móviles

**Ingeniería de Servicios · uo293890**

Fecha de trabajo: 13 de diciembre de 2026. Guion: «Sesión 7.2. Integración de servicios sobre móviles», descargado del campus virtual. El encabezado del guion conserva el curso 2025-2026; las fechas de esta memoria corresponden a la ejecución efectuada.

**Memoria en preparación. No constituye todavía una verificación completa de la práctica.** Se ha implementado el cliente Android y la ampliación Flask para FCM. Se han ejecutado el mapa y pruebas automatizadas locales. Quedan pendientes las pruebas de GPS en el emulador, el despliegue Docker/MariaDB en Ubuntu, el túnel HTTPS público y la entrega real de mensajes de Google.

El acceso a Firebase está bloqueado por la activación obligatoria de la verificación en dos pasos de la cuenta. Ubuntu está arrancado en VirtualBox, pero falta una sesión que permita conocer su IP actual. Android ha solicitado el permiso de ubicación y espera la decisión del usuario. Estos pasos se han dejado pendientes y no se han sustituido por evidencias inventadas.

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

**Verificación disponible:** el proyecto compila y las pruebas de Retrofit comprueban el JSON recibido y el PUT enviado. La respuesta local de Flask se ha probado por HTTP real. **Pendiente:** captura del mapa con chinchetas y traza del observador durante esa ejecución; el diálogo de permisos del emulador impide completar ahora la prueba de la interfaz.

En una ejecución con ngrok, cada consulta correcta debe aparecer como `GET /api/amigos 200` en su inspector o terminal. En esta fase no hay túnel ngrok: los registros observados pertenecen al backend local de Windows, no a una URL pública.

## 3. Backend accesible y polling: ejercicio 8

Se reutiliza el código de P2.2 en una carpeta nueva `backend/`, manteniendo la práctica histórica. La primera verificación se ha hecho en Windows con Flask y una SQLite separada, escuchando solo en `127.0.0.1:8072`. Los registros de la tabla son ficticios.

![Backend local real: cuatro amigos ficticios antes de editar la posición de Ana. Esta captura no corresponde a Docker/MariaDB.](capturas/04-backend-local.png)

La compilación debug sin configuración privada usa `http://10.0.2.2:8072/`, el puente del emulador hacia el equipo anfitrión. La excepción de tráfico sin cifrar se limita a ese host y existe solo en debug. El resto de destinos y release exigen HTTPS. Para completar el guion debe configurarse la URL HTTPS real de ngrok en `amigos.properties`, con `/` final.

La etapa intermedia del ejercicio 8 se puede reproducir con:

```powershell
./gradlew.bat :app:assembleDebug -PlabPolling=true
```

En esa etapa un bucle en `viewModelScope` consulta la lista cada 5000 ms, solo mientras la Activity está en primer plano. Se evita arrancar dos bucles y se detiene el trabajo al pausar. Sustituir los Marker al repintar evita tanto los duplicados de posición como mantener amigos que ya no están en la lista.

La compilación final se realiza **sin** esa propiedad y no inicia polling. Conserva el método de la etapa intermedia para poder reproducir el ejercicio, protegido por `BuildConfig.DEBUG` y `BuildConfig.LAB_POLLING`.

**Pendiente de ejecución:** observar varios GET espaciados cinco segundos, cambiar una posición y comprobar la nueva chincheta; añadir y borrar un amigo y verificar el número de marcadores. No se ha presentado la mera compilación del bucle como prueba de su funcionamiento visual.

## 4. GPS y actualización de posición: ejercicios 9 y 10

`LocationFlow.kt` expone un `Flow<LocationResult>`. Distingue `NewLocation`, `PermissionDenied` y `ProviderDisabled`. Usa `callbackFlow` para adaptar LocationListener y devuelve los eventos con `trySend()`.

Se piden actualizaciones al GPS con intervalo de 5000 ms y distancia mínima de 10 m. El callback se entrega en el Looper principal. `awaitClose` retira el listener cuando se cancela la colección. Se comprueba el permiso preciso y se trata también una posible SecurityException. El contexto utilizado es el de la aplicación, nunca una Activity conservada dentro del ViewModel.

`MainViewModel` deriva de AndroidViewModel. La Activity inicia la colección después del permiso y la detiene al pasar a segundo plano. Si se deniega el permiso o se desactiva el proveedor, la parte del mapa continúa disponible.

Al llegar una posición se prepara `LocationPayload(lati, longi)` y se hace un PUT a `api/amigo/{id}`. Los campos se envían como **cadenas**, porque la validación del backend de P2.2 rechaza números JSON en esos campos. Esto se ha comprobado con una prueba de Retrofit y con HTTP real.

En la prueba HTTP aislada se creó un amigo temporal, se cambió su posición a 52.5200, 13.4050, se volvió a consultar y se verificó el cambio. Una petición con `lati` numérica devolvió 422 sin modificar el dato anterior. Después se borró únicamente el amigo temporal. El registro está en `evidencias/http-local.json`.

**Estado real:** Android ha mostrado la solicitud de acceso a ubicación; el permiso sigue pendiente de la decisión del usuario. No se ha leído ni transmitido la ubicación real del anfitrión. Queda por enviar dos posiciones ficticias separadas más de 10 m desde los controles Location del emulador y comprobar los PUT, la base y el mapa.

## 5. Identidad, nulos y carreras: ejercicios 11 a 14

Se añade `id` a Amigo y la consulta `getAmigoByName()`. La Activity muestra un AlertDialog con EditText; el nombre pasa a `setUserName()` del ViewModel. Allí se hace la consulta asíncrona y se conserva el identificador de la respuesta. Un 404 no habilita actualizaciones sobre otro usuario.

![Diálogo de identificación observado en la aplicación. Esta captura acredita la apertura del formulario; la resolución real del id en el emulador sigue pendiente.](capturas/03-identificacion.png)

En la versión ingenua del guion, girar la pantalla vuelve a pedir el nombre porque se ejecuta otra vez `onCreate()`. El id del ViewModel, en cambio, puede conservarse al tratarse de una recreación por configuración. En la implementación se muestra el diálogo inicial solo cuando `userName` está vacío. El ViewModel no conserva referencias a la Activity. Se ha preparado así la conservación durante el giro; falta la comprobación visual en el emulador. Un reinicio completo del proceso puede volver a solicitar identidad.

El id es `Int?`. No puede pasarse directamente a una función que exige Int. Se toma una copia no nula mediante:

```kotlin
userId?.let { idNoNulo ->
    api.updateAmigoPosition(idNoNulo, payload)
}
```

El smart cast de una propiedad mutable no puede garantizar que el valor siga siendo el mismo entre comprobación y uso. Una variable local `val` o el parámetro de `let` resuelve ese problema. Esto no significa que la aplicación esté modificando necesariamente el id desde varios hilos.

También se resuelve la carrera GPS/id: si la posición llega primero, se guarda en `latestLocation`. Al obtener el id se envía esa posición, sin exigir un nuevo movimiento. La prueba `gpsAntesDelIdSeEnviaAlResolverLaIdentidad` retrasa deliberadamente la respuesta de identidad y comprueba que no hay PUT antes del id y que después se utiliza el id correcto, 7 en ese caso de prueba.

## 6. Cliente Firebase: ejercicios 15 a 19

Se han añadido Firebase Messaging con BoM 33.7.0 y coroutines-play-services 1.8.1. Son versiones fijadas para la configuración SDK comprobada. El plugin google-services se aplica al existir `app/google-services.json`. Sin ese archivo siguen compilando mapa, REST y GPS; la pantalla informa de que FCM no está configurado.

`MyFirebaseMessagingService`, declarado como servicio no exportado, implementa `onNewToken()` y `onMessageReceived()`. Los logs registran el evento sin imprimir el token. Después de resolver el id, el ViewModel espera el token con `.token.await()` y lo guarda mediante PUT en `device` del usuario. Si cambia un token en segundo plano, se registra el token actual al reanudar la aplicación.

En el ejercicio 18, al llegar un mensaje el servicio envía un Intent con la acción `es.uniovi.amigos.updateFromServer`, limitado al propio paquete con `setPackage()`. La Activity registra en `onResume()` un BroadcastReceiver con `RECEIVER_NOT_EXPORTED` y lo desregistra en `onPause()`. Se usa ContextCompat para mantener compatibilidad desde la API 26.

En el ejercicio 19, ese receptor llama a `getAmigosList("aviso FCM")`. La lista publicada activa el observador y repinta las chinchetas. La compilación final no arranca el bucle periódico. También se hace una consulta al reanudar para recuperar cambios cuyo aviso llegó mientras la Activity no estaba escuchando.

**Pendiente:** crear/configurar el proyecto Firebase, obtener el token real, registrarlo y enviar una notificación desde la consola. No se ha creado un token falso ni se ha inyectado un Intent local para presentarlo como recepción FCM. Las pruebas unitarias del registro usan un token ficticio claramente identificado como dato de test.

Las notificaciones de tipo `notification` se procesan con `onMessageReceived()` en primer plano. En segundo plano su comportamiento es distinto: pueden ir a la bandeja del sistema. Por eso las pruebas previstas del guion se realizarán con Amigos visible; no se atribuye al código una sincronización garantizada cuando la aplicación está cerrada.

## 7. Bloqueo de Firebase y configuración privada

La consola ya reconoce la cuenta de Google, pero muestra «Habilita la autenticación de varios factores (MFA)». No permite continuar al listado de proyectos hasta activar la verificación en dos pasos.

![Pantalla real que impide configurar Firebase durante esta ejecución.](capturas/05-firebase-bloqueo-mfa.png)

La activación de la verificación en dos pasos debe hacerla el titular de la cuenta. Después será posible preparar el proyecto de laboratorio sin Analytics ni facturación de pago. La creación de una clave privada de servicio se confirmará antes de realizarla; no se presupone que una sesión iniciada autorice crear credenciales persistentes.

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

El Dockerfile utiliza Python 3.12 y las dependencias de `requirements.txt`, incluida firebase-admin 7.8.0. Se ha preparado la imagen con tag `ing_serv_amigos_fcm:7.2`, mediante Compose; todavía no se ha construido en Ubuntu. El script `enviar_mensaje.py` permite una prueba real de Python con entrada oculta del token y devuelve error si falta la credencial o no se confirma un envío.

## 9. Despliegue e historial Git

`compose.yaml` define tres servicios: MariaDB, Gunicorn/Flask y Nginx. Utiliza el volumen nuevo `is72_datos72` y nombres de servicio propios. Solo Nginx publica `127.0.0.1:8072` de Ubuntu. MariaDB tiene un healthcheck y el arranque de Flask espera a que esté disponible.

`preparar-entorno.sh` genera claves locales en `.env` con umask 077. Construye la imagen y llama a `preparar_demo.py`, que **rechaza una base con tablas**. En una base nueva aplica las dos migraciones heredadas de P2.2 e inserta los cuatro amigos ficticios. La comprobación de migraciones se ha ejecutado en SQLite; falta repetir el despliegue en MariaDB.

```bash
cd ~/repositorio_practicas/practicas/7-2
bash preparar-entorno.sh           # Solo primera inicializacion
docker compose ps
curl http://127.0.0.1:8072/api/amigos
ngrok http 8072                   # Con cuenta ya configurada
```

La exposición pública por HTTPS es temporal y utiliza datos de laboratorio. Al disponer de la URL se copiará a la configuración privada Android. Para reinicios normales se usa `docker compose up -d`, sin repetir la inicialización de la base.

El proyecto Android se desarrolló en un repositorio local independiente y se integró sin squash mediante subtree en `practicas/7-2/amigos`. El historial integrado incluye `ffa6559` (mapa), `b03739c` (MVVM, GPS, FCM y pruebas) y `a8a92ee` (configuración y estado). La integración en el principal corresponde a `c16f5c8`.

No se ha creado otro repositorio remoto independiente para Amigos. El código y su historial se guardan en el repositorio principal solicitado por el alumno. La sincronización del clon Ubuntu y su verificación Git quedan pendientes de recuperar el acceso SSH a la VM.

## 10. Evidencias verificadas y pruebas restantes

| Comprobación | Resultado observado |
| --- | --- |
| Mapa predeterminado y centrado | Ejecutados, capturas 01 y 02 |
| Compilación debug y release | Correcta, también desde la carpeta integrada |
| Pruebas Android | 8 correctas; 0 fallos y 0 omitidas |
| Lint debug | 0 errores; 39 avisos |
| Pruebas backend | 9 correctas; transporte FCM simulado |
| HTTP local real | 9 intercambios correctos, incluidos 404 y 422 esperados |
| Migraciones en SQLite nueva | Dos revisiones aplicadas; reinicialización rechazada |
| Edición HTML | Coordenadas de Ana guardadas y consultadas |

Los avisos de lint incluyen versiones posteriores de librerías y mejoras de presentación/localización; no se afirma que la app se haya validado contra esos SDK más recientes. Firebase Admin también avisa de la futura sustitución de tokens por FIDs en su API nueva. Esta implementación conserva el contrato de tokens del guion.

Los registros están en `evidencias/android-unit-tests.xml`, `backend-unit-tests.txt`, `gradle-verificacion.txt`, `gradle-integrado.txt`, `http-local.json` y `migraciones-local.txt`. Las capturas son de esta ejecución; no se reutilizan las antiguas del repositorio.

Para cerrar la práctica falta comprobar en ejecución: lista y marcadores, polling intermedio, nombre e id durante el giro, dos posiciones GPS simuladas y su PUT, Docker/MariaDB en la VM, HTTPS/ngrok, token real, envío de consola y de Python, y el circuito completo web/API o GPS -> backend -> FCM -> nuevo GET -> mapa actualizado.

La secuencia pendiente se realizará con Amigos en primer plano, conservando el logcat y los registros de Nginx/Flask para relacionar el cambio, el mensaje y el GET. Se añadirán capturas del antes y después y se actualizará esta memoria para señalar qué resultados se han observado realmente.

## 11. Referencias

Guion de laboratorio «Sesión 7.2. Integración de servicios sobre móviles», copia HTML facilitada en la carpeta de la asignatura.

Código de la aplicación Amigos de P2.2 y configuración Android comprobada en P7.1, conservados en este repositorio.

Configuración oficial de Firebase para Android: https://firebase.google.com/docs/android/setup

Recepción de mensajes Android y diferencia entre primer y segundo plano: https://firebase.google.com/docs/cloud-messaging/android/receive-messages

Configuración del SDK Admin en el servidor: https://firebase.google.com/docs/admin/setup

La documentación se consultó para preparar la integración; su consulta no acredita que el proyecto Firebase haya quedado configurado ni que se haya realizado una entrega real.
