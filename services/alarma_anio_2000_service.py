import asyncio
from array import array
from datetime import datetime, time, timedelta
from importlib.resources import files
import io
import wave

import flet_audio as fa

from services.app_config_service import AppConfigService
from services.app_paths import AppPaths

try:
    import flet_notifications as fn
except ImportError:  # La app de escritorio puede ejecutarse sin el complemento.
    fn = None

try:
    from services.alarma_voz_duraciones import (
        ANCHO_MUESTRA_VOZ,
        CANALES_VOZ,
        DURACIONES_VOZ,
        FRECUENCIA_VOZ,
        RANGOS_VOZ,
    )
except ImportError:
    ANCHO_MUESTRA_VOZ = 2
    CANALES_VOZ = 1
    DURACIONES_VOZ = {}
    FRECUENCIA_VOZ = 22050
    RANGOS_VOZ = {}


FECHA_ANIO_2000 = datetime(2029, 4, 11, 0, 0, 0)
CLAVE_ALARMA = "tiempo_alarma_anio_2000_activa"
CLAVE_ALARMA_VERSION = "tiempo_alarma_anio_2000_v1"
CLAVE_ULTIMA_ALARMA = "tiempo_ultima_alarma_anio_2000"
CLAVE_VOLUMEN_VOZ = "tiempo_volumen_voz_alarma"
CLAVE_VOLUMEN_CAMPANAS = "tiempo_volumen_campanas_alarma"
ID_NOTIFICACION = 200011
CANAL_NOTIFICACION = "alarma_anio_2000_v2"
DURACION_CAMPANAS = 21.75
RETRASO_VOZ_SEGUNDOS = 1.2
_SPRITE_VOZ = None


def piezas_numero(numero):
    numero = max(0, min(999, int(numero)))
    if numero <= 29:
        return [str(numero)]

    piezas = []
    centenas, resto = divmod(numero, 100)
    if centenas:
        if numero == 100:
            return ["100"]
        piezas.append("101" if centenas == 1 else str(centenas * 100))

    if not resto:
        return piezas
    if resto <= 29:
        piezas.append(str(resto))
        return piezas

    decena, unidad = divmod(resto, 10)
    piezas.append(str(decena * 10))
    if unidad:
        piezas.extend(("y", str(unidad)))
    return piezas


def piezas_frase(dias):
    return ["faltan", *piezas_numero(dias), "dias_para"]


def construir_audio_voz(dias):
    global _SPRITE_VOZ
    claves = piezas_frase(dias)
    if not RANGOS_VOZ or any(clave not in RANGOS_VOZ for clave in claves):
        return None, 0.0
    if _SPRITE_VOZ is None:
        _SPRITE_VOZ = (
            files("services").joinpath("alarma_voz_sprite.bin").read_bytes()
        )
    salida = io.BytesIO()
    with wave.open(salida, "wb") as audio:
        audio.setnchannels(CANALES_VOZ)
        audio.setsampwidth(ANCHO_MUESTRA_VOZ)
        audio.setframerate(FRECUENCIA_VOZ)
        for clave in claves:
            inicio, longitud = RANGOS_VOZ[clave]
            audio.writeframesraw(_SPRITE_VOZ[inicio : inicio + longitud])
    return salida.getvalue(), sum(DURACIONES_VOZ[clave] for clave in claves)


def _leer_pcm_mono_16(datos):
    with wave.open(io.BytesIO(datos), "rb") as audio:
        if (
            audio.getnchannels() != 1
            or audio.getsampwidth() != 2
            or audio.getframerate() != FRECUENCIA_VOZ
            or audio.getcomptype() != "NONE"
        ):
            raise ValueError("El audio de la alarma debe ser PCM mono de 16 bits a 22050 Hz.")
        muestras = array("h")
        muestras.frombytes(audio.readframes(audio.getnframes()))
        return muestras


