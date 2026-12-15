import 'dart:convert';

import 'package:flutter/material.dart';

import 'companion_api.dart';
import 'companion_state.dart';

class AiAssistPage extends StatefulWidget {
  final CompanionState controller;
  final String projectId, name;
  final String? taskId;
  final String? taskTitle;

  const AiAssistPage(
      {required this.controller,
      required this.projectId,
      required this.name,
      this.taskId,
      this.taskTitle,
      super.key});

  @override
  State<AiAssistPage> createState() => _AiAssistPageState();
}

class _AiAssistPageState extends State<AiAssistPage> {
  final input = TextEditingController();
  late final Map<String, dynamic> _options = {
    ...?widget.controller.aiOptions[widget.projectId]
  };
  String? _error, _lastSubmission, _id;
  bool _sending = false;

  Future<void> _submit() async {
    if (_sending) return;
    final prompt = input.text.trim();
    if (prompt.isEmpty || prompt.length > 4000) {
      setState(() => _error = '请填写 1–4000 字的协助要求。');
      return;
    }
    final taskIds = widget.taskId == null ? <String>[] : [widget.taskId!];
    final submission = jsonEncode([prompt, taskIds, _options]);
    if (_lastSubmission != submission) {
      _lastSubmission = submission;
      _id = requestId();
    }
    final id = _id!;
    setState(() {
      _sending = true;
      _error = null;
    });
    try {
      await widget.controller.submit(id, widget.projectId, prompt,
          taskIds: taskIds, runOptions: _options);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('任务 ${id.substring(0, 8)} 已提交，等待电脑确认。')));
      Navigator.of(context).pop();
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  @override
  void dispose() {
    input.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: widget.controller,
        builder: (context, _) {
          final project = widget.controller.projects
              .where((p) => p.id == widget.projectId)
              .firstOrNull;
          final available = project != null && widget.controller.error == null;
          return Scaffold(
            appBar: AppBar(title: const Text('AI 协助')),
            body: SafeArea(
                child: ListView(padding: const EdgeInsets.all(20), children: [
              Text(widget.taskTitle ?? widget.name,
                  style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 8),
              const Text('使用当前选中任务的内容作为上下文，在 Windows 端执行。'),
              Text(_options.isEmpty
                  ? '使用项目默认 AI 配置'
                  : '${_options['provider']} · ${_options['model'] ?? '项目默认模型'}'),
              if (!available)
                Padding(
                    padding: const EdgeInsets.only(top: 12),
                    child: Text(widget.controller.error ?? '此项目已不再共享。',
                        style: TextStyle(
                            color: Theme.of(context).colorScheme.error))),
              const SizedBox(height: 16),
              TextField(
                  controller: input,
                  enabled: !_sending,
                  maxLength: 4000,
                  minLines: 6,
                  maxLines: 16,
                  decoration: InputDecoration(
                      labelText: '要 AI 做什么？',
                      alignLabelWithHint: true,
                      errorText: _error,
                      errorMaxLines: 4)),
              const SizedBox(height: 20),
              FilledButton(
                  onPressed: _sending || !available ? null : _submit,
                  child: Text(_sending ? '正在提交…' : '提交给电脑')),
            ])),
          );
        },
      );
}
