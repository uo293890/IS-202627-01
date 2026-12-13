package es.uniovi.amigos

import android.app.Application
import androidx.arch.core.executor.testing.InstantTaskExecutorRule
import androidx.lifecycle.ViewModelStore
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import okhttp3.MediaType
import okhttp3.ResponseBody
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import retrofit2.Response

@OptIn(ExperimentalCoroutinesApi::class)
class AmigosTest {
    @get:Rule val liveDataRule = InstantTaskExecutorRule()
    private val dispatcher = StandardTestDispatcher()
    private val store = ViewModelStore()
    @Before fun setup() { Dispatchers.setMain(dispatcher) }
    @After fun cleanup() { store.clear(); Dispatchers.resetMain() }

    private class Api : AmigosApiService {
        val alumno = Amigo(7, "Alumno", 43.0, -5.0)
        var lista: Response<List<Amigo>> = Response.success(listOf(alumno))
        var lookup: Response<Amigo> = Response.success(alumno)
        var lookupGate: CompletableDeferred<Unit>? = null
        val posiciones = mutableListOf<Pair<Int, LocationPayload>>()
        val tokens = mutableListOf<Pair<Int, String>>()
        override suspend fun getAmigos() = lista
        override suspend fun getAmigoByName(name: String): Response<Amigo> { lookupGate?.await(); return lookup }
        override suspend fun updateAmigoPosition(id: Int, payload: LocationPayload): Response<Amigo> {
            posiciones.add(id to payload); return Response.success(alumno)
        }
        override suspend fun updateAmigoDeviceToken(id: Int, payload: DeviceTokenPayload): Response<Amigo> {
            tokens.add(id to payload.device); return Response.success(alumno)
        }
    }
    private fun vm(api: Api, token: String? = null) = MainViewModel(Application(), api) { token }.also { store.put("vm", it) }
    private fun <T> error404(): Response<T> = Response.error(404, ResponseBody.create(MediaType.parse("application/json"), "{}"))

    @Test fun gpsAntesDelIdSeEnviaAlResolverLaIdentidad() = runTest(dispatcher) {
        val api = Api().apply { lookupGate = CompletableDeferred() }
        val vm = vm(api)
        vm.acceptLocation(LocationPayload("48.8583", "2.2944"))
        vm.setUserName("Alumno"); runCurrent()
        assertNull(vm.userId); assertTrue(api.posiciones.isEmpty())
        api.lookupGate!!.complete(Unit); runCurrent()
        assertEquals(7, vm.userId)
        assertEquals(listOf(7 to LocationPayload("48.8583", "2.2944")), api.posiciones)
    }
    @Test fun errorDeRedConservaLaUltimaLista() = runTest(dispatcher) {
        val api = Api(); val vm = vm(api)
        vm.getAmigosList(); runCurrent()
        api.lista = Response.error(500, ResponseBody.create(null, "fallo"))
        vm.getAmigosList(); runCurrent()
        assertEquals(listOf(api.alumno), vm.amigosList.value)
        assertTrue(vm.status.value!!.contains("500"))
    }
    @Test fun nombreInexistenteNoActualizaOtroUsuario() = runTest(dispatcher) {
        val api = Api().apply { lookup = error404() }; val vm = vm(api)
        vm.acceptLocation(LocationPayload("40", "-3")); vm.setUserName("NoExiste"); runCurrent()
        assertNull(vm.userId); assertTrue(api.posiciones.isEmpty()); assertTrue(api.tokens.isEmpty())
    }
    @Test fun registroDeTokenUsaElIdDeLaConsulta() = runTest(dispatcher) {
        val api = Api(); val vm = vm(api, "token-ficticio-de-test")
        vm.setUserName("Alumno"); runCurrent()
        assertEquals(listOf(7 to "token-ficticio-de-test"), api.tokens)
        assertEquals("FCM registrado", vm.fcm.value)
    }
    @Test fun denegarGpsNoInterrumpeLaConsultaDeAmigos() = runTest(dispatcher) {
        val api = Api(); val vm = vm(api)
        vm.startLocationUpdates(flowOf(LocationResult.PermissionDenied)); vm.getAmigosList(); runCurrent()
        assertEquals(1, vm.amigosList.value!!.size)
        assertTrue(vm.gps.value!!.contains("sin permiso")); assertTrue(api.posiciones.isEmpty())
    }
    @Test fun posicionInvalidaNoDebePintarse() {
        assertFalse(Amigo(1, "A", Double.NaN, 0.0).posicionValida())
        assertFalse(Amigo(1, "A", 91.0, 0.0).posicionValida())
        assertTrue(Amigo(1, "A", 48.8583, 2.2944).posicionValida())
    }
    @Test fun retrofitAceptaCoordenadasComoCadenas() = runTest {
        val server = MockWebServer(); server.start()
        try {
            server.enqueue(MockResponse().setBody("[{\"id\":7,\"name\":\"Alumno\",\"lati\":\"43.3\",\"longi\":\"-5.8\",\"device\":\"no-se-modela\"}]"))
            val result = RetrofitClient.create(server.url("/").toString()).getAmigos()
            assertEquals(43.3, result.body()!!.single().lati, 0.0001)
            assertEquals("/api/amigos", server.takeRequest().path)
        } finally { server.shutdown() }
    }
    @Test fun putConservaElContratoDeCadenasDeP22() = runTest {
        val server = MockWebServer(); server.start()
        try {
            server.enqueue(MockResponse().setBody("{\"id\":7,\"name\":\"Alumno\",\"lati\":\"40\",\"longi\":\"-3\"}"))
            RetrofitClient.create(server.url("/").toString()).updateAmigoPosition(7, LocationPayload("40", "-3"))
            val request = server.takeRequest()
            assertEquals("PUT", request.method); assertEquals("/api/amigo/7", request.path)
            assertEquals("{\"lati\":\"40\",\"longi\":\"-3\"}", request.body.readUtf8())
        } finally { server.shutdown() }
    }
}
