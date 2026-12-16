import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:worknode_companion/companion_api.dart';
import 'package:worknode_companion/companion_state.dart';
import 'package:worknode_companion/main.dart';
import 'package:worknode_companion/project_page.dart';
import 'package:worknode_companion/secure_store.dart';
import 'package:worknode_companion/ai_output_page.dart';
import 'package:worknode_companion/schedule_state.dart';

void main() {
  testWidgets(
      'the home screen displays the version read from the installed Android package',
      (tester) async {
    const channel = MethodChannel('org.worknode.companion/app_info');
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(channel,
        (call) async {
      expect(call.method, 'installedVersion');
      return '0.3.3+7';
    });
    addTearDown(() => tester.binding.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null));
    await tester.pumpWidget(
        WorkNodeCompanion(store: MemoryStore(), open: (_) => _FakeApi()));
    await tester.pumpAndSettle();
    expect(find.text('WorkNode v0.3.3+7'), findsOneWidget);
  });

  test(
      'the server is a complete relay URL, with legacy split fields still migrating',
      () {
    expect(Server.parse(' https://relay.example.com:8443/ ').url,
        'https://relay.example.com:8443');
    expect(Server.parse('https://1.2.3.4:8450').uri.toString(),
        'https://1.2.3.4:8450');
    expect(Server.parse('https://[::1]:8443').address, '::1');
    // Existing installations using the split fields still migrate through the parser.
    expect(Server.parse('relay.example.com', '8443').url,
        'https://relay.example.com:8443');
    for (final value in [
      '',
      'relay.example.com:8443',
      'https://relay.example.com/x',
      'https://user@relay.example.com:8443',
      'http://relay.example.com:8443',
      'ftp://relay.example.com:8443',
      'relay example.com:8443'
    ]) {
      expect(() => Server.parse(value), throwsFormatException, reason: value);
    }
  });

  test('refusals are rephrased into what the person should do next', () {
    expect(explain(401, null), contains('登录已失效'));
    expect(explain(503, {'message': '电脑未连接中转，请稍后重试'}), contains('「连接」'));
    expect(explain(403, {'error': '申请还在等电脑确认，同意后才能登录'}), contains('等电脑确认'));
    expect(explain(400, {'message': '访问地址不匹配'}), contains('管理页上的端口'));
    expect(explain(404, {'message': '此端口只提供中转管理'}), contains('服务的端口'));
    expect(explain(502, null), contains('502'));
  });

  testWidgets(
      'a server that cannot be reached keeps the person on the first screen',
      (tester) async {
    final api = _FakeApi()..reachable = false;
    await tester
        .pumpWidget(WorkNodeCompanion(store: MemoryStore(), open: (_) => api));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField).first, 'not a host');
    await tester.tap(find.text('下一步'));
    await tester.pumpAndSettle();
    expect(find.textContaining('请填写中继服务 URL'), findsOneWidget);
    expect(find.text('下一步'), findsOneWidget);

    await tester.enterText(
        find.byType(TextFormField).first, 'https://relay.example.com:8443');
    await tester.tap(find.text('下一步'));
    await tester.pumpAndSettle();
    expect(find.textContaining('连不上中继服务'), findsOneWidget);
    expect(find.text('下一步'), findsOneWidget);
  });

  testWidgets(
      'a computer that is not connected yet does not block choosing the server',
      (tester) async {
    final api = _FakeApi()..offline = true;
    await tester
        .pumpWidget(WorkNodeCompanion(store: MemoryStore(), open: (_) => api));
    await tester.pumpAndSettle();
    await tester.enterText(
        find.byType(TextFormField).first, 'https://relay.example.com:8443');
    await tester.tap(find.text('下一步'));
    await tester.pumpAndSettle();
    expect(find.text('中继服务：https://relay.example.com:8443'), findsOneWidget);

    await tester.enterText(find.widgetWithText(TextFormField, '账号'), 'alice');
    await tester.enterText(
        find.widgetWithText(TextFormField, '密码'), 'password-123');
    await tester.tap(find.widgetWithText(FilledButton, '登录'));
    await tester.pumpAndSettle();
    expect(find.textContaining('请先在电脑的 WorkNode'), findsOneWidget);
    expect(find.text('项目进度'), findsNothing);

    api.offline = false;
    api.approved['alice'] = 'password-123';
    await tester.tap(find.widgetWithText(FilledButton, '登录'));
    await tester.pumpAndSettle();
    expect(find.text('项目进度'), findsOneWidget);
  });

  testWidgets(
      'an account is applied for here and only works once the computer approves it',
      (tester) async {
    final api = _FakeApi();
    final store = MemoryStore();
    await tester.pumpWidget(WorkNodeCompanion(store: store, open: (_) => api));
    await tester.pumpAndSettle();
    await tester.enterText(
        find.byType(TextFormField).first, 'https://relay.example.com:8443');
    await tester.tap(find.text('下一步'));
    await tester.pumpAndSettle();
    expect(find.text('登录'), findsWidgets);
    expect(find.text('中继服务：https://relay.example.com:8443'), findsOneWidget);

    await tester.tap(find.text('没有账号？申请账号'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField, '账号'), 'alice');
    await tester.enterText(
        find.widgetWithText(TextFormField, '密码'), 'password-123');
    await tester.enterText(
        find.widgetWithText(TextFormField, '备注（选填）'), '我是张三');
    await tester.tap(find.text('提交申请'));
    await tester.pumpAndSettle();
    expect(api.applications, [('alice', 'password-123', '我是张三')]);
    expect(find.textContaining('申请已提交'), findsOneWidget);

    await tester.tap(find.text('已有账号，去登录'));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextFormField, '账号'), 'alice');
    await tester.enterText(
        find.widgetWithText(TextFormField, '密码'), 'password-123');
    await tester.tap(find.widgetWithText(FilledButton, '登录'));
    await tester.pumpAndSettle();
    expect(find.textContaining('等电脑确认'), findsOneWidget);

    api.approved['alice'] = 'password-123';
    await tester.tap(find.widgetWithText(FilledButton, '登录'));
    await tester.pumpAndSettle();
    expect(find.text('项目进度'), findsOneWidget);
    expect(find.textContaining('1 个共享项目 · alice'), findsOneWidget);
    expect(store.values['server_url'], 'https://relay.example.com:8443');
    expect(store.values['token'], isNotEmpty);

    await tester.tap(find.byTooltip('账号'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('退出登录'));
    await tester.pumpAndSettle();
    expect(api.signedOut, isTrue);
    expect(store.values['token'], isNull);
    expect(find.text('登录'), findsWidgets);
  });

  testWidgets(
      'a login the computer no longer knows sends the phone back to sign in',
      (tester) async {
    final api = _FakeApi();
    final store = MemoryStore()
      ..values.addAll({
        'server_url': 'https://relay.example.com:8443',
        'token': 't',
        'account': 'alice'
      });
    await tester.pumpWidget(WorkNodeCompanion(store: store, open: (_) => api));
    await tester.pumpAndSettle();
    expect(find.text('项目进度'), findsOneWidget);
    api.dropped = true;
    await tester.pump(const Duration(seconds: 4));
    await tester.pumpAndSettle();
    expect(find.text('登录'), findsWidgets);
    expect(store.values['token'], isNull);
  });

  testWidgets(
      'projects show real progress and send a request to the chosen project',
      (tester) async {
    final controller = _FakeState();
    await tester.pumpWidget(MaterialApp(home: _workspace(controller)));
    await tester.pumpAndSettle();
    expect(find.text('已同步'), findsOneWidget);
    await tester.tap(find.text('AI 协助'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '检查测试结果');
    await tester.ensureVisible(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    expect(controller.sent, ['demo', '检查测试结果']);
    expect(find.textContaining('等待电脑确认'), findsOneWidget);
  });

  testWidgets(
      'the left drawer selects one task and plugins save into its schedule body',
      (tester) async {
    final controller = _FakeState();
    await tester.pumpWidget(MaterialApp(home: _workspace(controller)));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('任务树'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('task-0.0')));
    await tester.pumpAndSettle();
    expect(find.byType(Drawer).hitTestable(), findsNothing);
    await tester.tap(find.text('添加围栏插件'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('tasklist'));
    await tester.pumpAndSettle();
    expect(controller.savedSource, contains('```tasklist'));
    expect(controller.savedPath, [0, 0]);
    expect(controller.sent, isNull);
    await tester.tap(find.byTooltip('任务树'));
    await tester.pumpAndSettle();
    final rows = tester
        .widgetList<RadioListTile<String>>(find.byType(RadioListTile<String>));
    expect(rows.where((row) => row.value == row.groupValue).length, 1);
    await tester.tap(find.byKey(const ValueKey('task-0.1')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('AI 协助'));
    await tester.pumpAndSettle();
    expect(find.text('添加围栏插件'), findsNothing);
    expect(find.byType(RadioListTile<String>), findsNothing);
    await tester.enterText(find.byType(TextField), '检查当前任务');
    await tester.ensureVisible(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    expect(controller.sentTasks, ['child-b']);
    await tester.pumpWidget(const SizedBox());
  });

  test('Windows changes cannot overwrite a dirty phone draft', () async {
    final controller = _FakeState();
    final state = ScheduleState(controller, 'demo');
    await state.refresh();
    state.edit('# 交付功能\n手机草稿\n');
    controller.externalChange('# 交付功能\n电脑的新内容\n');
    await state.refresh();
    expect(state.conflict, isTrue);
    expect(state.draft, contains('手机草稿'));
    expect(await state.save(), isFalse);
    expect(controller.savedSource, isNull);
    state.dispose();
    controller.dispose();
  });

  testWidgets(
      'output refreshes while running and a final conclusion stays readable',
      (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final controller = _FakeState();
    var templates = 0;
    await tester.pumpWidget(MaterialApp(
        home: AiOutputPage(
            load: () => controller.requestDetail('request'),
            loadTemplate: () async {
              templates++;
              return '<html>Windows shell</html>';
            },
            action: (_, __) async => {},
            previewBuilder: (context, html, action) => Text(html))));
    await tester.pumpAndSettle();
    expect(find.text('<p>开始分析</p>'), findsOneWidget);
    expect(find.text('开始分析\n'), findsNothing);
    controller.detail = {
      ...controller.detail,
      'state': 'finished',
      'logs': '开始分析\n测试全部通过\n',
      'logs_html': '<details><summary>思考与分析</summary>测试全部通过</details>',
      'conclusion': '已解决登录问题。',
      'conclusion_html': '<p><strong>已解决登录问题。</strong></p>'
    };
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();
    expect(find.text('<details><summary>思考与分析</summary>测试全部通过</details>'),
        findsOneWidget);
    expect(templates, 1);
    await tester.tap(find.text('最终结论'));
    await tester.pumpAndSettle();
    expect(find.text('<p><strong>已解决登录问题。</strong></p>'), findsOneWidget);
    controller.detailError = const ApiError('电脑暂时离线', 503);
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();
    expect(find.textContaining('电脑暂时离线'), findsOneWidget);
    expect(find.text('<p><strong>已解决登录问题。</strong></p>'), findsOneWidget);
    controller.detailError = const ApiError('登录已失效', 401);
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();
    expect(find.text('<p><strong>已解决登录问题。</strong></p>'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    controller.dispose();
    expect(tester.takeException(), isNull);
  });

  testWidgets('an older Windows server explains how to enable rendered output',
      (tester) async {
    await tester.pumpWidget(MaterialApp(
        home: AiOutputPage(
      load: () async => {'state': 'running', 'logs': '**raw log**'},
      loadTemplate: () async =>
          throw StateError('an old server has no rendering template'),
      action: (_, __) async => {},
    )));
    await tester.pumpAndSettle();
    expect(find.textContaining('请更新并重启 Windows'), findsOneWidget);
    expect(find.text('**raw log**'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    expect(tester.takeException(), isNull);
  });

  testWidgets('project output is reachable for tasks started on the desktop',
      (tester) async {
    final controller = _FakeState();
    await tester.pumpWidget(MaterialApp(home: _workspace(controller)));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('AI 日志与结论'));
    await tester.pumpAndSettle();
    expect(find.text('Windows 预览：<p>电脑端 AI 输出日志</p>'), findsOneWidget);
    expect(find.text('项目状态：运行中'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    controller.dispose();
  });

  testWidgets('AI service model and reasoning choices reach the submitted task',
      (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final controller = _FakeState();
    await tester.pumpWidget(MaterialApp(home: _workspace(controller)));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('任务树'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('drawer-ai-config')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('ai-provider')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('ChatGPT（Codex）').last);
    await tester.pumpAndSettle();
    expect(find.text('扩展思考'), findsNothing);
    await tester.tap(find.byKey(const ValueKey('ai-model-chatgpt')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('chatgpt 模型').last);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('ai-effort-chatgpt')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('high').last);
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('用于本次任务'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('用于本次任务'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('AI 协助'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '使用选中的模型检查任务');
    await tester.ensureVisible(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    expect(controller.sentOptions,
        {'provider': 'chatgpt', 'model': 'chatgpt-model', 'effort': 'high'});
    expect(controller.sentKind, 'task');
    expect(tester.takeException(), isNull);
  });

  testWidgets(
      'a failed catalog still allows configuring and saving a custom model',
      (tester) async {
    final controller = _FakeState()..modelError = true;
    await tester.pumpWidget(MaterialApp(home: _workspace(controller)));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('任务树'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('drawer-ai-config')));
    await tester.pumpAndSettle();
    expect(find.textContaining('模型服务暂时离线'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('ai-model-claude')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('手动填写模型编号').last);
    await tester.pumpAndSettle();
    await tester.enterText(
        find.byKey(const ValueKey('ai-custom-model')), 'gateway/custom-model');
    await tester.scrollUntilVisible(find.text('保存为项目默认（电脑确认）'), 200,
        scrollable: find.byType(Scrollable).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('保存为项目默认（电脑确认）'));
    await tester.pumpAndSettle();
    expect(controller.sentKind, 'ai_config');
    expect(controller.sentOptions['model'], 'gateway/custom-model');
    expect(find.textContaining('等待电脑确认后保存'), findsOneWidget);
  });

  testWidgets('a late model catalog cannot replace another services models',
      (tester) async {
    final pending = Completer<List<Map<String, dynamic>>>();
    final controller = _FakeState()..deferredModels['claude'] = pending.future;
    await tester.pumpWidget(MaterialApp(home: _workspace(controller)));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('任务树'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('drawer-ai-config')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('ai-provider')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('ChatGPT（Codex）').last);
    await tester.pumpAndSettle();
    pending.complete([
      {'id': 'old-model', 'label': '旧服务的模型'}
    ]);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('ai-model-chatgpt')));
    await tester.pumpAndSettle();
    expect(find.text('chatgpt 模型'), findsOneWidget);
    expect(find.text('旧服务的模型'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    controller.dispose();
  });

  testWidgets('retries reuse the id until the current task prompt changes',
      (tester) async {
    final controller = _FakeState()..submitError = true;
    await tester.pumpWidget(MaterialApp(home: _workspace(controller)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('AI 协助'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '分析');
    for (var attempt = 0; attempt < 2; attempt++) {
      await tester.ensureVisible(find.text('提交给电脑'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('提交给电脑'));
      await tester.pumpAndSettle();
    }
    expect(controller.sentIds[0], controller.sentIds[1]);
    await tester.enterText(find.byType(TextField), '修改后的要求');
    await tester.ensureVisible(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('提交给电脑'));
    await tester.pumpAndSettle();
    expect(controller.sentIds.last, isNot(controller.sentIds.first));
  });
}

Widget _workspace(_FakeState controller) => ProjectPage(
    controller: controller,
    projectId: 'demo',
    name: '示例项目',
    previewBuilder: (context, html, action) => Text('Windows 预览：$html'));

/// Enough of the companion API to drive the screens: accounts live here until "the computer" approves.
class _FakeApi extends CompanionApi {
  _FakeApi() : super(const Server('relay.example.com', 8443));

  bool reachable = true, dropped = false, signedOut = false, offline = false;
  final applications = <(String, String, String)>[];
  final approved = <String, String>{};

  @override
  Future<void> probe() async {
    // Like the real one: a relay that answers 503 (computer not connected) is still the right server.
    if (!reachable) throw const ApiError('连不上中继服务：请检查手机网络和中继服务 URL。');
  }

  @override
  Future<void> apply(String username, String password,
      [String note = '']) async {
    applications.add((username, password, note));
  }

  @override
  Future<Session> login(String username, String password) async {
    if (offline) {
      throw const ApiError(
          '电脑未连接中转，请稍后重试。请先在电脑的 WorkNode「视图 → 手机协作」里点「连接」。', 503);
    }
    if (approved[username] != password) {
      throw const ApiError('申请还在等电脑确认，同意后才能登录', 403);
    }
    return session = Session('token-$username', username,
        DateTime.now().add(const Duration(days: 30)));
  }

  @override
  Future<void> logout() async {
    signedOut = true;
    session = null;
  }

  @override
  Future<Map<String, dynamic>> state() async {
    if (dropped) throw const ApiError('登录已失效，请重新登录。', 401);
    return {
      'protocol': 1,
      'projects': [
        {
          'id': 'demo',
          'name': '示例项目',
          'status': 'in_progress',
          'done': 1,
          'total': 2,
          'steps': <Object>[],
          'running': <Object>[]
        }
      ],
      'requests': <Object>[]
    };
  }
}

class _FakeState extends CompanionState {
  int documentRevision = 1;
  String documentSource = '# 交付功能\n项目内容\n';
  String? savedSource;
  List<int>? savedPath;
  final documentEdits = <String, String>{};
  void externalChange(String source) {
    documentSource = source;
    documentRevision++;
  }

  @override
  Future<Map<String, dynamic>> document(
      String project, Map<String, dynamic> value) async {
    final path = (value['path'] as List? ?? []).cast<int>();
    final key = path.join('.');
    final tasks = [
      {
        'id': 'parent',
        'title': '交付功能',
        'status': '未开始',
        'depth': 0,
        'path': [0]
      },
      {
        'id': 'child-a',
        'title': '检查登录',
        'status': '未开始',
        'depth': 1,
        'path': [0, 0]
      },
      {
        'id': 'child-b',
        'title': '检查退出',
        'status': '未开始',
        'depth': 1,
        'path': [0, 1]
      },
    ];
    final task = tasks
        .where((task) => (task['path'] as List).join('.') == key)
        .firstOrNull;
    if (value['op'] == 'save') {
      if (value['revision'] != '$documentRevision') {
        throw const ApiError('schedule.md 已变化', 409);
      }
      savedSource = value['source'] as String;
      savedPath = path;
      documentEdits[key] = savedSource!;
      documentRevision++;
    } else if (value['revision'] == '$documentRevision') {
      return {'revision': '$documentRevision', 'unchanged': true};
    }
    final source = documentEdits[key] ??
        (path.isEmpty
            ? documentSource
            : '${'#' * path.length} ${task?['title']}\n任务正文\n');
    return {
      'revision': '$documentRevision',
      'path': path,
      'title': task?['title'] ?? '示例项目',
      'source': source,
      'tasks': tasks,
      'html': source,
      'task_id': task?['id'] ?? 'root'
    };
  }

  List<String>? sent;
  List<String> sentTasks = [];
  Map<String, dynamic> sentOptions = {};
  String sentKind = 'task';
  final sentIds = <String>[];
  bool submitError = false;
  bool modelError = false;
  final deferredModels = <String, Future<List<Map<String, dynamic>>>>{};
  ApiError? detailError;
  Map<String, dynamic> detail = {
    'id': 'request',
    'state': 'running',
    'prompt': '检查登录',
    'logs': '开始分析\n',
    'logs_html': '<p>开始分析</p>',
    'conclusion': '',
  };

  _FakeState() : super(store: MemoryStore(), open: (server) => _FakeApi()) {
    projects = [
      ProjectProgress({
        'id': 'demo',
        'name': '示例项目',
        'status': 'in_progress',
        'done': 1,
        'total': 2,
        'steps': <Map<String, dynamic>>[],
        'running': <Map<String, dynamic>>[],
        'tasks': [
          {'id': 'parent', 'title': '交付功能', 'status': '未开始', 'depth': 0},
          {'id': 'child-a', 'title': '检查登录', 'status': '未开始', 'depth': 1},
          {'id': 'child-b', 'title': '检查退出', 'status': '未开始', 'depth': 1},
        ],
        'tasks_total': 3,
      })
    ];
    plugins = [
      {
        'name': 'tasklist',
        'summary': '任务列表',
        'fence': '```tasklist\n- [ ] 验证结果\n```'
      }
    ];
  }

  @override
  Future<void> submit(String id, String project, String prompt,
      {List<String> taskIds = const [],
      Map<String, dynamic> runOptions = const {},
      String kind = 'task'}) async {
    sent = [project, prompt];
    sentTasks = taskIds;
    sentOptions = {...runOptions};
    sentKind = kind;
    sentIds.add(id);
    if (submitError) throw const ApiError('网络超时，请重试');
  }

  @override
  Future<Map<String, dynamic>> requestDetail(String id) async {
    if (detailError != null) throw detailError!;
    return detail;
  }

  @override
  Future<Map<String, dynamic>> projectOutput(String project) async =>
      {...detail, 'logs': '电脑端 AI 输出日志', 'logs_html': '<p>电脑端 AI 输出日志</p>'};

  @override
  Future<Map<String, dynamic>> aiConfig(String project) async => {
        'services': [
          {
            'id': 'claude',
            'label': 'Claude',
            'defaults': {
              'model': 'project-model',
              'effort': 'medium',
              'thinking': false,
              'enable_code_analysis': false
            },
            'efforts': ['low', 'medium', 'high', 'xhigh', 'max'],
            'supports_thinking': true
          },
          {
            'id': 'chatgpt',
            'label': 'ChatGPT（Codex）',
            'defaults': {
              'model': 'codex-default',
              'effort': '',
              'thinking': false,
              'enable_code_analysis': false
            },
            'efforts': ['low', 'medium', 'high', 'xhigh'],
            'supports_thinking': false
          },
        ]
      };

  @override
  Future<List<Map<String, dynamic>>> models(
      String project, String provider) async {
    if (modelError) throw const ApiError('模型服务暂时离线');
    if (deferredModels.containsKey(provider)) return deferredModels[provider]!;
    return [
      {'id': '$provider-model', 'label': '$provider 模型', 'description': ''}
    ];
  }
}
