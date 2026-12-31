"""Compass binary-only PortableApps staging. No upstream installer execution."""
import mmap, argparse, configparser, hashlib, html, json, os, re, shutil, stat, struct, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path, PurePosixPath
ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT/'config.json').read_text())
WORK, DIST = ROOT/'work', ROOT/'dist'
STAGE = WORK/C['app_id']
API = 'https://api.github.com/'
VER = re.compile(r'v?(\d{8})\.(\d{4})\Z')

def require(ok, message):
    if not ok: raise RuntimeError(message)

FLAG_NAMES = {'disable_machine_id':'--disable-machine-id', 'disable_encryption_win':'--disable-encryption-win'}

def selected_flags():
    def boolean(name):
        v=os.environ.get(name,'false').lower(); require(v in ('true','false'),f'Invalid Boolean: {name}'); return v=='true'
    return {'disable_machine_id':boolean('REQUEST_MACHINE_ID'),'disable_encryption_win':boolean('REQUEST_ENCRYPTION_WIN')}

def flag_variant(r):
    opts=r.get('optional_flags'); require(isinstance(opts,dict) and set(opts)==set(FLAG_NAMES) and all(type(v) is bool for v in opts.values()),'Invalid optional flag selection')
    return f"m{int(opts['disable_machine_id'])}e{int(opts['disable_encryption_win'])}"

def launcher_lines(r):
    return [r['version'],r['exe'],r['updater_mode'],flag_variant(r)]

def profile_path(r):
    flag_variant(r); return 'Data/Profile'

def optional_flag_evidence(root):
    # A literal in a verified binary is a hint, not proof that a switch is implemented or effective.
    found={k:False for k in FLAG_NAMES}
    for path in sorted(root.rglob('*')):
        if not path.is_file() or path.name.lower() not in ('compass.exe','chrome.exe','compass.dll','chrome.dll') or not path.stat().st_size: continue
        with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
            for k,flag in FLAG_NAMES.items():
                literal=flag[2:]; found[k] |= m.find(literal.encode('ascii')+b'\0')>=0 or m.find(literal.encode('utf-16le')+b'\0\0')>=0
    return {k:('literal-present-not-verified' if v else 'literal-not-found-support-unverified') for k,v in found.items()}

def version(s):
    m=VER.fullmatch(s); require(m, f'UNSUPPORTED_VERSION: {s}')
    import datetime
    datetime.datetime.strptime(m[1]+m[2], '%Y%m%d%H%M')
    return (int(m[1]), int(m[2]))

def package_version(s):
    a,b=version(s); return f'{a//10000}.{a%10000}.{b}.{C["package_revision"]}'

def digest(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def write_json(p, data):
    Path(p).parent.mkdir(parents=True,exist_ok=True); Path(p).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')

def request(url, destination=None, api=False):
    require(url.startswith(('https://api.github.com/','https://raw.githubusercontent.com/','https://github.com/')), 'Unapproved download origin')
    headers={'User-Agent':'Compass-PortableApps-Builder-'+C['revision'],'Accept':'application/vnd.github+json' if api else '*/*'}
    if api and os.environ.get('GH_TOKEN'): headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=60) as r:
                if destination:
                    target=Path(destination); partial=target.with_suffix(target.suffix+'.part')
                    total=0; start=time.monotonic()
                    with partial.open('wb') as out:
                        while True:
                            chunk=r.read(1024*1024)
                            if not chunk: break
                            total+=len(chunk); require(total<=1024**3 and time.monotonic()-start<900,'Download bound exceeded')
                            out.write(chunk)
                    partial.replace(target); return target
                data=r.read(8*1024*1024+1); require(len(data)<=8*1024*1024,'Metadata too large'); return data
        except Exception as e:
            if i==2: raise RuntimeError(f'Download failed: {url}: {e}') from e
            time.sleep(2**i)

def api(path): return json.loads(request(API+path,api=True))
def raw(commit,path): return request(f'https://raw.githubusercontent.com/{C["upstream"]}/{commit}/{path}')

