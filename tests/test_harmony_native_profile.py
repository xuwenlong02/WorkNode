"""Contract tests against the published NativeHook protobuf wire field types."""
import re
import unittest

from core.profiling.harmony_native import native_hook_plugin
from core.profiling.models import ProfilingError


class NativeHookConfigurationTests(unittest.TestCase):
    def test_one_existing_pid_only_never_global_or_launch_mode(self):
        text = native_hook_plugin(4321)
        self.assertEqual(text.count('plugin_configs {'), 1)
        self.assertEqual(re.findall(r'\bpid:\s*(\d+)', text), ['4321'])
        self.assertNotIn('process_name', text)
        self.assertNotIn('expand_pids', text)
        self.assertIn('startup_mode: false', text)

    def test_sampling_buffer_and_stack_limits_are_bounded_and_nonblocking(self):
        text = native_hook_plugin(1)
        self.assertIn('plugin_name: "nativehook"', text)
        self.assertEqual(re.findall(r'sample_interval:\s*(\d+)', text), ['2000', '4096'])
        self.assertIn('smb_pages: 4096', text)
        self.assertIn('max_stack_depth: 16', text)
        self.assertIn('blocked: false', text)
        self.assertIn('malloc_disable: false', text)
        self.assertIn('mmap_disable: true', text)
        self.assertNotIn('result_file', text)

    def test_invalid_and_injected_pid_rejected_before_text_generation(self):
        for pid in (0, -1, 2**31, True, 1.0, None, '123', '1\nprocess_name: "*"'):
            with self.subTest(pid=pid):
                with self.assertRaises(ProfilingError):
                    native_hook_plugin(pid)


if __name__ == '__main__':
    unittest.main()
