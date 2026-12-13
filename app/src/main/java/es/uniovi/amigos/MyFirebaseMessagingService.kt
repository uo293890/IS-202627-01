package es.uniovi.amigos

import android.content.Intent
import android.util.Log
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

class MyFirebaseMessagingService : FirebaseMessagingService() {
    override fun onMessageReceived(message: RemoteMessage) {
        Log.d("AmigosFCM", "Mensaje FCM recibido; id=${message.messageId}")
        sendBroadcast(Intent(ACTION_UPDATE).setPackage(packageName))
    }
    override fun onNewToken(token: String) {
        // Nunca escribir el token en logs. La Activity vuelve a consultarlo
        // al resolver la identidad o al volver a primer plano.
        Log.d("AmigosFCM", "Nuevo token FCM recibido (valor oculto)")
        sendBroadcast(Intent(ACTION_TOKEN).setPackage(packageName))
    }
    companion object {
        const val ACTION_UPDATE = "es.uniovi.amigos.updateFromServer"
        const val ACTION_TOKEN = "es.uniovi.amigos.tokenChanged"
    }
}
