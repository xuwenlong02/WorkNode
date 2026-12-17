using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using System.Text;

internal static class Launcher {
    private static string Quote(string value) {
        var result = new StringBuilder("\"");
        int slashes = 0;
        foreach (char c in value) {
            if (c == '\\') { slashes++; continue; }
            result.Append('\\', c == '"' ? slashes * 2 + 1 : slashes);
            result.Append(c);
            slashes = 0;
        }
        result.Append('\\', slashes * 2);
        return result.Append('"').ToString();
    }
    [STAThread]
    private static int Main(string[] args) {
        // The same launcher serves WorkNode and the independent mirror; name the product the user installed.
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string product = "WorkNode";
        try { product = File.ReadAllText(Path.Combine(root, "installer", "product.txt")).Trim(); } catch {}
        if (product.Length == 0) product = "WorkNode";
        try {
            // CreateNoWindow gives console Python an invisible console that Claude's
            // version probe and SDK process can inherit. pythonw has none to inherit.
            string interpreter = product == "WorkNode" ? "python.exe" : "pythonw.exe";
            string python = Path.Combine(root, "runtime", "Scripts", interpreter);
            string ready = Path.Combine(root, "runtime", "runtime.ready");
            string release = Path.Combine(root, "installer", "release-id.txt");
            if (!File.Exists(python) || !File.Exists(ready) ||
                File.ReadAllText(ready).Trim() != File.ReadAllText(release).Trim())
                throw new Exception(product + " 运行环境尚未安装完整，请重新运行 " + product + " 安装程序进行修复。");
            var start = new ProcessStartInfo(python);
            start.Arguments = "-X utf8 \"" + Path.Combine(root, "installer", "launch.py") + "\"";
            foreach (string arg in args) start.Arguments += " " + Quote(arg);
            start.WorkingDirectory = Path.Combine(root, "app");
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.EnvironmentVariables["WORKNODE_DATA_DIR"] = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "WorkNode");
            if (File.Exists(Path.Combine(root, "AppxManifest.xml"))) {
                // A packaged install is read-only and owns its complete Python runtime.
                start.EnvironmentVariables.Remove("PYTHONHOME");
                start.EnvironmentVariables.Remove("PYTHONPATH");
                start.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
                start.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
            }
            start.EnvironmentVariables["PYTHONUTF8"] = "1";
            start.EnvironmentVariables["QT_API"] = "pyqt6";
            start.EnvironmentVariables["PATH"] = Path.GetDirectoryName(python) + ";" + start.EnvironmentVariables["PATH"];
            Process.Start(start);
            return 0;
        } catch (Exception error) {
            MessageBox.Show(error.Message, product, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
