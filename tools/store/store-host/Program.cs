// store-host (新製, OF_STORE_OVERLAY): OUR OWN embedded page window for the 商城 page over the game's client area.
// One borderless popup window that this program creates and owns (owner = the game window), hosting one WebView2 control that fills it.
// The FFXIV-style frame, title and close button are drawn by the page (?overlay=1). The installed WebView2 Runtime (Evergreen) renders.
//
// Contract with the front (store_host.py):
//   args   --game <HWND decimal> --udf <empty temp dir> --origin http://127.0.0.1:<port>
//   stdin  line 1 "url <loopback url with token>" (the token never appears on the command line); then "close"; "eval <js>" only when
//          STORE_HOST_TEST=1. EOF on stdin = the front is gone -> close (parent watch; the front's Job object kills us as well).
//   stdout "hwnd <n>", "ready", "shown", "hidden", "nav-blocked <uri>", "req-blocked <uri>", "eval-result <json>", "closed <reason>",
//          "error <text>".
// Game window: read only (IsWindow, IsIconic, GetClientRect, ClientToScreen, GetDpiForWindow, GetForegroundWindow, GetAncestor). No message
// is sent to it, nothing is injected, no input is synthesised. On close our window is hidden first; Windows then activates its owner.
// Build: tools/store/build_store_host.py (Windows' .NET Framework csc, C# 5, x64, references the local WebView2 1.0.4370.26 net462 DLLs).
using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal static class Native
{
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint flags);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll", EntryPoint = "SetWindowLongPtrW")] public static extern IntPtr SetWindowLongPtr(IntPtr h, int index, IntPtr value);
    [DllImport("user32.dll")] public static extern IntPtr SetProcessDpiAwarenessContext(IntPtr ctx);
    [DllImport("shell32.dll")] public static extern int SHQueryUserNotificationState(out int state);
    public const int SW_HIDE = 0, SW_SHOWNOACTIVATE = 4;
    public const uint SWP_NOZORDER = 0x4, SWP_NOACTIVATE = 0x10, SWP_NOOWNERZORDER = 0x200;
    public const uint GA_ROOTOWNER = 3;
}

internal sealed class HostForm : Form
{
    private readonly IntPtr game;
    private readonly string udf, origin, url;
    private readonly bool testMode;
    private readonly StreamWriter output;
    private readonly WebView2 view;
    private readonly System.Windows.Forms.Timer follow;
    private CoreWebView2Environment env;
    private bool closing, pageOk;
    private int lastX = int.MinValue, lastY, lastW, lastH;

    public HostForm(IntPtr game, string udf, string origin, string url, bool testMode, StreamWriter output)
    {
        this.game = game; this.udf = udf; this.origin = origin; this.url = url; this.testMode = testMode; this.output = output;
        FormBorderStyle = FormBorderStyle.None;
        ShowInTaskbar = false;
        StartPosition = FormStartPosition.Manual;
        BackColor = Color.FromArgb(23, 24, 28);
        Text = "商城";
        int[] r = PlanRect();
        Bounds = new Rectangle(r[0], r[1], r[2], r[3]);
        view = new WebView2();
        view.Dock = DockStyle.Fill;
        view.DefaultBackgroundColor = Color.FromArgb(23, 24, 28);
        Controls.Add(view);
        follow = new System.Windows.Forms.Timer();
        follow.Interval = 30;
        follow.Tick += delegate { Follow(); };
        Load += async delegate { await Init(); };
    }

    // Our own window: popup (no caption, no frame), tool window (no taskbar / alt-tab entry), owner = the game window.
    protected override CreateParams CreateParams
    {
        get
        {
            CreateParams cp = base.CreateParams;
            cp.Style = unchecked((int)0x80000000) | 0x02000000 | 0x04000000;     // WS_POPUP | WS_CLIPCHILDREN | WS_CLIPSIBLINGS
            cp.ExStyle = (cp.ExStyle | 0x80) & ~0x40000;                          // + WS_EX_TOOLWINDOW, - WS_EX_APPWINDOW
            cp.Parent = game;                                                    // for a popup this is the OWNER
            return cp;
        }
    }

    public void Say(string line)
    {
        lock (output) { try { output.WriteLine(line); } catch (IOException) { } }
    }

    private bool Allowed(string uri)
    {
        // exactly our loopback origin: scheme, host and port (no userinfo); everything else is refused
        Uri u;
        if (!Uri.TryCreate(uri, UriKind.Absolute, out u)) return false;
        if (u.Scheme == "about" && uri == "about:blank") return true;
        return u.Scheme == "http" && u.Host == "127.0.0.1" && string.IsNullOrEmpty(u.UserInfo)
               && (u.Scheme + "://" + u.Host + ":" + u.Port) == origin;
    }

