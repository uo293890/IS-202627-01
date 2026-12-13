package es.uniovi.converter

import androidx.arch.core.executor.testing.InstantTaskExecutorRule
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.io.IOException

class ConverterTest {
    @get:Rule val liveDataRule = InstantTaskExecutorRule()

    @Test fun conversionesEnAmbosSentidosYComaDecimal() {
        assertEquals(116.0, Conversion.convert("100", 1.16)!!, 0.00001)
        assertEquals(100.0, Conversion.convert("116", 1.0 / 1.16)!!, 0.00001)
        assertEquals(10.5, Conversion.convert(" 10,5 ", 1.0)!!, 0.00001)
        assertEquals(0.0, Conversion.convert("0", 1.16)!!, 0.0)
    }
    @Test fun entradasInvalidasNoProducenResultados() {
        for (text in listOf("", "abc", "1,2.3", "NaN", "Infinity", "-1", "1e309"))
            assertNull(text, Conversion.convert(text, 1.16))
        assertNull(Conversion.convert("100", 0.0))
        assertNull(Conversion.convert("1e308", 100.0))
    }
    @Test fun retrofitEnviaParametrosYLeeElJson() = runBlocking {
        val server = MockWebServer()
        server.enqueue(MockResponse().setBody("""{"amount":1.0,"base":"EUR","date":"2026-12-11","rates":{"USD":1.082}}"""))
        server.start()
        try {
            val api = Retrofit.Builder().baseUrl(server.url("/"))
                .addConverterFactory(GsonConverterFactory.create()).build().create(ExchangeRateApi::class.java)
            val body = api.convert("EUR", "USD", 1.0).body()!!
            assertEquals(1.082, body.validRate(), 0.000001)
            assertEquals("2026-12-11", body.date)
            val request = server.takeRequest()
            assertEquals("GET", request.method)
            assertEquals("/latest?from=EUR&to=USD&amount=1.0", request.path)
        } finally { server.shutdown() }
    }
    @Test fun respuestaIncompletaOInvalidaSeRechaza() {
        for (response in listOf(ExchangeRateResponse(1.0,"EUR","2026-12-11",null),
            ExchangeRateResponse(1.0,"EUR","2026-12-11",Rates(0.0)),
            ExchangeRateResponse(1.0,"USD","2026-12-11",Rates(1.082)),
            ExchangeRateResponse(1.0,"EUR",null,Rates(1.082)))) {
            assertThrows(IllegalArgumentException::class.java) { response.validRate() }
        }
    }
    @Test fun viewModelEvitaPeticionesDuplicadasDuranteYDespuesDeLaDescarga() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            var calls = 0
            val api = object : ExchangeRateApi {
                override suspend fun convert(from: String, to: String, amount: Double): Response<ExchangeRateResponse> {
                    calls++; delay(100)
                    return Response.success(ExchangeRateResponse(1.0,"EUR","2026-12-11",Rates(1.082)))
                }
            }
            val vm = MainViewModel(api)
            vm.fetchExchangeRate(); vm.fetchExchangeRate()
            assertEquals(1, vm.solicitudes)
            advanceUntilIdle()
            vm.fetchExchangeRate(); advanceUntilIdle()
            assertEquals(1, calls)
            assertTrue(vm.yaDescargado)
            assertEquals(1.082, vm.euroToDollar, 0.00001)
            assertEquals("2026-12-11", vm.state.value!!.fecha)
        } finally { Dispatchers.resetMain() }
    }
    @Test fun errorDeRedConservaValorInicialYPermiteReintentar() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            var calls = 0
            val api = object : ExchangeRateApi {
                override suspend fun convert(from: String, to: String, amount: Double): Response<ExchangeRateResponse> {
                    if (++calls == 1) throw IOException("Sin red en prueba controlada")
                    return Response.success(ExchangeRateResponse(1.0,"EUR","2026-12-11",Rates(1.082)))
                }
            }
            val vm = MainViewModel(api)
            vm.fetchExchangeRate(); advanceUntilIdle()
            assertTrue(vm.state.value!!.error)
            assertFalse(vm.state.value!!.cargando)
            assertEquals(1.16, vm.euroToDollar, 0.00001)
            vm.fetchExchangeRate(); advanceUntilIdle()
            assertTrue(vm.yaDescargado)
            assertEquals(2, calls)
        } finally { Dispatchers.resetMain() }
    }
}