def run(args, timeout=600):
    p=subprocess.run([str(x) for x in args],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
    require(p.returncode==0, f'Command failed ({p.returncode}): {args[0]}\n{p.stdout[-4000:]}\n{p.stderr[-4000:]}'); return p.stdout

def verify_shared():
    for key in ('packager','publisher'):
        a=C[key]; ref=api(f'repos/{a["repo"]}/commits/{a["tag"]}')
        require(ref['sha']==a['commit'],f'SHARED_TAG_MOVED: {key}; refusing new version')
        release=api(f'repos/{a["repo"]}/releases/tags/{a["tag"]}')
        require(not release['draft'] and not release['prerelease'],f'Unpublished shared tag: {key}')
    print('Verified both shared release tags against immutable pins.')

def select_release(releases):
    good=[]
    for r in releases:
        if r.get('draft') or r.get('prerelease'): continue
        tag=r.get('tag_name','')
        if not VER.fullmatch(tag):
            raise RuntimeError(f'STABLE_VERSION_SCHEME_CHANGED: {tag}')
        v=version(tag)
        # Accept upstream mini-installer name; optional explicit x64/amd64 suffix.
        assets=[a for a in r.get('assets',[]) if re.fullmatch(r'CompassSetup[-_]?'+re.escape(tag.lstrip('v'))+r'(?:[-_](?:x64|amd64))?\.exe',a.get('name',''),re.I)]
        if assets: good.append((v,r,assets))
    require(good,'NO_STABLE_WINDOWS_RELEASE: no stable x64 mini-installer; no prerelease fallback')
    _,r,assets=max(good,key=lambda x:x[0]); require(len(assets)==1,'AMBIGUOUS_WINDOWS_ASSET')
    return r,assets[0]

def check_update_feed(header, manifest, updater):
    # Refuse unreviewed feed or transport changes rather than mapping the wrong host.
    hosts=re.findall(rb'kUpdateServer\[\]\s*=\s*"https://([A-Za-z0-9.-]+)"\s*;',header)
    require(hosts==[C['update_feed_host'].encode()] and b'ChannelManifestUrl' in manifest and b'kUpdateServer' in manifest and b'ChannelManifestUrl(' in updater and b'shared_url_loader_factory()' in updater,'UPDATER_FEED_CHANGED: review launcher DNS mitigation before building')

def updater_review(start, updater):
    """Flag possible new controls for human review. Never trust a string as an opt-out."""
    signal=re.compile(rb'\b(?:HasSwitch|GetSwitchValue\w*|GetBoolean|GetEnvironmentVariable\w*|'
                      rb'IsEnabled|HasVar|GetVar)\s*\(|(?:disable|skip|no|manual|automatic)[_-]?(?:auto[_-]?)?updates?\b',re.I)
    matches={}
    for name,source in [('start_updater.cc',start),('win_updater.cc',updater)]:
        lines=[i for i,line in enumerate(source.splitlines(),1)
               if signal.search(line.split(b'//',1)[0])]
        if lines:
            matches[name]=lines[:20]
    return matches

def require_long_smoke(smoke):
    length=smoke.get('long_profile_path_chars')
    require(type(length) is int and 300<length<32767,
            'LONG_PROFILE_SMOKE_MISSING: run the full b1r12 build with its Windows test')
    require(smoke.get('checkpoint_rotation') is True and smoke.get('portable_cache_excluded') is True
            and type(smoke.get('managed_backups_retained')) is int and smoke['managed_backups_retained']==1,
            'CHECKPOINT_ROTATION_MISSING: use a full build that verified both backup replacement and cache exclusion')

def resolve():
    all_r=[]
    for page in range(1,21):
        batch=api(f'repos/{C["upstream"]}/releases?per_page=100&page={page}')
        all_r.extend(batch)
        if len(batch)<100: break
    else: raise RuntimeError('Release pagination bound reached; refusing partial version ordering')
    r,a=select_release(all_r); tag=r['tag_name']; v=tag.lstrip('v')
    sha=api(f'repos/{C["upstream"]}/commits/{tag}')['sha']; require(re.fullmatch('[0-9a-f]{40}',sha),'Invalid source commit')
    h=a.get('digest') or ''; require(re.fullmatch(r'sha256:[0-9a-f]{64}',h),'ASSET_DIGEST_MISSING: no trusted GitHub SHA-256')
    expected_url=f'https://github.com/{C["upstream"]}/releases/download/{tag}/{a["name"]}'
    require(a['browser_download_url']==expected_url,'Asset origin or filename changed')
    gn=raw(sha,'config/args/release.gn').decode(); start=raw(sha,'browser/updates/start_updater.cc').decode(); engine=raw(sha,'config/chromium_version').decode().strip()
    require(re.fullmatch(r'\d+\.\d+\.\d+\.\d+',engine),'Chromium pin changed')
    flags=re.findall(r'^\s*compass_enable_win_updater\s*=\s*(true|false)\s*(?:#.*)?$',gn,re.M)
    require(len(flags)==1 and 'BUILDFLAG(ENABLE_WIN_UPDATER)' in start and 'StartWinUpdater()' in start,'UPDATER_LAYOUT_CHANGED: audit needed')
    updater=raw(sha,'browser/updates/win_updater.cc')
    require(b'RunInstaller' in updater and b'CheckNow' in updater,'UPDATER_SOURCE_CHANGED: audit needed')
    manifest_header=raw(sha,'browser/updates/update_manifest.h'); manifest_source=raw(sha,'browser/updates/update_manifest.cc')
    if flags[0]=='true': check_update_feed(manifest_header,manifest_source,updater)
    record={'upstream':C['upstream'],'tag':tag,'version':v,'commit':sha,'chromium':engine,'asset':a['name'],'asset_url':expected_url,'asset_sha256':h[7:],'asset_size':a['size'],'release_id':r['id'],'mode':'PORTABLEAPPS','app_id':C['app_id'],'revision':C['revision'],'package_version':package_version(v),'updater_mode':'online-test' if flags[0]=='true' else 'source-disabled','update_feed_host':C['update_feed_host'],'update_manifest_header_sha256':hashlib.sha256(manifest_header).hexdigest(),'update_manifest_source_sha256':hashlib.sha256(manifest_source).hexdigest(),'updater_source_sha256':hashlib.sha256(updater).hexdigest(),'release_gn_sha256':hashlib.sha256(gn.encode()).hexdigest(),'start_updater_sha256':hashlib.sha256(start.encode()).hexdigest(),'packager':C['packager'],'publisher':C['publisher'],'builder_commit':os.environ.get('GITHUB_SHA','local')}
    record['updater_review_lines']=updater_review(start.encode(),updater)
    if record['updater_review_lines']:
        print('::warning::Check possible new updater controls in browser/updates before changing the DNS rule. '
              +str(record['updater_review_lines']))
    else:
        print('Windows updater review: no matching runtime controls in startup and updater scan. Source setting:',flags[0])
    record['optional_flags']=selected_flags()
    # Fingerprint covers all tracked builder inputs, not mutable build output.
    tracked=run(['git','ls-files','-z'],60).split('\0') if (ROOT/'.git').exists() else []
    record['builder_files_sha256']=hashlib.sha256(''.join(p+':'+digest(ROOT/p)+'\n' for p in sorted(tracked) if p and p!='production-acceptance.json' and (ROOT/p).is_file()).encode()).hexdigest()
    print(f"Resolved {tag} {sha} / Chromium {engine}; updater={record['updater_mode']}")
    return record

def safe_member(name):
    n=name.replace('\\','/'); parts=n.rstrip('/').split('/')
    require(n and not n.startswith('/') and all(x and x not in ('.','..') and not any(c in x for c in ':*?"<>|') and not any(ord(c)<32 for c in x) and not x.endswith((' ','.')) and not re.fullmatch(r'(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',x,re.I) for x in parts),f'UNSAFE_ARCHIVE_PATH: {name}')
    return n

def no_reparse(p):
    for x in [p,*p.rglob('*')]:
        require(not x.is_symlink() and not (getattr(x.lstat(),'st_file_attributes',0)&0x400),f'REPARSE_POINT: {x}')

def sevenzip():
    paths=[shutil.which('7z'), str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'7-Zip/7z.exe')]
    z=next((p for p in paths if p and Path(p).is_file()),None); require(z,'7-Zip missing from runner; provision reviewed runner image')
    return z

