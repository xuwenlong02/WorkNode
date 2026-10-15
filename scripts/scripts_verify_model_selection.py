"""Verify fresh project models and UI override reset without API calls."""
import ast
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication, QComboBox
from core.ai_module import ai_config
from core.ai_module.config import ClaudeConfig

app = QApplication.instance() or QApplication([])


class ModelTests(unittest.TestCase):
    def test_dispatch_reloads_model_instead_of_using_stale_panel_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            ai_config.save_config(directory, ai_config.AIProjectConfig(model='glm-5.3'))
            panel = SimpleNamespace(_ai_cfg=ai_config.AIProjectConfig(model='glm-5.2'))
            tree = ast.parse(Path('ui/start_work.py').read_text(encoding='utf-8'))
            cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'StartWorkPanel')
            fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_dispatch_ai_run')
            assignments = [n for n in fn.body if isinstance(n, ast.Assign) and
                           any(isinstance(t, ast.Name) and t.id == 'cfg' for t in n.targets)]
            namespace = {'ai_config': ai_config, 'project_dir': directory, 'self': panel}
            exec(compile(ast.Module([assignments[0]], []), 'ui/start_work.py', 'exec'), namespace)
            self.assertEqual(namespace['cfg'].model, 'glm-5.3')

    def test_old_temporary_model_is_cleared_when_project_default_changes(self):
        from ui.floating_ai_window import FloatingAIWindow
        combo = QComboBox()
        fake = SimpleNamespace(_model_combo=combo, _effort_slider=SimpleNamespace(set_default_hint=Mock()))
        fake.get_run_options = lambda: {'model': combo.currentData()} if combo.currentData() else {}
        FloatingAIWindow.set_model_choices(fake, 'glm-5.2', ['glm-5.2'], '')
        combo.setCurrentIndex(combo.findData('glm-5.2'))
        FloatingAIWindow.set_model_choices(fake, 'glm-5.2', ['glm-5.2'], '')
        self.assertEqual(fake.get_run_options(), {'model': 'glm-5.2'})
        FloatingAIWindow.set_model_choices(fake, 'glm-5.3', ['glm-5.3'], '')
        self.assertEqual(fake.get_run_options(), {})
        self.assertEqual(combo.currentText(), 'glm-5.3')

    def test_pr_code_analysis_uses_selected_projects_model(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)/'second'
            ai_config.save_config(str(project), ai_config.AIProjectConfig(model='glm-5.3'))
            tree = ast.parse(Path('ui/pr_review_panel.py').read_text(encoding='utf-8'))
            cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'PRReviewPanel')
            fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_call_ai_for_code')
            captured = []
            def run_claude(**kwargs):
                captured.append(kwargs['config'])
                kwargs['on_output']('model: glm-5.3', 'system:info')
                kwargs['on_output']('modified code', 'success')
            namespace = {'os': os, 'ClaudeConfig': ClaudeConfig, 'run_claude': run_claude,
                         'load_settings': lambda: SimpleNamespace(workspace_dir=directory)}
            exec(compile(ast.Module([fn], []), 'ui/pr_review_panel.py', 'exec'), namespace)
            self.assertEqual(namespace['_call_ai_for_code'](SimpleNamespace(_current_project='second'), 'request'), 'modified code')
            self.assertEqual(captured[0].model, 'glm-5.3')
            self.assertEqual(captured[0].cwd, str(project))


if __name__ == '__main__':
    unittest.main()
