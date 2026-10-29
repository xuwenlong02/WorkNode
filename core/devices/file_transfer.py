"""HDC reports transfer failures in stdout even when its host exit code is zero."""
import re
from .hdc_errors import check_hdc_rejection


def check_hdc_transfer(output, expected_size=None, *, bundle=''):
    check_hdc_rejection(output, bundle, label='HDC 文件传输失败')
    finished = re.search(r'FileTransfer finish,\s*Size:\s*(\d+),\s*File count\s*=\s*(\d+)\b', output)
    if not finished or int(finished[2]) != 1:
        raise RuntimeError('HDC 未确认单个文件传输完成：' + output[-2000:])
    if expected_size is not None and int(finished[1]) != expected_size:
        raise RuntimeError('HDC 文件传输大小不一致，传输未完成')
    return output