def extract7(z, archive, out):
    require(not out.exists(),'Extraction target exists'); out.mkdir(parents=True)
    listing=run([z,'l','-slt','-sccUTF-8',archive]); require('----------' in listing,'Unknown 7z listing format')
    entries=listing.split('----------',1)[1]; seen=set(); total=0
    for line in entries.splitlines():
        if line.startswith('Path = '):
            n=safe_member(line[7:]); require(n.rstrip('/').casefold() not in seen,'Duplicate archive path'); seen.add(n.rstrip('/').casefold())
        if line.startswith(('Symbolic Link = ','Hard Link = ')): raise RuntimeError('Archive links forbidden')
        if line.startswith('Size = ') and line[7:].isdigit(): total+=int(line[7:])
    require(seen and total<4*1024**3,'Archive empty or expanded size exceeds bound')
    run([z,'x','-y','-sccUTF-8',f'-o{out}',archive],900); no_reparse(out)

def pe(path):
    with Path(path).open('rb') as f:
        require(f.read(2)==b'MZ',f'Not MZ: {path}'); f.seek(60); offset=struct.unpack('<I',f.read(4))[0]; f.seek(offset)
        require(f.read(4)==b'PE\0\0',f'Not PE: {path}'); return struct.unpack('<H',f.read(2))[0]

