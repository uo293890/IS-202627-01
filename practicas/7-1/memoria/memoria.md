# Consumo de servicios desde Android

**Ingeniería de Servicios · Sesión 7.1**

**Alumno:** uo293890

**Fecha de realización:** 13 de diciembre de 2026

**Proyecto:** Converter · es.uniovi.converter

Se desarrolla el conversor de euros y dólares del guion, comenzando por una aplicación vacía y una tasa fija. Después se reproduce el fallo de acceder a la red desde el hilo principal, se introduce Retrofit con corutinas y se resuelve la repetición de peticiones al girar la pantalla mediante ViewModel. Se completa también el apartado opcional con LiveData, mostrando la tasa descargada y su fecha.

La aplicación se ejecutó realmente en el emulador de Android. Las capturas son nuevas y los registros de compilación, pruebas y Logcat están en `evidencias/`. Para facilitar la lectura, el PDF muestra la zona superior de algunas capturas; los archivos originales completos permanecen en `capturas/`.

| Parte del guion | Resultado |
| --- | --- |
| Entorno y primera compilación | Proyecto creado desde Android Studio; Hello World ejecutado |
| Interfaz y eventos | Layout XML, recursos, Toast y conversión en ambos sentidos |
| Consumo HTTP | Excepción real en el hilo principal y solución con Retrofit |
| Cambios de configuración | Comparación de Activity y ViewModel mediante rotación y Logcat |
| Opcional | Tasa y fecha observadas mediante LiveData |
| Entrega | Proyecto Android e historial integrados en el repositorio principal |

## 1. Preparación del entorno

La práctica se realizó en Windows con Android Studio ya instalado. No necesita el servidor Ubuntu de las sesiones anteriores: el teléfono emulado consume directamente el servicio público indicado en el guion.

| Componente | Configuración comprobada |
| --- | --- |
| Android Studio | AI-253.32098.37.2534.15336583 |
| Android Gradle Plugin / Gradle | 9.2.1 / 9.4.1 |
| Java de Android Studio | OpenJDK 21.0.10 |
| SDK de compilación / destino | API 35 / API 35 |
| Minimum SDK | API 21, Android 5.0 |
| Build Tools | 36.1.0 |
| AVD | IS_Converter_API35, perfil Pixel 5 |
| Imagen del emulador | Google Play, API 35, x86_64, revisión 9 |
| Emulador / aceleración | 37.3.10.0 / WHPX |

Se creó un AVD porque todavía no había ninguno configurado. Se descargó la imagen oficial de Google Play para API 35. El emulador reconoció WHPX como instalado y utilizable. Se utilizó renderizado SwiftShader con Vulkan deshabilitado y se habilitó el teclado físico del AVD para introducir cantidades desde Windows. No fue necesario modificar las características de Windows ni usar una imagen ARM.

El acceso a Internet funcionó con el DNS habitual de la red doméstica. La aplicación recibió la respuesta del servicio sin tener que aplicar el DNS específico del laboratorio que explica el guion.

## 2. Creación y primera ejecución

Se eligió la plantilla **Empty Views Activity**, lenguaje Kotlin y configuración Gradle en Kotlin DSL. El nombre es `Converter` y el paquete `es.uniovi.converter`. La carpeta de trabajo no contiene espacios.

![Figura 1. Creación real de Converter en Android Studio. El asistente actual ofrece inicialmente API 24; el proyecto se ajustó después a API 21.](capturas/01_proyecto_converter.png)

La plantilla instalada incluía Core KTX 1.19.1, que exigía compilar contra API 37 aunque proponía SDK 36.1. Se ajustaron las dependencias a versiones compatibles con la API mínima del guion y se utilizó el SDK 35 ya disponible. Se conservaron AGP 9.2.1, Gradle 9.4.1 y el wrapper generado por Android Studio.

![Figura 2. Hello World ejecutado en el emulador, antes de desarrollar el conversor.](capturas/02_hello_world.png)

La compilación de esta primera aplicación terminó correctamente. El registro se conserva en `evidencias/compilacion_hello.txt`.

## 3. Estructura y diseño de la interfaz

`AndroidManifest.xml` declara las características de la aplicación y su Activity de inicio. `app/src/main/java/es/uniovi/converter` contiene Kotlin; `res/layout` define la interfaz; `res/values/strings.xml` contiene sus textos; y `res/mipmap` conserva los iconos de la plantilla. Gradle administra las dependencias y genera el APK.

Se siguió la jerarquía del guion: un ConstraintLayout contiene un LinearLayout vertical y dos filas horizontales. Cada fila tiene un EditText, el símbolo de moneda y un botón. Los campos utilizan peso 2 y los botones peso 1, con ancho `0dp`; los símbolos emplean `wrap_content`.

