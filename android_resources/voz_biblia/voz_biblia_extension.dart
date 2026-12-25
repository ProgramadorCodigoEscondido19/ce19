import 'package:flet/flet.dart';
import 'package:flutter/services.dart';

class VozBibliaExtension extends FletExtension {
  @override
  FletService? createService(Control control) => control.type == 'VozBibliaAndroid'
      ? VozBibliaService(control: control)
      : null;
}

class VozBibliaService extends FletService {
  static const _canal = MethodChannel('ce19/voz_biblia');

  VozBibliaService({required super.control});

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invocar);
  }

  Future<dynamic> _invocar(String metodo, dynamic argumentos) async {
    try {
      return {'valor': await _canal.invokeMethod<dynamic>(metodo, argumentos)};
    } on PlatformException catch (error) {
      return {'error': error.message ?? error.code};
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invocar);
    super.dispose();
  }
}
