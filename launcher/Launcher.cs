// Independent Compass PortableApps launcher. No injection or host cleanup.
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Diagnostics;
using System.Threading;
using System.Security.Cryptography;
using System.Windows.Forms;
using System.Management;
using System.Collections.Generic;
using System.Globalization;
using System.Runtime.InteropServices;

internal static class Launcher {
    static string root = AppDomain.CurrentDomain.BaseDirectory;
    static string data = Path.Combine(root,"Data");
    static string profile = Path.Combine(data,"Profile");
    static string state = data;
    static bool smoke;
    const string UpdateFeedHost = "updates.compassbrowser.org";
    static void Check(bool ok,string message) { if(!ok) throw new InvalidOperationException(message); }
    static void Safe(string p) {
        if(File.Exists(p)||Directory.Exists(p)) Check((File.GetAttributes(p)&FileAttributes.ReparsePoint)==0,"Reparse point not supported: "+p);
    }
    static void TreeSafe(string p) {
        Safe(p); if(!Directory.Exists(p)) return;
        foreach(string f in Directory.GetFiles(p)) Safe(f);
        foreach(string d in Directory.GetDirectories(p)) TreeSafe(d);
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
        Safe(src); Check(!Directory.Exists(dst),"Checkpoint target exists"); Directory.CreateDirectory(dst);
        foreach(string f in Directory.GetFiles(src)) {
            Safe(f); string t=Path.Combine(dst,Path.GetFileName(f)); File.Copy(f,t,false); Check(Hash(f)==Hash(t),"Checkpoint verification failed: "+f);
        }
        foreach(string d in Directory.GetDirectories(src)) CopyVerified(d,Path.Combine(dst,Path.GetFileName(d)));
    }
    static long VersionNumber(string s) { DateTime d; Check(DateTime.TryParseExact(s,"yyyyMMdd.HHmm",CultureInfo.InvariantCulture,DateTimeStyles.None,out d),"Invalid Compass version: "+s); return d.Ticks; }
    static void Checkpoint(string version) {
        string ledger=Path.Combine(state,"Versions"); Safe(ledger); Directory.CreateDirectory(ledger);
        string[] markers=Directory.GetFiles(ledger,"*.started");
        foreach(string marker in markers) { Safe(marker); Check(File.ReadAllText(marker)==Path.GetFileNameWithoutExtension(marker),"Incomplete version marker; restore a verified backup before proceeding."); }
        string previous=markers.Select(x=>Path.GetFileNameWithoutExtension(x)).OrderByDescending(VersionNumber).FirstOrDefault();
        if(previous!=null) {
            Check(VersionNumber(version)>=VersionNumber(previous),"Downgrade refused. Restore a matching pre-upgrade Data backup into a separate copy.");
            if(previous==version) return;
            if(Directory.Exists(profile)) {
                string backups=Path.Combine(state,"Checkpoints"); Safe(backups); Directory.CreateDirectory(backups);
                string name=previous+"-"+Guid.NewGuid().ToString("N"); string partial=Path.Combine(backups,name+".partial");
                CopyVerified(profile,partial); Directory.Move(partial,Path.Combine(backups,name));
            }
        } else Check(!Directory.Exists(profile)||!Directory.EnumerateFileSystemEntries(profile).Any(),"Existing untracked profile. Back it up and use the documented manual migration procedure.");
        using(FileStream f=new FileStream(Path.Combine(ledger,version+".started"),FileMode.CreateNew,FileAccess.Write,FileShare.None)) { byte[] b=Encoding.ASCII.GetBytes(version);f.Write(b,0,b.Length);f.Flush(true); }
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
    // WMI is a snapshot: an exiting Chromium child can have a null image path.
    // Recheck its PID with a read-only native handle and retry transient uncertainty.
    // Unknown live candidates still fail closed; do not simply ignore null paths.
    static bool BrowserRunning(string exe,string phase) {
        string appRoot=Path.GetFullPath(Path.Combine(root,"App","Compass"));
        string prefix=appRoot.TrimEnd('\\')+"\\";
        var names=new HashSet<string>(Directory.GetFiles(appRoot,"*.exe",SearchOption.AllDirectories).Select(Path.GetFileName),StringComparer.OrdinalIgnoreCase);
        names.Add(Path.GetFileName(exe));
        for(int attempt=0;attempt<8;attempt++) {
            var unknown=new List<string>();
            using(var search=new ManagementObjectSearcher("SELECT ProcessId,ExecutablePath,Name FROM Win32_Process")) using(var rows=search.Get()) {
                foreach(ManagementObject row in rows) using(row) {
                    string wmiPath=row["ExecutablePath"] as string, name=row["Name"] as string;
                    if(!IsOwnedPath(wmiPath,prefix) && !(String.IsNullOrEmpty(wmiPath) && names.Contains(name))) continue;
                    uint pid=Convert.ToUInt32(row["ProcessId"]); string path,detail;
                    ProbeState status=ProbeProcess(pid,out path,out detail);
                    if(status==ProbeState.Exited) continue;
                    if(status==ProbeState.KnownPath) {if(IsOwnedPath(path,prefix)) return true;continue;}
                    // Even if WMI had a path, an inaccessible live PID must not be treated as absent.
                    unknown.Add("PID "+pid+" ("+name+", "+detail+")");
                }
            }
            if(unknown.Count==0) return false;
            if(attempt==7) throw new InvalidOperationException("PROCESS_OWNERSHIP_UNRESOLVED ["+phase+"]: "+String.Join("; ",unknown.ToArray())+". Close the identified process normally and retry; no process was terminated.");
            Thread.Sleep(500);
        }
        throw new InvalidOperationException("Unexpected process ownership state");
    }
    static bool Allowed(string a) {
        if(a=="--new-window"||a=="--incognito"||a=="about:blank"||a=="chrome://version"||a=="chrome://credits") return true;
        Uri u; return Uri.TryCreate(a,UriKind.Absolute,out u) && (u.Scheme=="http"||u.Scheme=="https"||u.Scheme=="file");
    }
    [STAThread] static int Main(string[] args) {
        smoke=args.Length==1 && args[0]=="--portable-smoke";
        try {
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
            bool experimental=machine||encryption;
            foreach(string a in args) if(!smoke) Check(Allowed(a),"Unsupported argument (portable/security settings cannot be overridden): "+a);
            string lockPath=Path.Combine(data,"launcher.lock"); Safe(lockPath);
            using(var guard=new FileStream(lockPath,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)) {
                Check(!BrowserRunning(exe,"before-launch"),"Close the browser from this portable folder before launching again.");
                TreeSafe(data);
                // Reuse the same acknowledgement for the same upstream version and mitigation.
                if(test&&!smoke) {
                    string consent=Path.Combine(data,"online-test-b1r3-"+info[0]+".accepted");
                    // Keep b1r3 acknowledgement filename: mitigation and risk are unchanged.
                    Safe(consent);
                    if(File.Exists(consent)) Check(File.ReadAllText(consent)=="Experimental online test accepted\n","Invalid test acknowledgement; close Compass and review Data.");
                    else {
                        if(MessageBox.Show("Validation candidate (not production-approved). The built-in installer updater is still enabled; the feed restriction is not guaranteed. Use a disposable profile, no real credentials and a direct connection. Continue testing?","Compass Portable (VL) - Test",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return 2;
                        using(var marker=new FileStream(consent,FileMode.CreateNew,FileAccess.Write,FileShare.None)) { byte[] accepted=Encoding.ASCII.GetBytes("Experimental online test accepted\n");marker.Write(accepted,0,accepted.Length);marker.Flush(true); }
                    }
                }
                // Never open the default or another variant's profile with different optional flags.
                if(experimental) {
                    string parent=Path.Combine(data,"ExperimentalProfiles"); Safe(parent);
                    state=Path.Combine(parent,variant); Safe(state); Directory.CreateDirectory(state);
                    profile=Path.Combine(state,"Profile");
                    string acceptance=Path.Combine(state,"experimental-flags.accepted"); Safe(acceptance);
                    if(!smoke && !File.Exists(acceptance)) {
                        if(MessageBox.Show("Experimental flags: "+variant+". Compass support is unverified. Encryption may be weakened. This separate profile is for disposable testing only; never sign in or store real credentials. Continue?","Compass Portable (VL) - Experimental flags",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return 2;
                        using(var f=new FileStream(acceptance,FileMode.CreateNew,FileAccess.Write,FileShare.None)) { byte[] b=Encoding.ASCII.GetBytes(variant);f.Write(b,0,b.Length);f.Flush(true); }
                    }
                    if(File.Exists(acceptance)) Check(File.ReadAllText(acceptance)==variant,"Invalid experimental flag acknowledgement");
                }
                Checkpoint(info[0]); Directory.CreateDirectory(profile);
                string tmp=Path.Combine(state,"Runtime");Directory.CreateDirectory(tmp);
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
                using(var p=Process.Start(psi)) {
                    Check(p!=null,"Browser failed to start");p.WaitForExit();int code=p.ExitCode;
                    // Require two clear scans so a closing child cannot race folder relocation.
                    int clear=0;
                    while(clear<2) {clear=BrowserRunning(exe,"after-browser-exit") ? 0 : clear+1; if(clear<2) Thread.Sleep(500);}
                    return code;
                }
            }
        } catch(Exception e) {
            if(!smoke) MessageBox.Show(e.Message,"Compass Portable (VL)",MessageBoxButtons.OK,MessageBoxIcon.Error);
            try {if(Directory.Exists(data)) File.AppendAllText(Path.Combine(data,"launcher-errors.log"),DateTime.UtcNow.ToString("o")+" "+e.Message+Environment.NewLine);}catch{}
            return 1;
        }
    }
}
