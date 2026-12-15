import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'companion_api.dart';
import 'companion_state.dart';
import 'windows_preview.dart';

class AiOutputPage extends StatefulWidget {
  final Future<Map<String, dynamic>> Function() load;
  final bool projectOutput;
  final Future<String> Function() loadTemplate;
  final PreviewAction action;
  final WindowsPreviewBuilder? previewBuilder;
  const AiOutputPage(
      {required this.load,
      required this.loadTemplate,
      required this.action,
      this.previewBuilder,
      this.projectOutput = false,
      super.key});

  @override
  State<AiOutputPage> createState() => _AiOutputPageState();
}

class _AiOutputPageState extends State<AiOutputPage>
    with WidgetsBindingObserver {
  Map<String, dynamic>? _detail;
  String? _error;
  String? _template;
  Timer? _timer;
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _resume();
  }

  void _resume() {
    unawaited(_refresh());
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 3), (_) => _refresh());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _resume();
    } else {
      _timer?.cancel();
    }
  }

  Future<void> _refresh() async {
    if (_loading) return;
    _loading = true;
    try {
      final detail = await widget.load();
      var template = _template;
      if (template == null &&
          (detail['logs_html'] is String ||
              detail['conclusion_html'] is String)) {
        template = await widget.loadTemplate();
      }
      if (mounted) {
        setState(() {
          _detail = detail;
          _template = template;
          _error = null;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = '$e';
          if (e is ApiError && (e.unauthorized || e.status == 404)) {
            _detail = null;
          }
        });
      }
      if (e is ApiError && (e.unauthorized || e.status == 404)) {
        _timer?.cancel();
      }
    } finally {
      _loading = false;
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final detail = _detail;
    final state = detail?['state'] as String? ?? 'pending';
    return DefaultTabController(
        length: 2,
        child: Scaffold(
          appBar: AppBar(
              title: const Text('AI 日志与结论'),
              actions: [
                IconButton(
                    tooltip: '刷新输出',
                    onPressed: _refresh,
                    icon: const Icon(Icons.refresh))
              ],
              bottom:
                  const TabBar(tabs: [Tab(text: '运行日志'), Tab(text: '最终结论')])),
          body:
              Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                          '${widget.projectOutput ? '项目状态：' : ''}${statusNames[state] ?? state}',
                          style: Theme.of(context).textTheme.titleMedium),
                      if (detail != null)
                        Text(detail['prompt'] as String? ?? '',
                            maxLines: 2, overflow: TextOverflow.ellipsis),
                      if (_error != null)
                        Text('同步失败：$_error',
                            style: TextStyle(
                                color: Theme.of(context).colorScheme.error)),
                    ])),
            Expanded(
                child: detail == null && _error == null
                    ? const Center(child: CircularProgressIndicator())
                    : TabBarView(children: [
                        _output(
                            detail?['logs'] as String? ?? '',
                            detail?['logs_html'] as String?,
                            widget.projectOutput
                                ? '项目暂无 AI 输出记录。'
                                : state == 'pending'
                                    ? '等待电脑确认，启动后会显示 AI 输出日志。'
                                    : '暂无运行日志。',
                            detail?['logs_truncated'] == true
                                ? '日志较长，仅显示最近的部分。'
                                : null,
                            followTail: true),
                        _output(
                            detail?['conclusion'] as String? ?? '',
                            detail?['conclusion_html'] as String?,
                            state == 'pending' || state == 'running'
                                ? 'AI 尚未给出最终结论。'
                                : '本次运行没有生成结论，请查看运行日志。',
                            detail?['conclusion_truncated'] == true
                                ? (widget.projectOutput
                                    ? '结论记录较长，仅显示最近的部分。'
                                    : '结论较长，当前显示前半部分。')
                                : null),
                      ])),
          ]),
        ));
  }

  Widget _output(String text, String? html, String empty, String? notice,
      {bool followTail = false}) {
    if (text.isEmpty && (html == null || html.isEmpty)) {
      return RefreshIndicator(
          onRefresh: _refresh,
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            children: [
              if (notice != null)
                Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Text(notice)),
              SelectableText(empty),
            ],
          ));
    }
    if (html == null || _template == null) {
      return const Center(
          child: Padding(
              padding: EdgeInsets.all(24),
              child: Text('请更新并重启 Windows 端 WorkNode，以显示与电脑一致的 AI 输出。')));
    }
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Row(children: [
            Expanded(
                child: Text(notice ?? '与 Windows AI 输出面板同步',
                    style: Theme.of(context).textTheme.bodySmall)),
            IconButton(
                tooltip: followTail ? '复制运行日志' : '复制最终结论',
                onPressed: text.isEmpty
                    ? null
                    : () => Clipboard.setData(ClipboardData(text: text)),
                icon: const Icon(Icons.copy_outlined)),
          ])),
      Expanded(
          child: widget.previewBuilder?.call(context, html, widget.action) ??
              WindowsPreview(
                  key: ValueKey(
                      followTail ? 'ai-logs-preview' : 'ai-conclusion-preview'),
                  html: _template!,
                  content: html,
                  followTail: followTail,
                  live: _detail?['state'] == 'running',
                  action: widget.action)),
    ]);
  }
}
