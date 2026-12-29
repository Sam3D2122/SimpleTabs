"""Crea SimpleTabs_Setup.exe: un solo file che installa SimpleTabs, da dare anche a chi non ha Python.

Usa la versione autonoma (prima: python crea_autonoma.py) e il compilatore C# gia' presente in Windows.
Uso: python crea_installer.py [cartella] [--prova]
Con --prova crea una variante che usa registro e cartelle separati, per i test.
"""
import io
import os
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'installer'
CSC = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'


def images(tmp: Path):
    """L'icona di SimpleTabs come .ico (tutte le misure) e come immagine per la finestra."""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtWidgets import QApplication
    import simpletabs
    app = QApplication.instance() or QApplication([])
    icon, blobs = simpletabs.app_icon(), []
    for s in (16, 20, 24, 32, 48, 64, 128, 256):
        buf = QBuffer(); buf.open(QIODevice.WriteOnly)
        icon.pixmap(s, s).save(buf, 'PNG')
        blobs.append((s, bytes(buf.data())))
    (tmp / 'logo.png').write_bytes(blobs[-1][1])
    pos, head, body = 6 + 16 * len(blobs), struct.pack('<3H', 0, 1, len(blobs)), b''
    for s, b in blobs:
        head += struct.pack('<4B2H2I', s % 256, s % 256, 0, 0, 1, 32, len(b), pos + len(body))
        body += b
    (tmp / 'SimpleTabs.ico').write_bytes(head + body)
    del app
    return simpletabs.VERSION


def personal(data: bytes) -> bool:
    """Vero se i dati contengono percorsi di chi crea l'installer (cartella utente o di lavoro)."""
    low = data.lower()
    return any(p.lower().encode(e) in low for d in (Path.home(), HERE) for p in (str(d), d.as_posix()) for e in ('utf-8', 'utf-16le'))


def check_clean(files: dict[str, bytes]):
    """L'installer va dato ad altri: niente percorsi, collegamenti o contenitori di chi lo crea."""
    bad = [n for n, b in files.items() if personal(b) or Path(n).suffix.lower() in ('.lnk', '.url', '.json', '.log')]
    if bad:
        sys.exit('Dati personali, non creo l\'installer: ' + ', '.join(bad[:10]))


def compile_cs(tmp: Path, out: Path, trial: bool, zip_file: Path | None):
    refs = ['System.dll', 'System.Core.dll', 'System.Drawing.dll', 'System.Windows.Forms.dll', 'System.IO.Compression.dll',
            'System.IO.Compression.FileSystem.dll', 'Microsoft.VisualBasic.dll']
    r = subprocess.run([str(CSC), '/nologo', '/utf8output', '/codepage:65001', '/optimize+', '/platform:x64',
                        f'/target:{"exe" if trial else "winexe"}', f'/out:{out}', f'/win32icon:{tmp / "SimpleTabs.ico"}',
                        f'/win32manifest:{SRC / "app.manifest"}', *(f'/r:{x}' for x in refs),
                        *(['/define:PROVA'] if trial else []), f'/res:{tmp / "logo.png"},logo.png',
                        *([f'/res:{zip_file},programma.zip'] if zip_file else []),
                        str(tmp / 'Versione.cs'), str(SRC / 'Installer.cs')], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        sys.exit(r.stdout + r.stderr)


def main():
    trial = '--prova' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = Path(args[0]).resolve() if args else HERE
    app = HERE / 'DT_nuova' if (HERE / 'DT_nuova' / 'SimpleTabs.exe').exists() else HERE / 'SimpleTabs'
    if not (app / 'SimpleTabs.exe').exists():
        sys.exit('Manca la versione autonoma: esegui prima crea_autonoma.py')
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        version = images(tmp)
        (tmp / 'Versione.cs').write_text(f'[assembly: System.Reflection.AssemblyVersion("{version}")]\n'
                                         f'[assembly: System.Reflection.AssemblyInformationalVersion("{version}")]\n', encoding='utf-8')
        compile_cs(tmp, tmp / 'Disinstalla.exe', trial, None)
        with zipfile.ZipFile(tmp / 'p.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for f in sorted(app.rglob('*')):
                if f.is_file():
                    z.write(f, f.relative_to(app).as_posix())
            z.write(tmp / 'Disinstalla.exe', 'Disinstalla.exe')
            z.write(tmp / 'SimpleTabs.ico', 'SimpleTabs.ico')
        files = {}
        with zipfile.ZipFile(tmp / 'p.zip') as z:
            for n in z.namelist():
                files[n] = z.read(n)
                if n.endswith('.zip'):
                    with zipfile.ZipFile(io.BytesIO(files[n])) as inner:
                        files.update({f'{n}/{k}': inner.read(k) for k in inner.namelist()})
        check_clean(files)
        setup = out / ('SimpleTabs_Setup_prova.exe' if trial else 'SimpleTabs_Setup.exe')
        compile_cs(tmp, setup, trial, tmp / 'p.zip')
        check_clean({setup.name: setup.read_bytes()})
        print(f'Creato {setup.name}: {setup.stat().st_size / 1e6:.0f} MB, versione {version}, da {app.name}')


if __name__ == '__main__':
    main()
