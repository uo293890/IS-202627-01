package es.uniovi.converter

import android.os.Bundle
import android.util.Log
import android.view.View
import android.widget.EditText
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

/** Pasos intermedios del guion; estas actividades no se incluyen en release. */
open class FixedRateActivity : AppCompatActivity() {
    protected var euroToDollar = 1.16
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        findViewById<TextView>(R.id.rateText).text = getString(R.string.rate_initial, euroToDollar)
    }
    open fun onClickToDollars(view: View) = convert(R.id.editTextEuros, R.id.editTextDollars, euroToDollar)
    open fun onClickToEuros(view: View) = convert(R.id.editTextDollars, R.id.editTextEuros, 1.0 / euroToDollar)
    private fun convert(source: Int, destination: Int, factor: Double) {
        val number = Conversion.convert(findViewById<EditText>(source).text.toString(), factor)
        findViewById<EditText>(destination).setText(number?.let { String.format(Locale.US, "%.2f", it) } ?: "")
    }
}
class ToastActivity : FixedRateActivity() {
    override fun onClickToDollars(view: View) { notice() }
    override fun onClickToEuros(view: View) { notice() }
    private fun notice() {
        Toast.makeText(this, R.string.button_pressed, Toast.LENGTH_SHORT).show()
        Log.d("ConverterToast", "¡Me han pulsado!")
    }
}
class BlockingActivity : FixedRateActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Experimento intencionadamente incorrecto: provoca NetworkOnMainThreadException.
        val connection = URL("https://api.frankfurter.app/latest?from=EUR&to=USD").openConnection() as HttpURLConnection
        try {
            val json = connection.inputStream.bufferedReader().use { it.readText() }
            euroToDollar = JSONObject(json).getJSONObject("rates").getDouble("USD")
        } finally { connection.disconnect() }
    }
}
class ActivityRateActivity : FixedRateActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Log.d("ConverterAntesVM", "Solicitud en onCreate activity=${hashCode()}")
        lifecycleScope.launch {
            try {
                val response = RetrofitClient.api.convert("EUR", "USD", 1.0)
                check(response.isSuccessful)
                val body = checkNotNull(response.body())
                euroToDollar = body.validRate()
                findViewById<TextView>(R.id.rateText).text = getString(R.string.rate_updated, euroToDollar, body.date)
                Toast.makeText(this@ActivityRateActivity, getString(R.string.rate_toast, euroToDollar), Toast.LENGTH_SHORT).show()
                Log.d("ConverterAntesVM", "Cambio actualizado: $euroToDollar activity=${this@ActivityRateActivity.hashCode()}")
            } catch (cancelled: CancellationException) { throw cancelled }
            catch (error: Exception) { Log.e("ConverterAntesVM", "Error de red", error) }
        }
    }
}
