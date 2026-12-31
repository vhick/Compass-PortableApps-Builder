// Independent Compass PortableApps launcher. No injection or host cleanup.
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Diagnostics;
using System.Threading;
using System.Security.Cryptography;
using System.Windows.Forms;
using System.Collections.Generic;
using System.Globalization;
using System.Runtime.InteropServices;

// csc.exe is invoked directly without an MSBuild project. Explicitly select
// modern System.IO defaults before the CLR first uses any path helpers.
[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8")]

internal static class Launcher {
    static string root = AppDomain.CurrentDomain.BaseDirectory;
    static string data = Path.Combine(root,"Data");
    static readonly string profile = Path.Combine(data,"Profile");
    static readonly string state = data;
    static bool smoke;
    const string UpdateFeedHost = "updates.compassbrowser.org";
    static void Check(bool ok,string message) { if(!ok) throw new InvalidOperationException(message); }
    static string phase="initialization";
    static int pathChars;
    // Only launcher-owned absolute filesystem paths come here. Keep normal
    // Windows paths for Chromium, its profile, its environment and process checks.
    internal static string IoPath(string path) {
        if(path.StartsWith(@"\\?\",StringComparison.Ordinal)) return path;
        Check(!path.StartsWith(@"\\.\",StringComparison.Ordinal),"Device paths are unsupported.");
        if(path.StartsWith(@"\\",StringComparison.Ordinal)) return @"\\?\UNC\"+path.Substring(2);
        Check(path.Length>=3 && path[1]==':' && path[2]=='\\',"An absolute Windows path is required.");
        return @"\\?\"+path;
    }
    // Exists() can also return false on access and path errors. Distinguish
    // missing optional roots from failures, so a profile is never skipped.
    static FileAttributes? Safe(string p, bool required=false) {
        pathChars=p.Length;
        try {
            FileAttributes a=File.GetAttributes(IoPath(p));
            Check((a&FileAttributes.ReparsePoint)==0,"Reparse point not supported: "+p);
            return a;
        } catch(FileNotFoundException) { if(required) throw; }
          catch(DirectoryNotFoundException) { if(required) throw; }
        return null;
    }
    // Check each directory before entering it. Passing null for the destination
    // performs a read-only scan. The stack keeps nesting off the call stack.
    static void Walk(string source,string target,HashSet<string> executables) {
        var pending=new Stack<Tuple<string,string>>();
        pending.Push(Tuple.Create(IoPath(source),target==null ? null : IoPath(target)));
        while(pending.Count>0) {
            var pair=pending.Pop();
            string src=pair.Item1,dst=pair.Item2;
            Safe(src,true);
            if(dst!=null) {
                Check(!Safe(dst).HasValue,"Checkpoint target already exists.");
                Directory.CreateDirectory(dst);
                Safe(dst,true);
            }
            pathChars=src.Length;
            foreach(string item in Directory.EnumerateFileSystemEntries(src)) {
                FileAttributes a=Safe(item,true).Value;
                string name=Path.GetFileName(item);
                string dest=dst==null ? null : Path.Combine(dst,name);
                if((a&FileAttributes.Directory)!=0) {
                    pending.Push(Tuple.Create(item,dest));
                } else if(dest!=null) {
                    pathChars=dest.Length;
                    File.Copy(item,dest,false);
                    Safe(dest,true);
                    Check(Hash(item)==Hash(dest),"Checkpoint verification failed: "+item);
                } else if(executables!=null && name.EndsWith(".exe",StringComparison.OrdinalIgnoreCase)) {
                    executables.Add(Path.GetFileNameWithoutExtension(name));
                }
                pathChars=src.Length;
            }
        }
    }
    internal static void TreeSafe(string p) {
        phase="profile scan";
        if(Safe(p).HasValue) Walk(p,null,null);
    }
    // Windows command-line quoting, including terminal backslashes.
    static string Quote(string s) {
        StringBuilder b=new StringBuilder("\""); int slash=0;
        foreach(char c in s) {
            if(c=='\\') {slash++;continue;}
            if(c=='\"') {b.Append('\\',slash*2+1);b.Append(c);slash=0;continue;}
            b.Append('\\',slash);slash=0;b.Append(c);
        }
        b.Append('\\',slash*2);b.Append('"');return b.ToString();
    }
    static string Hash(string f) { using(var sha=SHA256.Create()) using(var stream=File.OpenRead(f)) return Convert.ToBase64String(sha.ComputeHash(stream)); }
    static void CopyVerified(string src,string dst) {
        phase="profile backup and verification";
        Walk(src,dst,null);
    }
    static long VersionNumber(string s) { DateTime d; Check(DateTime.TryParseExact(s,"yyyyMMdd.HHmm",CultureInfo.InvariantCulture,DateTimeStyles.None,out d),"Invalid Compass version: "+s); return d.Ticks; }
    internal static void Checkpoint(string version,string variant) {
        phase="version check";
        VersionNumber(version);
        bool hasProfile=Safe(profile).HasValue;
        string ledger=Path.Combine(state,"Versions"); Safe(ledger); Directory.CreateDirectory(ledger);
        string[] markers=Directory.GetFiles(ledger,"*.started");
        foreach(string marker in markers) { Safe(marker); Check(File.ReadAllText(marker)==Path.GetFileNameWithoutExtension(marker),"Incomplete version marker; restore a verified backup before proceeding."); }
        string previous=markers.Select(x=>Path.GetFileNameWithoutExtension(x)).OrderByDescending(VersionNumber).FirstOrDefault();
        string modeFile=Path.Combine(data,"profile-flags.txt"); Safe(modeFile);
        string[] modes=File.Exists(modeFile)?File.ReadAllLines(modeFile):new string[0];
        foreach(string mode in modes) Check(mode=="m0e0"||mode=="m1e0"||mode=="m0e1"||mode=="m1e1","Invalid profile flag record; review backup.");
        Check(!File.Exists(modeFile)||modes.Length>0,"Incomplete profile flag record; review backup.");
        string oldMode=modes.LastOrDefault()??"m0e0";
        if(previous!=null) Check(VersionNumber(version)>=VersionNumber(previous),"Downgrade refused. Restore a matching pre-upgrade Data backup into a separate copy.");
        else Check(!hasProfile||!Directory.EnumerateFileSystemEntries(IoPath(profile)).Any(),"Existing untracked profile. Follow the migration guide and preserve its version ledger.");
        // Preserve the same profile path. Back it up before either a browser upgrade or flag change.
        if(hasProfile && (previous!=version || oldMode!=variant)) {
            string backups=Path.Combine(data,"Checkpoints"); Safe(backups); Directory.CreateDirectory(backups);
            // Keep retained paths shorter. Never reuse or remove interrupted copies.
            string name=(previous??version)+"-"+Guid.NewGuid().ToString("N").Substring(0,12);
            string partial=Path.Combine(backups,name+".partial");
            CopyVerified(profile,partial);
            phase="commit verified backup";
            Directory.Move(IoPath(partial),IoPath(Path.Combine(backups,name)));
        }
        phase="record version and flags";
        if(previous!=version) using(FileStream f=new FileStream(Path.Combine(ledger,version+".started"),FileMode.CreateNew,FileAccess.Write,FileShare.None)) { byte[] b=Encoding.ASCII.GetBytes(version);f.Write(b,0,b.Length);f.Flush(true); }
        if(!File.Exists(modeFile)||oldMode!=variant) {
            // Append a small record; no NTFS-specific replacement required on removable drives.
            using(var f=new FileStream(modeFile,FileMode.Append,FileAccess.Write,FileShare.None)) {byte[] b=Encoding.ASCII.GetBytes(variant+"\n");f.Write(b,0,b.Length);f.Flush(true);}
        }
    }

    // Query only; never terminate or modify any process, and never request elevation.
    const uint QueryLimited = 0x1000, Synchronize = 0x00100000;
    const uint WaitSignaled = 0, WaitTimeout = 258;
    [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenProcess(uint access, bool inherit, uint pid);
    [DllImport("kernel32.dll", SetLastError=true)] static extern uint WaitForSingleObject(IntPtr handle, uint milliseconds);
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true, ExactSpelling=true)]
    static extern bool QueryFullProcessImageNameW(IntPtr handle, uint flags, StringBuilder path, ref uint size);
    [DllImport("kernel32.dll", SetLastError=true)] static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetExitCodeProcess(IntPtr handle,out uint code);
    // A query-only handle may be available when SYNCHRONIZE is denied.
    static uint ProcessStatus(IntPtr handle,bool canWait) {
        if(canWait) return WaitForSingleObject(handle,0);
        uint code; return GetExitCodeProcess(handle,out code) ? (code==259 ? WaitTimeout : WaitSignaled) : UInt32.MaxValue;
    }
    internal enum ProbeState { Exited, KnownPath, Unknown }
    internal static ProbeState ProbeProcess(uint pid, out string path, out string detail) {
        path=null; detail="";
        bool canWait=true;
        IntPtr handle=OpenProcess(QueryLimited|Synchronize,false,pid);
        if(handle==IntPtr.Zero && Marshal.GetLastWin32Error()==5) {
            canWait=false;handle=OpenProcess(QueryLimited,false,pid);
        }
        if(handle==IntPtr.Zero) {
            int error=Marshal.GetLastWin32Error(); detail="OpenProcess error "+error;
            // A vanished nonzero PID returns ERROR_INVALID_PARAMETER, not access denied.
            if(pid!=0 && error==87) {
                try {using(var p=Process.GetProcessById((int)pid)) {if(p.HasExited) return ProbeState.Exited;}}
                catch(ArgumentException) {return ProbeState.Exited;}
                catch(InvalidOperationException) {}
                catch(System.ComponentModel.Win32Exception) {}
            }
            return ProbeState.Unknown;
        }
        try {
            uint wait=ProcessStatus(handle,canWait);
            if(wait==WaitSignaled) return ProbeState.Exited;
            if(wait!=WaitTimeout) {detail="WaitForSingleObject result "+wait;return ProbeState.Unknown;}
            uint size=32768; var buffer=new StringBuilder((int)size);
            if(!QueryFullProcessImageNameW(handle,0,buffer,ref size)) {
                int error=Marshal.GetLastWin32Error();detail="QueryFullProcessImageNameW error "+error;
                return ProcessStatus(handle,canWait)==WaitSignaled ? ProbeState.Exited : ProbeState.Unknown;
            }
            wait=ProcessStatus(handle,canWait);
            if(wait==WaitSignaled) return ProbeState.Exited;
            if(wait!=WaitTimeout) {detail="WaitForSingleObject result "+wait;return ProbeState.Unknown;}
            path=buffer.ToString();return ProbeState.KnownPath;
        } finally {CloseHandle(handle);}
    }
    internal static bool IsOwnedPath(string path,string prefix) {
        return !String.IsNullOrEmpty(path) && path.StartsWith(prefix,StringComparison.OrdinalIgnoreCase);
    }
    // Check only processes whose executable path belongs to this package.
    // The exclusive launcher lock and Chromium's own profile singleton handle normal launches.
    // Unknown/unrelated PIDs are not grounds to block this portable copy.
    static bool BrowserRunning(string exe) {
        string appRoot=Path.GetFullPath(Path.Combine(root,"App","Compass"));
        string prefix=appRoot.TrimEnd('\\')+"\\";
        var names=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        Walk(appRoot,null,names);
        names.Add(Path.GetFileNameWithoutExtension(exe));
        foreach(string name in names) foreach(var p in Process.GetProcessesByName(name)) using(p) {
            string path,detail;
            if(ProbeProcess((uint)p.Id,out path,out detail)==ProbeState.KnownPath && IsOwnedPath(path,prefix)) return true;
        }
        return false;
    }
    static bool Allowed(string a) {
        if(a=="--new-window"||a=="--incognito"||a=="about:blank"||a=="chrome://version"||a=="chrome://credits") return true;
        Uri u; return Uri.TryCreate(a,UriKind.Absolute,out u) && (u.Scheme=="http"||u.Scheme=="https"||u.Scheme=="file");
    }
    [STAThread] static int Main(string[] args) {
        smoke=args.Length==1 && args[0]=="--portable-smoke";
        try {
            phase="portable folders and metadata";
            Safe(root); Safe(Path.Combine(root,"App")); Safe(data); Directory.CreateDirectory(data);
            string[] info=File.ReadAllLines(Path.Combine(root,"App","portable-build.txt"));
            Check(info.Length==4,"Invalid portable build metadata"); VersionNumber(info[0]);
            string exe=Path.GetFullPath(Path.Combine(root,info[1])); string app=Path.GetFullPath(Path.Combine(root,"App","Compass"))+"\\";
            Check(exe.StartsWith(app,StringComparison.OrdinalIgnoreCase)&&File.Exists(exe),"Missing or unsafe browser executable");
            Check(info[2]=="online-test"||info[2]=="source-disabled","Unknown updater mode");
            bool test=info[2]=="online-test";
            string variant=info[3];
            Check(variant=="m0e0"||variant=="m1e0"||variant=="m0e1"||variant=="m1e1","Invalid optional flag configuration");
            bool machine=variant[1]=='1', encryption=variant[3]=='1';
            foreach(string a in args) if(!smoke) Check(Allowed(a),"Unsupported argument (portable/security settings cannot be overridden): "+a);
            string lockPath=Path.Combine(data,"launcher.lock"); Safe(lockPath);
            using(var guard=new FileStream(lockPath,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)) {
                phase="application scan";
                Check(!BrowserRunning(exe),"Close Compass from this portable folder before launching again.");
                TreeSafe(profile);
                Checkpoint(info[0],variant);
                phase="prepare browser folders";
                Directory.CreateDirectory(profile);
                string tmp=Path.Combine(data,"Runtime");Safe(tmp);Directory.CreateDirectory(tmp);
                var flags=new List<string>{"--user-data-dir="+profile,"--disk-cache-dir="+Path.Combine(profile,"PortableCache"),"--no-first-run","--no-default-browser-check","--disable-breakpad","--disable-background-mode"};
                if(machine) flags.Add("--disable-machine-id");
                if(encryption) flags.Add("--disable-encryption-win");
                // Diagnostic rules only, NOT a network sandbox or production updater isolation.
                // Use direct connections in online-test so proxy-side DNS does not trivially bypass the rule.
                if(smoke) {flags.Add("--no-proxy-server");flags.Add("--host-resolver-rules=MAP * ^NOTFOUND");}
                else if(test) {flags.Add("--no-proxy-server");flags.Add("--host-resolver-rules=MAP "+UpdateFeedHost+" ^NOTFOUND");}
                if(smoke) flags.AddRange(new[]{"--headless","--dump-dom","about:blank"});
                else flags.AddRange(args);
                var psi=new ProcessStartInfo(exe,String.Join(" ",flags.Select(Quote).ToArray()));
                psi.UseShellExecute=false;psi.WorkingDirectory=Path.GetDirectoryName(exe);psi.EnvironmentVariables["TEMP"]=tmp;psi.EnvironmentVariables["TMP"]=tmp;
                phase="start Compass";
                pathChars=exe.Length;
                using(var p=Process.Start(psi)) {
                    Check(p!=null,"Browser failed to start");p.WaitForExit();int code=p.ExitCode;
                    phase="shutdown scan";
                    // Require two clear scans so a closing child cannot race folder relocation.
                    int clear=0;
                    for(int attempt=0;attempt<60 && clear<2;attempt++) {clear=BrowserRunning(exe) ? 0 : clear+1; if(clear<2) Thread.Sleep(500);}
                    Check(clear==2,"Compass is still closing. Close remaining browser processes normally before moving or upgrading the package.");
                    return code;
                }
            }
        } catch(Exception e) {
            string message=e is PathTooLongException
                ? "Windows rejected a path during "+phase+". Keep Data intact. Try a shorter package location and check Data\\launcher-errors.log."
                : phase+" - "+e.Message;
            try {
                string log=Path.Combine(data,"launcher-errors.log");
                int length=pathChars;
                Safe(data,true); Safe(log);
                File.AppendAllText(log,DateTime.UtcNow.ToString("o")+" [b1r9] "+phase+" "+
                    e.GetType().Name+" 0x"+e.HResult.ToString("X8")+" lastPathChars="+length+
                    " "+e.Message.Replace('\r',' ').Replace('\n',' ')+Environment.NewLine);
            } catch {}
            if(!smoke) MessageBox.Show(message,"Compass Portable (VL)",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
