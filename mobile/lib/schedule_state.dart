import 'dart:async';

import 'package:flutter/foundation.dart';

import 'companion_api.dart';
import 'companion_state.dart';

/// One selected heading, one Windows file revision, and a recoverable local draft.
class ScheduleState extends ChangeNotifier {
  final CompanionState companion;
  final String projectId;
  ScheduleState(this.companion, this.projectId);

  List<int> path = [];
  List<Map<String, dynamic>> tasks = [];
  String source = '', draft = '', html = '', title = '';
  String? revision, taskId, error;
  bool conflict = false, saving = false, closed = false;
  Timer? _poll, _debounce;
  Future<void>? _reading;
  Future<bool>? _writing;
  bool get dirty => source != draft;
  bool get loading => revision == null && _reading != null;
  String get pathKey => path.join('.');

  void resume() {
    unawaited(refresh());
    _poll?.cancel();
    _poll = Timer.periodic(const Duration(seconds: 1), (_) => refresh());
  }

  void pause() {
    _poll?.cancel();
    _poll = null;
  }

  Future<void> refresh() =>
      _reading ??= _read().whenComplete(() => _reading = null);

  Future<void> _read() async {
    if (saving || closed) return;
    try {
      final result = await companion.document(projectId, {
        'op': 'read',
        'path': path,
        if (revision != null) 'revision': revision
      });
      if (closed) return;
      if (result['unchanged'] == true) {
        if (!conflict) error = null;
        return;
      }
      tasks = (result['tasks'] as List).cast<Map<String, dynamic>>();
      final remote = result['source'] as String;
      if (dirty && remote != source) {
        conflict = true;
        error = 'Windows 已修改当前任务，本地草稿已保留。请先比较或复制草稿，再重新加载。';
      } else {
        final keepDraft = dirty;
        _accept(result);
        if (!keepDraft) draft = source;
        error = null;
      }
    } catch (e) {
      if (!closed) error = '$e';
    } finally {
      _tell();
    }
  }

  void _accept(Map<String, dynamic> result) {
    revision = result['revision'] as String;
    source = result['source'] as String;
    title = result['title'] as String;
    taskId = result['task_id'] as String?;
    path = (result['path'] as List).cast<int>();
    tasks = (result['tasks'] as List).cast<Map<String, dynamic>>();
    html = result['html'] as String? ?? '';
  }

  void edit(String text) {
    if (text == draft) return;
    draft = text;
    _debounce?.cancel();
    if (!conflict) {
      _debounce = Timer(const Duration(milliseconds: 650), () => save());
    }
    _tell();
  }

  Future<bool> save() => _writing ??= _save().whenComplete(() {
        _writing = null;
        if (dirty && !conflict && error == null && !closed) {
          _debounce = Timer(const Duration(milliseconds: 650), () => save());
        }
      });

  Future<bool> _save() async {
    _debounce?.cancel();
    await _reading;
    if (closed || conflict || revision == null) return false;
    if (!dirty) return true;
    final sent = draft;
    saving = true;
    _tell();
    try {
      final result = await companion.document(projectId,
          {'op': 'save', 'path': path, 'revision': revision, 'source': sent});
      if (closed) return false;
      final stillTyping = draft != sent;
      _accept(result);
      if (!stillTyping) draft = source;
      error = null;
      return true;
    } catch (e) {
      if (!closed) {
        error = '$e';
        conflict = e is ApiError && e.status == 409;
      }
      return false;
    } finally {
      saving = false;
      _tell();
    }
  }

  Future<bool> select(String key) async {
    if (key == pathKey) return true;
    if (dirty && !await save()) return false;
    await _reading;
    path = key.isEmpty ? [] : key.split('.').map(int.parse).toList();
    revision = null;
    html = '';
    await refresh();
    return revision != null;
  }

  Future<void> reload() async {
    _debounce?.cancel();
    await _reading;
    draft = source;
    conflict = false;
    revision = null;
    await refresh();
  }

  Future<Map<String, dynamic>> action(String method, List<dynamic> args) async {
    if (method == 'requestMermaid' || method == 'requestHljsLang') {
      return companion.document(projectId, {
        'op': 'asset',
        'name': method == 'requestMermaid' ? 'mermaid' : 'hljs:${args.first}'
      });
    }
    if (!await save()) throw ApiError(error ?? '任务尚未同步到 Windows，请先保存。');
    final result = await companion.document(projectId, {
      'op': 'action',
      'path': path,
      'revision': revision,
      'method': method,
      'args': args,
      'id': requestId()
    });
    if (result['source'] is String) {
      _accept(result);
      draft = source;
      _tell();
    }
    return result;
  }

  void _tell() {
    if (!closed) notifyListeners();
  }

  @override
  void dispose() {
    closed = true;
    pause();
    _debounce?.cancel();
    super.dispose();
  }
}