def locate_browser(root):
    found=[]
    for x in root.rglob('*.exe'):
        if x.name.lower() not in ('compass.exe','chrome.exe'): continue
        if pe(x)!=0x8664: continue
        p=x.parent
        if any(y.name.lower() in ('chrome.dll','compass.dll') for y in p.rglob('*.dll')) and any(p.rglob('icudtl.dat')): found.append(x)
    require(len(found)==1,f'BROWSER_LAYOUT_AMBIGUOUS: {found}'); return found[0]

def extract_payload(r):
    z=sevenzip(); r['7zip']=run([z,'i'],30).splitlines()[1:4]; r['7zip_sha256']=digest(z)
    a=WORK/r['asset']; request(r['asset_url'],a); require(a.stat().st_size==r['asset_size'] and digest(a)==r['asset_sha256'],'ASSET_INTEGRITY_FAILURE')
    outer=WORK/'unpack0'; extract7(z,a,outer)
    current=outer
    for depth in range(1,5):
        if any(x.name.lower() in ('compass.exe','chrome.exe') for x in current.rglob('*.exe')): break
        archives=[p for p in current.rglob('*') if p.is_file() and p.name.lower().endswith('.7z') and re.search(r'chrome|compass',p.name,re.I)]
        require(len(archives)==1,f'INSTALLER_LAYOUT_CHANGED: expected one nested Chromium archive, got {archives}')
        nxt=WORK/f'unpack{depth}'; extract7(z,archives[0],nxt); current=nxt
    exe=locate_browser(current); dest=STAGE/'App/Compass'; shutil.copytree(exe.parent,dest)
    r['exe']='App/Compass/'+exe.name; return STAGE/r['exe']

def app_manifest(root):
    no_reparse(root); return {p.relative_to(root).as_posix():digest(p) for p in sorted(root.rglob('*')) if p.is_file() and not p.relative_to(root).as_posix().startswith('Data/') and p.relative_to(root).as_posix()!='Other/Source/build-record.json'}

