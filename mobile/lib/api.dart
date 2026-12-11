import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiError implements Exception {
  final String message;
  final int status;
  ApiError(this.message, [this.status = 0]);
  bool get network => status == 0;
  bool get unauthorized => status == 401;
  bool get retryLater => status == 0 || status >= 500;
  @override
  String toString() => message;
}

class Api {
  String baseUrl = '';
  String? token;

  String get wsUrl => '${baseUrl.replaceFirst('http', 'ws')}/ws?token=$token';

  Future<dynamic> _send(String method, String path, {Object? body, bool auth = true}) async {
    try {
      final req = http.Request(method, Uri.parse('$baseUrl$path'));
      req.headers['Content-Type'] = 'application/json';
      if (auth && token != null) req.headers['Authorization'] = 'Bearer $token';
      if (body != null) req.body = jsonEncode(body);
      final client = http.Client();
      try {
        final res = await http.Response.fromStream(await client.send(req).timeout(const Duration(seconds: 12)));
        final text = utf8.decode(res.bodyBytes);
        final data = text.isEmpty ? null : jsonDecode(text);
        if (res.statusCode >= 200 && res.statusCode < 300) return data;
        throw ApiError(_detail(data) ?? 'Error ${res.statusCode}', res.statusCode);
      } finally {
        client.close();
      }
    } on ApiError {
      rethrow;
    } catch (_) {
      throw ApiError('Cannot reach the server. Check your connection and server address.');
    }
  }

  String? _detail(dynamic d) {
    if (d is Map && d['detail'] is String) return d['detail'];
    if (d is Map && d['detail'] is List) return 'Please check the entered values.';
    return null;
  }

  Future<dynamic> get(String p) => _send('GET', p);
  Future<dynamic> post(String p, Object body, {bool auth = true}) => _send('POST', p, body: body, auth: auth);
  Future<dynamic> put(String p, Object body) => _send('PUT', p, body: body);
  Future<dynamic> delete(String p) => _send('DELETE', p);
}
