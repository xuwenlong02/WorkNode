import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

/// The relay service URL shown by the desktop companion settings.
///
/// The phone never receives the desktop connector key. It only needs the public
/// service URL; the account created in the next screen authenticates the phone.
class Server {
  final String address;
  final int port;
  final bool secure;
  const Server(this.address, this.port, {this.secure = true});

  /// Parses a complete URL such as `https://relay.example.com:8443`.
  ///
  /// The optional [legacyPort] keeps old saved values and older callers
  /// readable during the transition from separate address/port fields.
  factory Server.parse(String url, [String? legacyPort]) {
    if (legacyPort != null) return _parseLegacy(url, legacyPort);
    final text = url.trim();
    final parsed = Uri.tryParse(text);
    if (parsed == null || parsed.scheme.isEmpty || parsed.host.isEmpty) {
      throw const FormatException(
          '请填写中继服务 URL，例如 https://relay.example.com:8443');
    }
    final scheme = parsed.scheme.toLowerCase();
    final loopback = parsed.host == 'localhost' ||
        parsed.host == '127.0.0.1' ||
        parsed.host == '::1';
    if (scheme != 'https' && !(scheme == 'http' && loopback)) {
      throw const FormatException('中继服务 URL 应以 https:// 开头');
    }
    if (parsed.userInfo.isNotEmpty ||
        (parsed.path.isNotEmpty && parsed.path != '/') ||
        parsed.query.isNotEmpty ||
        parsed.fragment.isNotEmpty) {
      throw const FormatException('URL 只填写中继服务地址，不要带账号、路径或查询参数');
    }
    final host = parsed.host;
    final plain = RegExp(r'^[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?$');
    final ipv6 = RegExp(r'^[0-9A-Fa-f:.]+$');
    if (!plain.hasMatch(host) && !(host.contains(':') && ipv6.hasMatch(host))) {
      throw const FormatException('URL 中的主机名或 IP 不正确');
    }
    final number =
        parsed.hasPort ? parsed.port : (scheme == 'https' ? 443 : 80);
    if (number < 1 || number > 65535) {
      throw const FormatException('URL 中的端口应是 1–65535 之间的整数');
    }
    return Server(host, number, secure: scheme == 'https');
  }

  static Server _parseLegacy(String address, String port) {
    final host = address
        .trim()
        .replaceAll(RegExp(r'^https?://'), '')
        .replaceAll(RegExp(r'/+$'), '');
    final number = int.tryParse(port.trim());
    if (host.isEmpty || number == null || number < 1 || number > 65535) {
      throw const FormatException('请填写服务器地址和端口');
    }
    return Server.parse('https://$host:$number');
  }

  Uri get uri =>
      Uri(scheme: secure ? 'https' : 'http', host: address, port: port);
  String get url => uri.toString();

  @override
  String toString() => url;
}

/// What a login returns; the token is what every later request presents.
class Session {
  final String token;
  final String account;
  final DateTime expiresAt;
  const Session(this.token, this.account, this.expiresAt);
}

class ApiError implements Exception {
  final String message;
  final int status;
  const ApiError(this.message, [this.status = 0]);

  /// The desktop no longer knows this login: the phone has to sign in again.
  bool get unauthorized => status == 401;

  @override
  String toString() => message;
}

/// Turns a refusal into something the person can act on. The desktop answers with
/// `error`; the relay in front of it answers with `message`.
String explain(int status, Map<String, dynamic>? body) {
  final detail = (body?['error'] ?? body?['message'] ?? '').toString();
  if (detail.contains('电脑未连接')) {
    return '$detail。请先在电脑的 WorkNode「视图 → 手机协作」里点「连接」。';
  }
  if (detail == '访问地址不匹配') {
    return '这个端口上没有服务：请核对中转管理页上的端口。';
  }
  if (detail.contains('只提供中转管理')) {
    return '这是中转的管理端口：请填写这个服务的端口。';
  }
  if (detail.isNotEmpty) return detail;
  if (status == 401) return '登录已失效，请重新登录。';
  return '服务器返回了意外的内容（HTTP $status），请核对中继服务 URL。';
}

/// Talks to one computer through the relay. The relay is only a carrier: accounts are
/// the computer's, so every request goes to the computer's companion API.
class CompanionApi {
  final Server server;
  Session? session;
  final HttpClient _client = HttpClient();
  static const _timeout = Duration(seconds: 15);
  static const _limit = 8 * 1024 * 1024;

  CompanionApi(this.server);

  void close() => _client.close(force: true);

  /// Whether the relay answers for this service at all. A computer asking for a login (401) is
  /// exactly the expected answer; the relay reporting that the computer is not connected (503)
  /// still means the server and port are right, and the next screens explain the rest.
  Future<void> probe() async {
    try {
      await _request('GET', '/v1/state');
    } on ApiError catch (e) {
      if (e.status != 401 && e.status != 503) rethrow;
    }
  }

  Future<void> apply(String username, String password,
      [String note = '']) async {
    await _request('POST', '/v1/account/apply', body: {
      'username': username,
      'password': password,
      if (note.isNotEmpty) 'note': note
    });
  }

