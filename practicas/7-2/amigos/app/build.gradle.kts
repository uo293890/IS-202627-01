import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    id("com.google.gms.google-services") version "4.4.4" apply false
}
if (file("google-services.json").exists()) apply(plugin = "com.google.gms.google-services")
val localConfig = Properties().apply {
    val configFile = rootProject.file("amigos.properties")
    if (configFile.exists()) configFile.inputStream().use { load(it) }
}
fun quoted(value: String) = "\"" + value.replace("\\", "\\\\").replace("\"", "\\\"") + "\""

android {
    namespace = "es.uniovi.amigos"
    compileSdk = 35
    buildToolsVersion = "36.1.0"
    buildFeatures { buildConfig = true }
    defaultConfig {
        applicationId = "es.uniovi.amigos"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        buildConfigField("boolean", "LAB_POLLING", (providers.gradleProperty("labPolling").orNull == "true").toString())
    }
    buildTypes {
        debug { buildConfigField("String", "BACKEND_URL", quoted(localConfig.getProperty("backend.url", "http://10.0.2.2:8072/"))) }
        release { buildConfigField("String", "BACKEND_URL", quoted(localConfig.getProperty("backend.url", "https://example.invalid/"))) }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    testOptions { unitTests.isReturnDefaultValues = true }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.appcompat)
    implementation(libs.androidx.activity.ktx)
    implementation(libs.material)
    implementation("org.osmdroid:osmdroid-android:6.1.13")
    implementation("androidx.preference:preference-ktx:1.2.1")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel-ktx:2.8.1")
    implementation("androidx.lifecycle:lifecycle-livedata-ktx:2.8.1")
    implementation("com.squareup.retrofit2:retrofit:2.9.0")
    implementation("com.squareup.retrofit2:converter-gson:2.9.0")
    implementation(platform("com.google.firebase:firebase-bom:33.7.0"))
    implementation("com.google.firebase:firebase-messaging")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-play-services:1.8.1")
    testImplementation(libs.junit)
    testImplementation("androidx.arch.core:core-testing:2.2.0")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.8.1")
    testImplementation("com.squareup.okhttp3:mockwebserver:3.14.9")
}