def stage():
    require(os.name=='nt','Windows required'); require(not WORK.exists() and not DIST.exists(),'Use a clean checkout; work/dist already exist')
    WORK.mkdir(); DIST.mkdir(); verify_shared(); r=resolve()
    if os.environ.get('REQUEST_PUBLISH')=='true':
        plan=release_plan(r,os.environ['REQUEST_ENGINE'])
        check_release_absent(plan['tag'])
    exe=extract_payload(r)
    r['optional_flag_evidence']=optional_flag_evidence(STAGE/'App/Compass')
    r['optional_flag_support']='unverified; binary literals are diagnostic only'
    print('Optional flag selection:',r['optional_flags'],'binary evidence:',r['optional_flag_evidence'])
    info=STAGE/'App/AppInfo'; source=STAGE/'Other/Source'; (info/'Launcher').mkdir(parents=True); source.mkdir(parents=True); (STAGE/'App/DefaultData').mkdir(); (STAGE/'Data').mkdir()
    (source/'Compass-LICENSE.txt').write_bytes(raw(r['commit'],'LICENSE'))
    shutil.copy2(ROOT/'NOTICE.md',source/'NOTICE.md'); shutil.copy2(ROOT/'launcher/Launcher.cs',source/'Launcher.cs'); shutil.copy2(ROOT/'docs/PORTABILITY.md',source/'PORTABILITY.md')
    display=f"{r['version']} {C['revision']}"
    (info/'appinfo.ini').write_text(f'''[Format]\nType=PortableApps.comFormat\nVersion=3.9\n\n[Details]\nName=Compass Portable (VL)\nAppID={C['app_id']}\nPublisher=Compass Authors and independent VL packaging\nHomepage=github.com/Compass-Browser/Compass\nCategory=Internet\nDescription=Chromium-based browser with Arc-style spaces and sidebar\nLanguage=Multilingual\n\n[License]\nShareable=true\nOpenSource=true\nFreeware=true\nCommercialUse=true\n\n[Version]\nPackageVersion={r['package_version']}\nDisplayVersion={display}\n\n[Control]\nIcons=1\nStart=CompassPortable.exe\n''',encoding='utf-8')
    (info/'Launcher/CompassPortable.ini').write_text('[Launch]\nProgramExecutable=Compass\\'+exe.name+'\nWaitForProgram=true\n; Compiled custom launcher implements profile and checkpoint management.\n',encoding='utf-8')
    (source/'installer.ini').write_text('[CheckRunning]\nCloseEXE='+exe.name+'\nCloseName=Compass Portable (VL)\n[MainDirectories]\nRemoveAppDirectory=true\nRemoveOtherDirectory=true\n',encoding='ascii')
    (STAGE/'App/portable-build.txt').write_text('\n'.join(launcher_lines(r))+'\n',encoding='ascii')
    repository=os.environ.get('GITHUB_REPOSITORY',''); require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository),'GITHUB_REPOSITORY missing')
    custom=ROOT/'help.html'; helpfile=STAGE/'help.html'
    if custom.is_file(): shutil.copy2(custom,helpfile)
    else: helpfile.write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Compass Portable (VL)</title></head><body><h1>Compass Portable (VL)</h1><p>Independent package, {html.escape(display)}. Start CompassPortable.exe. The active profile stays in Data/Profile. Data/Checkpoints keeps one verified managed backup, excluding selected caches. Approve old backup removal only if you have a separate copy and no longer need those restore points. Back up Data while Compass is closed before updating or changing optional flags.</p><p>Optional flag support is unverified; disabling encryption may expose credentials or make existing credentials unreadable. The updater feed restriction is not verified isolation; direct connections only. Chromium may show a security warning. Check upstream security releases regularly and update manually. Do not use validation packages for sensitive browsing.</p><p>Updates: <a href="https://github.com/{repository}/releases">independent releases</a>. <a href="https://github.com/Compass-Browser/Compass/issues">Upstream support</a>. See Other/Source/PORTABILITY.md for migration.</p></body></html>',encoding='utf-8')
    require(re.search(r'<body\b',helpfile.read_text(encoding='utf-8-sig'),re.I),'OFFICIAL_HELP_INVALID')
    write_json(WORK/'record.json',r)
    print(f'Staged browser: {exe}')

def build_id(r):
    fields={k:r[k] for k in ('asset_sha256','commit','builder_files_sha256','revision','app_id','updater_mode','7zip_sha256','optional_flags')}
    fields.update({k:r['toolchain'][k] for k in ('compiler_sha256','python','runner')})
    return hashlib.sha256(json.dumps(fields,sort_keys=True).encode()).hexdigest()

def emit_running_exe(r):
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f: f.write('running_exe='+r['exe'].replace('/','\\')+'\n')

def finalize():
    r=json.loads((WORK/'record.json').read_text()); require(pe(STAGE/'CompassPortable.exe')==0x8664,'Launcher is not x64 PE')
    require((WORK/'smoke.json').exists(),'Windows smoke evidence missing')
    r['smoke']=json.loads((WORK/'smoke.json').read_text()); require(r['smoke']['passed'] and r['smoke']['flag_variant']==flag_variant(r),'Windows smoke failed or variant mismatch')
    require_long_smoke(r['smoke'])
    r['files']=app_manifest(STAGE); require('App/AppInfo/appicon.ico' in r['files'],'Icon missing')
    r['build_id']=build_id(r)
    write_json(STAGE/'Other/Source/build-record.json',r)
    out=DIST/f"{C['app_id']}_{r['version']}-{C['revision']}-{flag_variant(r)}-portableapps.zip"
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for p in sorted(STAGE.rglob('*')):
            rel=p.relative_to(STAGE).as_posix(); require(not rel.startswith('Data/'),'Unexpected user Data in stage')
            z.write(p,C['app_id']+'/'+rel)
    verify_zip(out)
    write_json(DIST/'build-record.json',r); (DIST/(out.name+'.sha256')).write_text(digest(out)+'  '+out.name+'\n',encoding='ascii')
    emit_running_exe(r); print(f'Validated independent ZIP {out.name}')

