package es.uniovi.converter

import android.content.Context
import android.os.Bundle
import android.util.Log
import android.view.View
import android.view.inputmethod.InputMethodManager
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import java.util.Locale

class MainActivity : AppCompatActivity() {
    private val viewModel: MainViewModel by viewModels()
    private lateinit var editTextEuros: EditText
    private lateinit var editTextDollars: EditText

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main)) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }
        editTextEuros = findViewById(R.id.editTextEuros)
        editTextDollars = findViewById(R.id.editTextDollars)
        val rateText = findViewById<TextView>(R.id.rateText)
        val retry = findViewById<Button>(R.id.retryButton)
        retry.setOnClickListener { viewModel.fetchExchangeRate() }
        viewModel.state.observe(this) { state ->
            rateText.text = when {
                state.cargando -> getString(R.string.rate_loading, state.tasa)
                state.error -> getString(R.string.rate_error, state.tasa)
                state.descargado -> getString(R.string.rate_updated, state.tasa, state.fecha)
                else -> getString(R.string.rate_initial, state.tasa)
            }
            retry.visibility = if (state.error) View.VISIBLE else View.GONE
        }
        Log.d("ConverterActivity", "onCreate activity=${hashCode()} vm=${viewModel.hashCode()}")
        viewModel.fetchExchangeRate()
    }

    fun onClickToDollars(view: View) = convert(editTextEuros, editTextDollars, viewModel.euroToDollar)
    fun onClickToEuros(view: View) = convert(editTextDollars, editTextEuros, 1.0 / viewModel.euroToDollar)

    private fun convert(source: EditText, destination: EditText, factor: Double) {
        val result = Conversion.convert(source.text.toString(), factor)
        if (result == null) {
            destination.setText("")
            source.error = getString(R.string.invalid_amount)
        } else {
            source.error = null
            destination.setText(String.format(Locale.US, "%.2f", result))
            (getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager)
                .hideSoftInputFromWindow(source.windowToken, 0)
            findViewById<View>(R.id.main).requestFocus()
        }
    }
}
