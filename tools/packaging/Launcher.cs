using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Launcher {
    [STAThread]
    private static int Main() {
        try {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            string python = Path.Combine(root, "runtime", "Scripts", "pythonw.exe");
            string ready = Path.Combine(root, "runtime", "runtime.ready");
            string release = Path.Combine(root, "installer", "release-id.txt");
            if (!File.Exists(python) || !File.Exists(ready) ||
                File.ReadAllText(ready).Trim() != File.ReadAllText(release).Trim())
                throw new Exception("运行环境尚未安装完整，请重新运行 WorkNode 安装程序进行修复。");
            var start = new ProcessStartInfo(python);
            start.Arguments = "-X utf8 \"" + Path.Combine(root, "installer", "launch.py") + "\"";
            start.WorkingDirectory = Path.Combine(root, "app");
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.EnvironmentVariables["WORKNODE_DATA_DIR"] = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "WorkNode");
            start.EnvironmentVariables["PYTHONUTF8"] = "1";
            start.EnvironmentVariables["QT_API"] = "pyqt6";
            start.EnvironmentVariables["PATH"] = Path.GetDirectoryName(python) + ";" + start.EnvironmentVariables["PATH"];
            Process.Start(start);
            return 0;
        } catch (Exception error) {
            MessageBox.Show(error.Message, "WorkNode", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
