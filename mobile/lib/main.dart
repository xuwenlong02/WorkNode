import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'companion_api.dart';
import 'companion_state.dart';
import 'project_page.dart';
import 'secure_store.dart';

void main() => runApp(const WorkNodeCompanion());

class WorkNodeCompanion extends StatelessWidget {
  const WorkNodeCompanion({super.key, this.store, this.open});

  /// The encrypted store and the API factory; tests substitute plain fakes.
  final KeyValueStore? store;
  final CompanionApi Function(Server server)? open;

  ThemeData _theme(Brightness brightness) {
    final dark = brightness == Brightness.dark;
    final accent = Color(dark ? 0xff73cedc : 0xff0e6e8c);
    final scheme = ColorScheme.fromSeed(
            seedColor: accent, brightness: brightness)
        .copyWith(
            primary: accent,
            onPrimary: dark ? const Color(0xff002b32) : Colors.white,
            surface: dark ? const Color(0xff161f26) : const Color(0xfff7f9fb));
    final corners =
        RoundedRectangleBorder(borderRadius: BorderRadius.circular(8));
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      appBarTheme: const AppBarTheme(centerTitle: false),
      filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
              shape: corners, minimumSize: const Size(48, 48))),
      inputDecorationTheme: InputDecorationTheme(
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8))),
    );
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
        debugShowCheckedModeBanner: false,
        title: 'WorkNode 手机协作',
        theme: _theme(Brightness.light),
        darkTheme: _theme(Brightness.dark),
        home: _Home(store: store, open: open),
      );
}

class _Home extends StatefulWidget {
  const _Home({this.store, this.open});

  final KeyValueStore? store;
  final CompanionApi Function(Server server)? open;

  @override
  State<_Home> createState() => _HomeState();
}

/// Three screens, one after another: the server, the account on that server, the projects.
class _HomeState extends State<_Home> with WidgetsBindingObserver {
  late final controller =
      CompanionState(store: widget.store, open: widget.open);
  late final Future<String?> _installedVersion =
      const MethodChannel('org.worknode.companion/app_info')
          .invokeMethod<String>('installedVersion')
          .catchError((Object _) => null);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    controller.restore().then((_) => controller.resume());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      controller.resume();
    } else {
      controller.pause();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: controller,
        builder: (context, _) {
          final signedIn = controller.signedIn;
          return Scaffold(
            appBar: AppBar(
                title: Text(signedIn ? '项目进度' : 'WorkNode 手机协作'),
                actions: [
                  if (signedIn)
                    PopupMenuButton<String>(
                      tooltip: '账号',
                      onSelected: (choice) => choice == '退出登录'
                          ? controller.logout()
                          : controller.forgetServer(),
                      itemBuilder: (_) => const [
                        PopupMenuItem(value: '退出登录', child: Text('退出登录')),
                        PopupMenuItem(value: '更换服务器', child: Text('更换服务器')),
                      ],
                    ),
                ]),
            bottomNavigationBar: SafeArea(
                child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 6, 16, 10),
              child: FutureBuilder<String?>(
                future: _installedVersion,
                builder: (context, snapshot) => Text(
                    snapshot.data == null
                        ? 'WorkNode · 版本信息暂不可用'
                        : 'WorkNode v${snapshot.data}',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: Theme.of(context).colorScheme.onSurfaceVariant)),
              ),
            )),
            body: SafeArea(
                child: signedIn
                    ? _ProjectList(controller: controller)
                    : controller.server == null
                        ? _ServerForm(controller)
                        : _AccountForm(controller)),
          );
        },
      );
}

class _Problem extends StatelessWidget {
  const _Problem(this.text);
  final String? text;

  @override
  Widget build(BuildContext context) => text == null
      ? const SizedBox.shrink()
      : Padding(
          padding: const EdgeInsets.only(top: 12),
          child: Text(text!,
              style: TextStyle(color: Theme.of(context).colorScheme.error)),
        );
}

/// The complete service URL copied from the desktop companion or relay admin page.
class _ServerForm extends StatefulWidget {
  const _ServerForm(this.controller);
  final CompanionState controller;

  @override
  State<_ServerForm> createState() => _ServerFormState();
}

class _ServerFormState extends State<_ServerForm> {
  final _form = GlobalKey<FormState>();
  final url = TextEditingController();
  String? _error;
  bool _checking = false;

  Future<void> _next() async {
    if (_checking || !_form.currentState!.validate()) return;
    setState(() {
      _checking = true;
      _error = null;
    });
    try {
      await widget.controller.useServer(url.text);
    } on FormatException catch (e) {
      setState(() => _error = e.message);
    } on ApiError catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _checking = false);
    }
  }

  @override
  void dispose() {
    url.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Form(
        key: _form,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(20, 24, 20, 24),
          children: [
            Text('连接中继服务', style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 12),
            const Text('先填写电脑端「视图 → 手机协作」显示的手机连接地址。连接成功后，再申请或登录电脑端账号。'),
            const SizedBox(height: 24),
            TextFormField(
              controller: url,
              enabled: !_checking,
              autocorrect: false,
              enableSuggestions: false,
              keyboardType: TextInputType.url,
              decoration: const InputDecoration(
                labelText: '中继服务 URL',
                hintText: '例如 https://relay.example.com:8443',
                helperText: '只填完整地址，不填服务 key',
              ),
              textInputAction: TextInputAction.done,
              onFieldSubmitted: (_) => _next(),
              validator: (value) => (value == null || value.trim().isEmpty)
                  ? '请填写中继服务 URL'
                  : null,
            ),
            _Problem(_error ?? widget.controller.error),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: _checking ? null : _next,
              child: Text(_checking ? '正在连接…' : '下一步'),
            ),
          ],
        ),
      );
}

