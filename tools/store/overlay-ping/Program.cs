// overlay-ping (新製, OF_STORE_OVERLAY). Started by the client's own ShellExecuteA when a WebURL entry is used (the WebURL strings point
// at this exe in overlay mode). It reads the per-launch store session (logs/store-web.json, written by the launcher), POSTs
// {"action":"toggle"} to http://127.0.0.1:<port>/s/<token>/api/overlay with the X-Store-Token header and exits. Nothing else:
// - loopback only (the address is fixed to 127.0.0.1, the reserved ports are refused, the system proxy is bypassed);
// - no window, no console (WinExe), no input, no messages to any window;
// - AllowSetForegroundWindow(ASFW_ANY) on ITSELF: it was started by the foreground game, so it may pass that right on, which lets the
//   overlay window come to the front when it opens.
// Build: Windows' own C# compiler (.NET Framework 4, part of Windows), see build_overlay_ping.py. Language level C# 5.
using System;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;

internal static class OverlayPing
{
    [DllImport("user32.dll")]
    private static extern bool AllowSetForegroundWindow(int processId);

    private static readonly int[] Reserved = { 17431, 54994, 54995, 54996 };

    private static string FindSession()
    {
        // <run>/logs/store-web.json, looked up from the exe's folder upwards (the exe lives in <run>/overlay-ping/ or below)
        string env = Environment.GetEnvironmentVariable("OF_STORE_WEB_SESSION");
        if (!string.IsNullOrEmpty(env) && File.Exists(env)) return env;
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        for (int i = 0; i < 5 && dir != null; i++)
        {
            string p = Path.Combine(Path.Combine(dir, "logs"), "store-web.json");
            if (File.Exists(p)) return p;
            DirectoryInfo up = Directory.GetParent(dir.TrimEnd('\\', '/'));
            dir = up == null ? null : up.FullName;
        }
        return null;
    }

    private static int Main(string[] args)
    {
        string action = args.Length > 0 ? args[0] : "toggle";
        if (action != "toggle" && action != "open" && action != "close") return 2;
        string path = FindSession();
        if (path == null) return 3;
        string json = File.ReadAllText(path, Encoding.UTF8);
        Match mp = Regex.Match(json, "\"port\"\\s*:\\s*(\\d{1,5})");
        Match mt = Regex.Match(json, "\"token\"\\s*:\\s*\"([A-Za-z0-9_-]{16,64})\"");
        if (!mp.Success || !mt.Success) return 4;
        int port = int.Parse(mp.Groups[1].Value);
        if (port <= 0 || port > 65535 || Array.IndexOf(Reserved, port) >= 0) return 5;
        string token = mt.Groups[1].Value;
        AllowSetForegroundWindow(-1);
        try
        {
            HttpWebRequest req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + port + "/s/" + token + "/api/overlay");
            req.Method = "POST";
            req.Proxy = null;
            req.ContentType = "application/json";
            req.Headers["X-Store-Token"] = token;
            req.Timeout = 8000;
            req.AllowAutoRedirect = false;
            byte[] body = Encoding.UTF8.GetBytes("{\"action\":\"" + action + "\"}");
            req.ContentLength = body.Length;
            using (Stream s = req.GetRequestStream()) s.Write(body, 0, body.Length);
            using (HttpWebResponse res = (HttpWebResponse)req.GetResponse())
                return res.StatusCode == HttpStatusCode.OK ? 0 : 6;
        }
        catch (WebException)
        {
            return 7;
        }
    }
}