    private async Task Init()
    {
        try
        {
            // WinForms parks a form without taskbar button under its own hidden owner; set OUR window's owner to the game explicitly
            Native.SetWindowLongPtr(Handle, -8, game);                         // GWLP_HWNDPARENT on our own window
            Say("hwnd " + Handle.ToInt64());
            CoreWebView2EnvironmentOptions opt = new CoreWebView2EnvironmentOptions();
            opt.AdditionalBrowserArguments = "--disable-background-networking --disable-component-update --disable-sync --no-pings "
                                             + "--disable-features=msSmartScreenProtection,Translate,AutofillServerCommunication";
            env = await CoreWebView2Environment.CreateAsync(null, udf, opt);
            await view.EnsureCoreWebView2Async(env);
            CoreWebView2 core = view.CoreWebView2;
            CoreWebView2Settings s = core.Settings;
            s.AreDevToolsEnabled = false;
            s.AreDefaultContextMenusEnabled = false;
            s.IsStatusBarEnabled = false;
            s.IsZoomControlEnabled = false;
            s.IsPinchZoomEnabled = false;
            s.IsSwipeNavigationEnabled = false;
            s.IsPasswordAutosaveEnabled = false;
            s.IsGeneralAutofillEnabled = false;
            s.AreBrowserAcceleratorKeysEnabled = false;
            s.AreHostObjectsAllowed = false;
            s.AreDefaultScriptDialogsEnabled = false;
            s.IsBuiltInErrorPageEnabled = false;
            s.IsWebMessageEnabled = true;
            s.IsScriptEnabled = true;
            core.NavigationStarting += delegate(object o, CoreWebView2NavigationStartingEventArgs e)
            {
                if (!Allowed(e.Uri)) { e.Cancel = true; Say("nav-blocked " + e.Uri); }
            };
            core.FrameNavigationStarting += delegate(object o, CoreWebView2NavigationStartingEventArgs e)
            {
                if (!Allowed(e.Uri)) { e.Cancel = true; Say("nav-blocked " + e.Uri); }
            };
            core.NewWindowRequested += delegate(object o, CoreWebView2NewWindowRequestedEventArgs e)
            {
                e.Handled = true; Say("nav-blocked " + e.Uri);
            };
            core.DownloadStarting += delegate(object o, CoreWebView2DownloadStartingEventArgs e) { e.Cancel = true; };
            core.PermissionRequested += delegate(object o, CoreWebView2PermissionRequestedEventArgs e)
            {
                e.State = CoreWebView2PermissionState.Deny;
            };
            core.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All);
            core.WebResourceRequested += delegate(object o, CoreWebView2WebResourceRequestedEventArgs e)
            {
                if (!Allowed(e.Request.Uri))
                {
                    e.Response = env.CreateWebResourceResponse(null, 403, "Forbidden", "");
                    Say("req-blocked " + e.Request.Uri);
                }
            };
            core.NavigationCompleted += delegate(object o, CoreWebView2NavigationCompletedEventArgs e)
            {
                pageOk = e.IsSuccess;
                Say(e.IsSuccess ? "ready" : "error navigation " + e.WebErrorStatus);
            };
            core.WebMessageReceived += delegate(object o, CoreWebView2WebMessageReceivedEventArgs e)
            {
                string m = null;
                try { m = e.TryGetWebMessageAsString(); } catch (ArgumentException) { }
                if (m == "close") CloseHost("page");
            };
            core.ProcessFailed += delegate(object o, CoreWebView2ProcessFailedEventArgs e)
            {
                Say("error process " + e.ProcessFailedKind);
                if (e.ProcessFailedKind == CoreWebView2ProcessFailedKind.BrowserProcessExited) CloseHost("browser-exited");
            };
            if (!Allowed(url)) { Say("error url not allowed"); CloseHost("bad-url"); return; }
            core.Navigate(url);
            view.Focus();
            follow.Start();
            Follow();
        }
        catch (Exception ex)
        {
            Say("error init " + ex.GetType().Name + ": " + ex.Message.Replace('\n', ' '));
            CloseHost("init-failed");
        }
    }

    private int[] PlanRect()
    {
        Native.RECT c; Native.POINT p = new Native.POINT();
        Native.GetClientRect(game, out c); Native.ClientToScreen(game, ref p);
        uint dpi = Native.GetDpiForWindow(game); if (dpi == 0) dpi = 96;
        double s = dpi / 96.0;
        int cw = c.Right, ch = c.Bottom;
        int w = Math.Min((int)(1180 * s), (int)(cw * 0.94)), h = Math.Min((int)(760 * s), (int)(ch * 0.94));
        return new int[] { p.X + (cw - w) / 2, p.Y + (ch - h) / 2, w, h };
    }

    private static bool ExclusiveFullscreen()
    {
        int st;
        try { return Native.SHQueryUserNotificationState(out st) == 0 && st == 3; } catch (EntryPointNotFoundException) { return false; }
    }

    private void Follow()
    {
        if (closing) return;
        if (!Native.IsWindow(game)) { CloseHost("game-gone"); return; }
        IntPtr fg = Native.GetForegroundWindow();
        bool mine = fg == game || fg == Handle || (fg != IntPtr.Zero &&
                    (Native.GetAncestor(fg, Native.GA_ROOTOWNER) == game || Native.GetAncestor(fg, Native.GA_ROOTOWNER) == Handle));
        if (Native.IsIconic(game) || !mine || ExclusiveFullscreen())
        {
            if (Native.IsWindowVisible(Handle)) { Native.ShowWindow(Handle, Native.SW_HIDE); Say("hidden"); }
            return;
        }
        int[] r = PlanRect();
        if (r[0] != lastX || r[1] != lastY || r[2] != lastW || r[3] != lastH)
        {
            Native.SetWindowPos(Handle, IntPtr.Zero, r[0], r[1], r[2], r[3], Native.SWP_NOZORDER | Native.SWP_NOACTIVATE | Native.SWP_NOOWNERZORDER);
            lastX = r[0]; lastY = r[1]; lastW = r[2]; lastH = r[3];
        }
        if (!Native.IsWindowVisible(Handle)) { Native.ShowWindow(Handle, Native.SW_SHOWNOACTIVATE); Say("shown"); }
    }

    public void Command(string line)
    {
        if (line == null || line == "close") { CloseHost(line == null ? "front-gone" : "front"); return; }
        if (testMode && line.StartsWith("eval ") && view.CoreWebView2 != null)
        {
            Task<string> t = view.CoreWebView2.ExecuteScriptAsync(line.Substring(5));
            t.ContinueWith(delegate(Task<string> x) { Say("eval-result " + (x.IsFaulted ? "error" : x.Result)); },
                           TaskScheduler.FromCurrentSynchronizationContext());
        }
    }

    public void CloseHost(string reason)
    {
        if (closing) return;
        closing = true;
        follow.Stop();
        if (IsHandleCreated) Native.ShowWindow(Handle, Native.SW_HIDE);   // the active owned window disappears -> Windows activates the game
        try { view.Dispose(); } catch (Exception) { }                    // ends the WebView2 browser processes of our user data folder
        for (int i = 0; i < 80 && Directory.Exists(udf); i++)
        {
            try { Directory.Delete(udf, true); } catch (IOException) { Thread.Sleep(100); } catch (UnauthorizedAccessException) { Thread.Sleep(100); }
        }
        Say("closed " + reason + (Directory.Exists(udf) ? " udf-left" : ""));
        Application.ExitThread();
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (!closing) { e.Cancel = true; CloseHost("form"); }
        base.OnFormClosing(e);
    }
}

