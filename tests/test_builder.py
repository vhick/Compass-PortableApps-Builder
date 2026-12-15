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
    def test_package_version(self):self.assertEqual(b.package_version('20261201.2033'),'2026.1201.2033.4')
    def test_invalid_date(self):
        with self.assertRaises(ValueError):b.version('20261301.2033')
    def test_archive_path_guard(self):
        for path in ('../outside','a/../b','C:/root','/root','a/CON.txt','a/x:stream','a/foo.','a\\..\\b','a//b'):
            with self.subTest(path=path),self.assertRaises(RuntimeError):b.safe_member(path)
        self.assertEqual(b.safe_member('Chrome-bin/159.0.1.1/chrome.dll'),'Chrome-bin/159.0.1.1/chrome.dll')

class ZipTests(unittest.TestCase):
    def fixture(self, p, change=False, data=False, wrongroot=False):
        files={'CompassPortable.exe':fake_pe(),'App/Compass/compass.exe':fake_pe(),'App/AppInfo/appinfo.ini':b'[Details]\nAppID=CompassPortable.vl\n[Control]\nStart=CompassPortable.exe\n[Version]\nPackageVersion=2026.1201.2033.4\n','help.html':b'<!doctype html><html><body>Test</body></html>','App/portable-build.txt':b'20261201.2033\nApp/Compass/compass.exe\nonline-test\n'}
        r={'app_id':b.C['app_id'],'mode':'PORTABLEAPPS','revision':b.C['revision'],'packager':b.C['packager'],'publisher':b.C['publisher'],'package_version':'2026.1201.2033.4','version':'20261201.2033','smoke':{'passed':True},'exe':'App/Compass/compass.exe','asset_sha256':'a'*64,'commit':'b'*40,'builder_files_sha256':'c'*64,'updater_mode':'online-test','update_feed_host':b.C['update_feed_host'],'7zip_sha256':'d'*64,'toolchain':{'compiler_sha256':'e'*64,'python':'Python test','runner':'test'},'files':{k:hashlib.sha256(v).hexdigest() for k,v in files.items()}}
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
        self.assertIn('online-test-b1r3-',source)
        self.assertIn('MessageBoxDefaultButton.Button2',source)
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
    def test_private_rc_plan(self):
        from unittest.mock import patch
        r={'updater_mode':'online-test','version':'20261201.2033','revision':'b1r4'}
        with patch.dict(b.os.environ,{'GITHUB_REPOSITORY':'owner/repo','REQUEST_PRUNE':'false'}),patch.object(b,'api',return_value={'private':True}):
            plan=b.release_plan(r,'both')
            self.assertEqual(plan['tag'],'portable-rc-v20261201.2033-b1r4-portableapps-both')
            self.assertEqual(plan['prune'],'false')
            self.assertTrue(plan['title'].startswith('PRIVATE VALIDATION ONLY'))
            self.assertTrue(b.release_plan(r,'official',True)['tag'].endswith('-installer-only'))
    def test_public_or_unknown_visibility_rejected(self):
        from unittest.mock import patch
        r={'updater_mode':'online-test','version':'20261201.2033','revision':'b1r4'}
        with patch.dict(b.os.environ,{'GITHUB_REPOSITORY':'owner/repo','REQUEST_PRUNE':'false'}):
            for state in ({'private':False},{}, {'private':'true'}):
                with patch.object(b,'api',return_value=state),self.assertRaisesRegex(RuntimeError,'PRIVATE_RC_REQUIRED'): b.release_plan(r,'custom-nsis')
    def test_private_rc_prune_refused(self):
        from unittest.mock import patch
        r={'updater_mode':'online-test','version':'20261201.2033','revision':'b1r4'}
        with patch.dict(b.os.environ,{'GITHUB_REPOSITORY':'owner/repo','REQUEST_PRUNE':'true'}),patch.object(b,'api',return_value={'private':True}),self.assertRaisesRegex(RuntimeError,'RC_PRUNE_BLOCKED'): b.release_plan(r,'custom-nsis')
    def test_production_requires_acceptance(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp); (target/'build-record.json').write_text(json.dumps({'updater_mode':'source-disabled','version':'20261201.2033','revision':'b1r4','build_id':'fixture'})); (target/'output-set.json').write_text(json.dumps({'complete':True,'engine':'custom-nsis','build_id':'fixture'}))
            with patch.object(b,'ROOT',target),patch.object(b,'DIST',target),self.assertRaisesRegex(RuntimeError,'PRODUCTION_BLOCKED'): b.publish_gate('custom-nsis')
    def test_release_gate_rejects_incomplete(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp); (target/'build-record.json').write_text(json.dumps({'updater_mode':'online-test','build_id':'fixture'})); (target/'output-set.json').write_text(json.dumps({'complete':False}))
            with patch.object(b,'DIST',target),self.assertRaisesRegex(RuntimeError,'Incomplete'): b.publish_gate('custom-nsis')
    def test_release_gate_outputs_private_plan(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp); (target/'build-record.json').write_text(json.dumps({'updater_mode':'online-test','version':'20261201.2033','revision':'b1r4','build_id':'fixture'})); (target/'output-set.json').write_text(json.dumps({'complete':True,'engine':'both','build_id':'fixture'})); out=target/'outputs'
            with patch.object(b,'DIST',target),patch.dict(b.os.environ,{'GITHUB_REPOSITORY':'owner/repo','REQUEST_PRUNE':'false','GITHUB_OUTPUT':str(out)}),patch.object(b,'api',return_value={'private':True}),patch.object(b,'check_release_absent') as absent:
                b.publish_gate('both'); absent.assert_called_once_with('portable-rc-v20261201.2033-b1r4-portableapps-both')
            self.assertIn('prefix=portable-rc-',out.read_text()); self.assertIn('prune=false',out.read_text())
    def test_published_checksum_formats(self):
        h='a'*64
        for sep in (' ','  ','\t'): self.assertEqual(b.published_checksum(h+sep+'file.zip\n','file.zip'),h)
        for text in ('',h+' other-file.zip',h+' file.zip\n'+h+' file.zip'):
            with self.assertRaisesRegex(RuntimeError,'missing/ambiguous'): b.published_checksum(text,'file.zip')
    def test_workflow_publish_uses_validated_plan(self):
        for f in (P/'.github/workflows').glob('*.yml'):
            s=f.read_text();self.assertIn('REQUEST_PRUNE: ${{ inputs.prune }}',s);self.assertIn('tag-prefix: ${{ steps.gate.outputs.prefix }}',s);self.assertIn('prune: ${{ steps.gate.outputs.prune }}',s);self.assertEqual(s.count('package-revision: b1r4'),2)
        self.assertIn('(?:rc-)?',(P/'scripts/retrieve.ps1').read_text())
    def test_warning_not_suppressed(self):
        source=(P/'launcher/Launcher.cs').read_text()
        self.assertNotIn('--test-type',source);self.assertNotIn('--enable-automation',source);self.assertNotIn('--disable-infobars',source)
        self.assertIn('Keep b1r3 acknowledgement filename',source)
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

if __name__=='__main__':unittest.main()
