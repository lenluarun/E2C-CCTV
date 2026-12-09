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
            var info = new ProcessStartInfo(File.Exists(python) ? python : "pythonw.exe", "desktop.pyw");
            info.WorkingDirectory = root;
            info.UseShellExecute = false;
            Process.Start(info);
        } catch (Exception e) {
            MessageBox.Show(e.Message, "Sentinel CCTV");
        }
    }
}
