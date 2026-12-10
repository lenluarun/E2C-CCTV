using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;

class Sentinel : Form {
    readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    readonly TextBox log = new TextBox { Dock = DockStyle.Fill, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical };
    readonly Button install = new Button { Text = "Install missing requirements", AutoSize = true };
    readonly Button open = new Button { Text = "Open dashboard", AutoSize = true };
    readonly Button check = new Button { Text = "Check again", AutoSize = true };
    readonly bool maintenance;
    bool installing;

    Sentinel(bool maintenanceOnly) {
        maintenance = maintenanceOnly;
        Text = "E2C Sentinel CCTV | Requirements";
        ClientSize = new Size(650, 350);
        StartPosition = FormStartPosition.CenterScreen;
        var icon = Path.Combine(root, @"public\assets\brand\app.ico");
        if (File.Exists(icon)) Icon = new Icon(icon);
        var title = new Label { Text = "Startup requirements", Dock = DockStyle.Top, Height = 50, Font = new Font("Segoe UI", 17) };
        var actions = new FlowLayoutPanel { Dock = DockStyle.Bottom, Height = 45 };
        actions.Controls.AddRange(new Control[] { install, open, check });
        Controls.Add(log); Controls.Add(actions); Controls.Add(title);
        Padding = new Padding(16);
        open.Text = maintenance ? "Return to dashboard" : "Open dashboard";
        install.Enabled = open.Enabled = check.Enabled = false;
        Shown += async (sender, args) => await Review(false);
        check.Click += async (sender, args) => await Review(false);
        install.Click += async (sender, args) => await Review(true);
        open.Click += (sender, args) => {
            try {
                if (!maintenance) Process.Start(new ProcessStartInfo(Path.Combine(root, @".venv\Scripts\pythonw.exe"), "desktop.pyw") { WorkingDirectory = root, UseShellExecute = false });
                Close();
            } catch (Exception ex) { log.AppendText(ex.Message + Environment.NewLine); }
        };
        FormClosing += (sender, args) => { if (installing) { args.Cancel = true; log.AppendText("Wait for installation to finish.\r\n"); } };
    }

    async Task Review(bool apply) {
        install.Enabled = open.Enabled = check.Enabled = false;
        installing = apply;
        log.Text = apply ? "Installing missing requirements…\r\n" : "Checking installed requirements…\r\n";
        try {
            var info = new ProcessStartInfo("powershell.exe", "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File \"" +
                Path.Combine(root, "Install-Requirements.ps1") + "\"" + (apply ? "" : " -CheckOnly"));
            info.WorkingDirectory = root;
            info.UseShellExecute = false; info.CreateNoWindow = true;
            info.RedirectStandardOutput = info.RedirectStandardError = true;
            using (var process = new Process { StartInfo = info }) {
                DataReceivedEventHandler append = (sender, e) => {
                    if (e.Data != null && !IsDisposed && IsHandleCreated)
                        BeginInvoke((Action)(() => log.AppendText(e.Data + Environment.NewLine)));
                };
                process.OutputDataReceived += append; process.ErrorDataReceived += append;
                process.Start(); process.BeginOutputReadLine(); process.BeginErrorReadLine();
                await Task.Run((Action)process.WaitForExit);
                if (IsDisposed) return;
                open.Enabled = process.ExitCode == 0 || maintenance;
                install.Enabled = process.ExitCode != 0;
            }
        } catch (Exception ex) { if (!IsDisposed) log.AppendText(ex.Message + Environment.NewLine); }
        finally { installing = false; if (!IsDisposed) check.Enabled = true; }
    }

    [STAThread]
    static void Main(string[] args) {
        Application.EnableVisualStyles();
        Application.Run(new Sentinel(Array.IndexOf(args, "--requirements") >= 0));
    }
}
