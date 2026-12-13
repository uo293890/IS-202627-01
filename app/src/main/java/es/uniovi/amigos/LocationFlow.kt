package es.uniovi.amigos

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Bundle
import android.os.Looper
import androidx.core.content.ContextCompat
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow

sealed class LocationResult {
    data class NewLocation(val location: Location) : LocationResult()
    data object PermissionDenied : LocationResult()
    data object ProviderDisabled : LocationResult()
}

fun Context.createLocationFlow(): Flow<LocationResult> = callbackFlow {
    val ctx = applicationContext
    val manager = ctx.getSystemService(Context.LOCATION_SERVICE) as LocationManager
    if (ContextCompat.checkSelfPermission(ctx, Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
        trySend(LocationResult.PermissionDenied); close(); return@callbackFlow
    }
    val listener = object : LocationListener {
        override fun onLocationChanged(location: Location) { trySend(LocationResult.NewLocation(location)) }
        override fun onProviderDisabled(provider: String) { trySend(LocationResult.ProviderDisabled) }
        override fun onProviderEnabled(provider: String) = Unit
        @Deprecated("Interfaz anterior a API 29")
        override fun onStatusChanged(provider: String?, status: Int, extras: Bundle?) = Unit
    }
    if (!manager.isProviderEnabled(LocationManager.GPS_PROVIDER)) trySend(LocationResult.ProviderDisabled)
    try {
        manager.requestLocationUpdates(LocationManager.GPS_PROVIDER, 5000L, 10f, listener, Looper.getMainLooper())
    } catch (_: SecurityException) { trySend(LocationResult.PermissionDenied); close() }
    awaitClose { manager.removeUpdates(listener) }
}
