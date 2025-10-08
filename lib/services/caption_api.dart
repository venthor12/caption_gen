import 'dart:io';

import 'package:http/http.dart' as http;

class CaptionApiService {
  CaptionApiService({String? baseUrl}) : baseUrl = baseUrl ?? const String.fromEnvironment('API_BASE_URL', defaultValue: 'http://localhost:8000');

  final String baseUrl;

  Future<List<String>> generateCaptions(File imageFile) async {
    final uri = Uri.parse('$baseUrl/generate-captions');
    final request = http.MultipartRequest('POST', uri)
      ..files.add(await http.MultipartFile.fromPath('file', imageFile.path));

    final streamed = await request.send();
    final resp = await http.Response.fromStream(streamed);
    if (resp.statusCode != 200) {
      throw Exception('Backend error (${resp.statusCode}): ${resp.body}');
    }
    final data = resp.body;
    // naive parse to avoid adding a JSON package; http doesn't parse by itself.
    // Expecting: {"captions":["a","b","c"]}
    final matches = RegExp(r'\[([^\]]+)\]').firstMatch(data);
    if (matches == null) {
      throw Exception('Malformed response: $data');
    }
    final inner = matches.group(1)!;
    final parts = inner.split(',').map((s) => s.trim().replaceAll(RegExp(r'^"|"$'), '')).toList();
    return parts;
  }
}

