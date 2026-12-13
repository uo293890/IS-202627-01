package es.uniovi.amigos

import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.lifecycle.lifecycleScope
import androidx.preference.PreferenceManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint
import org.osmdroid.views.MapView

class MainActivity : AppCompatActivity() {
    private var map: MapView? = null
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.root)) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(bars.left, 0, bars.right, bars.bottom)
            insets
        }
        lifecycleScope.launch {
            withContext(Dispatchers.IO) {
                val ctx = applicationContext
                Configuration.getInstance().apply {
                    load(ctx, PreferenceManager.getDefaultSharedPreferences(ctx))
                    userAgentValue = "es.uniovi.amigos/1.0 (university laboratory)"
                    osmdroidBasePath = java.io.File(ctx.filesDir, "osmdroid")
                    osmdroidTileCache = java.io.File(ctx.cacheDir, "tiles")
                }
            }
            map = findViewById<MapView>(R.id.map).apply {
                setTileSource(TileSourceFactory.MAPNIK)
                setMultiTouchControls(true)
                onResume()
            }
            // Ejercicio 1: zoom predeterminado. El centrado se añade en el siguiente commit.
        }
    }
    private fun centrarMapaEnEuropa() {
        map?.controller?.setZoom(5.5)
        map?.controller?.setCenter(GeoPoint(48.8583, 2.2944))
    }
    override fun onResume() { super.onResume(); map?.onResume() }
    override fun onPause() { map?.onPause(); super.onPause() }
    override fun onDestroy() { map?.onDetach(); super.onDestroy() }
}
