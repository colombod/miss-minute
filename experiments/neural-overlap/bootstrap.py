"""Install the pinned offline worker in a fresh macOS arm64 checkout."""
from pathlib import Path
import argparse,hashlib,json,platform,subprocess
D=Path('.private/neural-overlap')
SRC=Path('experiments/neural-overlap')
PIN='8f861f0f8ffca26a3d1d16f17f2594ea89abe7ac'
WEIGHTS='9d24e128b4f409db18227b8babb343016625921f'
JDK='https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_aarch64_mac_hotspot_21.0.13.1_2.tar.gz'
JDK_SHA='48067f2b7c958ed104a9d8a5749be7d25220b0a356b4d2d1bcfaab3e16ad0b14'
HASH=json.loads(Path('contracts/evidence/neural-overlap.json').read_text())['hashes']

def verify(path,h):
    with path.open('rb') as src:actual=hashlib.file_digest(src,'sha256').hexdigest()
    if h!=actual:raise ValueError('digest mismatch '+str(path))
def download(name,url,h=None,*,check=False):
    dest=D/name
    if not dest.exists() and not check:
        tmp=dest.with_suffix(dest.suffix+'.tmp')
        subprocess.run(['curl','-fsSL','--max-time','240',url,'-o',tmp],check=True)
        if h:verify(tmp,h)
        tmp.rename(dest)
    if h:verify(dest,h)
    if not dest.is_file():raise FileNotFoundError(dest)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='verify existing files without network or writes')
    parser.add_argument('--lists',action='store_true',help='also retrieve the public recording indexes')
    args=parser.parse_args()
    if (platform.system(),platform.machine())!=('Darwin','arm64'):raise SystemExit('native runtime pinned to macOS arm64')
    if not args.check:D.mkdir(parents=True,exist_ok=True)
    for k,h in HASH.items():
        name=Path(k).name
        if name.endswith('.jar'):
            lib='javacpp' if name.startswith('javacpp') else 'tensorflow-lite'
            version='1.5.14' if lib=='javacpp' else '2.21.0-1.5.14'
            jar=f'{lib}-{version}-macosx-arm64.jar' if name=='lite.jar' else name
            download(name,f'https://repo.maven.apache.org/maven2/org/bytedeco/{lib}/{version}/{jar}',h,check=args.check)
        elif name.endswith('.tflite'):
            part=name[5]
            download(name,f'https://raw.githubusercontent.com/breizhn/DTLN-aec/{WEIGHTS}/pretrained_models/dtln_aec_256_{part}.tflite',h,check=args.check)
        elif name.endswith('.onnx') or k.startswith('experiments/'):verify(Path(k),h)
    download('jdk.tgz',JDK,JDK_SHA,check=args.check)
    if not args.check and not (D/'jdk').exists():
        (D/'jdk').mkdir()
        subprocess.run(['tar','-xzf',D/'jdk.tgz','-C',D/'jdk','--strip-components=1'],check=True)
    javac=D/'jdk/Contents/Home/bin/javac'
    if not javac.is_file():raise FileNotFoundError(javac)
    if not args.check and not (D/'scored').exists():
        subprocess.run([javac,'-cp',f'{D}:{D}/*','-d',D,SRC/'DuplexAec.java',SRC/'Online.java'],check=True)
    for name in ['DuplexAec.class','DuplexAec$Part.class','Online.class']:
        if not (D/name).exists():raise FileNotFoundError(name)
    if args.lists:
        for folder in ('doubletalk','farend-singletalk','nearend-singletalk'):
            name='far' if folder.startswith('far') else folder
            download(name+'.json',f'https://api.github.com/repos/microsoft/AEC-Challenge/contents/datasets/test_set_icassp2022/{folder}?ref={PIN}',check=args.check)
    print('runtime inputs verified')
if __name__=='__main__':main()
