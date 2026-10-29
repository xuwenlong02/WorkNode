"""Targeted NativeHook textproto configuration; never owns a profiler daemon.

Evidence: DevEco NativeHookPluginConfigurator.build/initConfig and OpenHarmony
developtools_profiler/protos/types/plugins/native_hook/native_hook_config.proto:
https://gitee.com/openharmony/developtools_profiler/raw/master/protos/types/plugins/native_hook/native_hook_config.proto

Unlike the IDE's blocking defaults this capture drops excess records rather than
blocking the application. Raw reports and analysis must disclose that limitation.
"""
from .models import ProfilingError


def native_hook_plugin(pid):
    """Return one complete plugin_configs block, bound to one existing PID.

    Outer polling interval is milliseconds; the inner sample interval is bytes.
    4096 shared-memory pages cap the client buffer at 16 MiB (4 KiB per page).
    Only malloc-family allocations are requested, with bounded native stack depth.
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or not 1 <= pid <= 2**31 - 1:
        raise ProfilingError('Harmony Native 堆采样需要有效的单个应用 PID')
    return f'''plugin_configs {{
  plugin_name: "nativehook"
  sample_interval: 2000
  config_data {{
    pid: {pid}
    save_file: false
    smb_pages: 4096
    filter_size: 0
    max_stack_depth: 16
    malloc_disable: false
    mmap_disable: true
    free_stack_report: false
    munmap_stack_report: false
    malloc_free_matching_interval: 0
    malloc_free_matching_cnt: 0
    string_compressed: true
    fp_unwind: true
    blocked: false
    record_accurately: false
    startup_mode: false
    memtrace_enable: false
    offline_symbolization: false
    callframe_compress: true
    statistics_interval: 0
    sample_interval: 4096
  }}
}}'''
