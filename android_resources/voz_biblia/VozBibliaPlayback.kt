package com.flet.app_ce_19

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.media.MediaMetadata
import android.media.MediaPlayer
import android.media.session.MediaSession
import android.media.session.PlaybackState
import android.os.Build
import android.os.IBinder
import android.os.PowerManager

class VozBibliaPlayback : Service() {
    companion object {
        const val CARGAR = "ce19.voz.CARGAR"
        private const val ANTERIOR = "ce19.voz.ANTERIOR"
        private const val SIGUIENTE = "ce19.voz.SIGUIENTE"
        private const val PAUSA = "ce19.voz.PAUSA"
        private const val REPRODUCIR = "ce19.voz.REPRODUCIR"
        private const val DETENER = "ce19.voz.DETENER"
        private const val CANAL = "ce19_voz_biblia"
        private const val NOTIFICACION = 192701
    }

    private lateinit var sesion: MediaSession
    private lateinit var audio: AudioManager
    private lateinit var notificaciones: NotificationManager
    private var reproductor: MediaPlayer? = null
    private var archivos = emptyList<String>()
    private var titulos = emptyList<String>()
    private var indice = 0
    private var preparado = false
    private var deseaReproducir = false
    private var tieneFoco = false
    private var solicitudFoco: AudioFocusRequest? = null
    private val atributos = AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()
    private val escuchaFoco = AudioManager.OnAudioFocusChangeListener { cambio ->
        when (cambio) {
            AudioManager.AUDIOFOCUS_LOSS -> stopSelf()
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT, AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK -> {
                tieneFoco = false
                if (preparado) reproductor?.pause()
                actualizarEstado(PlaybackState.STATE_PAUSED)
            }
            AudioManager.AUDIOFOCUS_GAIN -> {
                tieneFoco = true
                if (deseaReproducir && preparado) iniciar()
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        audio = getSystemService(AudioManager::class.java)
        notificaciones = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) {
            notificaciones.createNotificationChannel(NotificationChannel(
                CANAL, "Lectura bíblica grabada", NotificationManager.IMPORTANCE_LOW,
            ))
        }
        sesion = MediaSession(this, "CE19 Biblia").apply {
            setCallback(object : MediaSession.Callback() {
                override fun onPlay() = iniciar()
                override fun onPause() = pausar()
                override fun onSkipToNext() = avanzar(1)
                override fun onSkipToPrevious() = avanzar(-1)
                override fun onStop() = stopSelf()
            })
            isActive = true
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            CARGAR -> {
                archivos = intent.getStringArrayListExtra("archivos").orEmpty()
                titulos = intent.getStringArrayListExtra("titulos").orEmpty()
                indice = 0
                startForeground(NOTIFICACION, notificacion(false))
                if (archivos.isEmpty()) stopSelf() else cargar()
            }
            ANTERIOR -> avanzar(-1)
            SIGUIENTE -> avanzar(1)
            PAUSA -> pausar()
            REPRODUCIR -> iniciar()
            DETENER, null -> stopSelf()
        }
        return START_NOT_STICKY
    }

    private fun cargar() {
        liberarReproductor()
        deseaReproducir = true
        val titulo = titulos.getOrNull(indice) ?: "Biblia"
        sesion.setMetadata(MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE, titulo)
            .putString(MediaMetadata.METADATA_KEY_ARTIST, "CE19 · Mi voz").build())
        actualizarEstado(PlaybackState.STATE_BUFFERING)
        val nuevo = MediaPlayer()
        reproductor = nuevo
        try {
            nuevo.setAudioAttributes(atributos)
            nuevo.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK)
            nuevo.setDataSource(archivos[indice])
            nuevo.setOnPreparedListener {
                if (reproductor !== it) return@setOnPreparedListener
                preparado = true
                if (deseaReproducir) iniciar()
            }
            nuevo.setOnCompletionListener { avanzar(1, terminarAlFinal = true) }
            nuevo.setOnErrorListener { _, _, _ -> avanzar(1, terminarAlFinal = true); true }
            nuevo.prepareAsync()
        } catch (error: Exception) {
            // Pasar al siguiente desde la cola del reproductor evita recursión con archivos dañados.
            android.os.Handler(mainLooper).post {
                if (reproductor === nuevo) avanzar(1, terminarAlFinal = true)
            }
        }
    }

    private fun iniciar() {
        deseaReproducir = true
        if (!preparado) return
        if (!pedirFoco()) {
            pausar()
            return
        }
        reproductor?.start()
        actualizarEstado(PlaybackState.STATE_PLAYING)
    }

    private fun pausar() {
        deseaReproducir = false
        if (preparado) reproductor?.pause()
        abandonarFoco()
        actualizarEstado(PlaybackState.STATE_PAUSED)
    }

    private fun avanzar(delta: Int, terminarAlFinal: Boolean = false) {
        val nueva = indice + delta
        if (nueva !in archivos.indices) {
            if (terminarAlFinal) stopSelf()
            return
        }
        indice = nueva
        cargar()
    }

    @Suppress("DEPRECATION")
    private fun pedirFoco(): Boolean {
        if (tieneFoco) return true
        val resultado = if (Build.VERSION.SDK_INT >= 26) {
            val solicitud = solicitudFoco ?: AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(atributos).setWillPauseWhenDucked(true)
                .setOnAudioFocusChangeListener(escuchaFoco).build()
            solicitudFoco = solicitud
            audio.requestAudioFocus(solicitud)
        } else audio.requestAudioFocus(escuchaFoco, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN)
        tieneFoco = resultado == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
        return tieneFoco
    }

    @Suppress("DEPRECATION")
    private fun abandonarFoco() {
        if (Build.VERSION.SDK_INT >= 26) solicitudFoco?.let { audio.abandonAudioFocusRequest(it) }
        else audio.abandonAudioFocus(escuchaFoco)
        tieneFoco = false
    }

    private fun actualizarEstado(estado: Int) {
        val acciones = PlaybackState.ACTION_PLAY_PAUSE or PlaybackState.ACTION_PLAY or PlaybackState.ACTION_PAUSE or
            PlaybackState.ACTION_STOP or PlaybackState.ACTION_SKIP_TO_NEXT or PlaybackState.ACTION_SKIP_TO_PREVIOUS
        sesion.setPlaybackState(PlaybackState.Builder().setActions(acciones)
            .setState(estado, if (preparado) (reproductor?.currentPosition ?: 0).toLong() else 0L,
                      if (estado == PlaybackState.STATE_PLAYING) 1f else 0f).build())
        notificaciones.notify(NOTIFICACION, notificacion(estado == PlaybackState.STATE_PLAYING))
    }

    @Suppress("DEPRECATION")
    private fun notificacion(enMarcha: Boolean): Notification {
        val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CANAL) else Notification.Builder(this)
        val abrir = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        fun accion(nombre: String, icono: Int, valor: String): Notification.Action {
            val intent = Intent(this, VozBibliaPlayback::class.java).setAction(valor)
            return Notification.Action.Builder(icono, nombre,
                PendingIntent.getService(this, 0, intent, PendingIntent.FLAG_IMMUTABLE)).build()
        }
        return builder.setSmallIcon(android.R.drawable.ic_media_play)
            .setContentTitle(titulos.getOrNull(indice) ?: "Biblia")
            .setContentText("CE19 · Mi voz").setContentIntent(abrir).setOnlyAlertOnce(true)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .addAction(accion("Anterior", android.R.drawable.ic_media_previous, ANTERIOR))
            .addAction(if (enMarcha) accion("Pausar", android.R.drawable.ic_media_pause, PAUSA)
                       else accion("Reproducir", android.R.drawable.ic_media_play, REPRODUCIR))
            .addAction(accion("Siguiente", android.R.drawable.ic_media_next, SIGUIENTE))
            .addAction(accion("Detener", android.R.drawable.ic_menu_close_clear_cancel, DETENER))
            .setStyle(Notification.MediaStyle().setMediaSession(sesion.sessionToken).setShowActionsInCompactView(0, 1, 2))
            .build()
    }

    private fun liberarReproductor() {
        reproductor?.release()
        reproductor = null
        preparado = false
    }

    override fun onDestroy() {
        liberarReproductor()
        abandonarFoco()
        sesion.release()
        stopForeground(STOP_FOREGROUND_REMOVE)
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
