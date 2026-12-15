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
            // Execute real checkpoint logic in the temporary preflight directory.
            string data=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Data");
            Directory.CreateDirectory(data);
            Launcher.Checkpoint("20261201.2033","m0e0");
            string profile=Path.Combine(data,"Profile");
            Directory.CreateDirectory(Path.Combine(profile,"empty","nested"));
            File.WriteAllText(Path.Combine(profile,"marker.txt"),"preserve me");
            Launcher.Checkpoint("20261201.2033","m1e1");
            string backups=Path.Combine(data,"Checkpoints");
            string[] copies=Directory.GetDirectories(backups);
            Require(copies.Length==1,"Flag change must checkpoint once");
            Require(File.ReadAllText(Path.Combine(copies[0],"marker.txt"))=="preserve me","Backup file lost");
            Require(Directory.Exists(Path.Combine(copies[0],"empty","nested")),"Backup empty tree lost");
            Require(File.ReadAllText(Path.Combine(profile,"marker.txt"))=="preserve me","Canonical profile changed");
            Require(!Directory.Exists(Path.Combine(data,"ExperimentalProfiles")),"Extra profile tree created");
            Launcher.Checkpoint("20261201.2033","m1e1");
            Require(Directory.GetDirectories(backups).Length==1,"Unchanged flags made redundant backup");
            Launcher.Checkpoint("20261202.2033","m1e1");
            Require(Directory.GetDirectories(backups).Length==2,"Upgrade backup missing");
            bool rejected=false;
            try { Launcher.Checkpoint("20261201.2033","m1e1"); } catch(InvalidOperationException) { rejected=true; }
            Require(rejected,"Downgrade was accepted");
            Console.WriteLine("Windows ownership probe tests passed (live image, exited child, folder boundary); canonical profile and checkpoint tests passed.");return 0;
        } catch(Exception e) {Console.Error.WriteLine(e);return 1;}
    }
}
