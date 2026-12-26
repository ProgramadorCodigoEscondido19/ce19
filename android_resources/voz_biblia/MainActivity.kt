package com.flet.app_ce_19

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.media.MediaRecorder
import android.net.Uri
import android.os.Build
import android.provider.Settings
import android.system.Os
import androidx.core.content.FileProvider
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel
import java.io.File

class MainActivity : FlutterActivity() {
    private val codigoMicrofono = 3261
    private var permisoPendiente: Pair<MethodCall, MethodChannel.Result>? = null
    private var grabadora: MediaRecorder? = null
    private var borrador: File? = null
    private var destino: File? = null
    private var tomaLista = false

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "ce19/voz_biblia")
            .setMethodCallHandler(::atender)
    }

    private fun carpeta(call: MethodCall): File {
        val libro = requireNotNull(call.argument<Int>("libro"))
        val capitulo = requireNotNull(call.argument<Int>("capitulo"))
        require(libro in 1..66 && capitulo in 1..150)
        return File(filesDir, "voz_biblia/$libro/$capitulo")
    }

    private fun numero(call: MethodCall): Int = requireNotNull(call.argument<Int>("versiculo")).also {
        require(it in 0..176)
    }

    private fun atender(call: MethodCall, result: MethodChannel.Result) {
        try {
            when (call.method) {
                "ruta_actualizacion" -> result.success(archivoActualizacion().absolutePath)
                "instalar_actualizacion" -> result.success(instalarActualizacion())
                "listar" -> result.success(carpeta(call).listFiles().orEmpty().mapNotNull { archivo ->
                    archivo.nameWithoutExtension.toIntOrNull()?.takeIf {
                        archivo.extension == "m4a" && archivo.length() > 0 && it in 0..176
                    }
                }.sorted())
                "grabar" -> {
                    check(grabadora == null && permisoPendiente == null) { "Ya hay una grabación activa." }
                    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                        permisoPendiente = call to result
                        requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), codigoMicrofono)
                    } else {
                        iniciarGrabacion(call)
                        result.success(true)
                    }
                }
                "terminar" -> {
                    val activa = checkNotNull(grabadora) { "La grabación se interrumpió. Volvé a grabar." }
                    grabadora = null
                    try {
                        activa.stop()
                        tomaLista = (borrador?.length() ?: 0) > 0
                    } catch (error: RuntimeException) {
                        descartar()
                        throw IllegalStateException("Grabación demasiado corta o interrumpida.", error)
                    } finally {
                        activa.release()
                    }
                    check(tomaLista) { "La grabación no contiene audio." }
                    result.success(true)
                }
                "guardar" -> {
                    check(tomaLista) { "Primero grabá una toma." }
                    val temporal = checkNotNull(borrador)
                    val archivo = checkNotNull(destino)
                    Os.rename(temporal.absolutePath, archivo.absolutePath)
                    descartar()
                    result.success(true)
                }
                "descartar" -> { descartar(); result.success(true) }
                "borrar" -> {
                    val archivo = File(carpeta(call), "${numero(call)}.m4a")
                    check(!archivo.exists() || archivo.delete()) { "No se pudo borrar la grabación." }
                    result.success(true)
                }
                "probar" -> {
                    check(tomaLista) { "No hay una toma lista para escuchar." }
                    reproducir(arrayListOf(checkNotNull(borrador).absolutePath), arrayListOf("Vista previa"))
                    result.success(true)
                }
                "reproducir" -> {
                    val directorio = carpeta(call)
                    val numeros = requireNotNull(call.argument<List<Int>>("versiculos"))
                    require(numeros.size in 1..177 && numeros.all { it in 0..176 })
                    val referencia = requireNotNull(call.argument<String>("referencia"))
                    val disponibles = numeros.filter { File(directorio, "$it.m4a").length() > 0 }
                    check(disponibles.isNotEmpty()) { "Todavía no hay grabaciones para reproducir." }
                    reproducir(ArrayList(disponibles.map { File(directorio, "$it.m4a").absolutePath }),
                                ArrayList(disponibles.map { if (it == 0) referencia else "$referencia:$it" }))
                    result.success(true)
                }
                "detener" -> { stopService(Intent(this, VozBibliaPlayback::class.java)); result.success(true) }
                else -> result.notImplemented()
            }
        } catch (error: Exception) {
            result.error("voz_biblia", error.message ?: "No se pudo completar la acción.", null)
        }
    }

    private fun archivoActualizacion() = File(cacheDir, "ce19_update/actualizacion.apk")

    private fun instalarActualizacion(): Boolean {
        val apk = archivoActualizacion()
        check(apk.isFile) { "No se encontró el paquete de actualización." }
        @Suppress("DEPRECATION")
        val paquete = packageManager.getPackageArchiveInfo(apk.absolutePath, 0)
        check(paquete?.packageName == packageName) { "El paquete no corresponde a Código Escondido 19." }
        if (Build.VERSION.SDK_INT >= 26 && !packageManager.canRequestPackageInstalls()) {
            startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:$packageName")))
            return false
        }
        val uri = FileProvider.getUriForFile(this, "$packageName.actualizaciones", apk)
        val instalador = Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        startActivity(instalador)
        return true
    }

    private fun iniciarGrabacion(call: MethodCall) {
        stopService(Intent(this, VozBibliaPlayback::class.java))
        descartar()
        val directorio = carpeta(call)
        val versiculo = numero(call)
        check(directorio.isDirectory || directorio.mkdirs()) { "No se pudo crear la carpeta de grabaciones." }
        destino = File(directorio, "$versiculo.m4a")
        borrador = File.createTempFile(".toma-", ".tmp", directorio)
        try {
            @Suppress("DEPRECATION")
            val nueva = if (Build.VERSION.SDK_INT >= 31) MediaRecorder(this) else MediaRecorder()
            grabadora = nueva
            nueva.setAudioSource(MediaRecorder.AudioSource.MIC)
            nueva.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
            nueva.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
            nueva.setAudioChannels(1)
            nueva.setAudioSamplingRate(24000)
            nueva.setAudioEncodingBitRate(40_000)
            nueva.setOutputFile(checkNotNull(borrador).absolutePath)
            nueva.prepare()
            nueva.start()
        } catch (error: Exception) {
            descartar()
            throw error
        }
    }

    private fun descartar() {
        grabadora?.release()
        grabadora = null
        borrador?.delete()
        borrador = null
        destino = null
        tomaLista = false
    }

    private fun reproducir(archivos: ArrayList<String>, titulos: ArrayList<String>) {
        val intent = Intent(this, VozBibliaPlayback::class.java).setAction(VozBibliaPlayback.CARGAR)
            .putStringArrayListExtra("archivos", archivos).putStringArrayListExtra("titulos", titulos)
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent) else startService(intent)
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode != codigoMicrofono) return
        val (call, result) = permisoPendiente ?: return
        permisoPendiente = null
        if (grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) atender(call, result)
        else result.error("permiso", "Permití el acceso al micrófono para grabar.", null)
    }

    override fun onStop() {
        if (grabadora != null) descartar()
        super.onStop()
    }

    override fun onDestroy() {
        descartar()
        super.onDestroy()
    }
}