  Future<Session> login(String username, String password) async {
    final value = await _request('POST', '/v1/account/login',
        body: {'username': username, 'password': password});
    final token = value['token'];
    final account = value['account'];
    final expires = value['expires_at'];
    if (token is! String || account is! String || expires is! num) {
      throw const ApiError('电脑端返回的登录信息不完整，请更新电脑上的 WorkNode。');
    }
    return session = Session(token, account,
        DateTime.fromMillisecondsSinceEpoch((expires * 1000).round()));
  }

  Future<void> logout() async {
    final token = session?.token;
    session = null;
    if (token == null) return;
    try {
      await _request('POST', '/v1/account/logout', token: token);
    } on ApiError {
      // Being refused here only means the login was already gone.
    }
  }

  Future<Map<String, dynamic>> state() async {
    final token = session?.token;
    if (token == null) throw const ApiError('请先登录。');
    final value = await _request('GET', '/v1/state', token: token);
    if (value['protocol'] != 1) {
      throw const ApiError('电脑端 WorkNode 的版本不一致，请更新后再试。');
    }
    return value;
  }

  Future<Map<String, dynamic>> requestDetail(String id) async {
    final token = session?.token;
    if (token == null) throw const ApiError('请先登录。');
    return _request('GET', '/v1/requests/${Uri.encodeComponent(id)}',
        token: token);
  }

  Future<Map<String, dynamic>> projectOutput(String project) async {
    final token = session?.token;
    if (token == null) throw const ApiError('请先登录。');
    return _request(
        'GET', '/v1/projects/${Uri.encodeComponent(project)}/output',
        token: token);
  }

  Future<Map<String, dynamic>> aiConfig(String project) async {
    final token = session?.token;
    if (token == null) throw const ApiError('请先登录。');
    return _request(
        'GET', '/v1/projects/${Uri.encodeComponent(project)}/ai-config',
        token: token);
  }

  Future<Map<String, dynamic>> document(
      String project, Map<String, dynamic> value) async {
    final token = session?.token;
    if (token == null) throw const ApiError('请先登录。');
    return _request(
        'POST', '/v1/projects/${Uri.encodeComponent(project)}/schedule',
        body: value, token: token, timeout: const Duration(seconds: 40));
  }

  Future<List<Map<String, dynamic>>> models(
      String project, String provider) async {
    final token = session?.token;
    if (token == null) throw const ApiError('请先登录。');
    final result = await _request(
        'POST', '/v1/projects/${Uri.encodeComponent(project)}/models',
        body: {'provider': provider},
        token: token,
        timeout: const Duration(seconds: 45));
    return (result['models'] as List).cast<Map<String, dynamic>>();
  }

  Future<void> submit(String id, String project, String prompt,
      {List<String> taskIds = const [],
      Map<String, dynamic> runOptions = const {},
      String kind = 'task'}) async {
    final token = session?.token;
    if (token == null) throw const ApiError('请先登录。');
    await _request('POST', '/v1/requests',
        body: {
          'id': id,
          'project_id': project,
          'prompt': prompt,
          if (runOptions.isNotEmpty) 'run_options': runOptions,
          if (kind != 'task') 'kind': kind,
          if (taskIds.isNotEmpty) 'task_ids': taskIds
        },
        token: token);
  }

  Future<Map<String, dynamic>> _request(String method, String path,
      {Map<String, Object?> body = const {},
      String? token,
      Duration timeout = _timeout}) async {
    try {
      final request = await _client
          .openUrl(method, server.uri.replace(path: path))
          .timeout(timeout);
      request.followRedirects = false;
      if (token != null) {
        request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $token');
      }
      if (body.isNotEmpty) {
        final bytes = utf8.encode(jsonEncode(body));
        request.headers.contentType = ContentType.json;
        request.contentLength = bytes.length;
        request.add(bytes);
      }
      final response = await request.close().timeout(timeout, onTimeout: () {
        request.abort();
        throw const ApiError('服务器没有及时回应，请稍后重试。');
      });
      final bytes = <int>[];
      await for (final chunk in response.timeout(timeout)) {
        if (bytes.length + chunk.length > _limit) {
          throw const ApiError('服务器返回的数据过多。');
        }
        bytes.addAll(chunk);
      }
      Map<String, dynamic>? value;
      try {
        value = jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>?;
      } on FormatException {
        value =
            null; // an HTML error page from a proxy or the relay's HTTPS layer
      }
      if (response.statusCode >= 300) {
        throw ApiError(
            explain(response.statusCode, value), response.statusCode);
      }
      return value ?? <String, dynamic>{};
    } on ApiError {
      rethrow;
    } on HandshakeException {
      throw const ApiError('无法与中继服务建立安全连接：请确认 URL 与电脑端显示的手机连接地址一致。');
    } on SocketException {
      throw const ApiError('连不上中继服务：请检查手机网络和中继服务 URL。');
    } on TimeoutException {
      throw const ApiError('服务器没有及时回应，请稍后重试。');
    } catch (_) {
      throw const ApiError('连接失败，请稍后重试。');
    }
  }
}

String requestId() {
  final random = Random.secure();
  final bytes = List.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  final text = bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  return '${text.substring(0, 8)}-${text.substring(8, 12)}-${text.substring(12, 16)}-'
      '${text.substring(16, 20)}-${text.substring(20)}';
}