def verify_zip(p, destination=None):
    with zipfile.ZipFile(p) as z:
        seen=set(); total=0
        for i in z.infolist():
            n=safe_member(i.filename); require(n.startswith(C['app_id']+'/'),'Wrong root/AppID (Native ZIPs rejected)'); require(n.rstrip('/').casefold() not in seen,'Duplicate ZIP path'); seen.add(n.rstrip('/').casefold()); total+=i.file_size
            require(not stat.S_ISLNK(i.external_attr>>16),'ZIP symlink'); require(not (n.startswith(C['app_id']+'/Data/') and n.rstrip('/')!=C['app_id']+'/Data'),'ZIP must not contain user Data'); require(n.rstrip('/')!=C['app_id']+'/Data' or i.is_dir(),'Data must be a directory')
        require(total<4*1024**3,'ZIP size bound exceeded'); require(z.testzip() is None,'ZIP CRC failure')
        base=C['app_id']+'/'
        r=json.loads(z.read(base+'Other/Source/build-record.json')); require(r['app_id']==C['app_id'] and r['mode']=='PORTABLEAPPS' and r['revision']==C['revision'] and r['packager']==C['packager'] and r['publisher']==C['publisher'],'Incompatible ZIP provenance')
        require(r['updater_mode'] in ('online-test','source-disabled') and r['update_feed_host']==C['update_feed_host'],'Unknown updater disposition or feed'); require(z.read(base+'App/portable-build.txt').decode('ascii').splitlines()==launcher_lines(r),'Launcher metadata mismatch')
        require(r.get('optional_flag_support')=='unverified; binary literals are diagnostic only' and isinstance(r.get('optional_flag_evidence'),dict) and set(r['optional_flag_evidence'])==set(FLAG_NAMES) and all(v in ('literal-present-not-verified','literal-not-found-support-unverified') for v in r['optional_flag_evidence'].values()),'Missing or invalid optional flag evidence')
        require(r['package_version']==package_version(r['version']) and r['smoke']['passed'] and r['smoke'].get('flag_variant')==flag_variant(r) and r['build_id']==build_id(r),'Invalid version, build identity or smoke evidence')
        require_long_smoke(r['smoke'])
        require(re.fullmatch(r'App/Compass/(compass|chrome)\.exe',r['exe'],re.I),'Unexpected browser executable')
        for name in ('CompassPortable.exe',r['exe']):
            with z.open(base+name) as f:
                h=f.read(64); require(len(h)==64 and h[:2]==b'MZ','Missing PE header'); offset=struct.unpack_from('<I',h,60)[0]; require(64<=offset<=1024*1024,'Unsafe PE offset'); f.seek(offset); require(f.read(6)==b'PE\0\0\x64\x86','Not x64 PE')
        actual={i.filename[len(base):] for i in z.infolist() if not i.is_dir() and i.filename!=base+'Other/Source/build-record.json'}
        require(actual==set(r['files']),'Payload manifest mismatch')
        for n,h in r['files'].items():
            with z.open(base+n) as f: require(hashlib.file_digest(f,'sha256').hexdigest()==h,f'Payload checksum mismatch: {n}')
        cfg=configparser.ConfigParser(); cfg.read_string(z.read(base+'App/AppInfo/appinfo.ini').decode('utf-8-sig'))
        require(cfg['Details']['AppID']==C['app_id'] and cfg['Control']['Start']=='CompassPortable.exe' and cfg['Version']['PackageVersion']==r['package_version'],'Metadata mismatch')
        require(re.search(rb'<body\b',z.read(base+'help.html'),re.I),'OFFICIAL_HELP_MISSING or invalid')
        if destination: z.extractall(destination)
    return r

