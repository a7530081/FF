# Microsoft.Web.WebView2 1.0.4370.26（外部二進位檔，使用者 2026-12-08 同意）

- 來源：https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.4370.26/microsoft.web.webview2.1.0.4370.26.nupkg（微軟官方 NuGet 套件），2026-12-08 由主線下載。
- 用途：商城頁面的自有內嵌主機（取代借用 Edge 應用程式視窗的做法）。僅本機使用，不進 Git。
- pkg.nupkg SHA-256：1c0dacac84b70109b3fd42f90c53a0ba942abc3a87590d7a4e0ccd86e4a06cf4（9,829,410 B）
- 只取出三個檔案（x/），Authenticode 皆為 Valid，簽署者 Microsoft Corporation：
  - lib/net462/Microsoft.Web.WebView2.Core.dll — 43319abb99f77a74cc7e05c987e8e3dc9029bfd95bb2bbb9eef61c4976998313
  - lib/net462/Microsoft.Web.WebView2.WinForms.dll — ad7fa76950f997368c17e8cc83cbaa2e75f8f9b4e66ad793ced7db82cb66caec
  - runtimes/win-x64/native/WebView2Loader.dll — 37996d81f0f3a13e93549f74f722fce25d70b00e93e4a470c34b75d7231bfd1d
- 授權：x/LICENSE.txt、x/NOTICE.txt（隨套件保留）。
- 執行階段：使用 Windows 11 已安裝的 WebView2 Runtime（Evergreen），不另外下載瀏覽器。
