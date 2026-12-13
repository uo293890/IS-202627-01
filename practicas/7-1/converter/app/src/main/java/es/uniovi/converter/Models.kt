package es.uniovi.converter

import okhttp3.OkHttpClient
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

data class Rates(val USD: Double?)
data class ExchangeRateResponse(val amount: Double?, val base: String?, val date: String?, val rates: Rates?) {
    fun validRate(): Double {
        val rate = rates?.USD
        require(base == "EUR" && amount == 1.0 && rate != null && rate.isFinite() && rate > 0)
        require(date?.matches(Regex("\\d{4}-\\d{2}-\\d{2}")) == true)
        return rate
    }
}

interface ExchangeRateApi {
    @GET("latest")
    suspend fun convert(@Query("from") from: String, @Query("to") to: String,
                        @Query("amount") amount: Double): Response<ExchangeRateResponse>
}

object RetrofitClient {
    private const val BASE_URL = "https://api.frankfurter.app/"
    val api: ExchangeRateApi by lazy {
        val client = OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS).readTimeout(20, TimeUnit.SECONDS)
            .callTimeout(30, TimeUnit.SECONDS).retryOnConnectionFailure(false).build()
        Retrofit.Builder().baseUrl(BASE_URL).client(client)
            .addConverterFactory(GsonConverterFactory.create()).build()
            .create(ExchangeRateApi::class.java)
    }
}