def published_checksum(text, filename):
    # Shared publisher v1.1.1 uses one space, older local checksums use two.
    matches=[]
    for line in text.splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})[ \t]+(.+)',line)
        if m and m[2]==filename: matches.append(m[1])
    require(len(matches)==1,'ZIP checksum missing/ambiguous')
    return matches[0]

def reuse():
    verify_shared(); require(not WORK.exists(),'Work exists'); WORK.mkdir(); DIST.mkdir(exist_ok=True)
    candidates=list(DIST.glob('*.zip')); require(len(candidates)==1,'Expected exactly one previously validated PortableApps ZIP')
    p=candidates[0]; side=DIST/(p.name+'.sha256')
    if not side.exists() and (DIST/'SHA256SUMS.txt').is_file():
        matches=published_checksum((DIST/'SHA256SUMS.txt').read_text(),p.name)
        side.write_text(matches+'  '+p.name+'\n',encoding='ascii')
    require(side.is_file() and side.read_text().split()[0]==digest(p),'ZIP checksum missing/mismatch')
    r=verify_zip(p,WORK); require(p.name==f"{C['app_id']}_{r['version']}-{r['revision']}-{flag_variant(r)}-portableapps.zip",'ZIP filename/variant mismatch'); external=DIST/'build-record.json'
    if external.exists(): require(json.loads(external.read_text())==r,'External build record mismatch')
    else: write_json(external,r)
    up=api(f'repos/{C["upstream"]}/releases/tags/{r["tag"]}'); require(not up['draft'] and not up['prerelease'] and up['id']==r['release_id'],'Original release no longer verified stable')
    require(api(f'repos/{C["upstream"]}/commits/{r["tag"]}')['sha']==r['commit'],'Original source tag moved')
    require(any(a['name']==r['asset'] and a.get('digest')=='sha256:'+r['asset_sha256'] for a in up['assets']),'Original asset identity changed')
    write_json(WORK/'record.json',r); no_reparse(STAGE); emit_running_exe(r)
    # Rebuild outputs contain only fresh installers; preserve verified ZIP in scratch.
    p.replace(WORK/p.name); side.replace(WORK/side.name)
    if (DIST/'SHA256SUMS.txt').exists(): (DIST/'SHA256SUMS.txt').replace(WORK/'SHA256SUMS.txt')

def release_plan(r, engine, rebuild=False):
    require(engine in ('custom-nsis','official','both'),'Invalid engine')
    require(r['updater_mode'] in ('online-test','source-disabled'),'Unknown updater mode')
    version(r['version']); require(re.fullmatch(r'b[0-9]+r[0-9]+',r['revision']),'Invalid revision')
    variant=flag_variant(r)
    candidate=r['updater_mode']=='online-test' or variant!='m0e0'
    prune=os.environ.get('REQUEST_PRUNE','false').lower()
    require(prune in ('true','false'),'Invalid prune Boolean')
    # Publisher v1.1.1 scopes retention by prefix. Put configuration BEFORE version.
    # Preserve legacy tags and keep full ZIP releases separate from installer-only ones.
    channel='rc' if candidate else 'prod'
    kind='installer-only' if rebuild else 'full'
    prefix=f'portable-{channel}-{variant}-portableapps-{engine}-{kind}-v'
    tag=f"{prefix}{r['version']}-{r['revision']}"
    title=f"Compass Portable (VL) {r['version']} {r['revision']} - {engine}" + (f' [{variant}]' if variant!='m0e0' else '') + (' - Validation build' if candidate else '')
    # No repository visibility API call or restriction; caller chooses visibility.
    return {'tag':tag,'prefix':prefix,'title':title,'prune':prune}

def check_release_absent(tag):
    repo=os.environ['GITHUB_REPOSITORY']
    existing=subprocess.run(['gh','release','view',tag,'--repo',repo],capture_output=True,text=True,timeout=60)
    if existing.returncode==0: raise RuntimeError('RELEASE_ALREADY_EXISTS: no overwrite; use publish=false for another test build or review a new revision')
    require('not found' in existing.stderr.lower() or 'http 404' in existing.stderr.lower(),'Release lookup failed; refusing duplicate risk')

