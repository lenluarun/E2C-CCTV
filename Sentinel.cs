using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class Sentinel {
    [STAThread]
    static void Main() {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(root, @".venv\Scripts\pythonw.exe");
        try {
            var info = new ProcessStartInfo(python, "desktop.pyw");
            if (!File.Exists(python) || !File.Exists(Path.Combine(root, @".venv\sentinel-ready"))) {
                if (MessageBox.Show("Install the requirements to open E2C Sentinel CCTV?", "Lenlu Groups", MessageBoxButtons.OKCancel) != DialogResult.OK) return;
                info = new ProcessStartInfo("powershell.exe", "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(root, "Install-Requirements.ps1") + "\" -Launch");
            }
            info.WorkingDirectory = root;
            info.UseShellExecute = false;
            Process.Start(info);
        } catch (Exception e) {
            MessageBox.Show(e.Message, "E2C Sentinel CCTV");
        }
    }
}