Los identificadores son `editTextEuros`, `editTextDollars`, `buttonToDollars` y `buttonToEuros`. Los botones se vinculan mediante `android:onClick` con `onClickToDollars` y `onClickToEuros`. Los EditText usan `numberDecimal`.

Las cadenas **To Dollars**, **To Euros**, los símbolos y el resto de mensajes se obtienen de recursos. Esto permite traducirlos sin modificar la lógica. Se añadió el título Converter, un pie para tasa y fecha y un botón Reintentar que solo se muestra si falla la descarga.

`onCreate` carga el XML con `setContentView`. Después se obtienen las referencias a los campos mediante `findViewById`. Se aplican los insets de las barras del sistema para que no oculten los controles. Tras una conversión correcta se cierra el teclado, facilitando la lectura y la rotación.

## 4. Eventos y conversión con tasa fija

Se verificaron primero los eventos con `ToastActivity`. Al pulsar un botón apareció el mensaje «¡Me han pulsado!» en el registro del dispositivo. Esta fase se conserva como actividad de demostración en el código debug.

La siguiente fase, `FixedRateActivity`, utiliza `euroToDollar = 1.16`. Para convertir euros se multiplica por esa tasa; para convertir dólares se multiplica por su inversa. Se comprobó manualmente el recorrido completo:

![Figura 3. Con la tasa fija, 100 euros producen 116.00 dólares.](capturas/04_conversion_fija.png) ![Figura 4. El botón inverso devuelve 100.00 euros a partir de 116.00 dólares.](capturas/05_conversion_inversa_fija.png)

La función de conversión recibe el texto de origen, comprueba que representa un número y calcula el resultado. Una entrada vacía o inválida deja vacío el destino; en la versión final también se indica el error en el campo. Se aceptan punto o coma decimal, se rechazan valores negativos, no finitos y resultados fuera de rango, y se muestran dos decimales.

El uso de `toDoubleOrNull` evita lanzar una excepción por una entrada no numérica. Las referencias a EditText se inicializan después de crear la Activity; el ViewModel de la solución final no conserva esas vistas.

## 5. Consulta del servicio Frankfurter

Se abrió la URL propuesta en el guion y se comprobó su respuesta JSON:

```text
https://api.frankfurter.app/latest?from=EUR&to=USD
```

![Figura 5. Respuesta real del servicio consultada desde el navegador.](capturas/03_api_frankfurter.jpg)

La consulta redirigió a `https://api.frankfurter.dev/v1/latest?from=EUR&to=USD`. Se conservó en el cliente la URL original del guion, que seguía funcionando. La respuesta recibida durante esta sesión fue:

```json
{"amount":1.0,"base":"EUR","date":"2026-12-11","rates":{"USD":1.082}}
```

`amount` indica la cantidad de origen; `base`, EUR; `date`, la fecha de la tasa devuelta; y `rates.USD`, los dólares correspondientes a un euro. La fecha del JSON es 11/12/2026, mientras que la ejecución de esta práctica fue el 13/12/2026. Se muestra la fecha recibida del servidor, sin sustituirla por la del dispositivo.

La respuesta y los datos HTTP de la consulta desde Windows están en `frankfurter_windows.json` y `consulta_windows.json`. La aplicación del emulador recibió también la tasa 1.082. Las cantidades se convierten localmente después de descargarla; pulsar cada botón no genera una petición nueva.

## 6. Primer intento: red en el hilo principal

Se reprodujo el intento incorrecto con `BlockingActivity`. Su `onCreate` abre una HttpURLConnection y trata de leer su `inputStream` desde el hilo principal. La actividad no puede arrancar y Android genera la excepción esperada.

Extracto del registro real `evidencias/error_hilo_principal.txt`:

```text
FATAL EXCEPTION: main
Unable to start activity ... BlockingActivity:
android.os.NetworkOnMainThreadException
Caused by: android.os.NetworkOnMainThreadException
at es.uniovi.converter.BlockingActivity.onCreate(Experimentos.kt:47)
```

El hilo principal atiende la interfaz. Una espera de red impediría procesar los eventos y dibujar la pantalla, de modo que Android impide este acceso bloqueante en él. La solución consiste en realizar la operación sin bloquearlo y actualizar después la interfaz en el hilo adecuado.

El permiso `android.permission.INTERNET` se declara antes de `application` en el manifiesto. Ese permiso permite abrir conexiones; no elimina la restricción del hilo principal. No se desactiva StrictMode para ocultar el problema.

La actividad que falla se conserva solo en `src/debug`, para repetir el experimento. No es la Activity de inicio y no forma parte del APK release.

## 7. Retrofit, modelos y corutinas

Se añadieron Retrofit 2.9.0 y su convertidor Gson. `Models.kt` contiene `Rates`, `ExchangeRateResponse`, la interfaz `ExchangeRateApi` y el singleton `RetrofitClient`, como propone el guion.

