using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
internal static class OwnershipTests {
    static void Require(bool ok,string message) {if(!ok) throw new Exception(message);}
    static string DeepFolder(string root) {
        return Path.Combine(Launcher.IoPath(root),"Default","Extensions",
            new string('a',90),new string('b',90),new string('c',90),"nested \u2603");
    }
    static void RequireCopy(string root) {
        string deep=DeepFolder(root);
        Require(File.ReadAllText(Path.Combine(deep,"long.txt"))=="portable","Long file lost");
        Require(Directory.Exists(Path.Combine(deep,"empty","sub")),"Long empty directory lost");
        Require(File.ReadAllText(Path.Combine(root,"marker.txt"))=="preserve me","Marker lost");
        Require(Directory.Exists(Path.Combine(root,"empty","nested")),"Short empty directory lost");
    }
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
            Require(Launcher.IoPath(@"C:\Portable Apps\P")==@"\\?\C:\Portable Apps\P","Drive conversion");
            Require(Launcher.IoPath(@"\\server\share\P")==@"\\?\UNC\server\share\P","UNC conversion");
            Require(Launcher.IoPath(Launcher.IoPath(profile))==Launcher.IoPath(profile),"Double prefix");
            Directory.CreateDirectory(Path.Combine(profile,"empty","nested"));
            File.WriteAllText(Path.Combine(profile,"marker.txt"),"preserve me");
            // This path fits before the upgrade, but even the shorter b1r9
            // checkpoint folder takes its copy beyond the legacy limit.
            int pad=229-profile.Length-1-4;
            Require(pad>0 && pad<240,"Unexpectedly long preflight temp root");
            string boundary=new string('X',pad)+".txt";
            File.WriteAllText(Path.Combine(profile,boundary),"near limit");
            string deep=DeepFolder(profile);
            Require(deep.Length-4>300,"Profile fixture too short");
            Directory.CreateDirectory(Path.Combine(deep,"empty","sub"));
            File.WriteAllText(Path.Combine(deep,"long.txt"),"portable");
            Launcher.TreeSafe(profile);
            Launcher.Checkpoint("20261201.2033","m0e0");
            string backups=Path.Combine(data,"Checkpoints");
            Require(!Directory.Exists(backups),"Unchanged version created a checkpoint");
            Launcher.Checkpoint("20261201.2033","m1e1");
            string[] copies=Directory.GetDirectories(backups);
            Require(copies.Length==1,"Flag change must checkpoint once");
            string boundaryCopy=Path.Combine(copies[0],boundary);
            Require(boundaryCopy.Length>=260 && File.ReadAllText(Launcher.IoPath(boundaryCopy))=="near limit",
                    "Backup-only path overflow");
            RequireCopy(copies[0]);
            RequireCopy(profile);
            Require(!Directory.Exists(Path.Combine(data,"ExperimentalProfiles")),"Extra profile tree created");
            Launcher.Checkpoint("20261201.2033","m1e1");
            Require(Directory.GetDirectories(backups).Length==1,"Unchanged flags made redundant backup");
            // A file held open must stop the upgrade without advancing its ledger.
            bool failed=false;
            using(var locked=new FileStream(Path.Combine(deep,"long.txt"),FileMode.Open,FileAccess.Read,FileShare.None)) {
                try { Launcher.Checkpoint("20261202.2033","m1e1"); } catch(IOException) { failed=true; }
            }
            Require(failed,"Locked deep file was silently skipped");
            Require(!File.Exists(Path.Combine(data,"Versions","20261202.2033.started")),"Failed copy advanced ledger");
            string partial=Directory.GetDirectories(backups).Single(p=>p.EndsWith(".partial"));
            RequireCopy(profile);
            Launcher.Checkpoint("20261202.2033","m1e1");
            Require(Directory.Exists(partial),"Retry touched the earlier partial copy");
            string[] completed=Directory.GetDirectories(backups).Where(p=>!p.EndsWith(".partial")).ToArray();
            Require(completed.Length==2,"Upgrade backup missing");
            foreach(string backup in completed) RequireCopy(backup);
            RequireCopy(profile);
            Launcher.Checkpoint("20261202.2033","m1e1");
            Require(Directory.GetDirectories(backups).Length==3,"Repeat launch duplicated backups");
            bool rejected=false;
            try { Launcher.Checkpoint("20261201.2033","m1e1"); } catch(InvalidOperationException) { rejected=true; }
            Require(rejected,"Downgrade was accepted");
            Console.WriteLine("Long-path scan, verified backup, nested empty tree, locked file and retry passed. Profile path length: "+(deep.Length-4));
            Console.WriteLine("Windows ownership probe tests passed (live image, exited child, folder boundary); canonical profile and checkpoint tests passed.");return 0;
        } catch(Exception e) {Console.Error.WriteLine(e);return 1;}
    }
}
