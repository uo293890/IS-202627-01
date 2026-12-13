package es.uniovi.amigos

import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.PUT
import retrofit2.http.Path

// Gson convierte tambien las coordenadas que Flask devuelve como cadenas JSON.
data class Amigo(val id: Int, val name: String, val lati: Double, val longi: Double) {
    fun posicionValida() = lati.isFinite() && longi.isFinite() && lati in -90.0..90.0 && longi in -180.0..180.0
}
// La API de P2.2 exige cadenas en estos campos, aunque representen numeros.
data class LocationPayload(val lati: String, val longi: String)
data class DeviceTokenPayload(val device: String)

interface AmigosApiService {
    @GET("api/amigos") suspend fun getAmigos(): Response<List<Amigo>>
    @GET("api/amigo/byName/{name}") suspend fun getAmigoByName(@Path("name") name: String): Response<Amigo>
    @PUT("api/amigo/{id}") suspend fun updateAmigoPosition(@Path("id") id: Int, @Body payload: LocationPayload): Response<Amigo>
    @PUT("api/amigo/{id}") suspend fun updateAmigoDeviceToken(@Path("id") id: Int, @Body payload: DeviceTokenPayload): Response<Amigo>
}

object RetrofitClient {
    val api: AmigosApiService by lazy { create(BuildConfig.BACKEND_URL) }
    fun create(baseUrl: String): AmigosApiService = Retrofit.Builder()
        .baseUrl(baseUrl).addConverterFactory(GsonConverterFactory.create())
        .build().create(AmigosApiService::class.java)
}