def construir_audio_alarma(dias, volumen_voz=1.0, volumen_campanas=0.9):
    voz, _ = construir_audio_voz(dias)
    if not voz:
        return None, 0.0
    campanas = _leer_pcm_mono_16(
        (AppPaths.ASSETS / "alarma_anio_2000_campanas.wav").read_bytes()
    )
    voz_muestras = _leer_pcm_mono_16(voz)
    retraso = round(FRECUENCIA_VOZ * RETRASO_VOZ_SEGUNDOS)
    total = max(len(campanas), retraso + len(voz_muestras))
    mezcla = array("h", [0]) * total
    volumen_campanas = max(0.0, min(1.0, float(volumen_campanas)))
    volumen_voz = max(0.0, min(1.0, float(volumen_voz)))

    for indice, muestra in enumerate(campanas):
        mezcla[indice] = round(muestra * volumen_campanas)
    for indice, muestra in enumerate(voz_muestras, start=retraso):
        combinado = mezcla[indice] + round(muestra * volumen_voz)
        mezcla[indice] = max(-32768, min(32767, combinado))

    salida = io.BytesIO()
    with wave.open(salida, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(FRECUENCIA_VOZ)
        audio.writeframes(mezcla.tobytes())
    return salida.getvalue(), total / FRECUENCIA_VOZ


class AlarmaAnio2000Service:
    def __init__(self, page):
        self.page = page
        self.notificaciones = None
        self._tarea_iniciada = False
        self._reproduciendo = False
        self._configuracion = self._leer_configuracion()
        self.activa = bool(self._configuracion.get(CLAVE_ALARMA, True))
        self.volumen_voz = self._volumen_guardado(CLAVE_VOLUMEN_VOZ, 1.0)
        self.volumen_campanas = self._volumen_guardado(
            CLAVE_VOLUMEN_CAMPANAS, 0.9
        )

    @classmethod
    def obtener(cls, page):
        servicio = getattr(page, "_alarma_anio_2000_service", None)
        if not isinstance(servicio, cls):
            servicio = cls(page)
            setattr(page, "_alarma_anio_2000_service", servicio)
        return servicio

    @classmethod
    def inicializar(cls, page):
        servicio = cls.obtener(page)
        if not servicio._tarea_iniciada and hasattr(page, "run_task"):
            servicio._tarea_iniciada = True
            page.run_task(servicio._iniciar)
        return servicio

    def _leer_configuracion(self):
        datos = AppConfigService.leer_json(AppPaths.CONFIG_APP, {})
        datos = datos if isinstance(datos, dict) else {}
        if not datos.get(CLAVE_ALARMA_VERSION):
            datos[CLAVE_ALARMA] = True
            datos[CLAVE_ALARMA_VERSION] = True
            AppConfigService.guardar_json(AppPaths.CONFIG_APP, datos)
        return datos

    def _guardar(self):
        datos = AppConfigService.leer_json(AppPaths.CONFIG_APP, {})
        datos = datos if isinstance(datos, dict) else {}
        datos[CLAVE_ALARMA] = self.activa
        datos[CLAVE_ALARMA_VERSION] = True
        AppConfigService.guardar_json(AppPaths.CONFIG_APP, datos)
        self._configuracion = datos

    def _volumen_guardado(self, clave, predeterminado):
        try:
            valor = float(self._configuracion.get(clave, predeterminado))
        except (TypeError, ValueError):
            valor = predeterminado
        return max(0.0, min(1.0, valor))

    def establecer_volumenes(self, voz=None, campanas=None):
        datos = AppConfigService.leer_json(AppPaths.CONFIG_APP, {})
        datos = datos if isinstance(datos, dict) else {}
        if voz is not None:
            self.volumen_voz = max(0.0, min(1.0, float(voz)))
            datos[CLAVE_VOLUMEN_VOZ] = self.volumen_voz
        if campanas is not None:
            self.volumen_campanas = max(0.0, min(1.0, float(campanas)))
            datos[CLAVE_VOLUMEN_CAMPANAS] = self.volumen_campanas
        AppConfigService.guardar_json(AppPaths.CONFIG_APP, datos)
        self._configuracion = datos

    def dias_restantes(self, ahora=None):
        ahora = ahora or datetime.now()
        return max(0, (FECHA_ANIO_2000.date() - ahora.date()).days)

    def _es_android(self):
        plataforma = str(getattr(self.page, "platform", "")).lower()
        return "android" in plataforma

    async def _iniciar(self):
        await self._configurar_notificacion()
        await self._reproducir_si_corresponde()
        while True:
            ahora = datetime.now()
            siguiente = datetime.combine(ahora.date() + timedelta(days=1), time.min)
            espera = max(1.0, min(60.0, (siguiente - ahora).total_seconds()))
            await asyncio.sleep(espera)
            await self._reproducir_si_corresponde()

    async def establecer_activa(self, activa):
        self.activa = bool(activa)
        self._guardar()
        await self._configurar_notificacion(solicitar_permisos=self.activa)

    async def _configurar_notificacion(self, solicitar_permisos=True):
        if fn is None or not self._es_android():
            return
        try:
            if self.notificaciones is None:
                self.notificaciones = fn.LocalNotifications(app_name="CODIGO ESCONDIDO 19")
                self.page.services.append(self.notificaciones)
                try:
                    self.page.update()
                except (RuntimeError, AssertionError, AttributeError):
                    pass
                await asyncio.sleep(0)
            if not self.activa or self.dias_restantes() <= 0:
                await self.notificaciones.cancel(ID_NOTIFICACION)
                return
            if solicitar_permisos:
                await self.notificaciones.request_permissions()
                if not await self.notificaciones.can_schedule_exact_notifications():
                    await self.notificaciones.request_exact_alarm_permission()
                await self.notificaciones.request_full_screen_intent_permission()
            await self.notificaciones.create_notification_channel(
                fn.NotificationChannel(
                    id=CANAL_NOTIFICACION,
                    name="Alarma del año 2000",
                    description="Aviso diario de la cuenta regresiva",
                    importance=fn.Importance.MAX,
                    play_sound=True,
                    sound="alarma_anio_2000",
                    enable_vibration=True,
                    bypass_dnd=True,
                )
            )
            ahora = datetime.now()
            proxima = datetime.combine(ahora.date() + timedelta(days=1), time.min)
            await self.notificaciones.cancel(ID_NOTIFICACION)
            await self.notificaciones.schedule(
                ID_NOTIFICACION,
                proxima,
                title="Cuenta regresiva al año 2000",
                body="Faltan días para el año 2000",
                match_components=fn.DateTimeComponents.TIME,
                schedule_mode=fn.AndroidScheduleMode.ALARM_CLOCK,
                channel_id=CANAL_NOTIFICACION,
                options=fn.NotificationOptions(
                    android=fn.AndroidOptions(
                        channel_id=CANAL_NOTIFICACION,
                        importance="max",
                        priority="max",
                        play_sound=True,
                        sound="alarma_anio_2000",
                        category="alarm",
                        visibility="public",
                        full_screen_intent=True,
                        auto_cancel=False,
                    )
                ),
            )
        except Exception:
            # En Windows y web sigue funcionando mientras la app permanezca abierta.
            pass

    async def _reproducir_si_corresponde(self, ahora=None):
        ahora = ahora or datetime.now()
        if not self.activa or ahora.date() >= FECHA_ANIO_2000.date():
            return False
        if ahora.hour != 0 or ahora.minute > 4:
            return False
        fecha = ahora.date().isoformat()
        datos = AppConfigService.leer_json(AppPaths.CONFIG_APP, {})
        datos = datos if isinstance(datos, dict) else {}
        if datos.get(CLAVE_ULTIMA_ALARMA) == fecha:
            return False
        datos[CLAVE_ULTIMA_ALARMA] = fecha
        AppConfigService.guardar_json(AppPaths.CONFIG_APP, datos)
        await self.reproducir(ahora)
        return True

    async def reproducir(self, ahora=None, forzar_campanas=False):
        if self._reproduciendo:
            return False
        self._reproduciendo = True
        ahora = ahora or datetime.now()
        dias = self.dias_restantes(ahora)
        datos, duracion = construir_audio_alarma(
            dias,
            volumen_voz=self.volumen_voz,
            volumen_campanas=self.volumen_campanas,
        )
        if not datos:
            self._reproduciendo = False
            return False
        cargado = asyncio.Event()
        reproductor = fa.Audio(
            src=datos,
            autoplay=False,
            volume=1.0,
            release_mode=fa.ReleaseMode.RELEASE,
            on_loaded=lambda e: cargado.set(),
        )
        self.page.services.append(reproductor)
        try:
            try:
                self.page.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass
            try:
                await asyncio.wait_for(cargado.wait(), timeout=4)
            except asyncio.TimeoutError:
                pass
            await reproductor.play(position=0)
            await asyncio.sleep(duracion)
            return True
        finally:
            if reproductor in self.page.services:
                self.page.services.remove(reproductor)
            self._reproduciendo = False
            try:
                self.page.update()
            except (RuntimeError, AssertionError, AttributeError):
                pass
