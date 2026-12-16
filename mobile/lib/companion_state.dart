import 'dart:async';

import 'package:flutter/foundation.dart';

import 'companion_api.dart';
import 'secure_store.dart';

List<Map<String, dynamic>> _rows(Object? value) =>
    (value as List? ?? const []).cast<Map<String, dynamic>>();

class ProjectProgress {
  final String id, name, status;
  final int done, total;
  final List<Map<String, dynamic>> steps, runs, tasks;
  final int tasksTotal;

  ProjectProgress(Map<String, dynamic> json)
      : id = json['id'] as String,
        name = json['name'] as String,
        status = json['status'] as String,
        done = json['done'] as int,
        total = json['total'] as int,
        steps = _rows(json['steps']),
        runs = _rows(json['running']),
        tasks = _rows(json['tasks']),
        tasksTotal = json['tasks_total'] as int? ?? 0;
}

/// What the three screens read: which server, whether signed in, and the last snapshot.
/// A phone always goes through the relay; accounts belong to the computer behind it.
class CompanionState extends ChangeNotifier {
  CompanionState(
      {KeyValueStore? store, CompanionApi Function(Server server)? open})
      : _store = store ?? SecureStore(),
        _open = open ?? CompanionApi.new;

  static const _serverUrl = 'server_url';
  // Kept only to migrate installations that stored separate address/port fields.
  static const _legacyServer = 'server', _legacyPort = 'port';
  static const _token = 'token';
  static const _account = 'account', _expires = 'expires';

  final KeyValueStore _store;
  final CompanionApi Function(Server) _open;
  CompanionApi? _api;
  Timer? _timer;
  Future<void>? _refreshing;
  bool _closed = false;

  Server? server;
  Session? session;
  List<ProjectProgress> projects = const [];
  List<Map<String, dynamic>> requests = const [];
  List<Map<String, dynamic>> plugins = const [];
  final aiOptions = <String, Map<String, dynamic>>{};
  String? error; // what went wrong with the last refresh or action
  String? notice; // something that worked, shown until the next action
  bool busy = false;

  bool get signedIn => session != null;
  bool get loading => _refreshing != null;

  /// Picks up the server and login remembered from last time.
  Future<void> restore() async {
    final savedUrl = await _store.read(_serverUrl);
    final legacyAddress = await _store.read(_legacyServer);
    final legacyPort = await _store.read(_legacyPort);
    if (savedUrl == null && (legacyAddress == null || legacyPort == null)) {
      return;
    }
    try {
      server = savedUrl != null
          ? Server.parse(savedUrl)
          : Server.parse(legacyAddress!, legacyPort!);
    } on FormatException {
      return; // something was remembered once but no longer makes sense
    }
    final api = _api = _open(server!);
    final token = await _store.read(_token);
    if (token != null) {
      session = api.session = Session(
          token,
          await _store.read(_account) ?? '',
          DateTime.tryParse(await _store.read(_expires) ?? '') ??
              DateTime.now());
      await _read(api);
    }
    _tell();
  }

  /// Checks that the relay answers for this server before remembering it.
  Future<void> useServer(String url) async {
    final chosen = Server.parse(url);
    await _leave();
    final api = _api = _open(chosen);
    server = chosen;
    try {
      await api.probe();
    } catch (_) {
      _forget();
      rethrow;
    }
    await _store.write(_serverUrl, chosen.url);
    // Remove the old split form after a successful migration or new setup.
    await _store.remove(_legacyServer);
    await _store.remove(_legacyPort);
    _tell();
  }

  Future<void> apply(String username, String password, String note) =>
      _act(() async {
        await _api!.apply(username, password, note);
        notice = '申请已提交。等电脑端同意后，再在这里登录。';
      });

  Future<void> login(String username, String password) => _act(() async {
        final api = _api!, found = await api.login(username, password);
        session = found;
        await _rememberLogin(found);
        await _read(api);
      });

  Future<void> logout() async {
    pause();
    await _api?.logout();
    session = null;
    projects = const [];
    requests = const [];
    plugins = const [];
    aiOptions.clear();
    error = notice = null;
    await _forgetLogin();
    _tell();
  }

  /// Forgets the server too: back to the first screen with nothing filled in.
  Future<void> forgetServer() async {
    await _leave();
    _forget();
    _tell();
  }

  void pause() {
    _timer?.cancel();
    _timer = null;
  }

  void resume() {
    if (!signedIn || _timer != null) return;
    unawaited(refresh());
    _timer = Timer.periodic(const Duration(seconds: 3), (_) => refresh());
  }

