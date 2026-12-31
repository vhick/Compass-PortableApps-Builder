"""Check actual C# allowlists, package evidence and CI wiring without Windows.
The compiled behavioral checks are in OwnershipTests.cs and smoke.ps1.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import unittest
import zipfile
import test_builder as fixtures
from test_builder import b, P

CS=(P/'launcher/Launcher.cs').read_text()

def names(field):
    group=CS.split('HashSet<string> '+field+'=',1)[1].split('};',1)[0]
    return {s.casefold() for s in re.findall(r'"([^"]+)"',group)}

def pattern(field):
    raw=CS.split('Regex '+field+'=new Regex(@"',1)[1].split('"',1)[0]
    return re.compile(raw.replace(r'\z',r'\Z'),re.I if field=='ProfileName' else 0)

def excluded(path,directory):
    first,sep,tail=path.partition('/')
    if not sep:
        return first.casefold() in names('RootCaches' if directory else 'SessionFiles')
    return bool(directory and pattern('ProfileName').fullmatch(first)
                and tail.casefold() in names('BrowserCaches'))

class PolicyTests(unittest.TestCase):
    def test_scoped_cache_names(self):
        for folder in ('PortableCache','ShaderCache','GrShaderCache','GraphiteDawnCache',
                       'Default/Cache','Profile 13/GPUCache','Profile 2/Code Cache',
                       'system profile/DawnGraphiteCache','Guest Profile/DawnWebGPUCache'):
            self.assertTrue(excluded(folder,True),folder)
            self.assertFalse(excluded(folder,False),folder)
        self.assertTrue(excluded('DevToolsActivePort',False))
        self.assertFalse(excluded('DevToolsActivePort',True))

    def test_protect_storage_and_lookalikes(self):
        for path in ('Cache','Default/Service Worker/CacheStorage','Default/IndexedDB','Default/Local Storage',
                     'Default/Downloads/Cache','Profile 2/Extensions/Cache','Default/Network/Cookies',
                     'Profile Shared/Cache','Default/History','Default/Network','Default/Bookmarks',
                     'Default/Extensions','anything.tmp','My Folder/PortableCache','Default/Code Cache Backup',
                     'Profile 1/Sessions','Default/Downloads/image.crdownload','Default/SingletonCookie'):
            for directory in (True,False):
                self.assertFalse(excluded(path,directory),path)

    def test_exclusions_are_backup_only(self):
        self.assertIn('(dst!=null || measure) && ExcludeFromBackup(relative,directory)',CS)
        self.assertIn('Walk(p,null,null)',CS)
        self.assertIn('Walk(src,dst,null,inventory)',CS)
        self.assertIn('Walk(profile,null,null,null,true)',CS)
        self.assertIn('Walk(path,null,null,actual,false,items)',CS)
        self.assertIn('--disk-cache-dir="+Path.Combine(profile,"PortableCache")',CS)

    def test_names_are_disjoint_and_anchored(self):
        old='20261226.1200-'+'a'*12
        older='20261226.1200-'+'b'*32
        managed='vl-'+old
        self.assertTrue(pattern('LegacyName').fullmatch(old))
        self.assertTrue(pattern('LegacyName').fullmatch(older))
        self.assertTrue(pattern('ManagedName').fullmatch(managed))
        self.assertFalse(pattern('LegacyName').fullmatch(managed))
        self.assertFalse(pattern('ManagedName').fullmatch(old))
        for n in (old+'.partial',managed+'.partial',old+'.retiring',managed+'.sha256','Profile',
                  old+' suffix','..\\'+managed,old+'z',managed+'/Personal','vl-'+older,old+'\n'):
            self.assertFalse(pattern('ManagedName').fullmatch(n),n)
            self.assertFalse(pattern('LegacyName').fullmatch(n),n)

    def test_commit_before_retirement(self):
        body=CS.split('Func<string[],bool> review) {',2)[-1]
        calls=['CheckSpace(backups','CopyVerified(profile,partial)','Walk(partial,null,null,checkedCopy)',
               'Receipt(name,checkedCopy)==receipt','Directory.Move(IoPath(partial)','WriteOnce(target+',
               'ReadReceipt(target)==receipt','committed=name','phase="record version and flags"',
               'if(committed!=null) RetireOlder(']
        indices=[body.index(c) for c in calls]
        self.assertEqual(indices,sorted(indices))
        self.assertIn('version || oldMode!=variant || legacy.Length>0',body)

    def test_pruning_is_scoped_and_nonrecursive(self):
        pruning=CS.split('static void RetireOne(',1)[1].split('static void RetireOlder(',1)[0]
        self.assertIn('Path.Combine(data,"Checkpoints")',pruning)
        self.assertIn('!String.Equals(name,current,StringComparison.OrdinalIgnoreCase)',pruning)
        self.assertIn('LegacyName.IsMatch(name) : ManagedName.IsMatch(name)',pruning)
        self.assertLess(pruning.index('stamp==Receipt(name,actual)'),pruning.index('Directory.Move('))
        self.assertIn('Safe(item,true)',pruning)
        self.assertIn('FileAttributes.ReparsePoint',CS)
        self.assertNotIn('profile,',pruning)
        self.assertTrue(all(call.endswith(',false') for call in re.findall(r'Directory\.Delete\((.*)\);',CS)))
        self.assertNotIn('Directory.Delete(',CS.replace(pruning,''))
        self.assertNotIn('File.Delete(',CS.replace(pruning,''))

    def test_legacy_requires_evidence_and_choice(self):
        self.assertIn('versions.Contains(match.Groups[1].Value)',CS)
        self.assertIn('if(HasProfileFiles(entry)) names.Add(name)',CS)
        self.assertIn('if(review(names.ToArray())) return names.ToArray()',CS)
        self.assertIn('MessageBoxDefaultButton.Button2',CS)
        self.assertIn('if(smoke || !Environment.UserInteractive) return false',CS)
        self.assertIn('if(Safe(keep).HasValue || !HasProfileFiles(profile))',CS)
        self.assertIn('if(name==current || (!legacy && !ManagedName.IsMatch(name))) continue;',CS)

    def test_rotation_evidence_is_mandatory(self):
        for key,bad in (('checkpoint_rotation',False),('checkpoint_rotation','true'),
                        ('portable_cache_excluded',1),('managed_backups_retained',True),
                        ('managed_backups_retained',2),('managed_backups_retained',None)):
            with self.subTest(key=key,bad=bad),self.assertRaisesRegex(RuntimeError,'CHECKPOINT_ROTATION_MISSING'):
                smoke=dict(long_profile_path_chars=380,checkpoint_rotation=True,portable_cache_excluded=True,managed_backups_retained=1)
                smoke[key]=bad
                b.require_long_smoke(smoke)

    def test_installer_only_rejects_unproven_zip(self):
        with TemporaryDirectory() as tmp:
            old=Path(tmp)/'ok.zip'
            bad=Path(tmp)/'no-proof.zip'
            fixtures.ZipTests().fixture(old)
            with zipfile.ZipFile(old) as source,zipfile.ZipFile(bad,'w') as output:
                for f in source.infolist():
                    raw=source.read(f.filename)
                    if f.filename.endswith('build-record.json'):
                        record=json.loads(raw)
                        del record['smoke']['checkpoint_rotation']
                        raw=json.dumps(record).encode()
                    output.writestr(f,raw)
            with self.assertRaisesRegex(RuntimeError,'CHECKPOINT_ROTATION_MISSING'):
                b.verify_zip(bad)

    def test_windows_checks_run_on_selected_build(self):
        smoke=(P/'scripts/smoke.ps1').read_text()
        tests=(P/'tests/OwnershipTests.cs').read_text()
        self.assertIn('TestRetention(profile,backups,completed[0])',tests)
        self.assertIn('Changed backup retired',tests)
        self.assertIn('Declining legacy consolidation must be remembered',tests)
        self.assertIn('RequireSpace(50000000,1000UL)',tests)
        self.assertEqual(smoke.count('Run-Smoke $relocated'),3)
        self.assertLess(smoke.index('Repeat launch duplicated a checkpoint'),smoke.index('checkpoint_rotation=$true'))
        self.assertIn('Unnecessary cache in backup',smoke)
        self.assertIn('$first=Verify-Backup $stateBefore',smoke)
        self.assertIn('$second=Verify-Backup $stateBefore',smoke)
        self.assertIn('AssemblyTitle("Compass Portable (VL) Launcher '+b.C['revision']+'")',CS)