internal static class StoreHost
{
    private static string Arg(string[] a, string name)
    {
        int i = Array.IndexOf(a, name);
        return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
    }

    [STAThread]
    private static int Main(string[] args)
    {
        try { Native.SetProcessDpiAwarenessContext(new IntPtr(-4)); } catch (EntryPointNotFoundException) { }
        StreamWriter output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false));
        output.AutoFlush = true;
        StreamReader input = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false));
        string g = Arg(args, "--game"), udf = Arg(args, "--udf"), origin = Arg(args, "--origin");
        long gv;
        if (g == null || udf == null || origin == null || !long.TryParse(g, out gv)) { output.WriteLine("error usage"); return 2; }
        IntPtr game = new IntPtr(gv);
        if (!Native.IsWindow(game)) { output.WriteLine("error no-game-window"); return 3; }
        if (!origin.StartsWith("http://127.0.0.1:")) { output.WriteLine("error origin"); return 4; }
        string first = input.ReadLine();                     // wait for the front (it has put us in its Job object by now)
        if (first == null || !first.StartsWith("url ")) { output.WriteLine("error no-url"); return 5; }
        Application.EnableVisualStyles();
        HostForm form = new HostForm(game, udf, origin, first.Substring(4).Trim(),
                                     Environment.GetEnvironmentVariable("STORE_HOST_TEST") == "1", output);
        Thread reader = new Thread(delegate()
        {
            string line;
            do
            {
                try { line = input.ReadLine(); } catch (IOException) { line = null; }
                string l = line;
                try { form.BeginInvoke((MethodInvoker)delegate { form.Command(l); }); } catch (InvalidOperationException) { return; }
            } while (line != null);
        });
        reader.IsBackground = true;
        form.HandleCreated += delegate { reader.Start(); };
        Application.Run(form);
        return 0;
    }
}
