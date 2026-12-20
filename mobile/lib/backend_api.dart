import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

/// Local demo backend. Override with --dart-define=API_BASE_URL=http://host:8000.
class BackendApi {
  static const _configuredBase = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );
  static const _deviceKey = 'demo_device_id';
  static const _residentKey = 'demo_resident_id';
  static const _buildingKey = 'demo_building_id';
  static const _apartmentKey = 'demo_apartment_id';
  static const _incidentKey = 'demo_incident_id';
  static const _managerBuildingKey = 'demo_manager_building_id';
  static const _managerBuildingsKey = 'demo_manager_building_ids';
  static String? _deviceId;

  static String get baseUrl =>
      kIsWeb ? 'http://localhost:8000' : _configuredBase;

  static Future<String> deviceId() async {
    if (_deviceId != null) return _deviceId!;
    final prefs = await SharedPreferences.getInstance();
    _deviceId = prefs.getString(_deviceKey);
    if (_deviceId == null) {
      final suffix = List.generate(
          24, (_) => Random.secure().nextInt(16).toRadixString(16)).join();
      _deviceId = 'device-$suffix';
      await prefs.setString(_deviceKey, _deviceId!);
    }
    return _deviceId!;
  }

  static Future<String?> value(String key) async =>
      (await SharedPreferences.getInstance()).getString(key);

  static Future<void> saveJoin(Map<String, dynamic> result) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_residentKey, result['resident_id'] as String);
    await prefs.setString(_apartmentKey, result['apartment_id'] as String);
    await prefs.setString(_buildingKey, result['building_id'] as String);
  }

  static Future<List<String>> managerBuildingIds() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getStringList(_managerBuildingsKey);
    if (saved != null && saved.isNotEmpty) return saved;
    final legacy = prefs.getString(_managerBuildingKey);
    return legacy == null ? const [] : [legacy];
  }

  static Future<void> saveManagerBuilding(String id) async {
    final prefs = await SharedPreferences.getInstance();
    final ids = await managerBuildingIds();
    if (!ids.contains(id)) ids.add(id);
    await prefs.setStringList(_managerBuildingsKey, ids);
    await prefs.setString(_managerBuildingKey, id);
  }

  static Future<String?> managerBuildingId() async {
    final ids = await managerBuildingIds();
    return ids.isEmpty ? null : ids.last;
  }

  static Future<void> setIncident(String id) async =>
      (await SharedPreferences.getInstance()).setString(_incidentKey, id);

  static Future<Map<String, dynamic>> createBuilding({
    required String name,
    required String address,
    required List<Map<String, dynamic>> apartments,
  }) async =>
      _request('POST', '/api/buildings', body: {
        'name': name,
        'address': address,
        'manager_device_id': await deviceId(),
        'apartments': apartments,
      });

  static Future<Map<String, dynamic>> join(String code, String name) async {
    final result = await _request('POST', '/api/join', body: {
      'code': code.trim().toUpperCase(),
      'display_name': name.trim(),
      'device_id': await deviceId(),
    });
    await saveJoin(result);
    return result;
  }

  static Future<Map<String, dynamic>> building(String id) =>
      _request('GET', '/api/buildings/$id');

  static Future<Map<String, dynamic>> renewCode(String apartmentId) =>
      _request('POST', '/api/apartments/$apartmentId/renew-code',
          body: const {});

  static Future<Map<String, dynamic>> status(String id) =>
      _request('GET', '/api/buildings/$id/status');

  static Future<Map<String, dynamic>> simulate(String buildingId) async {
    final result = await _request(
      'POST',
      '/api/buildings/$buildingId/incidents/simulate',
      body: const {},
    );
    final incidentId = result['id'] as String?;
    if (incidentId != null) {
      (await SharedPreferences.getInstance())
          .setString(_incidentKey, incidentId);
    }
    return result;
  }

  static Future<Map<String, dynamic>> endIncident(String incidentId) =>
      _request('POST', '/api/incidents/$incidentId/end', body: const {});

  static Future<Map<String, dynamic>> checkIn(String status,
      {String details = '',
      List<Map<String, String>> dependentStatuses = const []}) async {
    final prefs = await SharedPreferences.getInstance();
    final incidentId = prefs.getString(_incidentKey);
    final residentId = prefs.getString(_residentKey);
    if (incidentId == null || residentId == null) {
      throw const BackendException(
          'Bu telefonda aktif deprem oturumu veya daire kaydı yok.');
    }
    return _request('POST', '/api/incidents/$incidentId/check-ins', body: {
      'resident_id': residentId,
      'status': status,
      'details': details,
      'dependent_statuses': dependentStatuses,
    });
  }

  static Future<Map<String, dynamic>> neighborObservation({
    required String targetId,
    required bool targetIsDependent,
    required String status,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    final incidentId = prefs.getString(_incidentKey);
    final observerId = prefs.getString(_residentKey);
    if (incidentId == null || observerId == null) {
      throw const BackendException(
          'Komşu gözlemi için binaya katılmış olman ve aktif deprem oturumu gerekir.');
    }
    return _request('POST', '/api/incidents/$incidentId/observations', body: {
      'observer_id': observerId,
      'target_id': targetId,
      'target_kind': targetIsDependent ? 'dependent' : 'resident',
      'status': status,
    });
  }

  static Future<Map<String, dynamic>> heat() =>
      _request('GET', '/api/map/heat');

  static Future<Map<String, dynamic>> pollEvents(int afterId) async => _request(
      'GET',
      '/api/events?device_id=${Uri.encodeQueryComponent(await deviceId())}&after_id=$afterId');

  static Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    try {
      final uri = Uri.parse('$baseUrl$path');
      final response = method == 'GET'
          ? await http.get(uri).timeout(const Duration(seconds: 8))
          : await http
              .post(uri,
                  headers: const {'content-type': 'application/json'},
                  body: jsonEncode(body ?? const {}))
              .timeout(const Duration(seconds: 8));
      final payload = jsonDecode(utf8.decode(response.bodyBytes));
      if (response.statusCode < 200 || response.statusCode >= 300) {
        final detail = payload is Map ? payload['detail'] : null;
        throw BackendException(detail?.toString() ??
            'Sunucu isteği başarısız (${response.statusCode}).');
      }
      return Map<String, dynamic>.from(payload as Map);
    } on BackendException {
      rethrow;
    } catch (_) {
      throw const BackendException('Sunucuya bağlanılamadı. Backend açık mı?');
    }
  }
}

class BackendException implements Exception {
  final String message;
  const BackendException(this.message);
  @override
  String toString() => message;
}
