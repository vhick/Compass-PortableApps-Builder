import importlib.util, json, pathlib, struct, tempfile, unittest, zipfile, hashlib
P=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',P/'scripts/build.py'); b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

def release(v, prerelease=False, name=None):
    return {'tag_name':'v'+v,'draft':False,'prerelease':prerelease,'assets':[{'name':name or 'CompassSetup-'+v+'.exe'}]}

def fake_pe():
    # Synthetic header for static fixture only, never a distributable executable.
    h=bytearray(128);h[:2]=b'MZ';struct.pack_into('<I',h,60,64);h[64:70]=b'PE\0\0\x64\x86';return bytes(h)

class ResolverTests(unittest.TestCase):
    def test_version_order_not_publication_order(self):
        r,a=b.select_release([release('20261201.2033'),release('20261213.2001',True),release('20261202.0100')]);self.assertEqual(r['tag_name'],'v20261202.0100')
    def test_arm_excluded(self):
        r,a=b.select_release([release('20261201.2033'),release('20261202.0100',name='CompassSetup-20261202.0100-arm64.exe')]);self.assertEqual(r['tag_name'],'v20261201.2033')
    def test_no_prerelease_fallback(self):
        with self.assertRaisesRegex(RuntimeError,'NO_STABLE'):b.select_release([release('20261213.2001',True)])
    def test_unknown_version_fails(self):
        with self.assertRaisesRegex(RuntimeError,'SCHEME_CHANGED'):b.select_release([release('1.0.0')])
    def test_ambiguous_asset(self):
        r=release('20261201.2033');r['assets'].append({'name':'CompassSetup-20261201.2033-x64.exe'})
        with self.assertRaisesRegex(RuntimeError,'AMBIGUOUS'):b.select_release([r])
    def test_package_version(self):self.assertEqual(b.package_version('20261201.2033'),'2026.1201.2033.12')
    def test_invalid_date(self):
        with self.assertRaises(ValueError):b.version('20261301.2033')
    def test_archive_path_guard(self):
        for path in ('../outside','a/../b','C:/root','/root','a/CON.txt','a/x:stream','a/foo.','a\\..\\b','a//b'):
            with self.subTest(path=path),self.assertRaises(RuntimeError):b.safe_member(path)
        self.assertEqual(b.safe_member('Chrome-bin/159.0.1.1/chrome.dll'),'Chrome-bin/159.0.1.1/chrome.dll')

class ZipTests(unittest.TestCase):
    def fixture(self, p, change=False, data=False, wrongroot=False, variant="m0e0"):
        files={'CompassPortable.exe':fake_pe(),'App/Compass/compass.exe':fake_pe(),'App/AppInfo/appinfo.ini':b'[Details]\nAppID=CompassPortable.vl\n[Control]\nStart=CompassPortable.exe\n[Version]\nPackageVersion=2026.1201.2033.12\n','help.html':b'<!doctype html><html><body>Test</body></html>','App/portable-build.txt':b'20261201.2033\nApp/Compass/compass.exe\nonline-test\nm0e0\n'}
        r={'app_id':b.C['app_id'],'mode':'PORTABLEAPPS','revision':b.C['revision'],'packager':b.C['packager'],'publisher':b.C['publisher'],'package_version':'2026.1201.2033.12','version':'20261201.2033','smoke':{'passed':True,'flag_variant':'m0e0','long_profile_path_chars':384,'checkpoint_rotation':True,'portable_cache_excluded':True,'managed_backups_retained':1},'optional_flags':{'disable_machine_id':False,'disable_encryption_win':False},'optional_flag_support':'unverified; binary literals are diagnostic only','optional_flag_evidence':{k:'literal-not-found-support-unverified' for k in b.FLAG_NAMES},'exe':'App/Compass/compass.exe','asset_sha256':'a'*64,'commit':'b'*40,'builder_files_sha256':'c'*64,'updater_mode':'online-test','update_feed_host':b.C['update_feed_host'],'7zip_sha256':'d'*64,'toolchain':{'compiler_sha256':'e'*64,'python':'Python test','runner':'test'},'files':{k:hashlib.sha256(v).hexdigest() for k,v in files.items()}}
        r['optional_flags']={'disable_machine_id':variant[1]=='1','disable_encryption_win':variant[3]=='1'}
        r['smoke']['flag_variant']=variant
        files['App/portable-build.txt']=('\n'.join(b.launcher_lines(r))+'\n').encode('ascii')
        r['files']={k:hashlib.sha256(v).hexdigest() for k,v in files.items()}
        r['build_id']=b.build_id(r);root='Native/' if wrongroot else b.C['app_id']+'/'
        with zipfile.ZipFile(p,'w') as z:
            for k,v in files.items():z.writestr(root+k,v+b'altered' if change and k=='help.html' else v)
            z.writestr(root+'Other/Source/build-record.json',json.dumps(r));z.writestr(root+'Data/','')
            if data:z.writestr(root+'Data/private.txt','user data')
        return r
    def test_zip_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip';r=self.fixture(p);self.assertEqual(b.verify_zip(p),r)
    def test_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip';self.fixture(p,change=True)
            with self.assertRaisesRegex(RuntimeError,'checksum mismatch'):b.verify_zip(p)
    def test_user_data_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip';self.fixture(p,data=True)
            with self.assertRaisesRegex(RuntimeError,'user Data'):b.verify_zip(p)
    def test_native_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip';self.fixture(p,wrongroot=True)
            with self.assertRaisesRegex(RuntimeError,'Wrong root'):b.verify_zip(p)
    def test_build_fingerprint_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=self.fixture(pathlib.Path(tmp)/'test.zip');r['toolchain']['compiler_sha256']='f'*64;self.assertNotEqual(r['build_id'],b.build_id(r))

