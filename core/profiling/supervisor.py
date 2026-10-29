"""Build an owned capture supervisor detached from the HDC/ADB shell session."""
import shlex


def detached_capture_script(command, directory):
    """Keep the real collector PID and exit status after the launch channel exits."""
    def path(name):
        return shlex.quote(directory + '/' + name)
    worker = (shlex.join(command) + ' >' + path('capture.log') + ' 2>&1 & '
              'p=$!; printf "%s\\n" "$p" >' + path('pid') + '; '
              'wait "$p"; rc=$?; printf "%s\\n" "$rc" >' + path('exit'))
    launch = 'sh -c ' + shlex.quote(worker)
    redirects = ' </dev/null >' + path('supervisor.log') + ' 2>&1 &'
    # A background subshell alone remains attached to HDC's remote shell: HDC
    # can wait for the whole recording before returning the launch command.
    return ('if command -v setsid >/dev/null 2>&1; then setsid ' + launch + redirects + '\n'
            'elif command -v nohup >/dev/null 2>&1; then nohup ' + launch + redirects + '\n'
            'else echo "Device requires setsid or nohup to start a detached capture" >&2; exit 127; fi')