  Future<void> refresh() {
    final api = _api;
    if (api == null || !signedIn) return Future.value();
    final pending = _refreshing;
    if (pending != null) return pending;
    return _refreshing = _read(api);
  }

  Future<void> _read(CompanionApi api) async {
    try {
      final json = await api.state();
      if (!identical(api, _api)) return;
      projects = _rows(json['projects'])
          .map(ProjectProgress.new)
          .toList(growable: false);
      requests = _rows(json['requests']);
      plugins = _rows(json['plugins']);
      error = null;
    } on ApiError catch (e) {
      if (!identical(api, _api)) return;
      error = e.message;
      if (e.unauthorized) {
        // The computer dropped this login (expired, or the account was removed).
        pause();
        session = null;
        projects = const [];
        requests = const [];
        plugins = const [];
        aiOptions.clear();
        await _forgetLogin();
      }
    } catch (_) {
      if (identical(api, _api)) error = '电脑返回的项目数据无效。';
    } finally {
      if (identical(api, _api)) {
        _refreshing = null;
        _tell();
      }
    }
  }

  Future<Map<String, dynamic>> requestDetail(String id) async {
    return _authenticated((api) => api.requestDetail(id));
  }

  Future<Map<String, dynamic>> projectOutput(String project) async {
    return _authenticated((api) => api.projectOutput(project));
  }

  Future<Map<String, dynamic>> aiConfig(String project) =>
      _authenticated((api) => api.aiConfig(project));

  Future<Map<String, dynamic>> document(
          String project, Map<String, dynamic> value) =>
      _authenticated((api) => api.document(project, value));

  Future<List<Map<String, dynamic>>> models(String project, String provider) =>
      _authenticated((api) => api.models(project, provider));

  Future<T> _authenticated<T>(Future<T> Function(CompanionApi) read) async {
    final api = _api;
    if (api == null || !signedIn) throw const ApiError('请先登录。');
    try {
      final detail = await read(api);
      if (!identical(api, _api) || !signedIn) {
        throw const ApiError('登录已失效，请重新登录。', 401);
      }
      return detail;
    } on ApiError catch (e) {
      if (e.unauthorized) await refresh();
      rethrow;
    }
  }

  Future<void> submit(String id, String project, String prompt,
      {List<String> taskIds = const [],
      Map<String, dynamic> runOptions = const {},
      String kind = 'task'}) async {
    final api = _api;
    if (api == null) throw const ApiError('请先登录。');
    await api.submit(id, project, prompt,
        taskIds: taskIds, runOptions: runOptions, kind: kind);
    if (identical(api, _api)) {
      await _refreshing;
      await refresh();
    }
  }

  Future<void> _act(Future<void> Function() work) async {
    error = notice = null;
    busy = true;
    _tell();
    try {
      await work();
    } on ApiError catch (e) {
      error = e.message;
    } catch (_) {
      error = '操作没有完成，请稍后重试。';
    } finally {
      busy = false;
      _tell();
    }
    if (signedIn) resume();
  }

  Future<void> _leave() async {
    pause();
    _api?.close();
    _api = null;
    server = null;
    session = null;
    projects = const [];
    requests = const [];
    plugins = const [];
    aiOptions.clear();
    error = notice = null;
  }

  Future<void> _rememberLogin(Session found) async {
    await _store.write(_token, found.token);
    await _store.write(_account, found.account);
    await _store.write(_expires, found.expiresAt.toIso8601String());
  }

  Future<void> _forgetLogin() async {
    for (final key in [_token, _account, _expires]) {
      await _store.remove(key);
    }
  }

  Future<void> _forget() async {
    server = null;
    _api = null;
    await _forgetLogin();
    for (final key in [_serverUrl, _legacyServer, _legacyPort]) {
      await _store.remove(key);
    }
  }

  void _tell() {
    if (!_closed) notifyListeners();
  }

  @override
  void dispose() {
    _closed = true;
    pause();
    _api?.close();
    super.dispose();
  }
}

const statusNames = {
  'running': '运行中',
  'error': '上次运行失败',
  'blocked': '阻塞',
  'in_progress': '进行中',
  'done': '已完成',
  'idle': '未开始',
  'pending': '等待电脑确认',
  'rejected': '已拒绝',
  'failed': '运行失败',
  'finished': '运行结束',
  'stopped': '已停止',
};

const phaseNames = {
  'starting': '正在启动',
  'planning': '整理执行方案',
  'thinking': '正在分析',
  'tool': '正在使用工具',
  'retrying': '正在重试',
  'responding': '正在回复',
  'waiting': '等待后台任务',
  'running': '正在运行',
};
