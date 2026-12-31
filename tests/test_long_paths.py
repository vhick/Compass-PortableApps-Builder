"""Offline build-contract tests. Actual path I/O is covered by Windows preflight and smoke."""
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
import json
import unittest
import zipfile
import test_builder as fixtures
from test_builder import b, P


class LongPathTests(unittest.TestCase):
    def test_reproduces_old_backup_length_problem(self):
        data=PureWindowsPath(r'D:\PortableApps\CompassPortable.vl\Data')
        file=PureWindowsPath('Default','Extensions','a'*32,'1.0.0_0','assets','b'*100,'settings.json')
        src=data/'Profile'/file
        dst=data/'Checkpoints'/('20261201.2033-'+'c'*32+'.partial')/file
        self.assertLess(len(str(src)),260)
        self.assertGreaterEqual(len(str(dst)),260)

    def test_extended_io_separate_from_command_line(self):
        cs=(P/'launcher/Launcher.cs').read_text()
        self.assertIn('TargetFramework(".NETFramework,Version=v4.8")',cs)
        self.assertIn('Walk(p,null,null)',cs)
        self.assertIn('Walk(src,dst,null,inventory)',cs)
        self.assertIn('Walk(appRoot,null,names)',cs)
        self.assertIn('IoPath(source)',cs)
        self.assertIn('IoPath(target)',cs)
        self.assertIn('Safe(item,true)',cs)
        self.assertIn('FileAttributes.ReparsePoint',cs)
        self.assertIn('File.Copy(item,dest,false)',cs)
        self.assertIn('string digest=Hash(item)',cs)
        self.assertIn('digest==Hash(dest)',cs)
        self.assertIn('Directory.Move(IoPath(partial)',cs)
        self.assertIn('"--user-data-dir="+profile',cs)
        self.assertNotIn('IoPath(',cs.split('var flags=new List<string>',1)[1].split('using(var p=Process.Start',1)[0])
        self.assertNotIn('LongPathsEnabled',cs)
        outside=cs.split('static void RetireOne(')[0]+cs.split('static void RetireOlder(')[1]
        self.assertNotIn('Directory.Delete(',outside)
        self.assertNotIn('File.Delete(',outside)

    def test_metadata_after_verified_backup(self):
        cs=(P/'launcher/Launcher.cs').read_text()
        self.assertLess(cs.index('CopyVerified(profile,partial)'),cs.index('Directory.Move(IoPath(partial)'))
        self.assertLess(cs.index('Directory.Move(IoPath(partial)'),cs.index('WriteOnce(target+'))
        self.assertIn('lastPathChars=',cs)
        self.assertIn('profile backup and verification',cs)

    def test_long_smoke_required(self):
        b.require_long_smoke({'long_profile_path_chars':381,'managed_backups_retained':1,'checkpoint_rotation':True,'portable_cache_excluded':True})
        for invalid in (None,True,0,259,300,'401',32767):
            with self.subTest(invalid=invalid),self.assertRaisesRegex(RuntimeError,'LONG_PROFILE_SMOKE_MISSING'):
                b.require_long_smoke({'long_profile_path_chars':invalid})
        with TemporaryDirectory() as d:
            p=Path(d)/'valid.zip'
            q=Path(d)/'missing.zip'
            fixtures.ZipTests().fixture(p)
            with zipfile.ZipFile(p) as src, zipfile.ZipFile(q,'w') as dst:
                for item in src.infolist():
                    raw=src.read(item.filename)
                    if item.filename.endswith('build-record.json'):
                        r=json.loads(raw)
                        del r['smoke']['long_profile_path_chars']
                        raw=json.dumps(r).encode()
                    dst.writestr(item,raw)
            with self.assertRaisesRegex(RuntimeError,'LONG_PROFILE_SMOKE_MISSING'):
                b.verify_zip(q)

    def test_both_windows_checks_wired(self):
        pre=(P/'tests/OwnershipTests.cs').read_text()
        smoke=(P/'scripts/smoke.ps1').read_text()
        self.assertIn('Launcher.TreeSafe(profile)',pre)
        self.assertIn('deep.Length-4>300',pre)
        self.assertIn('Locked deep file was silently skipped',pre)
        self.assertIn('RequireCopy(backup)',pre)
        self.assertLess(smoke.index('Move-Item -LiteralPath $test'),smoke.index('[IO.File]::WriteAllText($deepMarker'))
        self.assertLess(smoke.index('[IO.File]::WriteAllText($deepMarker'),smoke.index('Run-Smoke $relocated'))
        self.assertLess(smoke.index('Run-Smoke $relocated'),smoke.index('[IO.File]::ReadAllText($deepMarker'))
        self.assertIn('long_profile_path_chars=$longDir.Length',smoke)

    def test_updater_control_hints_are_review_only(self):
        self.assertEqual(b.updater_review(b'StartWinUpdater();',b'command.AppendSwitch("do-not-launch-chrome");'),{})
        self.assertEqual(b.updater_review(b'// HasSwitch(x)\nif (cmd.HasSwitch(x)) return;',
                                         b'if (prefs.GetBoolean(kAutomaticUpdates)) Check();'),
                         {'start_updater.cc':[2],'win_updater.cc':[1]})
        self.assertEqual(b.updater_review(b'',b'const char kName[] = "manual-updates";'),
                         {'win_updater.cc':[1]})
        self.assertIn('else if(test) {flags.Add("--no-proxy-server");flags.Add("--host-resolver-rules=MAP "+UpdateFeedHost+" ^NOTFOUND");}',
                      (P/'launcher/Launcher.cs').read_text())
