import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'ai_assist_page.dart';
import 'ai_config_page.dart';
import 'ai_output_page.dart';
import 'companion_state.dart';
import 'companion_api.dart';
import 'windows_preview.dart';
import 'schedule_state.dart';
import 'task_tree.dart';
export 'project_progress.dart';

class ProjectPage extends StatefulWidget {
  final CompanionState controller;
  final String projectId, name;
  final WindowsPreviewBuilder? previewBuilder;
  const ProjectPage(
      {required this.controller,
      required this.projectId,
      required this.name,
      this.previewBuilder,
      super.key});

  @override
  State<ProjectPage> createState() => _ProjectPageState();
}

class _ProjectPageState extends State<ProjectPage> with WidgetsBindingObserver {
  final _scaffold = GlobalKey<ScaffoldState>();
  final _input = TextEditingController();
  late final _schedule = ScheduleState(widget.controller, widget.projectId);
  bool _sourceView = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _schedule.addListener(_changed);
    _input.addListener(() => _schedule.edit(_input.text));
    _schedule.resume();
  }

  void _changed() {
    if (!mounted) return;
    if (_input.text != _schedule.draft) {
      final old = _input.selection;
      _input.value = TextEditingValue(
          text: _schedule.draft,
          selection: TextSelection.collapsed(
              offset: old.isValid
                  ? old.extentOffset.clamp(0, _schedule.draft.length)
                  : _schedule.draft.length));
    }
    setState(() {});
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _schedule.resume();
    } else {
      unawaited(_schedule.save());
      _schedule.pause();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _schedule.removeListener(_changed);
    _schedule.dispose();
    _input.dispose();
    super.dispose();
  }

  Future<void> _select(String key) async {
    if (await _schedule.select(key) && mounted) Navigator.of(context).pop();
  }

  Future<void> _configureAi() async {
    Navigator.of(context).pop();
    final options = await Navigator.of(context).push<Map<String, dynamic>>(
        MaterialPageRoute(
            builder: (_) => AiConfigPage(
                controller: widget.controller,
                projectId: widget.projectId,
                initial: widget.controller.aiOptions[widget.projectId] ?? {})));
    if (!mounted || options == null) return;
    setState(() => widget.controller.aiOptions[widget.projectId] = options);
  }

  Future<void> _assist() async {
    if (!await _schedule.save()) return;
    if (!mounted) return;
    await Navigator.of(context).push(MaterialPageRoute<void>(
        builder: (_) => AiAssistPage(
            controller: widget.controller,
            projectId: widget.projectId,
            name: widget.name,
            taskId: _schedule.taskId,
            taskTitle: _schedule.title)));
  }

  Future<void> _insertPlugin() async {
    final plugin = await showModalBottomSheet<Map<String, dynamic>>(
        context: context,
        isScrollControlled: true,
        builder: (context) => SafeArea(
            child: SizedBox(
                height: MediaQuery.sizeOf(context).height * .7,
                child: Column(children: [
                  Padding(
                      padding: const EdgeInsets.all(16),
                      child: Text('添加围栏插件到任务内容',
                          style: Theme.of(context).textTheme.titleLarge)),
                  Expanded(
                      child: ListView(children: [
                    for (final plugin in widget.controller.plugins)
                      ListTile(
                          title: Text(plugin['name'] as String),
                          subtitle: Text(plugin['summary'] as String),
                          trailing: const Icon(Icons.add),
                          onTap: () => Navigator.pop(context, plugin))
                  ])),
                ]))));
    if (!mounted || plugin == null) return;
    final text = _input.text;
    final selection = _sourceView && _input.selection.isValid
        ? _input.selection
        : TextSelection.collapsed(offset: text.length);
    final inserted = '\n\n${plugin['fence']}\n\n';
    _input.value = TextEditingValue(
        text: text.replaceRange(selection.start, selection.end, inserted),
        selection:
            TextSelection.collapsed(offset: selection.start + inserted.length));
    await _schedule.save();
  }

  Future<Map<String, dynamic>> _previewAction(
      String method, List<dynamic> args) async {
    if (method == 'onEditBlock' ||
        method == 'onPluginContext' ||
        method == 'onTaskContext' ||
        method == 'onTaskEdit') {
      setState(() => _sourceView = true);
      return {};
    }
    if (method == 'onLinkActivated') {
      await Clipboard.setData(ClipboardData(text: args.first as String));
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(const SnackBar(content: Text('链接已复制。')));
      }
      return {};
    }
    final result = await _schedule.action(method, args);
    if (!mounted) return result;
    if (result['state'] == 'pending') {
      ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('执行请求已发送到 Windows，等待电脑端确认。')));
    }
    return result;
  }

  Future<void> _reload() async {
    if (_schedule.dirty) {
      final discard = await showDialog<bool>(
          context: context,
          builder: (context) => AlertDialog(
                  title: const Text('重新加载 Windows 版本？'),
                  content: const Text('本地草稿会被替换。可先返回并复制草稿。'),
                  actions: [
                    TextButton(
                        onPressed: () => Navigator.pop(context, false),
                        child: const Text('保留草稿')),
                    FilledButton(
                        onPressed: () => Navigator.pop(context, true),
                        child: const Text('重新加载'))
                  ]));
      if (discard != true) return;
    }
    await _schedule.reload();
  }

  Widget _outputPage(Future<Map<String, dynamic>> Function() load,
          {bool projectOutput = false}) =>
      AiOutputPage(
          load: load,
          projectOutput: projectOutput,
          previewBuilder: widget.previewBuilder,
          loadTemplate: () async => (await widget.controller.document(
              widget.projectId, {'op': 'template'}))['html'] as String,
          action: (method, args) async {
            if (method == 'requestMermaid' || method == 'requestHljsLang') {
              return widget.controller.document(widget.projectId, {
                'op': 'asset',
                'name': method == 'requestMermaid'
                    ? 'mermaid'
                    : 'hljs:${args.first}'
              });
            }
            if (method == 'onLinkActivated') {
              await Clipboard.setData(
                  ClipboardData(text: args.first as String));
              if (mounted) {
                ScaffoldMessenger.of(context)
                    .showSnackBar(const SnackBar(content: Text('链接已复制。')));
              }
              return {};
            }
            throw const ApiError('请在 Windows AI 输出面板处理此操作。');
          });

  void _history() {
    showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        builder: (context) => SafeArea(
            child: SizedBox(
                height: MediaQuery.sizeOf(context).height * .7,
                child: AnimatedBuilder(
                    animation: widget.controller,
                    builder: (context, _) => ListView(children: [
                          const ListTile(title: Text('Windows 执行与配置请求')),
                          for (final request in widget.controller.requests
                              .where(
                                  (r) => r['project_id'] == widget.projectId))
                            ListTile(
                                title: Text(
                                    request['prompt'] as String? ?? '任务',
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis),
                                subtitle: Text(
                                    statusNames[request['state']] ?? '状态未知'),
                                trailing: const Icon(Icons.chevron_right),
                                onTap: () {
                                  Navigator.pop(context);
                                  Navigator.of(this.context).push(
                                      MaterialPageRoute<void>(
                                          builder: (_) => _outputPage(() =>
                                              widget.controller.requestDetail(
                                                  request['id'] as String))));
                                }),
                        ])))));
  }

  @override
  Widget build(BuildContext context) {
    final ready = _schedule.revision != null;
    final selected = _schedule.pathKey;
    return PopScope(
        canPop: !_schedule.dirty,
        onPopInvoked: (popped) async {
          if (!popped && await _schedule.save() && context.mounted) {
            Navigator.pop(context);
          }
        },
        child: Scaffold(
          key: _scaffold,
          appBar: AppBar(
              title: Text(widget.name),
              leading: IconButton(
                  tooltip: '任务树',
                  icon: const Icon(Icons.menu),
                  onPressed: () => _scaffold.currentState!.openDrawer()),
              actions: [
                IconButton(
                    tooltip: '同步 schedule.md',
                    onPressed: () => _schedule.refresh(),
                    icon: const Icon(Icons.sync)),
                IconButton(
                    tooltip: 'AI 日志与结论',
                    onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                            builder: (_) => _outputPage(
                                () => widget.controller
                                    .projectOutput(widget.projectId),
                                projectOutput: true))),
                    icon: const Icon(Icons.article_outlined)),
                IconButton(
                    tooltip: '执行记录',
                    onPressed: _history,
                    icon: const Icon(Icons.history))
              ]),
          drawer: Drawer(
              child: SafeArea(
                  child: Column(children: [
            ListTile(
                title: Text(widget.name,
                    style: Theme.of(context).textTheme.titleLarge),
                subtitle: const Text('任务树 · 单选')),
            const Divider(height: 1),
            Expanded(
                child: SingleChildScrollView(
                    padding: const EdgeInsets.symmetric(horizontal: 12),
                    child: TaskTree(
                        selected: selected,
                        onChanged: ready ? _select : null,
                        tasks: [
                          {
                            'id': 'root',
                            'title': widget.name,
                            'status': '',
                            'path': const <int>[],
                            'depth': 0
                          },
                          for (final task in _schedule.tasks)
                            {...task, 'depth': (task['depth'] as int) + 1}
                        ]))),
            const Divider(height: 1),
            ListTile(
                key: const ValueKey('drawer-ai-config'),
                leading: const Icon(Icons.tune),
                title: const Text('AI 配置'),
                subtitle: const Text('服务、模型与执行参数'),
                onTap: _configureAi),
          ]))),
          bottomNavigationBar: SafeArea(
              child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 6, 16, 10),
                  child: FilledButton.icon(
                      onPressed: ready && !_schedule.conflict ? _assist : null,
                      icon: const Icon(Icons.auto_awesome_outlined),
                      label: const Text('AI 协助')))),
          body:
              Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 8, 4),
                child: Row(children: [
                  Expanded(
                      child: Text(ready ? _schedule.title : '正在同步任务…',
                          style: Theme.of(context).textTheme.titleMedium)),
                  Text(
                      _schedule.saving
                          ? '保存中…'
                          : _schedule.dirty
                              ? '待同步'
                              : '已同步',
                      style: Theme.of(context).textTheme.bodySmall),
                ])),
            if (_schedule.error != null)
              Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(_schedule.error!,
                            style: TextStyle(
                                color: Theme.of(context).colorScheme.error)),
                        Wrap(children: [
                          TextButton(
                              onPressed: _reload, child: const Text('重新加载')),
                          if (_schedule.dirty)
                            TextButton(
                                onPressed: () => Clipboard.setData(
                                    ClipboardData(text: _schedule.draft)),
                                child: const Text('复制草稿'))
                        ]),
                      ])),
            Padding(
                padding: const EdgeInsets.symmetric(horizontal: 8),
                child: Row(children: [
                  TextButton.icon(
                      onPressed: !ready
                          ? null
                          : () async {
                              if (_sourceView && !await _schedule.save()) {
                                return;
                              }
                              if (mounted) {
                                setState(() => _sourceView = !_sourceView);
                              }
                            },
                      icon: Icon(
                          _sourceView ? Icons.visibility_outlined : Icons.code),
                      label: Text(_sourceView ? '渲染' : '源码')),
                  TextButton.icon(
                      onPressed: ready ? _insertPlugin : null,
                      icon: const Icon(Icons.extension_outlined),
                      label: const Text('添加围栏插件')),
                  const Spacer(),
                  IconButton(
                      tooltip: '保存到 schedule.md',
                      onPressed: ready ? () => _schedule.save() : null,
                      icon: const Icon(Icons.save_outlined)),
                ])),
            Expanded(
                child: !ready
                    ? Center(
                        child: _schedule.error == null
                            ? const CircularProgressIndicator()
                            : const Text('任务尚未同步'))
                    : _sourceView
                        ? Padding(
                            padding: const EdgeInsets.fromLTRB(12, 4, 12, 8),
                            child: TextField(
                                key: const ValueKey('task-source'),
                                controller: _input,
                                maxLines: null,
                                expands: true,
                                textAlignVertical: TextAlignVertical.top,
                                keyboardType: TextInputType.multiline,
                                style: const TextStyle(
                                    fontFamily: 'monospace', fontSize: 14),
                                decoration: const InputDecoration(
                                    border: OutlineInputBorder(),
                                    labelText: '任务内容 · schedule.md',
                                    alignLabelWithHint: true)))
                        : widget.previewBuilder?.call(
                                context, _schedule.html, _previewAction) ??
                            WindowsPreview(
                                html: _schedule.html, action: _previewAction)),
          ]),
        ));
  }
}
