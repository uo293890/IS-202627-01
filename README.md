# Converter

Aplicación de la sesión 7.1 de Ingeniería de Servicios. Convierte euros y dólares con Kotlin y vistas XML. Consulta Frankfurter una vez por ViewModel, conserva la tasa al recrear la Activity y muestra automáticamente tasa y fecha mediante LiveData.

Abre esta carpeta con Android Studio. Usa el SDK 35, Build Tools 36.1.0, JDK 21, AGP 9.2.1 y Gradle 9.4.1. `minSdk` es 21. Android Studio genera `local.properties` con la ruta de tu SDK; ese archivo no se comparte.

```bash
./gradlew assembleDebug
./gradlew testDebugUnitTest lintDebug assembleRelease
```

En Windows utiliza `gradlew.bat`. La Activity de inicio es `MainActivity`. Ejecuta en un dispositivo o AVD API 21 o superior; en esta práctica se utilizó un Pixel 5 con Google Play y API 35. El proyecto no necesita la VM Ubuntu ni un servidor propio.

Los botones siguen el XML del guion: `onClickToDollars` multiplica y `onClickToEuros` utiliza el inverso de la tasa. Se aceptan punto o coma decimal, se muestran dos decimales y una entrada inválida vacía el destino y muestra un error. El valor inicial 1.16 se identifica como tal mientras carga la red o si falla; el botón Reintentar aparece en caso de error.

La API del guion `https://api.frankfurter.app/` redirige actualmente a su servicio v1 en `api.frankfurter.dev`. Se conserva la URL del guion y se valida la respuesta antes de actualizar la tasa. Se mantiene HTTPS con la validación habitual de certificados. No se necesitan credenciales ni claves API.

`Models.kt` define el JSON y Retrofit; `MainViewModel.kt` administra descarga, estado y LiveData; `MainActivity.kt` observa ese estado y atiende la interfaz. El ViewModel no guarda referencias a Activity, vistas o Context. `Conversion.kt` contiene la operación numérica comprobada por las pruebas.

## Experimentos del guion

Las fases intermedias están en `app/src/debug/java/es/uniovi/converter/Experimentos.kt` y solo aparecen en debug. Sus actividades se declaran únicamente en el manifiesto debug, para ejecutarlas explícitamente durante el laboratorio:

```bash
adb shell am start -n es.uniovi.converter/.ToastActivity
adb shell am start -n es.uniovi.converter/.FixedRateActivity
adb shell am start -n es.uniovi.converter/.BlockingActivity
adb shell am start -n es.uniovi.converter/.ActivityRateActivity
adb shell am start -n es.uniovi.converter/.MainActivity
```

`ToastActivity` verifica los botones; `FixedRateActivity` usa 1.16; `BlockingActivity` provoca intencionadamente `NetworkOnMainThreadException`; `ActivityRateActivity` descarga con Retrofit y `lifecycleScope` pero repite la petición al girar. `MainActivity` contiene la solución final con `viewModelScope` y LiveData, incluida la fecha del JSON. El APK release excluye todos los experimentos.

Para revisar la recreación y las descargas:

```bash
adb logcat -s ConverterActivity:D ConverterVM:D ConverterAntesVM:D AndroidRuntime:E
```

El ViewModel evita peticiones duplicadas tanto mientras una descarga está en curso como después de recibirla. Si el proceso completo muere, se crea otro ViewModel y se consulta de nuevo: no se afirma persistencia en disco.

## Control de versiones

El proyecto se creó como repositorio Git independiente y se integra conservando su historial mediante `git subtree` en `practicas/7-1/converter` del repositorio principal. No hace falta compartir otro repositorio con el profesor. La memoria y las evidencias están en el directorio hermano `memoria`.

Los directorios de compilación, SDK, AVD, `.idea`, `.gradle`, archivos locales, APK y almacenes de claves quedan fuera de Git. Se conserva el wrapper de Gradle, incluida su suma de verificación, para repetir la compilación.
