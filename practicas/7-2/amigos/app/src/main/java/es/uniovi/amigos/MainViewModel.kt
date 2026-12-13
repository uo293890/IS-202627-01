package es.uniovi.amigos

import android.app.Application
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import androidx.lifecycle.viewModelScope
import com.google.firebase.FirebaseApp
import com.google.firebase.messaging.FirebaseMessaging
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await

class MainViewModel @JvmOverloads constructor(
    application: Application,
    private val api: AmigosApiService = RetrofitClient.api,
    private val tokenProvider: suspend () -> String? = {
        if (FirebaseApp.getApps(application).isEmpty()) null
        else FirebaseMessaging.getInstance().token.await()
    },
) : AndroidViewModel(application) {
    private val _amigosList = MutableLiveData<List<Amigo>>(emptyList())
    val amigosList: LiveData<List<Amigo>> = _amigosList
    private val _status = MutableLiveData("Cargando amigos...")
    val status: LiveData<String> = _status
    private val _identity = MutableLiveData("Sin identificar")
    val identity: LiveData<String> = _identity
    private val _gps = MutableLiveData("GPS sin permiso")
    val gps: LiveData<String> = _gps
    private val _fcm = MutableLiveData("FCM sin registrar")
    val fcm: LiveData<String> = _fcm
    var userName = ""
        private set
    var userId: Int? = null
        private set
    private var latestLocation: LocationPayload? = null
    private var locationJob: Job? = null
    private var identityJob: Job? = null
    private var refreshJob: Job? = null
    private var positionJob: Job? = null
    private var tokenJob: Job? = null
    private var refreshPending = false
    private var pollingJob: Job? = null

    init { Log.d("AmigosVM", "ViewModel creado vm=${hashCode()}") }

    fun getAmigosList(reason: String = "manual") {
        refreshPending = true
        if (refreshJob?.isActive == true) return
        refreshJob = viewModelScope.launch {
            do {
                refreshPending = false
                try {
                    val response = api.getAmigos()
                    val list = response.body()
                    if (!response.isSuccessful || list == null) {
                        _status.value = "Error HTTP ${response.code()}; se conserva el mapa"
                    } else {
                        _amigosList.value = list.orEmpty()
                        _status.value = "${list.size} amigos · $reason"
                        Log.d("AmigosVM", "GET amigos OK n=${list.size} motivo=$reason; despues de publicar LiveData")
                    }
                } catch (e: CancellationException) { throw e
                } catch (_: Exception) { _status.value = "Sin conexion; se conserva el mapa" }
            } while (refreshPending)
        }
    }

    fun setUserName(name: String) {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) return
        identityJob?.cancel(); positionJob?.cancel(); tokenJob?.cancel()
        userName = trimmed
        userId = null
        _identity.value = "Buscando $trimmed..."
        identityJob = viewModelScope.launch {
            try {
                val response = api.getAmigoByName(trimmed)
                val friend = response.body()
                if (!response.isSuccessful || friend == null) {
                    _identity.value = "Nombre no encontrado (HTTP ${response.code()})"
                    return@launch
                }
                userId = friend.id
                _identity.value = "${friend.name} · id ${friend.id}"
                Log.d("AmigosVM", "Identidad resuelta id=${friend.id}")
                // El GPS pudo llegar antes que el id: conserva y envia esa posicion.
                latestLocation?.let { uploadPosition(it) }
                syncDeviceToken()
            } catch (e: CancellationException) { throw e
            } catch (_: Exception) { _identity.value = "No se pudo consultar el nombre" }
        }
    }

    fun startLocationUpdates(events: Flow<LocationResult> = getApplication<Application>().createLocationFlow()) {
        if (locationJob?.isActive == true) return
        locationJob = viewModelScope.launch {
            events.collect { result ->
                when (result) {
                    is LocationResult.NewLocation -> acceptLocation(LocationPayload(
                        result.location.latitude.toString(), result.location.longitude.toString()))
                    LocationResult.PermissionDenied -> { _gps.value = "GPS sin permiso; mapa disponible" }
                    LocationResult.ProviderDisabled -> { _gps.value = "GPS desactivado; mapa disponible" }
                }
            }
        }
    }

    internal fun acceptLocation(payload: LocationPayload) {
        latestLocation = payload
        _gps.value = "GPS ${payload.lati}, ${payload.longi}"
        Log.d("AmigosVM", "Posicion GPS recibida; identidad lista=${userId != null}")
        uploadPosition(payload)
    }

    private fun uploadPosition(payload: LocationPayload) {
        userId?.let { idNoNulo ->
            positionJob?.cancel()
            positionJob = viewModelScope.launch {
                try {
                    val response = api.updateAmigoPosition(idNoNulo, payload)
                    if (response.isSuccessful) {
                        _gps.value = "GPS enviado · ${payload.lati}, ${payload.longi}"
                        Log.d("AmigosVM", "PUT posicion OK id=$idNoNulo")
                    } else _gps.value = "Error GPS HTTP ${response.code()}"
                } catch (e: CancellationException) { throw e
                } catch (_: Exception) { _gps.value = "No se pudo enviar el GPS" }
            }
        }
    }

    fun syncDeviceToken() {
        val id = userId ?: return
        tokenJob?.cancel()
        tokenJob = viewModelScope.launch {
            try {
                val token = tokenProvider()
                if (token.isNullOrBlank()) {
                    _fcm.value = "FCM pendiente de configurar"; return@launch
                }
                val response = api.updateAmigoDeviceToken(id, DeviceTokenPayload(token))
                _fcm.value = if (response.isSuccessful) "FCM registrado" else "Error FCM HTTP ${response.code()}"
                Log.d("AmigosVM", "Registro FCM: HTTP ${response.code()} (token oculto)")
            } catch (e: CancellationException) { throw e
            } catch (_: Exception) { _fcm.value = "No se pudo registrar FCM" }
        }
    }

    // Etapa intermedia del ejercicio 8. La compilacion final no inicia el bucle.
    fun startLabPolling() {
        if (!BuildConfig.DEBUG || !BuildConfig.LAB_POLLING || pollingJob?.isActive == true) return
        pollingJob = viewModelScope.launch {
            while (true) { getAmigosList("polling 5 s"); delay(5000) }
        }
    }
    fun stopForegroundWork() {
        locationJob?.cancel(); locationJob = null
        pollingJob?.cancel(); pollingJob = null
    }
}
