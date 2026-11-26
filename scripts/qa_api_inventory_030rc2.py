"""Offline runtime evidence; not a CVE applicability verdict."""
import importlib.util, importlib.metadata, pathlib, shutil, sqlite3, ssl, subprocess, sys
import pip
vendor=pathlib.Path(pip.__file__).parent/'_vendor'
print('pip',pip.__version__,'vendor',vendor)
for n in ['setuptools','pip._vendor.setuptools','pip._vendor.pkg_resources','pip._vendor.setuptools.package_index']:
    try: s=importlib.util.find_spec(n); print(n, s.origin if s else 'NOT IMPORTABLE')
    except (ModuleNotFoundError, ImportError, AttributeError): print(n,'NOT IMPORTABLE')
for p in sorted(vendor.iterdir()):
    if 'setuptools' in p.name or 'pkg_resources' in p.name: print('actual vendor entry',p)
for n in ('setuptools','pkg_resources'):
    try: print('dist',n,importlib.metadata.version(n))
    except importlib.metadata.PackageNotFoundError: print('dist',n,'NOT INSTALLED')
for n in ['mount','umount','nsenter','login','infocmp','systemd-homed','homectl','perl','openssl']:
    print('binary',n,shutil.which(n))
for p in ('/usr/lib/systemd/systemd-homed','/lib/systemd/systemd-homed'):
    print('path',p,pathlib.Path(p).exists())
if shutil.which('perl'):
    p=subprocess.run(['perl','-MArchive::Tar','-e','print $Archive::Tar::VERSION'],capture_output=True,text=True,timeout=10)
    print('Perl Archive::Tar:',p.returncode,p.stdout,p.stderr)
print('ssl:',ssl.OPENSSL_VERSION,'sqlite:',sqlite3.sqlite_version)
with sqlite3.connect(':memory:') as c: print('SQLite build options:',[r[0] for r in c.execute('PRAGMA compile_options')])
print('Inventory only. No vulnerability waiver.')

# Package contents and paths, not file contents: no user data or credentials.
packages = ['bsdutils','util-linux','mount','login','libmount1','libsmartcols1','libuuid1','libblkid1','liblastlog2-2','libncursesw6','libtinfo6','ncurses-base','ncurses-bin','libsystemd0','libudev1','libacl1','perl-base','libsqlite3-0','libssl3t64','openssl','openssl-provider-legacy']
for pkg in packages:
    p=subprocess.run(['dpkg-query','-W','-f=${Package} ${Version} ${Status}\n',pkg],capture_output=True,text=True,timeout=10)
    print('dpkg',pkg,p.returncode,p.stdout.strip())
    if p.returncode==0:
        listing=subprocess.run(['dpkg-query','-L',pkg],capture_output=True,text=True,timeout=10,check=True)
        print('FILES',pkg,listing.stdout)
for name in ('mount','umount','nsenter','login','infocmp','openssl','rclone'):
    binary=shutil.which(name)
    if binary:
        import hashlib
        with open(binary,'rb') as stream: print('binary sha256',name,hashlib.file_digest(stream,'sha256').hexdigest())
for root in (pathlib.Path('/usr/lib'),pathlib.Path('/usr/local/lib'),pathlib.Path('/usr/share/perl5')):
    if root.is_dir():
        for path in root.rglob('*'):
            if path.name in ('systemd-homed','homectl','package_index.py','Tar.pm') or path.name.startswith('setuptools-'):
                print('review-path',path)
print('OpenSSL CLI:',subprocess.run(['openssl','version','-a'],capture_output=True,text=True,timeout=10,check=True).stdout)
