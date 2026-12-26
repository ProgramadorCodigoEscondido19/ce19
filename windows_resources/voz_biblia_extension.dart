import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:audioplayers/audioplayers.dart';
import 'package:flet/flet.dart';
import 'package:path/path.dart' as ruta;
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

class VozBibliaExtension extends FletExtension {
  @override
  FletService? createService(Control control) => control.type == 'VozBibliaAndroid'
      ? VozBibliaWindows(control: control)
      : null;
}

class VozBibliaWindows extends FletService {
  VozBibliaWindows({required super.control});

  final _grabadora = AudioRecorder();
  final _reproductor = AudioPlayer();
  StreamSubscription<void>? _alCompletar;
  List<File> _cola = [];
  int _posicion = 0;
  File? _borrador;
  File? _destino;
  bool _grabando = false;
  bool _lista = false;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invocar);
    _alCompletar = _reproductor.onPlayerComplete.listen((_) async {
      try {
        if (++_posicion < _cola.length) {
          await _reproductor.play(DeviceFileSource(_cola[_posicion].path));
        } else {
          _cola = [];
        }
      } catch (_) {
        await _detener();
      }
    });
  }

  Future<dynamic> _invocar(String metodo, dynamic args) async {
    try {
      return {'valor': await _ejecutar(metodo, Map<String, dynamic>.from(args as Map))};
    } catch (error) {
      return {'error': error is StateError ? error.message : 'No se pudo completar la acción: $error'};
    }
  }

  int _numero(dynamic valor, int maximo, {int minimo = 1}) {
    if (valor is! int || valor < minimo || valor > maximo) throw StateError('Referencia inválida.');
    return valor;
  }

  Future<Directory> _carpeta(Map<String, dynamic> datos) async {
    final base = await getApplicationSupportDirectory();
    return Directory(ruta.join(base.path, 'voz_biblia',
        '${_numero(datos['libro'], 66)}', '${_numero(datos['capitulo'], 150)}'));
  }

  Future<File> _archivo(Map<String, dynamic> datos) async => File(ruta.join(
      (await _carpeta(datos)).path, '${_numero(datos['versiculo'], 176, minimo: 0)}.m4a'));

  Future<void> _detener() async {
    _cola = [];
    await _reproductor.stop();
    await _reproductor.release();
  }

  Future<void> _tocar(List<File> pistas) async {
    if (pistas.isEmpty) throw StateError('No hay grabaciones para reproducir.');
    await _detener();
    _cola = pistas;
    _posicion = 0;
    await _reproductor.setReleaseMode(ReleaseMode.stop);
    await _reproductor.play(DeviceFileSource(pistas.first.path));
  }

  Future<void> _descartar() async {
    if (_grabando) await _grabadora.cancel();
    _grabando = _lista = false;
    final archivo = _borrador;
    _borrador = _destino = null;
    if (archivo != null && await archivo.exists()) {
      if (_cola.any((pista) => pista.path == archivo.path)) await _detener();
      await archivo.delete();
    }
  }

  Future<dynamic> _ejecutar(String metodo, Map<String, dynamic> datos) async {
    switch (metodo) {
      case 'ubicacion_actualizacion':
        return {'ejecutable': Platform.resolvedExecutable, 'pid': pid};
      case 'listar':
        final carpeta = await _carpeta(datos);
        if (!await carpeta.exists()) return <int>[];
        final numeros = <int>[];
        await for (final archivo in carpeta.list()) {
          final coincidencia = RegExp(r'^(\d+)\.m4a$').firstMatch(ruta.basename(archivo.path));
          if (archivo is File && coincidencia != null && await archivo.length() > 0) {
            numeros.add(int.parse(coincidencia[1]!));
          }
        }
        return numeros..sort();
      case 'grabar':
        await _detener();
        await _descartar();
        if (!await _grabadora.hasPermission()) throw StateError('Permití el micrófono en la configuración de Windows.');
        final archivo = await _archivo(datos);
        await archivo.parent.create(recursive: true);
        _destino = archivo;
        _borrador = File(ruta.join(archivo.parent.path, '.toma-${DateTime.now().microsecondsSinceEpoch}.m4a'));
        try {
          await _grabadora.start(const RecordConfig(encoder: AudioEncoder.aacLc,
              numChannels: 1, bitRate: 96000, sampleRate: 44100), path: _borrador!.path);
          _grabando = true;
        } catch (_) {
          await _descartar();
          rethrow;
        }
        return true;
      case 'terminar':
        if (!_grabando) throw StateError('No hay una grabación activa.');
        try {
          final toma = await _grabadora.stop();
          _grabando = false;
          _lista = toma != null && await _borrador!.exists() && await _borrador!.length() > 0;
          if (!_lista) throw StateError('La grabación no contiene audio.');
        } catch (_) {
          await _descartar();
          rethrow;
        }
        return true;
      case 'guardar':
        if (!_lista) throw StateError('Primero grabá una toma.');
        await _detener();
        await _borrador!.rename(_destino!.path);
        await _descartar();
        return true;
      case 'descartar':
        await _descartar();
        return true;
      case 'borrar':
        final archivo = await _archivo(datos);
        if (_cola.any((pista) => pista.path == archivo.path)) await _detener();
        if (await archivo.exists()) await archivo.delete();
        return true;
      case 'probar':
        if (!_lista) throw StateError('No hay una toma para escuchar.');
        await _tocar([_borrador!]);
        return true;
      case 'reproducir':
        final carpeta = await _carpeta(datos);
        final pistas = <File>[];
        for (final numero in datos['versiculos'] as List) {
          final archivo = File(ruta.join(carpeta.path, '${_numero(numero, 176, minimo: 0)}.m4a'));
          if (await archivo.exists()) pistas.add(archivo);
        }
        await _tocar(pistas);
        return true;
      case 'detener':
        await _detener();
        return true;
      case 'leer':
        return {'extension': 'm4a', 'base64': base64Encode(await (await _archivo(datos)).readAsBytes())};
      default:
        throw StateError('Acción de grabación desconocida.');
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invocar);
    _alCompletar?.cancel();
    unawaited(_cerrar());
    super.dispose();
  }

  Future<void> _cerrar() async {
    try {
      await _descartar();
    } finally {
      await _grabadora.dispose();
      await _reproductor.dispose();
    }
  }
}