```kotlin
@GET("latest")
suspend fun convert(
    @Query("from") from: String,
    @Query("to") to: String,
    @Query("amount") amount: Double
): Response<ExchangeRateResponse>
```

Retrofit construye la petición GET con sus parámetros y Gson convierte el JSON en objetos Kotlin. El cliente se crea mediante `by lazy`, cuando hace falta por primera vez. Antes de aceptar el resultado se comprueban el código HTTP, el cuerpo, la moneda base, la cantidad y una tasa positiva y finita con fecha presente.

En `ActivityRateActivity` la llamada se realiza dentro de `lifecycleScope.launch`. El teléfono descargó correctamente la tasa y continuó mostrando la interfaz:

![Figura 6. Versión con Retrofit en la Activity, con tasa y fecha recibidas del servicio.](capturas/06_retrofit_activity.png)

Una función `suspend` puede suspender la corutina sin bloquear el hilo que la ejecutaba. `launch` no significa por sí mismo «crear otro hilo»: en este caso comienza en el hilo principal, Retrofit/OkHttp realiza la E/S de red fuera de él y la corutina se reanuda en el contexto de la interfaz. Las actualizaciones de vistas y el Toast vuelven así al hilo principal.

El scope vincula la corutina al ciclo de vida de la Activity. Se propaga `CancellationException` en vez de tratar una cancelación como un error de red. Para los fallos reales se conserva el valor inicial y se registra el error.

## 8. Problema al girar sin ViewModel

Se ejecutó la versión con `lifecycleScope` y se giró el emulador. Android destruyó la Activity y creó otra para la nueva configuración. Su nuevo `onCreate` volvió a solicitar la tasa, aunque acababa de descargarse.

![Figura 7. La versión sin ViewModel en horizontal. Tras el giro, Logcat registró otra petición.](capturas/07_rotacion_sin_viewmodel.png)

Se registraron tres solicitudes: la inicial, otra al pasar a horizontal y otra al volver a vertical. `evidencias/activity_despues_rotar.txt` conserva las tres líneas «Solicitud en onCreate» y sus respuestas.

`lifecycleScope` evita mantener una corutina ligada a una Activity destruida, pero no conserva por sí mismo sus datos. Por tanto, el problema observado es repetir trabajo y perder estado local al recrear la pantalla; la solución requiere que ese estado tenga un ciclo de vida diferente.

## 9. Solución mediante ViewModel

`MainViewModel` almacena la tasa y la información de descarga. La Activity lo obtiene con `private val viewModel: MainViewModel by viewModels()`. Al recrearse la pantalla, Android entrega la misma instancia del ViewModel.

La descarga se mueve a `viewModelScope`. El método público `fetchExchangeRate` termina inmediatamente si ya hay una descarga en curso o si los datos se recibieron correctamente. La primera condición evita duplicados durante una respuesta lenta; la segunda conserva la tasa tras girar.

![Figura 8. Aplicación final: 100 euros se convierten en 108.20 dólares con la tasa descargada.](capturas/08_conversion_servicio_viewmodel.png)

En una ejecución de la versión final se observaron cuatro Activity diferentes, con identificadores `207165736`, `40125247`, `51573486` y `136159858`. Todas utilizaron el mismo ViewModel `62706317`. El registro contiene una única línea «Solicitud 1» y una única actualización con tasa 1.082 y fecha 2026-12-11.

La prueba se conserva en `evidencias/viewmodel_rotacion.txt`. No se impide la recreación de la Activity mediante `configChanges`; se comprueba que realmente ocurre y que los datos siguen disponibles. El ViewModel sobrevive a cambios de configuración, pero no se presenta como almacenamiento permanente: si muere el proceso, habrá que descargar otra vez.

## 10. Rotación y conversión después del cambio

Tras convertir 100 euros, se giró la versión final a horizontal. Los campos conservaron 100 y 108.20, y siguieron apareciendo la tasa 1.0820 y su fecha. El botón To Euros continuó funcionando y devolvió 100.00 euros.

![Figura 9. La rotación conserva importes, tasa y fecha en la aplicación final.](capturas/09_rotacion_con_viewmodel.png)

![Figura 10. Conversión inversa correcta después de girar el dispositivo.](capturas/10_conversion_tras_rotar.png)

Los campos mantienen identificadores estables y Android restaura su estado al recrear la pantalla. La tasa se conserva en el ViewModel. Son mecanismos distintos que se complementan.

## 11. Apartado opcional: LiveData con tasa y fecha

Se completó el opcional usando `LiveData<RateUiState>`. Esa clase de datos contiene la tasa, la fecha y los indicadores de carga, error y descarga completada. El ViewModel mantiene un MutableLiveData privado y expone únicamente LiveData a la Activity.

