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
    static void Put(string folder,string relative,string text) {
        string path=Path.Combine(folder,relative);
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        File.WriteAllText(path,text);
    }
    static readonly string[] Cached={@"PortableCache\Default\Cache\data",
        @"Default\Cache\Cache_Data\400",@"Profile 12\Code Cache\js\001",
        @"Default\GPUCache\data_1",@"ShaderCache\a",@"GrShaderCache\b",@"GraphiteDawnCache\c",
        @"Guest Profile\DawnWebGPUCache\abc",@"Default\DawnGraphiteCache\def","DevToolsActivePort"};
    static readonly string[] Valuable={"Local State",@"Default\Preferences",@"Default\Bookmarks",
        @"Default\Network\Cookies",@"Profile 12\History",@"Default\Sessions\Last Session",
        @"Default\IndexedDB\Cache\info",@"Default\Service Worker\CacheStorage\data",
        @"Default\Extensions\example\Cache\config",@"Default\Local Storage\leveldb\CURRENT",
        @"My Files\Profile 12\Cache\myfile",@"My Files\draft.tmp",@"Default\Login Data",
        @"Default\MyCache\important",@"Profile 1\Network\Cache\other",@"Default\Downloads\partial.crdownload"};
    static void CheckLean(string source,string copy) {
        foreach(string file in Cached) {
            Require(!File.Exists(Path.Combine(copy,file)),"Included transient "+file);
            Require(File.ReadAllText(Path.Combine(source,file))=="cache","Changed active "+file);
        }
        foreach(string file in Valuable) {
            Require(File.ReadAllText(Path.Combine(copy,file))=="keep","Omitted persistent "+file);
            Require(File.ReadAllText(Path.Combine(source,file))=="keep","Changed active "+file);
        }
        Require(File.Exists(copy+".sha256"),"No receipt");
    }
    static void TestRetention(string profile,string backups,string current) {
        const string version="20261202.2033";
        string changed=Path.Combine(current,"my manual addition.txt");
        File.WriteAllText(changed,"do not retire");
        string legacy=Path.Combine(backups,version+"-aaaaaaaaaaaa");
        string legacy32=Path.Combine(backups,version+"-"+new string('b',32));
        string unrelated=Path.Combine(backups,"my backup");
        string partial=legacy+".partial";
        string lookalike=Path.Combine(backups,"20261101.0100-aaaaaaaaaaaa");
        string noReceipt=Path.Combine(backups,"vl-"+version+"-aaaaaaaaaaaa");
        string missingSettings=Path.Combine(backups,version+"-cccccccccccc");
        Put(missingSettings,"Local State","not enough");
        foreach(string folder in new[]{legacy,legacy32,unrelated,partial,lookalike,noReceipt}) {
            Put(folder,"Local State","old state");
            Put(folder,@"Default\Preferences","old prefs");
        }
        // A failed replacement must preserve the user's previous backups,
        // including the legacy ones whose retirement was explicitly approved.
        int reviews=0;
        Func<string[],bool> consent=delegate(string[] folders) {
            reviews++;
            Require(folders.Length==2 && folders.Contains(Path.GetFileName(legacy)) &&
                folders.Contains(Path.GetFileName(legacy32)),"Wrong legacy candidates");
            return true;
        };
        bool locked=false;
        using(var f=File.Open(Path.Combine(profile,"marker.txt"),FileMode.Open,FileAccess.Read,FileShare.None)) {
            try { Launcher.Checkpoint(version,"m1e1",consent); } catch(IOException) {locked=true;}
        }
        Require(locked && Directory.Exists(legacy) && Directory.Exists(legacy32) && File.Exists(changed),"Failed backup retired an old copy");
        Launcher.Checkpoint(version,"m1e1",consent);
        Require(reviews==2 && !Directory.Exists(legacy) && !Directory.Exists(legacy32),"Approved legacy cleanup failed");
        Require(File.ReadAllText(changed)=="do not retire","Changed backup retired");
        foreach(string folder in new[]{partial,unrelated,lookalike,noReceipt,missingSettings})
            Require(File.Exists(Path.Combine(folder,"Local State")),"Non-candidate deleted");
        Put(legacy,"Local State","old state");
        Put(legacy,@"Default\Preferences","old prefs");
        int before=Directory.GetDirectories(backups).Length;
        Launcher.Checkpoint(version,"m1e1",delegate(string[] folders){ reviews++;return false; });
        Launcher.Checkpoint(version,"m1e1",delegate(string[] folders){ reviews++;return true; });
        Require(reviews==3 && Directory.Exists(legacy) && Directory.GetDirectories(backups).Length==before,
                "Declining legacy consolidation must be remembered");
        bool refused=false;
        try { Launcher.RequireSpace(50000000,1000UL); } catch(InvalidOperationException) {refused=true;}
        Require(refused,"Insufficient space accepted");
        Console.WriteLine("Managed backup rotation, legacy choice, refusal, free space and changed-tree protection passed.");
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
            foreach(string file in Cached) Put(profile,file,"cache");
            foreach(string file in Valuable) Put(profile,file,"keep");
            File.WriteAllText(Path.Combine(profile,"marker.txt"),"preserve me");
            // This path fits before the upgrade, but even the shorter b1r12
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
            CheckLean(profile,copies[0]);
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
            RequireCopy(copies[0]);
            Require(!File.Exists(Path.Combine(data,"Versions","20261202.2033.started")),"Failed copy advanced ledger");
            string partial=Directory.GetDirectories(backups).Single(p=>p.EndsWith(".partial"));
            RequireCopy(profile);
            Launcher.Checkpoint("20261202.2033","m1e1");
            Require(Directory.Exists(partial),"Retry touched the earlier partial copy");
            string[] completed=Directory.GetDirectories(backups).Where(p=>!p.EndsWith(".partial")).ToArray();
            Require(completed.Length==1 && !Directory.Exists(copies[0]) &&
                    !File.Exists(copies[0]+".sha256"),"Expected only the new verified backup and its receipt");
            CheckLean(profile,completed[0]);
            foreach(string backup in completed) RequireCopy(backup);
            RequireCopy(profile);
            Launcher.Checkpoint("20261202.2033","m1e1");
            Require(Directory.GetDirectories(backups).Length==2,"Repeat launch duplicated backups");
            bool rejected=false;
            try { Launcher.Checkpoint("20261201.2033","m1e1"); } catch(InvalidOperationException) { rejected=true; }
            Require(rejected,"Downgrade was accepted");
            TestRetention(profile,backups,completed[0]);
            Console.WriteLine("Long-path scan, verified backup, nested empty tree, locked file and retry passed. Profile path length: "+(deep.Length-4));
            Console.WriteLine("Windows ownership probe tests passed (live image, exited child, folder boundary); canonical profile and checkpoint tests passed.");return 0;
        } catch(Exception e) {Console.Error.WriteLine(e);return 1;}
    }
}