class WorkflowTests(unittest.TestCase):
    def test_mode_and_pins(self):
        for f in (P/'.github/workflows').glob('*.yml'):
            s=f.read_text();self.assertIn('options: [custom-nsis, official, both]',s);self.assertNotIn('portability_mode:',s)
            self.assertEqual(s.count('vhick/Portable-Package-Builder@'+b.C['packager']['commit']),2)
            self.assertEqual(s.count('vhick/portable-release-publisher@'+b.C['publisher']['commit']),2)
            self.assertIn('dry-run: \'true\'',s);self.assertIn('source-dir: work/CompassPortable.vl',s)
    def test_installer_only_has_no_compile(self):
        s=(P/'.github/workflows/installer-only.yml').read_text();self.assertNotIn('compile.ps1',s);self.assertIn('scripts/build.py reuse',s)

class LauncherRegressionTests(unittest.TestCase):
    def test_absolute_native_compiler_source(self):
        script=(P/'scripts/compile.ps1').read_text()
        self.assertTrue((P/'launcher/Launcher.cs').is_file())
        self.assertIn("$source=(Resolve-Path -LiteralPath $sourceCandidate).ProviderPath",script)
        self.assertIn('$compileArgs=$commonArgs+@("/win32icon:$ico","/out:$launcher",$source)',script)
        self.assertIn('& $csc @compileArgs',script)
        self.assertIn('LAUNCHER_SOURCE_MISSING',script)
    def test_compiler_preflight_before_download(self):
        workflow=(P/'.github/workflows/build.yml').read_text()
        self.assertLess(workflow.index('./scripts/compile.ps1 -PreflightOnly'),workflow.index('scripts/build.py stage'))
        self.assertIn('LAUNCHER_PREFLIGHT_COMPILE_FAILED',(P/'scripts/compile.ps1').read_text())
    def test_browser_launch_flags(self):
        source=(P/'launcher/Launcher.cs').read_text()
        flags=source.split('var flags=new List<string>{',1)[1].split('};',1)[0]
        for switch in ('--no-default-browser-check','--disable-breakpad'):
            self.assertEqual(flags.count('"'+switch+'"'),1)
        for switch in ('--disable-machine-id','--disable-encryption-win','--disable-encryption','--no-sandbox'):
            self.assertNotIn('"'+switch+'"',flags)