La Activity registra `viewModel.state.observe(this)`. Cuando llegan los datos actualiza `rateText` con la tasa y la fecha. El observador está asociado al ciclo de vida: la nueva Activity recibe el último estado al activarse, mientras que el observador de la anterior se elimina al destruirse.

El ViewModel no accede a TextView, EditText, Toast ni Context. La vista decide cómo presentar los datos. Como la corutina de `viewModelScope` se reanuda en el hilo principal, se utiliza `mutableState.value`; `postValue` sería apropiado si se publicara desde otro hilo.

Durante la carga se identifica expresamente 1.16 como valor inicial. En caso de fallo se conserva ese valor, se indica que no se pudo actualizar y aparece Reintentar. Las respuestas HTTP incorrectas o los datos inválidos no sustituyen la tasa por cero ni provocan una división inválida.

## 12. Verificación y límites

Se ejecutaron `assembleDebug`, `testDebugUnitTest`, `lintDebug` y `assembleRelease`. Las seis pruebas unitarias terminaron sin fallos ni errores. Incluyen conversiones en los dos sentidos, coma decimal y entradas inválidas, una petición real de Retrofit a un servidor HTTP local de prueba, validación del JSON, prevención de descargas duplicadas y recuperación tras un fallo de red simulado.

| Comprobación | Resultado |
| --- | --- |
| Hello World y conversor en el emulador | Ejecutados |
| Tasa fija | 100 € → 116.00 $ → 100.00 € |
| HTTP desde el hilo principal | NetworkOnMainThreadException reproducida |
| Retrofit contra Frankfurter | Tasa 1.082 y fecha 2026-12-11 recibidas |
| Activity sin ViewModel | Tres peticiones en la secuencia de dos giros |
| Versión final con ViewModel | Cuatro Activity, un ViewModel y una petición |
| Conversión tras girar | 108.20 $ → 100.00 € |
| Pruebas unitarias | 6, sin fallos ni errores |
| Lint | 0 errores; 32 avisos |
| Compilación debug y release | Correcta |

Los avisos de Lint incluyen versiones más recientes disponibles, el uso de `android:onClick` solicitado por el guion y atributos o recursos de compatibilidad. No se declara que Lint esté libre de avisos. El resumen está en `evidencias/lint_resumen.json`.

La prueba de fallo de red es controlada y está en las pruebas unitarias; no se presenta como una caída real de Frankfurter. Las capturas y Logcat sí proceden del emulador conectado al servicio público. No se probó en un teléfono físico ni en un dispositivo API 21: esa es la API mínima configurada, mientras que la ejecución observada fue API 35.

## 13. Integración Git y reproducción

Se creó primero un repositorio independiente para el proyecto Android. Su historial conserva la plantilla inicial, el ajuste para compilar con API 21 mínima y el desarrollo del conversor. Después se incorpora al repositorio de prácticas mediante `git subtree`, sin descartar ese historial, bajo `practicas/7-1/converter`.

El origen intermedio es el repositorio local de Windows, en lugar de crear otro repositorio remoto. La entrega permanece en el GitHub principal del alumno, como se solicita. El efecto de subtree es conservar tanto los commits Android como el historial anterior de las prácticas; no se copia un `.git` anidado.

Para reproducirlo, abrir la carpeta `converter` con Android Studio y dejar terminar la sincronización. Elegir un dispositivo y ejecutar `MainActivity`. Desde esa carpeta también se puede compilar y verificar:

```bash
./gradlew assembleDebug
./gradlew testDebugUnitTest lintDebug assembleRelease
```

En Windows se usa `gradlew.bat`. La práctica necesita acceso HTTPS para obtener las dependencias y consultar Frankfurter. El README del proyecto incluye las órdenes para lanzar explícitamente las actividades intermedias de debug y revisar Logcat.

Se versionan los fuentes, los recursos, los scripts y el wrapper de Gradle. Se excluyen SDK, AVD, compilaciones, archivos locales, cachés, APK y almacenes de claves. El PDF se regenera con `python memoria/generar_pdf.py`, desde la carpeta de la sesión, con ReportLab y Pillow instalados.

## 14. Fuentes

Guion proporcionado: «Sesión 7.1. Introducción al consumo de servicios desde móviles». Su encabezado indica 2025-2026; esta ejecución se realizó el 13/12/2026.

Android Studio y herramientas oficiales: https://developer.android.com/studio

Compatibilidad de AGP 9.2: https://developer.android.com/build/releases/agp-9-2-0-release-notes

Aceleración del emulador: https://developer.android.com/studio/run/emulator-acceleration

ViewModel: https://developer.android.com/topic/libraries/architecture/viewmodel

LiveData: https://developer.android.com/topic/libraries/architecture/livedata

Servicio Frankfurter: https://frankfurter.dev/

Repositorio de entrega: https://github.com/uo293890/IS-202627-01
