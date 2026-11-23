        // Shared edit lifecycle. Prose keeps its rendered DOM and native caret;
        // plugins/code retain their source textarea. Read-only views have no IDs.
        var __wbEditBackup = {};
        var __wbEditRaw = {};
        var __wbEditRevision = 0;
        function wbInlineEditingAllowed() {
            return !document.body.classList.contains('wb-review-mode');
        }
        function wbFinishInlineEditing() {
            wbEndProseSelection(false);
            var active = document.activeElement;
            if (active && active.closest('.wb-editing')) active.blur();
            Object.keys(__wbEditBackup).forEach(function(idx) {
                var el = wbEditEl(idx);
                if (el) delete el._wbProseNext;  // Review mode must not reopen a saved caret.
                wbCommitEdit(idx);
            });
        }
        function wbSaveCurrentEdit() {
            var active = document.activeElement;
            if (!active || !active.closest('.wb-editing')) return false;
            active.dispatchEvent(new KeyboardEvent('keydown', {
                key: 's', code: 'KeyS', ctrlKey: true, bubbles: true, cancelable: true
            }));
            return true;
        }
        function wbEditControl(el) {
            return el && (el.classList.contains('wb-prose-editing') ? el : el.querySelector('textarea.wb-edit-area'));
        }
        function wbEditValue(el) {
            if (!el._wbProse) return wbEditControl(el).value;
            var value = el._wbProse.value().replace(/\r\n/g, '\n')
                .replace(/^(?:[ \t]*\n)+|(?:\n[ \t]*)+$/g, '');
            return el._wbProseEol === '\r\n' ? value.replace(/\n/g, '\r\n') : value;
        }
        function wbUpdateEditPreview(idx, revision, html) {
            var el = wbEditEl(idx);
            if (!el || el.dataset.editRevision !== revision || el.dataset.composing === 'true') return;
            var preview = el.querySelector('.wb-edit-preview');
            if (preview) preview.innerHTML = html;
        }
        function wbEditEl(idx) {
            return document.querySelector('[data-wb-edit="' + idx + '"]');
        }
        function wbPreserveDisclosures(previous, rendered) {
            if (!rendered) return;
            function nodes(root) {
                return (root.matches('details') ? [root] : []).concat(Array.from(root.querySelectorAll('details')));
            }
            var expanded = nodes(previous).map(function(node) { return node.open; });
            nodes(rendered).forEach(function(node, index) {
                if (index < expanded.length) node.open = expanded[index];
            });
        }
        function wbRestoreEdit(idx) {
            var el = wbEditEl(idx);
            if (!el || !__wbEditBackup[idx]) return;
            if (el._wbProse && el._wbProse.dispose) el._wbProse.dispose();
            el.outerHTML = __wbEditBackup[idx];
            wbPreserveDisclosures(el, wbEditEl(idx));
            if (bridge) bridge.onEditBlockCancel(String(idx));
            delete __wbEditBackup[idx];
            delete __wbEditRaw[idx];
        }
        function wbCommitEdit(idx) {
            var el = wbEditEl(idx);
            if (!el || !__wbEditBackup[idx]) return;
            if (el._wbProseJoining) { el._wbProseCommitAfterJoin = true; return; }
            var ta = wbEditControl(el);
            if (!ta) return;
            if (el.dataset.composing === 'true') {
                el.dataset.commitAfterComposition = 'true';
                return;
            }
            var value = wbEditValue(el);
            if (el.dataset.committing === 'true') {
                if (el._wbProse && value !== el._wbProseCommitValue) el.dataset.commitAgain = 'true';
                return;
            }
            if (value === __wbEditRaw[idx] || (el.hasAttribute('data-wb-prose-gap') && !value.trim())) {
                if (el._wbProseSelecting) return; // Keep the selected live DOM for native copy.
                if (el._wbProseNext && el._wbProseNext.self) {
                    delete el._wbProseNext;
                    return;  // Saving unchanged prose must not dismiss its caret.
                }
                wbRestoreEdit(idx);  // 没改：页面内还原，不打扰宿主
                return;
            }
            if (bridge) {
                el.dataset.committing = 'true';
                el._wbProseCommitValue = value;
                bridge.onEditBlockCommit(String(idx), value, el._wbProse ? wbProseScrollAnchor(el) : wbScrollAnchor(el));
            }
            // Wait for the host's local prose patch or full-render fallback.
        }
        function wbEditCommitFailed(idx) {
            var el = wbEditEl(idx);
            if (el) {
                delete el.dataset.committing;
                delete el.dataset.commitAgain;
            }
            var ta = wbEditControl(el);
            if (ta) ta.focus();
        }
        function wbBeginEdit(idx, raw) {
            if (!wbInlineEditingAllowed()) return;
            var el = wbEditEl(idx);
            if (!el || __wbEditBackup[idx]) return;  // 不存在 / 已在编辑
            if (el.matches('[data-wb-prose], [data-wb-prose-heading], [data-wb-prose-gap]')) {
                wbBeginProseEdit(el, raw);
                return;
            }
            // 同时只编辑一个块，避免相同源码块的出现序号在两次提交间漂移。
            if (document.querySelector('.wb-editing')) return;
            __wbEditBackup[idx] = el.outerHTML;
            __wbEditRaw[idx] = raw;
            var ta = document.createElement('textarea');
            ta.className = 'wb-edit-area';
            ta.value = raw;
            ta.rows = Math.max(4, Math.min(30, raw.split('\n').length + 1));
            ta.spellcheck = false;
            while (el.firstChild) el.removeChild(el.firstChild);
            el.classList.add('wb-editing');
            el.appendChild(ta);
            var hint = document.createElement('div');
            hint.className = 'wb-edit-hint';
            hint.textContent = 'Ctrl+Enter 保存 · Esc 取消 · 点击其他位置保存';
            el.appendChild(hint);
            var preview = document.createElement('div');
            preview.className = 'wb-edit-preview';
            preview.setAttribute('inert', '');
            el.appendChild(preview);
            var timer;
            function resize() {
                ta.style.height = 'auto';
                ta.style.height = Math.max(60, ta.scrollHeight + 2) + 'px';
            }
            function refresh() {
                var revision = String(++__wbEditRevision);
                el.dataset.editRevision = revision;
                clearTimeout(timer);
                timer = setTimeout(function() {
                    if (bridge && el.isConnected && el.dataset.committing !== 'true')
                        bridge.onEditPreview(String(idx), ta.value, revision);
                }, 120);
            }
            function edited() {
                if (!el.isConnected || el.dataset.committing === 'true') return;
                resize();
                if (el.dataset.composing === 'true') return;
                if (bridge)
                    bridge.onEditBlockDraft(String(idx), ta.value, wbScrollAnchor(el));
                refresh();
            }
            ta.addEventListener('input', edited);
            ta.addEventListener('compositionstart', function() {
                el.dataset.composing = 'true';
                clearTimeout(timer);
            });
            ta.addEventListener('compositionend', function() {
                delete el.dataset.composing;
                edited();
                if (el.dataset.commitAfterComposition === 'true') {
                    delete el.dataset.commitAfterComposition;
                    wbCommitEdit(idx);
                }
            });
            refresh();
            ta.focus();
            resize();
            ta.addEventListener('keydown', function(ev) {
                if (ev.isComposing || el.dataset.composing === 'true' || ev.keyCode === 229) {
                    ev.stopPropagation();
                    return;
                }
                if (ev.key === 'Escape') {
                    ev.preventDefault();
                    wbRestoreEdit(idx);
                } else if ((ev.ctrlKey || ev.metaKey) && (ev.key === 'Enter' || ev.key.toLowerCase() === 's')) {
                    ev.preventDefault();
                    ev.stopPropagation();
                    wbCommitEdit(idx);
                } else {
                    ev.stopPropagation();
                }
            });
            // 点其他地方 = 结束编辑：没改就地还原，改了提交
            ta.addEventListener('blur', function() {
                setTimeout(function() {
                    if (wbEditEl(idx) && wbEditEl(idx).querySelector('textarea.wb-edit-area')) {
                        wbCommitEdit(idx);
                    }
                }, 0);
            });
        }
        function wbOpenProse(el, ev) {
            if (!el || !wbInlineEditingAllowed()) return;
            var active = document.querySelector('.wb-editing');
            if (active) {
                if (active === el || !active._wbProse) return;
                if (wbEditValue(active) === __wbEditRaw[active.dataset.wbEdit]) {
                    wbRestoreEdit(active.dataset.wbEdit);
                } else {
                    active._wbProseNext = wbProseFocusTarget(el, ev || {});
                    wbCommitEdit(active.dataset.wbEdit);
                    return;
                }
            }
            var raw = el.hasAttribute('data-wb-prose-gap') ? '' :
                new TextDecoder().decode(Uint8Array.from(atob(el.dataset.wbProseSource), function(c) { return c.charCodeAt(0); }));
            wbBeginProseEdit(el, raw, ev);
        }
        document.addEventListener('mousedown', function(ev) {
            // 右键也会让 tabindex 区域获焦；保留 contextmenu，避免先被 focusin 转成编辑器。
            if (ev.button !== 0 && ev.target.closest('[data-wb-prose-gap]:not(.wb-editing)'))
                ev.preventDefault();
        }, true);
        document.addEventListener('focusin', function(ev) {
            if (wbProseSelection && wbProseSelection.down) return;
            if (ev.target.hasAttribute && ev.target.hasAttribute('data-wb-prose-gap')) wbOpenProse(ev.target);
        });
        document.addEventListener('click', function(ev) {
            if (ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return;
            if (wbNativeEditControl(ev.target) || ev.target.closest('[contenteditable="true"], [contenteditable="plaintext-only"], .wb-editing')) return;
            var link = ev.target.closest('a');
            if (link && !link.closest('[data-wb-prose], [data-wb-prose-heading]')) return;
            if (wbHasTextSelection()) return;
            var el = ev.target.closest('[data-wb-prose], [data-wb-prose-heading], [data-wb-prose-gap]');
            if (!el && (ev.target === document.body || ev.target.matches('[data-wb-document], #content-container'))) {
                // Outer document whitespace still belongs to its nearest insertion island.
                var distance = Infinity;
                document.querySelectorAll('[data-wb-prose-gap]').forEach(function(gap) {
                    var rect = gap.getBoundingClientRect();
                    var delta = Math.max(rect.top - ev.clientY, ev.clientY - rect.bottom, 0);
                    if (delta < distance) { el = gap; distance = delta; }
                });
            }
            if (!el) return;
            ev.preventDefault();
            wbOpenProse(el, ev);
        });
        /* 流程节点键盘操作：tabindex=0 的节点可用 Enter/空格触发与点击相同的行为 */
        document.addEventListener('keydown', function(ev) {
            if (ev.key !== 'Enter' && ev.key !== ' ') return;
            var n = ev.target && ev.target.closest ? ev.target.closest('.flow-node') : null;
            if (!n) return;
            ev.preventDefault();
            onFlowNodeClick(n);
        });
        document.addEventListener('dblclick', function(ev) {
            if (ev.target.closest('[data-wb-prose], [data-wb-prose-heading], [data-wb-prose-gap]')) return;
            if (wbNativeEditControl(ev.target) || ev.target.closest('a')) return;
            var el = ev.target && ev.target.closest ? ev.target.closest('[data-wb-edit]') : null;
            if (!el) return;
            ev.preventDefault();
            var idx = el.getAttribute('data-wb-edit');
            var item = ev.target.closest('.task-item');
            var plugin = item && item.closest('[data-wb-plugin-source]');
            if (item && plugin) {
                var raw = new TextDecoder().decode(Uint8Array.from(atob(plugin.dataset.wbPluginSource), function(c) { return c.charCodeAt(0); }));
                if (/^\s*`{3,}tasklist(?:\s|$)/.test(raw)) {
                    var body = item.parentElement;
                    var rows = Array.from(body.children).filter(function(node) { return node.classList.contains('task-item'); });
                    var matches = [el].concat(Array.from(el.querySelectorAll('[data-wb-plugin-source]'))).filter(function(node) {
                        return node.dataset.wbPluginSource === plugin.dataset.wbPluginSource;
                    });
                    if (bridge) bridge.onTaskEdit(idx, raw, rows.indexOf(item), wbScrollAnchor(el), matches.indexOf(plugin));
                    return;
                }
            }
            if (bridge) bridge.onEditBlock(idx);
        });
        window.addEventListener('blur', function() {
            Object.keys(__wbEditBackup).forEach(wbCommitEdit);
        });
