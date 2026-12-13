package es.uniovi.amigos

import android.Manifest
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.os.Bundle
import android.util.Log
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.activity.enableEdgeToEdge
import androidx.activity.SystemBarStyle
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.preference.PreferenceManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.CopyrightOverlay
import org.osmdroid.views.overlay.Marker

class MainActivity : AppCompatActivity() {
    private val viewModel: MainViewModel by viewModels()
    private var map: MapView? = null
    private var nameDialog: AlertDialog? = null
    private var receiverRegistered = false
    private val locationPermission = registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
        if (hasPrecisePermission() && lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) viewModel.startLocationUpdates()
    }
    private val updateReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                MyFirebaseMessagingService.ACTION_UPDATE -> {
                    Log.d("AmigosActivity", "Aviso FCM recibido; solicitar lista")
                    viewModel.getAmigosList("aviso FCM")
                }
                MyFirebaseMessagingService.ACTION_TOKEN -> viewModel.syncDeviceToken()
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(statusBarStyle = SystemBarStyle.dark(android.graphics.Color.TRANSPARENT))
        setContentView(R.layout.activity_main)
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.root)) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }
        viewModel.identity.observe(this) { findViewById<TextView>(R.id.identity).text = it }
        viewModel.status.observe(this) { findViewById<TextView>(R.id.status).text = it }
        viewModel.gps.observe(this) { findViewById<TextView>(R.id.gps).text = it }
        viewModel.fcm.observe(this) { findViewById<TextView>(R.id.fcm).text = it }
        findViewById<Button>(R.id.refresh).setOnClickListener { viewModel.getAmigosList() }
        findViewById<Button>(R.id.identify).setOnClickListener { askUserName() }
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
                overlays.add(CopyrightOverlay(this@MainActivity))
                if (lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) onResume()
            }
            centrarMapaEnEuropa()
            // Observar despues de inicializar el mapa resuelve la carrera mapa/REST.
            viewModel.amigosList.observe(this@MainActivity) { friends ->
                Log.d("AmigosActivity", "Observer notificado; n=${friends.size}")
                paintAmigosList(friends)
            }
        }
        if (viewModel.userName.isBlank()) askUserName()
        Log.d("AmigosActivity", "onCreate activity=${hashCode()} vm=${viewModel.hashCode()} id=${viewModel.userId}")
    }

    private fun centrarMapaEnEuropa() {
        map?.controller?.setZoom(5.5)
        map?.controller?.setCenter(GeoPoint(48.8583, 2.2944))
    }
    private fun paintAmigosList(friends: List<Amigo>) {
        map?.let { currentMap ->
            currentMap.overlays.filterIsInstance<Marker>().forEach { it.closeInfoWindow() }
            currentMap.overlays.removeAll { it is Marker }
            friends.filter { it.posicionValida() }.forEach { friend ->
                currentMap.overlays.add(Marker(currentMap).apply {
                    position = GeoPoint(friend.lati, friend.longi)
                    setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_BOTTOM)
                    title = friend.name
                    snippet = "${friend.lati}, ${friend.longi}"
                })
            }
            currentMap.invalidate()
        }
    }
    private fun askUserName() {
        if (nameDialog?.isShowing == true) return
        val input = EditText(this).apply {
            hint = getString(R.string.name_hint)
            setText(viewModel.userName)
            setSingleLine()
        }
        nameDialog = AlertDialog.Builder(this).setTitle(R.string.name_title)
            .setView(input).setPositiveButton(R.string.connect) { _, _ ->
                viewModel.setUserName(input.text.toString())
                requestLocationPermission()
            }.setNegativeButton(R.string.cancel, null).create()
        nameDialog?.show()
    }
    private fun hasPrecisePermission() = ContextCompat.checkSelfPermission(this,
        Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
    private fun requestLocationPermission() {
        if (hasPrecisePermission()) viewModel.startLocationUpdates()
        else locationPermission.launch(arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION))
    }
    override fun onResume() {
        super.onResume(); map?.onResume()
        val filter = IntentFilter(MyFirebaseMessagingService.ACTION_UPDATE).apply { addAction(MyFirebaseMessagingService.ACTION_TOKEN) }
        ContextCompat.registerReceiver(this, updateReceiver, filter, ContextCompat.RECEIVER_NOT_EXPORTED)
        receiverRegistered = true
        // Recupera tambien cambios ocurridos mientras la app estaba en segundo plano.
        viewModel.getAmigosList("reanudar")
        viewModel.syncDeviceToken()
        if (hasPrecisePermission()) viewModel.startLocationUpdates()
        viewModel.startLabPolling()
    }
    override fun onPause() {
        if (receiverRegistered) { unregisterReceiver(updateReceiver); receiverRegistered = false }
        viewModel.stopForegroundWork()
        map?.onPause(); super.onPause()
    }
    override fun onDestroy() {
        nameDialog?.dismiss(); map?.onDetach(); super.onDestroy()
    }
}