def publish_gate(engine, rebuild=False):
    r=json.loads((DIST/'build-record.json').read_text())
    complete_record=json.loads((DIST/'output-set.json').read_text())
    require(complete_record.get('complete') is True and complete_record.get('engine')==engine and complete_record.get('build_id')==r['build_id'],'Incomplete or mismatched output set')
    plan=release_plan(r,engine,rebuild)
    if r['updater_mode']=='source-disabled' and flag_variant(r)=='m0e0':
        a=ROOT/'production-acceptance.json'; require(a.is_file(),'PRODUCTION_BLOCKED: exact-build acceptance record required')
        v=json.loads(a.read_text()); require(v.get('build_id')==r['build_id'] and all(v.get(k) is True for k in ('updater_isolation','platform_identity','both_installer_upgrades','runtime_portability','redistribution_review','rollback_review')),'PRODUCTION_BLOCKED: manual acceptance is incomplete or for different inputs')
    else:
        print('VALIDATION ONLY: not production approved; updater isolation and/or experimental flags unverified.')
    check_release_absent(plan['tag'])
    with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:
        for k,v in plan.items(): f.write(f'{k}={v}\n')

def collect(engine, folder):
    r=json.loads((DIST/'build-record.json').read_text()); folder=Path(folder)
    files=list(folder.glob('*.paf.exe')); require(len(files)==1,f'{engine}: expected one installer')
    p=files[0]; meta=json.loads(Path(str(p)+'.json').read_text()); h=digest(p)
    require(meta['sha256']==h and meta['app_id']==C['app_id'] and meta['version']==r['package_version'] and meta['engine']==engine,'Installer metadata mismatch')
    expected='official-3.9.26-source-compiled-bundled-nsis' if engine=='official' else 'independent-nsis'
    require(meta['provenance']==expected,'Installer provenance mismatch'); pe(p)
    listing=run([sevenzip(),'l','-slt','-sccUTF-8',p],120).replace('\\','/').lower()
    for entry in ('App/AppInfo/appinfo.ini','CompassPortable.exe',r['exe']):
        require(any(line.startswith('path = ') and (line[7:]==entry.lower() or line[7:].endswith('/'+entry.lower())) for line in listing.splitlines()),f'Installer payload missing {entry}')
    name=f"{C['app_id']}_{r['version']}-{r['revision']}-{flag_variant(r)}-{engine}.paf.exe"
    dest=DIST/name; require(not dest.exists(),'Installer collision'); shutil.copy2(p,dest)
    (DIST/(name+'.sha256')).write_text(h+'  '+name+'\n',encoding='ascii'); meta['file']=name; write_json(DIST/(name+'.json'),meta)

def complete(engine, rebuild=False):
    wanted={'custom-nsis':['custom-nsis'],'official':['official'],'both':['custom-nsis','official']}[engine]
    r=json.loads((DIST/'build-record.json').read_text()); files=[]
    for e in wanted:
        p=DIST/f"{C['app_id']}_{r['version']}-{r['revision']}-{flag_variant(r)}-{e}.paf.exe"; require(p.is_file(),f'INCOMPLETE_OUTPUT_SET: {e}')
        require((DIST/(p.name+'.sha256')).read_text().split()[0]==digest(p),'Installer checksum mismatch'); files.append(p.name)
    if not rebuild:
        z=list(DIST.glob('*.zip')); require(len(z)==1,'ZIP missing'); verify_zip(z[0]); files.insert(0,z[0].name)
    write_json(DIST/'output-set.json',{'complete':True,'engine':engine,'files':files,'build_id':r['build_id'],'optional_flags':r['optional_flags'],'production_eligible_source':r['updater_mode']=='source-disabled' and flag_variant(r)=='m0e0'})
    print('Complete requested output set (not necessarily production eligible).')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['stage','finalize','reuse','collect','complete','gate']); p.add_argument('--engine',default='custom-nsis'); p.add_argument('--folder'); p.add_argument('--rebuild',action='store_true'); a=p.parse_args()
    try:
        if a.command=='stage': stage()
        elif a.command=='finalize': finalize()
        elif a.command=='reuse': reuse()
        elif a.command=='collect': collect(a.engine,a.folder)
        elif a.command=='complete': complete(a.engine,a.rebuild)
        elif a.command=='gate': publish_gate(a.engine,a.rebuild)
    except Exception as e: print(f'ERROR: {e}',file=sys.stderr); sys.exit(1)
