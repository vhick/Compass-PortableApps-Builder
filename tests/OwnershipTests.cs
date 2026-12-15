using System;
using System.Diagnostics;
using System.IO;
internal static class OwnershipTests {
    static void Require(bool ok,string message) {if(!ok) throw new Exception(message);}
    public static int Main() {
        try {
            string path,detail;
            using(var self=Process.GetCurrentProcess()) {
                Require(Launcher.ProbeProcess((uint)self.Id,out path,out detail)==Launcher.ProbeState.KnownPath,"Live process probe: "+detail);
                Require(String.Equals(path,self.MainModule.FileName,StringComparison.OrdinalIgnoreCase),"Live image path mismatch");
                string prefix=Path.GetDirectoryName(path)+"\\";
                Require(Launcher.IsOwnedPath(path,prefix),"Owned path rejected");
                Require(!Launcher.IsOwnedPath(Path.GetDirectoryName(path)+"-other\\compass.exe",prefix),"Sibling path misclassified");
                Require(!Launcher.IsOwnedPath(null,prefix),"Null path classified as owned");
            }
            var psi=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"cmd.exe"),"/d /c exit 0");
            psi.UseShellExecute=false;psi.CreateNoWindow=true;
            using(var child=Process.Start(psi)) {
                Require(child!=null,"Child start failed");
                Require(child.WaitForExit(10000),"Child exit timeout");
                Require(Launcher.ProbeProcess((uint)child.Id,out path,out detail)==Launcher.ProbeState.Exited,"Exited child probe: "+detail);
            }
            Console.WriteLine("Windows ownership probe tests passed (live image, exited child, folder boundary).");return 0;
        } catch(Exception e) {Console.Error.WriteLine(e);return 1;}
    }
}
