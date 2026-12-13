# Sesión 7.1: consumo de servicios desde Android

[Memoria editable](memoria/memoria.md) · [PDF](memoria/memoria.pdf) · [Proyecto Converter](converter)

Aplicación Kotlin con vistas XML para convertir euros y dólares. Incluye la tasa fija, los experimentos de eventos y acceso a la red del guion, la solución con Retrofit y ViewModel y el opcional LiveData con tasa y fecha.

Se ejecutó en un Pixel 5 emulado con Google Play y API 35. Las pruebas reales verificaron 100 € → 116 $ con tasa fija y 100 € → 108.20 $ con la respuesta recibida de Frankfurter. Al recrearse cuatro veces la Activity de la versión final se mantuvieron un solo ViewModel y una petición. La memoria conserva las capturas y los registros correspondientes.

## Abrir y verificar

Abrir la carpeta `converter` con Android Studio. El proyecto utiliza JDK 21, SDK 35, Build Tools 36.1.0, Gradle 9.4.1 y AGP 9.2.1; la API mínima configurada es 21. Android Studio debe generar `local.properties` con la ruta local del SDK.

```bash
cd converter
./gradlew assembleDebug
./gradlew testDebugUnitTest lintDebug assembleRelease
```

En Windows usar `gradlew.bat`. La Activity de inicio es `MainActivity`. El [README del proyecto](converter/README.md) explica cómo ejecutar las fases intermedias de debug. Estas fases no se incluyen en el APK release.

Las seis pruebas unitarias, la compilación debug y release y Lint finalizaron correctamente. Lint informa de 32 avisos y cero errores; las versiones más recientes y el uso de onClick en XML del guion se documentan en la memoria. Las entradas inválidas y los errores de red se controlan, y la aplicación permite reintentar una descarga fallida.

## Historial y documentación

Se desarrolló primero un repositorio Android independiente y se integró mediante `git subtree` en esta carpeta, conservando sus commits. La fuente de esa integración fue una carpeta local de Windows; la entrega se publica en el GitHub principal, sin necesitar otro repositorio remoto.

`memoria/capturas` contiene 11 capturas originales nuevas; diez se utilizan en el PDF y la adicional muestra el proyecto sincronizado en Android Studio. `memoria/evidencias` reúne el JSON recibido, Logcat, las pruebas y las compilaciones. Para regenerar el PDF, desde esta carpeta: `python memoria/generar_pdf.py`, con ReportLab y Pillow instalados.

No se necesitan servicios propios ni la VM Ubuntu para ejecutar esta sesión. El SDK, AVD, compilaciones, cachés, archivos locales y claves de firma no forman parte del repositorio.
