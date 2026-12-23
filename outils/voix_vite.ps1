# Sort le moteur de voix (python de VoiceStudio, plus de 3 Go reserves ; pas WS : Windows le vide quand la memoire manque) du mode economie de Windows et monte sa priorite, jusqu'a sa fermeture. Lance par voix.sh.
Add-Type @"
using System; using System.Runtime.InteropServices;
public class Q { [StructLayout(LayoutKind.Sequential)] public struct S { public uint V, C, M; }
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool SetProcessInformation(IntPtr h, int c, ref S s, int n);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool GetProcessInformation(IntPtr h, int c, ref S s, int n); }
"@
$ps = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.PrivateMemorySize64 -gt 3GB }
foreach ($p in $ps) { $s = New-Object Q+S; $s.V = 1; [void][Q]::GetProcessInformation($p.Handle, 4, [ref]$s, 12)
"$($p.Id) avant : priorite $($p.PriorityClass) controle $($s.C) etat $($s.M)"
$s.V = 1; $s.C = 1; $s.M = 0; $ok = [Q]::SetProcessInformation($p.Handle, 4, [ref]$s, 12); $p.PriorityClass = 'AboveNormal'; "apres : $ok $($p.PriorityClass)" }
