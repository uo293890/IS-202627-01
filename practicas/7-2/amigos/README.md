# Amigos - Android (sesión 7.2)

Aplicación Kotlin `es.uniovi.amigos`, minimum SDK 26, mapa OpenStreetMap con
osmdroid 6.1.13, Retrofit, AndroidViewModel, LiveData, GPS con callbackFlow y FCM.
El proyecto usa la configuración Gradle/SDK compatible comprobada en la 7.1.

## Estado de verificación

Compilan debug y release; pasan ocho pruebas unitarias y lint termina sin errores
(con avisos de versiones y presentación). Se ha ejecutado y capturado el mapa
inicial, el mapa con amigos y el centrado en Europa. Se han comprobado identidad,
giro, GPS con la ruta ficticia GPX y polling con altas/bajas contra MariaDB de
Ubuntu. Firebase cliente ya obtiene y registra un token real. La entrega real de
notificaciones y HTTPS/ngrok siguen pendientes; los dobles unitarios no acreditan
una entrega FCM.

## Configuración privada

1. Copiar `amigos.properties.example` a `amigos.properties` y poner la URL **HTTPS**
   del backend, con `/` final. En ngrok la URL puede cambiar al reiniciar.
2. Registrar `es.uniovi.amigos` en un proyecto Firebase sin Analytics y descargar
   `google-services.json` a `app/`. Este archivo se excluye de Git.
3. La clave del servidor `serviceAccount.json` pertenece al backend. Nunca se
   instala en el teléfono ni se introduce en la imagen Docker o en el repositorio.
4. Crear el usuario ficticio `Alumno` en el backend de la práctica, introducir ese
   nombre al abrir la app y conceder ubicación precisa para el GPS simulado.

Si falta `google-services.json`, se puede comprobar mapa/REST/GPS. La pantalla
informa de que FCM sigue pendiente; no se usan credenciales inventadas. La
compilación release requiere configurar un backend HTTPS válido antes de usarla.

## Compilación y pruebas

```powershell
$env:JAVA_HOME='C:/Program Files/Android/Android Studio/jbr'
./gradlew.bat :app:assembleDebug :app:testDebugUnitTest :app:lintDebug :app:assembleRelease
```

La compilación final no hace polling. Solicita la lista al reanudar, al pulsar
Actualizar y al recibir un aviso FCM. El receptor se registra con
`RECEIVER_NOT_EXPORTED` y el servicio limita el broadcast al paquete de la app.
El servicio registra eventos sin imprimir tokens. Si cambia un token mientras
la app está en segundo plano, se registra el token actual al volver a primer plano.

Para reproducir **solo el ejercicio intermedio 8**:

```powershell
./gradlew.bat :app:assembleDebug -PlabPolling=true
```

Esta opción activa consultas cada 5 s únicamente en debug y en primer plano.
Volver a compilar sin la propiedad desactiva el bucle.

## Backend local de desarrollo

Sin `amigos.properties`, debug usa `http://10.0.2.2:8072/`, el puente privado del
emulador hacia este equipo. La excepción de HTTP se limita a ese host y existe
solo en el manifiesto debug. El resto de destinos y release exigen HTTPS.
No se desactiva la validación TLS. Para la prueba pública del guion se configura
la URL HTTPS de ngrok en lugar de este modo local.

Las chinchetas se sustituyen al recibir una lista nueva y conservan la atribución
a OpenStreetMap. Los datos se observan después de inicializar el mapa para evitar
la carrera de arranque. El ViewModel conserva identidad y último GPS al rotar;
si la posición llega antes del id, la envía al resolverlo. El GPS se detiene al
pasar a segundo plano y el listener se libera en `awaitClose`.

`LocationPayload` envía coordenadas como cadenas: así conserva el contrato de la
API de P2.2. `Amigo` las interpreta como `Double` y no modela el token `device`.

Se mantiene el historial Android y se integra con `git subtree` en el repositorio
principal de la asignatura, en `practicas/7-2/amigos`.
