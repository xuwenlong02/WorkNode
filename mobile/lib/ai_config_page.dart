import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';

import 'companion_api.dart';
import 'companion_state.dart';

class AiConfigPage extends StatefulWidget {
  final CompanionState controller;
  final String projectId;
  final Map<String, dynamic> initial;
  const AiConfigPage(
      {required this.controller,
      required this.projectId,
      this.initial = const {},
      super.key});

  @override
  State<AiConfigPage> createState() => _AiConfigPageState();
}

class _AiConfigPageState extends State<AiConfigPage> {
  static const _custom = '\u0000custom';
  final _customModel = TextEditingController();
  List<Map<String, dynamic>> _services = [], _models = [];
  String _provider = 'claude', _model = '', _effort = '';
  bool? _thinking, _codeAnalysis;
  String? _error, _modelError, _saveId, _saveSignature;
  bool _loading = true, _loadingModels = false, _saving = false;
  int _generation = 0;

  Map<String, dynamic> get _service =>
      _services.firstWhere((s) => s['id'] == _provider);
  Map<String, dynamic> get _defaults =>
      _service['defaults'] as Map<String, dynamic>;

  @override
  void initState() {
    super.initState();
    unawaited(_load());
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final result = await widget.controller.aiConfig(widget.projectId);
      if (!mounted) return;
      final services =
          (result['services'] as List).cast<Map<String, dynamic>>();
      if (services.isEmpty) throw const ApiError('电脑端没有可用的 AI 服务。');
      setState(() {
        _services = services;
        final initial =
            services.any((s) => s['id'] == widget.initial['provider'])
                ? widget.initial
                : <String, dynamic>{};
        _provider = services.any((s) => s['id'] == initial['provider'])
            ? initial['provider'] as String
            : services.first['id'] as String;
        _model = initial['model'] as String? ?? '';
        _effort = initial['effort'] as String? ?? '';
        _thinking = initial['thinking'] as bool?;
        _codeAnalysis = initial['enable_code_analysis'] as bool?;
        _loading = false;
      });
      unawaited(_refreshModels());
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = '$e';
          _loading = false;
        });
      }
    }
  }

  Future<void> _refreshModels() async {
    final generation = ++_generation;
    setState(() {
      _loadingModels = true;
      _modelError = null;
      _models = [];
    });
    try {
      final models =
          await widget.controller.models(widget.projectId, _provider);
      if (mounted && generation == _generation) {
        setState(() => _models = models);
      }
    } catch (e) {
      if (mounted && generation == _generation) {
        setState(() => _modelError = '$e');
      }
    } finally {
      if (mounted && generation == _generation) {
        setState(() => _loadingModels = false);
      }
    }
  }

  Map<String, dynamic>? _options() {
    final model = _model == _custom ? _customModel.text.trim() : _model;
    if (_model == _custom &&
        (model.isEmpty ||
            model.length > 200 ||
            RegExp(r'\s').hasMatch(model))) {
      setState(() => _error = '请填写有效的模型编号，最多 200 个非空白字符。');
      return null;
    }
    return {
      'provider': _provider,
      if (model.isNotEmpty) 'model': model,
      if (_effort.isNotEmpty) 'effort': _effort,
      if (_thinking != null) 'thinking': _thinking,
      if (_codeAnalysis != null) 'enable_code_analysis': _codeAnalysis
    };
  }

  Future<void> _saveDefaults() async {
    final options = _options();
    if (options == null || _saving) return;
    final signature = jsonEncode(options);
    if (_saveSignature != signature) {
      _saveSignature = signature;
      _saveId = requestId();
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await widget.controller.submit(_saveId!, widget.projectId, '更新项目 AI 配置',
          runOptions: options, kind: 'ai_config');
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('AI 配置已提交，等待电脑确认后保存。')));
      Navigator.pop(context, options);
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  void dispose() {
    _customModel.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('模型与 AI 配置')),
        body: SafeArea(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : ListView(padding: const EdgeInsets.all(20), children: [
                    if (_error != null)
                      Padding(
                          padding: const EdgeInsets.only(bottom: 16),
                          child: Text(_error!,
                              style: TextStyle(
                                  color: Theme.of(context).colorScheme.error))),
                    if (_services.isEmpty)
                      OutlinedButton(
                          onPressed: _load, child: const Text('重新加载配置')),
                    if (_services.isNotEmpty) ...[
                      DropdownButtonFormField<String>(
                          key: const ValueKey('ai-provider'),
                          value: _provider,
                          isExpanded: true,
                          decoration: const InputDecoration(labelText: 'AI 服务'),
                          items: [
                            for (final service in _services)
                              DropdownMenuItem(
                                  value: service['id'] as String,
                                  child: Text(service['label'] as String))
                          ],
                          onChanged: _saving
                              ? null
                              : (value) {
                                  setState(() {
                                    _provider = value!;
                                    _model = '';
                                    _effort = '';
                                    _thinking = null;
                                    _error = null;
                                  });
                                  unawaited(_refreshModels());
                                }),
                      const SizedBox(height: 20),
                      DropdownButtonFormField<String>(
                          key: ValueKey('ai-model-$_provider'),
                          value: _model,
                          isExpanded: true,
                          decoration: const InputDecoration(labelText: '模型'),
                          items: _modelItems(),
                          onChanged: _saving
                              ? null
                              : (value) => setState(() => _model = value!)),
                      if (_model == _custom)
                        Padding(
                            padding: const EdgeInsets.only(top: 12),
                            child: TextField(
                                key: const ValueKey('ai-custom-model'),
                                controller: _customModel,
                                enabled: !_saving,
                                maxLength: 200,
                                decoration:
                                    const InputDecoration(labelText: '模型编号'))),
                      Align(
                          alignment: Alignment.centerRight,
                          child: TextButton.icon(
                              onPressed: _loadingModels || _saving
                                  ? null
                                  : _refreshModels,
                              icon: const Icon(Icons.refresh),
                              label:
                                  Text(_loadingModels ? '加载模型中…' : '刷新模型列表'))),
                      if (_modelError != null)
                        Text('$_modelError\n可以使用项目默认或手动填写模型编号。'),
                      if ((_service['efforts'] as List).isNotEmpty) ...[
                        const SizedBox(height: 12),
                        DropdownButtonFormField<String>(
                            key: ValueKey('ai-effort-$_provider'),
                            value: _effort,
                            decoration:
                                const InputDecoration(labelText: '推理强度'),
                            items: [
                              DropdownMenuItem(
                                  value: '',
                                  child: Text('项目默认（${_defaults['effort']}）')),
                              for (final effort in _service['efforts'] as List)
                                DropdownMenuItem(
                                    value: effort as String,
                                    child: Text(effort))
                            ],
                            onChanged: _saving
                                ? null
                                : (value) => setState(() => _effort = value!)),
                      ],
                      if (_service['supports_thinking'] == true)
                        _toggle(
                            '扩展思考',
                            _thinking,
                            _defaults['thinking'] == true,
                            (value) => setState(() => _thinking = value)),
                      _toggle(
                          '代码分析',
                          _codeAnalysis,
                          _defaults['enable_code_analysis'] == true,
                          (value) => setState(() => _codeAnalysis = value)),
                      const SizedBox(height: 20),
                      const Text('本次任务使用所选配置；保存项目默认配置需要电脑端确认。'),
                      const SizedBox(height: 16),
                      FilledButton(
                          onPressed: _saving
                              ? null
                              : () {
                                  final options = _options();
                                  if (options != null) {
                                    Navigator.pop(context, options);
                                  }
                                },
                          child: const Text('用于本次任务')),
                      const SizedBox(height: 8),
                      OutlinedButton(
                          onPressed: _saving ? null : _saveDefaults,
                          child: Text(_saving ? '正在提交…' : '保存为项目默认（电脑确认）')),
                    ],
                  ])),
      );

  List<DropdownMenuItem<String>> _modelItems() {
    final choices = <String, String>{
      '': '项目默认（${_defaults['model'] == '' ? '服务默认模型' : _defaults['model']}）',
      for (final model in _models)
        if ((model['id'] as String).isNotEmpty)
          model['id'] as String: model['label'] as String,
      if (_model.isNotEmpty &&
          _model != _custom &&
          !_models.any((m) => m['id'] == _model))
        _model: _model,
      _custom: '手动填写模型编号',
    };
    return [
      for (final item in choices.entries)
        DropdownMenuItem(
            value: item.key,
            child: Text(item.value, overflow: TextOverflow.ellipsis))
    ];
  }

  Widget _toggle(String label, bool? value, bool defaultValue,
          ValueChanged<bool?> changed) =>
      Padding(
          padding: const EdgeInsets.only(top: 20),
          child: DropdownButtonFormField<String>(
              key: ValueKey('ai-$label'),
              value: value == null ? '' : '$value',
              decoration: InputDecoration(labelText: label),
              items: [
                DropdownMenuItem(
                    value: '',
                    child: Text('项目默认（${defaultValue ? '开启' : '关闭'}）')),
                const DropdownMenuItem(value: 'true', child: Text('开启')),
                const DropdownMenuItem(value: 'false', child: Text('关闭'))
              ],
              onChanged: _saving
                  ? null
                  : (value) => changed(value == '' ? null : value == 'true')));
}
