"""Crea SimpleTabs/: versione autonoma e leggera, che non richiede Python ne' PySide6 installati.

Non scarica niente: copia da questo PC solo i componenti che SimpleTabs usa davvero. I moduli di Python
necessari si ricavano dai test, che percorrono tutta l'app. Uso: python crea_autonoma.py
"""
import compileall
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINAL = HERE / 'SimpleTabs'
OUT = HERE / 'DT_nuova'     # si costruisce a parte: la versione in uso non viene toccata
BASE = Path(sys.base_prefix)
TAG = f'python{sys.version_info[0]}{sys.version_info[1]}'
# moduli usati solo in casi rari, che i test non toccano
EXTRA = ['winreg', '_strptime', 'traceback', 'encodings.idna', 'encodings.cp1252', 'encodings.cp850', 'encodings.mbcs',
         'encodings.utf_16', 'encodings.utf_8_sig', 'encodings.latin_1', 'encodings.ascii', 'encodings.oem']
QT_DLL = ['Qt6Core', 'Qt6Gui', 'Qt6Widgets', 'Qt6Svg', 'pyside6.abi3', 'msvcp140', 'msvcp140_1', 'msvcp140_2',
          'vcruntime140', 'vcruntime140_1']
PLUGINS = ['platforms/qwindows', 'imageformats/qico', 'imageformats/qjpeg', 'imageformats/qsvg',
           'imageformats/qwebp', 'imageformats/qgif']


def used_modules() -> dict[str, str]:
    """Moduli caricati eseguendo tutti i test: {nome: file}."""
    code = ("import sys,runpy\nruntime=set(sys.modules)\n"
            "try: runpy.run_path('test_simpletabs.py', run_name='__main__')\nexcept SystemExit: pass\n"
            + ''.join(f"import {m}\n" for m in EXTRA) +
            "print('@@' + '|'.join(f'{n}={getattr(m, \"__file__\", None) or \"\"}' for n, m in list(sys.modules.items())))")
    r = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], cwd=HERE, capture_output=True, text=True,
                       encoding='utf-8', timeout=100)
    if 'OK tutti i test passati' not in r.stdout:
        sys.exit('I test non passano, non creo niente:\n' + r.stdout[-500:] + r.stderr[-1500:])
    return dict(x.split('=', 1) for x in r.stdout.split('@@')[1].strip().split('|'))


def main():
    import PySide6
    import shiboken6
    import lingue
    qt, sh = Path(PySide6.__file__).parent, Path(shiboken6.__file__).parent
    mods = used_modules()
    if OUT.exists():
        if not (OUT / 'SimpleTabs.exe').exists():
            sys.exit(f'{OUT} esiste ma non l\'ho creata io: non la tocco.')
        shutil.rmtree(OUT)          # contiene solo il programma; i dati stanno in %APPDATA%
    OUT.mkdir()

    # Python: eseguibile, libreria e soli moduli usati, compilati dentro un archivio
    shutil.copy2(BASE / 'pythonw.exe', OUT / 'SimpleTabs.exe')
    for n in (f'{TAG}.dll', 'python3.dll', 'vcruntime140.dll', 'vcruntime140_1.dll'):
        shutil.copy2(BASE / n, OUT / n)
    lib = BASE / 'Lib'
    build = OUT / '_build'
    for name, file in mods.items():
        p = Path(file) if file else None
        if not p or 'site-packages' in p.parts:
            continue
        if p.suffix == '.pyd' and p.parent == BASE / 'DLLs':
            shutil.copy2(p, OUT / p.name)
        elif p.suffix == '.py' and lib in p.parents:
            dst = build / p.relative_to(lib)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
    if (OUT / '_ctypes.pyd').exists():
        shutil.copy2(next((BASE / 'DLLs').glob('libffi-*.dll')), OUT)
    compileall.compile_dir(build, quiet=1, legacy=True, optimize=2, stripdir=build)     # senza percorsi di questo PC
    with zipfile.ZipFile(OUT / f'{TAG}.zip', 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in build.rglob('*.pyc'):
            z.write(f, f.relative_to(build))
    shutil.rmtree(build)
    for n in (TAG, 'SimpleTabs'):
        (OUT / f'{n}._pth').write_text(f'{TAG}.zip\n.\n', encoding='ascii')

    # Qt: tre moduli invece di tutto PySide6
    (OUT / 'PySide6').mkdir(); (OUT / 'shiboken6').mkdir()
    for n in ('__init__.py', '_config.py', '_git_pyside_version.py', 'QtCore.pyd', 'QtGui.pyd', 'QtWidgets.pyd'):
        shutil.copy2(qt / n, OUT / 'PySide6' / n)
    for n in QT_DLL:
        shutil.copy2(qt / f'{n}.dll', OUT / 'PySide6')
    for n in PLUGINS:
        dst = OUT / 'PySide6' / 'plugins' / f'{n}.dll'
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(qt / 'plugins' / f'{n}.dll', dst)
    (OUT / 'PySide6' / 'translations').mkdir()
    for _, qm, _ in lingue.LANGUAGES.values():
        shutil.copy2(qt / 'translations' / f'{qm}.qm', OUT / 'PySide6' / 'translations')
    for n in ('__init__.py', '_config.py', '_git_shiboken_module_version.py', 'Shiboken.pyd', 'shiboken6.abi3.dll'):
        shutil.copy2(sh / n, OUT / 'shiboken6' / n)

    # SimpleTabs
    for n in ('simpletabs.py', 'lingue.py'):
        shutil.copy2(HERE / n, OUT / n)
    for d in (OUT, OUT / 'PySide6', OUT / 'shiboken6'):
        if not compileall.compile_dir(d, quiet=1, legacy=True, optimize=2, maxlevels=0, stripdir=OUT):
            sys.exit('Compilazione non riuscita: la versione in uso resta quella di prima.')
        for f in d.glob('*.py'):
            f.unlink()
    shutil.copy2(HERE / 'avvia.py', OUT)
    shutil.copy2(BASE / 'LICENSE.txt', OUT / 'LICENZA_Python.txt')
    (OUT / 'LICENZA_Qt.txt').write_text(
        'SimpleTabs usa Qt e PySide6 (The Qt Company), con licenza LGPL v3: https://www.gnu.org/licenses/lgpl-3.0.html\n'
        'Codice sorgente: https://code.qt.io. Le librerie sono file separati e si possono sostituire.\n', encoding='utf-8')
    shutil.copy2(HERE / 'LICENSE', OUT / 'LICENZA_SimpleTabs.txt')
    shutil.copy2(HERE / 'installer' / 'LGPL-3.0.txt', OUT / 'LICENZA_LGPL.txt')
    size = sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file())
    count = sum(1 for f in OUT.rglob('*') if f.is_file())
    old = HERE / 'DT_prima'
    try:
        if old.exists():
            shutil.rmtree(old)
        if FINAL.exists():
            with open(FINAL / 'SimpleTabs.exe', 'ab'):    # errore se e' in esecuzione: rinominare invece riuscirebbe
                pass
            FINAL.rename(old)
        OUT.rename(FINAL)
        shutil.rmtree(old, ignore_errors=True)
        where = FINAL
    except OSError:
        where = OUT
        print('SimpleTabs e\' aperto: la nuova versione verra\' usata al prossimo avvio con Avvia_SimpleTabs.bat')
    print(f'Creata {where.name}: {size / 1e6:.0f} MB, {count} file')


if __name__ == '__main__':
    main()
