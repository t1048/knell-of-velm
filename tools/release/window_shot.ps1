# 窓が描かれるのを待って PNG に撮り、閉じる知らせ（× と同じ）を送る。check_exe.py plain が使う。前面には出さない。
param([int]$ProcessId, [string]$Path, [int]$Wait = 20)
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Shot {
  public struct Rect { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out Rect r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
[void][Shot]::SetProcessDPIAware()
$p = Get-Process -Id $ProcessId
Start-Sleep -Seconds $Wait
$p.Refresh()
if ($p.HasExited -or $p.MainWindowHandle -eq 0) { "窓が無い（終了 $($p.HasExited)）"; exit 1 }
$r = New-Object Shot+Rect
[void][Shot]::GetWindowRect($p.MainWindowHandle, [ref]$r)
$image = New-Object Drawing.Bitmap ($r.R - $r.L), ($r.B - $r.T)
$g = [Drawing.Graphics]::FromImage($image)
$dc = $g.GetHdc()
$done = [Shot]::PrintWindow($p.MainWindowHandle, $dc, 2)
$g.ReleaseHdc($dc)
$image.Save($Path)
"窓「$($p.MainWindowTitle)」 $($image.Width)x$($image.Height) 撮影 $done メモリ $([int]($p.WorkingSet64 / 1MB)) MB"
[void]$p.CloseMainWindow()