/// Sign in, or apply for an account and wait until the computer approves it.
class _AccountForm extends StatefulWidget {
  const _AccountForm(this.controller);
  final CompanionState controller;

  @override
  State<_AccountForm> createState() => _AccountFormState();
}

class _AccountFormState extends State<_AccountForm> {
  final _form = GlobalKey<FormState>();
  bool _applying = false;
  String? _error;
  final username = TextEditingController();
  final password = TextEditingController();
  final note = TextEditingController();

  Future<void> _submit() async {
    if (widget.controller.busy || !_form.currentState!.validate()) return;
    setState(() => _error = null);
    if (_applying) {
      await widget.controller
          .apply(username.text.trim(), password.text, note.text.trim());
    } else {
      await widget.controller.login(username.text.trim(), password.text);
    }
  }

  void _switch(bool applying) => setState(() {
        _applying = applying;
        _error = null;
      });

  @override
  void dispose() {
    username.dispose();
    password.dispose();
    note.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final controller = widget.controller, busy = controller.busy;
    return Form(
      key: _form,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 24, 20, 24),
        children: [
          Text(_applying ? '申请账号' : '登录',
              style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 12),
          Text('中继服务：${controller.server}'),
          TextButton(
              onPressed: busy ? null : () => controller.forgetServer(),
              child: const Text('更换服务器')),
          const SizedBox(height: 8),
          Text(_applying
              ? '申请由电脑端同意。同意后，用这里的账号和密码登录。'
              : '账号要向电脑申请：点下方「申请账号」，在电脑端 WorkNode 的「手机协作」里同意后才能登录。'),
          const SizedBox(height: 20),
          TextFormField(
            controller: username,
            enabled: !busy,
            autocorrect: false,
            enableSuggestions: false,
            decoration: const InputDecoration(labelText: '账号'),
            textInputAction: TextInputAction.next,
            validator: (value) =>
                (value == null || value.trim().isEmpty) ? '请填写账号' : null,
          ),
          TextFormField(
            controller: password,
            enabled: !busy,
            obscureText: true,
            autocorrect: false,
            enableSuggestions: false,
            decoration: const InputDecoration(labelText: '密码'),
            onFieldSubmitted: (_) => _submit(),
          ),
          if (_applying)
            TextFormField(
              controller: note,
              enabled: !busy,
              maxLength: 80,
              decoration: const InputDecoration(
                  labelText: '备注（选填）', helperText: '写明你是谁，方便电脑端同意'),
            ),
          _Problem(_error ?? controller.error),
          if (controller.notice != null) ...[
            const SizedBox(height: 12),
            Text(controller.notice!,
                style: TextStyle(color: Theme.of(context).colorScheme.primary)),
          ],
          const SizedBox(height: 16),
          FilledButton(
            onPressed: busy ? null : _submit,
            child: Text(busy
                ? (_applying ? '正在提交…' : '正在登录…')
                : (_applying ? '提交申请' : '登录')),
          ),
          const SizedBox(height: 8),
          TextButton(
            onPressed: busy ? null : () => _switch(!_applying),
            child: Text(_applying ? '已有账号，去登录' : '没有账号？申请账号'),
          ),
        ],
      ),
    );
  }
}

class _ProjectList extends StatelessWidget {
  const _ProjectList({required this.controller});
  final CompanionState controller;

  @override
  Widget build(BuildContext context) {
    final projects = controller.projects;
    final account = controller.session?.account ?? '';
    return RefreshIndicator(
      onRefresh: controller.refresh,
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(20, 4, 20, 20),
        itemCount: projects.length + 1,
        itemBuilder: (context, index) {
          if (index == 0) {
            final problem = controller.error;
            return Padding(
              padding: const EdgeInsets.symmetric(vertical: 14),
              child: Text(
                  problem ??
                      (projects.isEmpty
                          ? '电脑未共享可用项目。'
                          : '${projects.length} 个共享项目 · $account · 下拉刷新'),
                  style: TextStyle(
                      color: problem != null
                          ? Theme.of(context).colorScheme.error
                          : Theme.of(context).colorScheme.onSurfaceVariant)),
            );
          }
          final project = projects[index - 1];
          return Column(children: [
            const Divider(height: 1),
            InkWell(
              onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                  builder: (_) => ProjectPage(
                      controller: controller,
                      projectId: project.id,
                      name: project.name))),
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 16),
                child: Row(children: [
                  Expanded(child: ProgressSummary(project: project)),
                  const SizedBox(width: 12),
                  const Icon(Icons.chevron_right),
                ]),
              ),
            ),
          ]);
        },
      ),
    );
  }
}
