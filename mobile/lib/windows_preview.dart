import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:webview_flutter/webview_flutter.dart';

typedef PreviewAction = Future<Map<String, dynamic>> Function(
    String method, List<dynamic> args);
typedef WindowsPreviewBuilder = Widget Function(
    BuildContext context, String html, PreviewAction action);

class WindowsPreview extends StatefulWidget {
  final String html;
  final String? content;
  final bool followTail;
  final bool live;
  final PreviewAction action;
  const WindowsPreview(
      {required this.html,
      required this.action,
      this.content,
      this.followTail = false,
      this.live = false,
      super.key});

  @override
  State<WindowsPreview> createState() => _WindowsPreviewState();
}

class _WindowsPreviewState extends State<WindowsPreview> {
  bool _ready = false;
  late final WebViewController _web = WebViewController()
    ..setJavaScriptMode(JavaScriptMode.unrestricted)
    ..setBackgroundColor(Colors.transparent)
    ..addJavaScriptChannel('CompanionBridge',
        onMessageReceived: (message) => _message(message.message))
    ..setNavigationDelegate(NavigationDelegate(
        onPageFinished: (_) async {
          _ready = true;
          await _web
              .runJavaScript("if(typeof wbReveal==='function')wbReveal();");
          await _syncContent();
        },
        onNavigationRequest: (request) =>
            request.url.startsWith('about:') || request.url.startsWith('data:')
                ? NavigationDecision.navigate
                : NavigationDecision.prevent));

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(covariant WindowsPreview oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.html != oldWidget.html) {
      _load();
    } else if (widget.content != oldWidget.content ||
        widget.live != oldWidget.live) {
      _syncContent();
    }
  }

  Future<void> _load() {
    _ready = false;
    return _web.loadHtmlString(widget.html);
  }

  Future<void> _syncContent() async {
    if (!_ready || widget.content == null) return;
    await _web.runJavaScript(
        'wbSyncOutput(${jsonEncode(widget.content)}, ${widget.followTail}, ${widget.live});');
  }

  Future<void> _message(String message) async {
    try {
      final value = jsonDecode(message) as Map<String, dynamic>;
      final method = value['method'] as String;
      final args = value['args'] as List<dynamic>;
      if (method == 'onCopyText' || method == 'onPluginCopyContent') {
        await Clipboard.setData(ClipboardData(text: args.first as String));
        return;
      }
      final result = await widget.action(method, args);
      if (!mounted) return;
      if (result['code'] is String && (result['code'] as String).isNotEmpty) {
        await _web.runJavaScript(result['code'] as String);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('$e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) => WebViewWidget(controller: _web);
}
