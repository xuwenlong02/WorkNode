// Keep the desktop page and its renderers; replace only the host transport.
var qt = {webChannelTransport: null};
function QWebChannel(_transport, ready) {
    var methods = new Set(['onExecuteClicked','onFlowRun','onFlowRestart','onTaskRun',
        'onLoopAction','onTaskToggle','onFlowToggle','onTaskFollowupSave','onLinkActivated',
        'onCopyText','onPluginCopyContent','requestMermaid','requestHljsLang',
        'onEditBlock','onPluginContext','onTaskContext','onTaskEdit']);
    var remote = new Proxy({}, {get: function(_object, method) {
        if (!methods.has(method)) return undefined;
        return function() {
            var args = Array.from(arguments);
            var callback = typeof args[args.length - 1] === 'function' ? args.pop() : null;
            if (window.CompanionBridge) CompanionBridge.postMessage(JSON.stringify({method: method, args: args}));
            if (callback) callback(true);
        };
    }});
    setTimeout(function() { ready({objects: {bridge: remote}}); }, 0);
}
