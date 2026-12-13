package es.uniovi.converter

import android.util.Log
import androidx.lifecycle.LiveData
import androidx.lifecycle.MutableLiveData
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch

data class RateUiState(val tasa: Double = 1.16, val fecha: String? = null,
                       val descargado: Boolean = false, val cargando: Boolean = false,
                       val error: Boolean = false)

class MainViewModel(private val api: ExchangeRateApi = RetrofitClient.api) : ViewModel() {
    private val mutableState = MutableLiveData(RateUiState())
    val state: LiveData<RateUiState> = mutableState
    val euroToDollar: Double get() = mutableState.value!!.tasa
    val yaDescargado: Boolean get() = mutableState.value!!.descargado
    var solicitudes: Int = 0
        private set

    init { Log.d("ConverterVM", "ViewModel creado id=${hashCode()}") }

    fun fetchExchangeRate() {
        val previous = mutableState.value!!
        if (previous.descargado || previous.cargando) return
        mutableState.value = previous.copy(cargando = true, error = false)
        solicitudes++
        Log.d("ConverterVM", "Solicitud $solicitudes id=${hashCode()}")
        viewModelScope.launch {
            try {
                val response = api.convert("EUR", "USD", 1.0)
                check(response.isSuccessful) { "HTTP ${response.code()}" }
                val body = checkNotNull(response.body())
                val rate = body.validRate()
                mutableState.value = RateUiState(rate, body.date, descargado = true)
                Log.d("ConverterVM", "Cambio actualizado: $rate fecha=${body.date} id=${this@MainViewModel.hashCode()}")
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                mutableState.value = previous.copy(error = true)
                Log.e("ConverterVM", "No se pudo actualizar el cambio", error)
            }
        }
    }
}
