import 'package:flutter_test/flutter_test.dart';
import 'package:reuma_nutri_app/core/error/api_exception.dart';

void main() {
  group('ApiException', () {
    test('formatea mensaje con y sin código HTTP', () {
      expect(ApiException('Fallo').toString(), 'Fallo');
      expect(
        ApiException('No encontrado', statusCode: 404).toString(),
        'No encontrado (Código: 404)',
      );
    });

    test('subclases asignan códigos esperados', () {
      expect(UnauthorizedException().statusCode, 401);
      expect(ServerException(statusCode: 503).statusCode, 503);
      final val = ValidationException('Dato inválido', errors: {'campo': 'x'});
      expect(val.statusCode, 422);
      expect(val.message, 'Dato inválido');
      expect(val.errors, {'campo': 'x'});
    });
  });
}