class OnlineModeTests(unittest.TestCase):
    def test_no_network_adapter_gate(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertNotIn('GetIsNetworkAvailable',source)
        self.assertNotIn('offline-test',source)
        self.assertNotIn('online-test-b1r3-',source)
        self.assertNotIn('MessageBoxDefaultButton.Button2',source.split('[STAThread]')[1])
    def test_smoke_and_online_rules_separate(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertIn('if(smoke) {flags.Add("--no-proxy-server");flags.Add("--host-resolver-rules=MAP * ^NOTFOUND");}',source)
        self.assertIn('else if(test) {flags.Add("--no-proxy-server");flags.Add("--host-resolver-rules=MAP "+UpdateFeedHost+" ^NOTFOUND");}',source)
        self.assertIn('const string UpdateFeedHost = "'+b.C['update_feed_host']+'";',source)
    def test_feed_change_fails_closed(self):
        h=b'inline constexpr char kUpdateServer[] = "https://updates.compassbrowser.org";'
        m=b'ChannelManifestUrl kUpdateServer'; u=b'ChannelManifestUrl( shared_url_loader_factory()'
        b.check_update_feed(h,m,u)
        for hh,mm,uu in ((h.replace(b'updates.',b'new.'),m,u),(h,b'',u),(h,m,b'')):
            with self.assertRaisesRegex(RuntimeError,'UPDATER_FEED_CHANGED'): b.check_update_feed(hh,mm,uu)
    def test_candidate_release_plan(self):
        from unittest.mock import patch
        r={'updater_mode':'online-test','version':'20261201.2033','revision':'b1r12','optional_flags':{'disable_machine_id':False,'disable_encryption_win':False}}
        with patch.dict(b.os.environ,{'REQUEST_PRUNE':'false'}):
            plan=b.release_plan(r,'both')
            self.assertEqual(plan['tag'],'portable-rc-m0e0-portableapps-both-full-v20261201.2033-b1r12')
            self.assertEqual(plan['prune'],'false')
            self.assertTrue(plan['title'].endswith(' - Validation build'))
            self.assertIn('-installer-only-v',b.release_plan(r,'official',True)['tag'])
    def test_visibility_independent_release(self):
        from unittest.mock import patch
        r={'updater_mode':'online-test','version':'20261201.2033','revision':'b1r12','optional_flags':{'disable_machine_id':True,'disable_encryption_win':True}}
        # No visibility lookup even when the API is unavailable.
        with patch.dict(b.os.environ,{'REQUEST_PRUNE':'true'}),patch.object(b,'api',side_effect=AssertionError('Unexpected visibility lookup')) as api:
            for repo in ('public/repo','private/repo',''):
                with patch.dict(b.os.environ,{'GITHUB_REPOSITORY':repo}):
                    self.assertEqual(b.release_plan(r,'both')['prune'],'true')
            api.assert_not_called()
    def test_candidate_prune_scope(self):
        from unittest.mock import patch
        import itertools
        prefixes=[]; tags=[]
        with patch.dict(b.os.environ,{'REQUEST_PRUNE':'true'}):
            for m,e,engine,rebuild in itertools.product((False,True),(False,True),('custom-nsis','official','both'),(False,True)):
                r={'updater_mode':'online-test','version':'20261201.2033','revision':'b1r12','optional_flags':{'disable_machine_id':m,'disable_encryption_win':e}}
                plan=b.release_plan(r,engine,rebuild); prefixes.append(plan['prefix']); tags.append(plan['tag'])
                self.assertEqual(plan['prune'],'true')
                newer=dict(r,version='20261202.2033',revision='b1r12')
                self.assertTrue(b.release_plan(newer,engine,rebuild)['tag'].startswith(plan['prefix']))
            for i,prefix in enumerate(prefixes):
                self.assertEqual([t for t in tags if t.startswith(prefix)],[tags[i]])
                self.assertFalse('portable-rc-v20261201.2033-b1r5-m1e1-portableapps-both'.startswith(prefix))
                self.assertFalse('portable-v20261201.2033-b1r5-m0e0-portableapps-both'.startswith(prefix))
    def test_invalid_prune_rejected(self):
        from unittest.mock import patch
        r={'updater_mode':'online-test','version':'20261201.2033','revision':'b1r12','optional_flags':{'disable_machine_id':False,'disable_encryption_win':False}}
        with patch.dict(b.os.environ,{'REQUEST_PRUNE':'yes'}),self.assertRaisesRegex(RuntimeError,'Invalid prune'): b.release_plan(r,'both')
    def test_production_prefix_distinct(self):
        from unittest.mock import patch
        r={'updater_mode':'source-disabled','version':'20261201.2033','revision':'b1r12','optional_flags':{'disable_machine_id':False,'disable_encryption_win':False}}
        with patch.dict(b.os.environ,{'REQUEST_PRUNE':'true'}):
            prod=b.release_plan(r,'both'); rc=b.release_plan(dict(r,updater_mode='online-test'),'both')
            self.assertFalse(prod['tag'].startswith(rc['prefix']))
            self.assertFalse(rc['tag'].startswith(prod['prefix']))
    def test_production_requires_acceptance(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp); (target/'build-record.json').write_text(json.dumps({'updater_mode':'source-disabled','version':'20261201.2033','revision':'b1r12','optional_flags':{'disable_machine_id':False,'disable_encryption_win':False},'build_id':'fixture'})); (target/'output-set.json').write_text(json.dumps({'complete':True,'engine':'custom-nsis','build_id':'fixture'}))
            with patch.object(b,'ROOT',target),patch.object(b,'DIST',target),self.assertRaisesRegex(RuntimeError,'PRODUCTION_BLOCKED'): b.publish_gate('custom-nsis')
    def test_release_gate_rejects_incomplete(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp); (target/'build-record.json').write_text(json.dumps({'updater_mode':'online-test','build_id':'fixture'})); (target/'output-set.json').write_text(json.dumps({'complete':False}))
            with patch.object(b,'DIST',target),self.assertRaisesRegex(RuntimeError,'Incomplete'): b.publish_gate('custom-nsis')
    def test_release_gate_outputs_candidate_plan(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp); (target/'build-record.json').write_text(json.dumps({'updater_mode':'online-test','version':'20261201.2033','revision':'b1r12','optional_flags':{'disable_machine_id':False,'disable_encryption_win':False},'build_id':'fixture'})); (target/'output-set.json').write_text(json.dumps({'complete':True,'engine':'both','build_id':'fixture'})); out=target/'outputs'
            with patch.object(b,'DIST',target),patch.dict(b.os.environ,{'GITHUB_REPOSITORY':'owner/repo','REQUEST_PRUNE':'false','GITHUB_OUTPUT':str(out)}),patch.object(b,'api',return_value={'private':True}),patch.object(b,'check_release_absent') as absent:
                b.publish_gate('both'); absent.assert_called_once_with('portable-rc-m0e0-portableapps-both-full-v20261201.2033-b1r12')
            self.assertIn('prefix=portable-rc-m0e0-portableapps-both-full-v',out.read_text()); self.assertIn('prune=false',out.read_text())
    def test_published_checksum_formats(self):
        h='a'*64
        for sep in (' ','  ','\t'): self.assertEqual(b.published_checksum(h+sep+'file.zip\n','file.zip'),h)
        for text in ('',h+' other-file.zip',h+' file.zip\n'+h+' file.zip'):
            with self.assertRaisesRegex(RuntimeError,'missing/ambiguous'): b.published_checksum(text,'file.zip')
    def test_workflow_publish_uses_validated_plan(self):
        for f in (P/'.github/workflows').glob('*.yml'):
            s=f.read_text();self.assertIn('REQUEST_PRUNE: ${{ inputs.prune }}',s);self.assertIn('tag-prefix: ${{ steps.gate.outputs.prefix }}',s);self.assertIn('prune: ${{ steps.gate.outputs.prune }}',s);self.assertEqual(s.count('package-revision: b1r12'),2)
        self.assertIn('(rc|prod)',(P/'scripts/retrieve.ps1').read_text()); self.assertIn('-full-v',(P/'scripts/retrieve.ps1').read_text())
    def test_warning_not_suppressed(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertNotIn('--test-type',source);self.assertNotIn('--enable-automation',source);self.assertNotIn('--disable-infobars',source)
        self.assertEqual(source.count('MessageBoxButtons.YesNo'),1)
        self.assertIn('MessageBoxButtons.YesNo',source.split('static bool ReviewLegacy(')[1].split('static void Warn')[0])
    def test_metadata_mode_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip'; ZipTests().fixture(p)
            q=pathlib.Path(tmp)/'changed.zip'
            with zipfile.ZipFile(p) as src, zipfile.ZipFile(q,'w') as dst:
                for i in src.infolist():
                    raw=src.read(i.filename)
                    if i.filename.endswith('portable-build.txt'): raw=raw.replace(b'online-test',b'source-disabled')
                    dst.writestr(i,raw)
            with self.assertRaisesRegex(RuntimeError,'Launcher metadata mismatch'): b.verify_zip(q)

class OptionalFlagTests(unittest.TestCase):
    def test_default_and_independent_boolean_inputs(self):
        from unittest.mock import patch
        for m in (False,True):
            for e in (False,True):
                with patch.dict(b.os.environ,{'REQUEST_MACHINE_ID':str(m).lower(),'REQUEST_ENCRYPTION_WIN':str(e).lower()},clear=True):
                    self.assertEqual(b.selected_flags(),{'disable_machine_id':m,'disable_encryption_win':e})
        with patch.dict(b.os.environ,{},clear=True): self.assertEqual(b.flag_variant({'optional_flags':b.selected_flags()}),'m0e0')
        with patch.dict(b.os.environ,{'REQUEST_MACHINE_ID':'yes'},clear=True),self.assertRaisesRegex(RuntimeError,'Invalid Boolean'): b.selected_flags()
    def test_all_variants_zip_and_build_identity(self):
        ids=set(); paths=set()
        with tempfile.TemporaryDirectory() as tmp:
            for v in ('m0e0','m1e0','m0e1','m1e1'):
                p=pathlib.Path(tmp)/(v+'.zip'); r=ZipTests().fixture(p,variant=v)
                self.assertEqual(b.verify_zip(p),r); self.assertEqual(b.flag_variant(r),v)
                ids.add(r['build_id']); paths.add(b.profile_path(r))
        self.assertEqual(len(ids),4);self.assertEqual(paths,{'Data/Profile'})
    def test_invalid_manifest_selection(self):
        for opts in ({},{'disable_machine_id':'false','disable_encryption_win':False},{'disable_machine_id':0,'disable_encryption_win':False},{'disable_machine_id':False,'disable_encryption_win':False,'extra':True}):
            with self.assertRaisesRegex(RuntimeError,'Invalid optional flag'): b.flag_variant({'optional_flags':opts})
    def test_binary_evidence_is_not_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);(root/'chrome.dll').write_bytes(b'disable-machine-id\0'+b'extra')
            (root/'not-browser.txt').write_bytes(b'disable-encryption-win\0')
            evidence=b.optional_flag_evidence(root)
            self.assertEqual(evidence['disable_machine_id'],'literal-present-not-verified')
            self.assertEqual(evidence['disable_encryption_win'],'literal-not-found-support-unverified')
    def test_variant_release_tags_distinct_and_candidate(self):
        from unittest.mock import patch
        tags=set()
        with tempfile.TemporaryDirectory() as tmp,patch.dict(b.os.environ,{'GITHUB_REPOSITORY':'owner/repo','REQUEST_PRUNE':'false'}),patch.object(b,'api',return_value={'private':True}):
            for v in ('m0e0','m1e0','m0e1','m1e1'):
                r=ZipTests().fixture(pathlib.Path(tmp)/(v+'.zip'),variant=v)
                tags.add(b.release_plan(r,'both')['tag']); self.assertIn(v,b.release_plan(r,'both',True)['tag'])
                if v!='m0e0':
                    r['updater_mode']='source-disabled'
                    self.assertTrue(b.release_plan(r,'official')['tag'].startswith('portable-rc-'))
                    with patch.object(b,'api',side_effect=AssertionError('Visibility lookup')): self.assertTrue(b.release_plan(r,'official')['tag'].startswith('portable-rc-'))
        self.assertEqual(len(tags),4)
    def test_launcher_selects_flags_and_one_profile(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertIn('if(machine) flags.Add("--disable-machine-id");',source)
        self.assertIn('if(encryption) flags.Add("--disable-encryption-win");',source)
        self.assertIn('static readonly string profile = Path.Combine(data,"Profile");',source)
        self.assertNotIn('ExperimentalProfiles',source)
        self.assertNotIn('experimental-flags.accepted',source)
        self.assertIn('Checkpoint(info[0],variant)',source)
        self.assertIn('previous!=version || oldMode!=variant',source)
        self.assertLess(source.index('CopyVerified(profile,partial)'),source.index('if(!File.Exists(modeFile)||oldMode!=variant)'))
        self.assertIn('profile-flags.txt',source)
        self.assertIn('$profileRel="Data/Profile"',(P/'scripts/smoke.ps1').read_text())
    def test_workflow_inputs_only_in_full_build(self):
        full=(P/'.github/workflows/build.yml').read_text(); reuse=(P/'.github/workflows/installer-only.yml').read_text()
        for name,env in [('disable_machine_id','REQUEST_MACHINE_ID'),('disable_encryption_win','REQUEST_ENCRYPTION_WIN')]:
            self.assertIn(name+':',full); self.assertIn(env+': ${{ inputs.'+name+' }}',full)
            self.assertIn('type: boolean\n        default: false',full.split(name+':',1)[1].split('      publish:',1)[0]); self.assertNotIn(name+':',reuse); self.assertNotIn(env,reuse)
        self.assertIn('m[01]e[01]',(P/'scripts/retrieve.ps1').read_text())
    def test_variant_metadata_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip';ZipTests().fixture(p,variant='m1e1'); q=pathlib.Path(tmp)/'changed.zip'
            with zipfile.ZipFile(p) as src,zipfile.ZipFile(q,'w') as dst:
                for i in src.infolist():
                    raw=src.read(i.filename)
                    if i.filename.endswith('portable-build.txt'):raw=raw.replace(b'm1e1',b'm0e0')
                    dst.writestr(i,raw)
            with self.assertRaisesRegex(RuntimeError,'Launcher metadata mismatch'):b.verify_zip(q)
    def test_variant_smoke_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'test.zip';ZipTests().fixture(p,variant='m1e0');q=pathlib.Path(tmp)/'changed.zip'
            with zipfile.ZipFile(p) as src,zipfile.ZipFile(q,'w') as dst:
                for i in src.infolist():
                    raw=src.read(i.filename)
                    if i.filename.endswith('build-record.json'):
                        r=json.loads(raw);r['smoke']['flag_variant']='m0e0';raw=json.dumps(r).encode()
                    dst.writestr(i,raw)
            with self.assertRaisesRegex(RuntimeError,'Invalid version, build identity or smoke evidence'):b.verify_zip(q)



class ProcessOwnershipRegressionTests(unittest.TestCase):
    def test_native_read_only_probe(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertIn('OpenProcess(QueryLimited|Synchronize,false,pid)',source)
        self.assertIn('QueryFullProcessImageNameW(handle,0,buffer,ref size)',source)
        self.assertIn('finally {CloseHandle(handle);}',source)
        self.assertIn('if(pid!=0 && error==87)',source)
        self.assertIn('Process.GetProcessById((int)pid)',source)
        self.assertIn('OpenProcess(QueryLimited,false,pid)',source)
        self.assertIn('GetExitCodeProcess(handle,out code)',source)
        self.assertNotIn('PROCESS_TERMINATE',source)
    def test_only_known_owned_processes_block(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertNotIn('ManagementObjectSearcher',source)
        self.assertNotIn('PROCESS_OWNERSHIP_UNRESOLVED',source)
        self.assertIn('Process.GetProcessesByName(name)',source)
        self.assertIn('==ProbeState.KnownPath && IsOwnedPath(path,prefix)',source)
        self.assertIn('FileShare.None',source)
    def test_shutdown_bounded_and_startup_check(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertIn('Check(!BrowserRunning(exe)',source)
        self.assertIn('clear=BrowserRunning(exe)',source)
        self.assertIn('attempt<60 && clear<2',source)
        self.assertIn('Smoke launch:',(P/'scripts/smoke.ps1').read_text())
    def test_windows_probe_preflight_wiring(self):
        s=(P/'scripts/compile.ps1').read_text()
        self.assertIn('/main:OwnershipTests',s)
        self.assertIn('& $ownershipProbe',s)
        self.assertIn('OWNERSHIP_TEST_FAILED',s)
        test=(P/'tests/OwnershipTests.cs').read_text()
        self.assertIn('ProbeState.KnownPath',test)
        self.assertIn('ProbeState.Exited',test)

if __name__=='__main__':unittest.main()
