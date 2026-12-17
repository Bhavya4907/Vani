import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

class Speaker {
  final int id;
  final String name;
  Speaker(this.id, this.name);
}

class Challenge {
  final String id;
  final String sentence;
  final int expiresIn;
  Challenge(this.id, this.sentence, this.expiresIn);
}

/// Thin client for the FastAPI backend in ../backend.
class Api {
  static const _prefKey = 'server_url';
  static const defaultUrl = 'http://192.168.1.10:8000';

  static String baseUrl = defaultUrl;

  /// Never throws: falls back to [defaultUrl] if storage is unavailable.
  static Future<void> load() async {
    try {
      final prefs = await SharedPreferences.getInstance().timeout(const Duration(seconds: 3));
      baseUrl = prefs.getString(_prefKey) ?? defaultUrl;
    } catch (_) {}
  }

  static Future<void> setBaseUrl(String url) async {
    baseUrl = url.trim().replaceAll(RegExp(r'/+$'), '');
    try {
      final prefs = await SharedPreferences.getInstance().timeout(const Duration(seconds: 3));
      await prefs.setString(_prefKey, baseUrl);
    } catch (_) {}
  }

  static Uri _u(String path) => Uri.parse('$baseUrl$path');

  static dynamic _decode(http.Response res) {
    final body = res.body.isEmpty ? null : jsonDecode(utf8.decode(res.bodyBytes));
    if (res.statusCode >= 400) {
      final detail = body is Map && body['detail'] != null ? body['detail'].toString() : 'HTTP ${res.statusCode}';
      throw ApiException(detail);
    }
    return body;
  }

  static Future<dynamic> _multipart(String path, Map<String, String> fields, String audioPath) async {
    final req = http.MultipartRequest('POST', _u(path))
      ..fields.addAll(fields)
      ..files.add(await http.MultipartFile.fromPath('audio', audioPath, filename: 'clip.wav'));
    final streamed = await req.send().timeout(const Duration(minutes: 3));
    return _decode(await http.Response.fromStream(streamed));
  }

  static Future<bool> ping() async {
    try {
      final res = await http.get(_u('/health')).timeout(const Duration(seconds: 5));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  static Future<List<Speaker>> listSpeakers() async {
    final res = await http.get(_u('/api/enroll/speakers')).timeout(const Duration(seconds: 15));
    final data = _decode(res) as Map;
    return (data['speakers'] as List).map((s) => Speaker(s['id'] as int, s['name'] as String)).toList();
  }

  static Future<Map> enroll(String name, String audioPath) async =>
      await _multipart('/api/enroll/', {'name': name}, audioPath) as Map;

  static Future<Challenge> newChallenge() async {
    final res = await http.get(_u('/api/challenge/new')).timeout(const Duration(seconds: 15));
    final d = _decode(res) as Map;
    return Challenge(d['challenge_id'], d['sentence'], d['expires_in']);
  }

  static Future<Map> verifyChallenge({
    required String challengeId,
    required int speakerId,
    required String eventName,
    required String audioPath,
  }) async =>
      await _multipart('/api/challenge/verify', {
        'challenge_id': challengeId,
        'speaker_id': '$speakerId',
        'event_name': eventName,
      }, audioPath) as Map;

  static Future<Map> processSession(String audioPath, String eventName) async =>
      await _multipart('/api/session/process', {'event_name': eventName}, audioPath) as Map;
}
