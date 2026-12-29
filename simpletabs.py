"""SimpleTabs - contenitori per il desktop con schede.

Ogni finestra e' un *gruppo* che contiene uno o piu' *contenitori* (schede).
I file NON vengono mai spostati ne' copiati: un contenitore salva solo collegamenti.

Uso rapido
- Trascina l'intestazione di un contenitore sopra un altro -> diventano schede.
- Trascina una scheda fuori dalla barra -> si stacca; dentro la barra -> riordina.
- Pulsante "+" -> nuova scheda; "▾" -> arrotola. Doppio click sul titolo -> rinomina.
- Rotellina sulla barra -> cambia scheda. Trascinando un file sopra una scheda la apre.
- Durante lo spostamento i contenitori si agganciano ai bordi (Shift = niente aggancio).
- Scrivi dentro un contenitore per cercare; Esc annulla.
"""
from __future__ import annotations

import base64
import ctypes
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from ctypes import wintypes
from pathlib import Path

from PySide6.QtCore import (QEvent, QFile, QFileInfo, QFileSystemWatcher, QLibraryInfo, QLocale, QMimeData, QPoint, QProcess, QRect, QSize,
                            QStandardPaths,
                            Qt, QTimer, QTranslator, QUrl, Signal)
from PySide6.QtGui import (QBrush, QColor, QCursor, QDrag, QFont, QFontMetrics, QIcon, QImage, QImageReader,
                           QKeySequence, QLinearGradient, QPainter, QPen, QPixmap, QPolygon, QRegion, QShortcut)
from PySide6.QtWidgets import (QComboBox, QHeaderView, QTreeWidget, QTreeWidgetItem,
                               QCheckBox, QColorDialog, QDialog, QDialogButtonBox, QFormLayout, QGridLayout,
                               QHBoxLayout, QKeySequenceEdit, QLabel, QPushButton, QSlider,
                               QAbstractItemView, QApplication, QFileDialog, QFileIconProvider,
                               QInputDialog, QLineEdit, QListWidget, QListWidgetItem, QMenu,
                               QMessageBox, QStyle, QStyledItemDelegate, QSystemTrayIcon,
                               QToolTip, QVBoxLayout, QWidget)

import lingue
from lingue import LANGUAGES, tx

VERSION = '1.2.0'
APP_DIR = Path(os.environ.get('APPDATA', Path.home())) / 'SimpleTabs'
LAYOUT = APP_DIR / 'layout.json'

# Misure in px a 96 DPI
TAB_GAP = 6         # spazio tra una scheda e l'altra
TAB_PAD = 4         # spazio sopra e sotto le schede
HEADER_H = 30
ROLLED_H = 24       # altezza intestazione quando arrotolato
BTN_W = 24          # pulsanti "+" e "▾" a destra dell'intestazione
DETACH_DIST = 28    # px fuori dalla barra prima di staccare una scheda
SNAP = 12           # distanza di aggancio ai bordi
AUTOROLL_MS = 700

COLORS = {'Grafite': '#141820', 'Blu notte': '#13284a', 'Verde bosco': '#16382a',
          'Viola': '#33204a', 'Rosso vino': '#45181f', 'Ambra': '#4a3512'}
MIN_W, MIN_H = 170, 130  # dimensione minima di un contenitore
HANDLE_W = 16            # maniglia per spostare un gruppo di schede


# ------------------------------------------------------------------------- tema
# Stile "Neon": scuro, angoli smussati a 45°, bordi luminosi, effetto RGB a ciclo.
# Ispirato al genere "gaming RGB", nessun logo o grafica di terzi.
THEME = {'style': 'neon', 'accent': '#ff2a4f', 'accent2': '#00e5ff',
         'rgb': True, 'speed': 40, 'glow': 3}
_hue = [0.0]


def neon() -> bool:
    return THEME.get('style') == 'neon'


def accent(offset=0.0) -> QColor:
    if neon() and THEME.get('rgb'):
        return QColor.fromHsvF((_hue[0] + offset) % 1.0, 0.85, 1.0)
    return QColor(THEME['accent'])


def accent2() -> QColor:
    return QColor(THEME['accent2'])


def chamfer(r: QRect, c: int) -> QPolygon:
    """Rettangolo con angoli in alto a sinistra e in basso a destra tagliati."""
    return QPolygon([QPoint(r.left() + c, r.top()), QPoint(r.right(), r.top()),
                     QPoint(r.right(), r.bottom() - c), QPoint(r.right() - c, r.bottom()),
                     QPoint(r.left(), r.bottom()), QPoint(r.left(), r.top() + c)])


def draw_panel(p: QPainter, r: QRect, c: int):
    """Sagoma comune a tutta l'app: smussata nel tema Neon, arrotondata nel Classico."""
    if neon():
        p.drawPolygon(chamfer(r, c))
    else:
        p.drawRoundedRect(r, c, c)


def ink_for(color: str, opacity: float) -> QColor:
    """Testo chiaro o scuro secondo lo sfondo scelto; se e' molto trasparente resta chiaro."""
    dark_text = QColor(color).lightness() > 150 and opacity > 0.45
    return QColor('#12151b' if dark_text else '#f2f4f8')


def animations_on() -> bool:
    """Rispetta Windows > Accessibilita' > Effetti di animazione: se spenti i colori restano fermi."""
    on = wintypes.BOOL(True)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)  # SPI_GETCLIENTAREAANIMATION
    return bool(on.value)


class _LastInput(ctypes.Structure):
    _fields_ = [('size', wintypes.UINT), ('time', wintypes.DWORD)]


def idle_ms() -> int:
    """Da quanto tempo non si toccano mouse e tastiera."""
    li = _LastInput(ctypes.sizeof(_LastInput), 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return (ctypes.windll.kernel32.GetTickCount() - li.time) & 0xffffffff


_window_at = ctypes.WINFUNCTYPE(wintypes.HWND, wintypes.POINT)(('WindowFromPoint', ctypes.windll.user32))


def on_top(w: QWidget) -> bool:
    """Vero se almeno un punto della cornice non e' coperto da altre finestre."""
    me, r = int(w.winId()), wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(wintypes.HWND(me), ctypes.byref(r))
    d = round(8 * w.devicePixelRatioF())
    xs = [r.left + d + (r.right - r.left - 2 * d) * k // 6 for k in range(7)]
    ys = [r.top + d + (r.bottom - r.top - 2 * d) * k // 6 for k in range(7)]
    points = [(x, y) for x in xs[1:-1] for y in (ys[0], ys[-1])] + [(x, y) for y in ys[1:-1] for x in (xs[0], xs[-1])]
    return any(_window_at(wintypes.POINT(x, y)) == me for x, y in points)


def app_icon() -> QIcon:
    """Icona originale: contenitore con due schede. Disegnata a ogni misura, sempre nitida."""
    ico = QIcon()
    for s in (16, 20, 24, 32, 48, 64, 128, 256):
        pm = QPixmap(s, s); pm.fill(Qt.transparent)
        p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
        p.scale(s / 64, s / 64)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#00e5ff')); p.drawRoundedRect(QRect(6, 8, 25, 20), 5, 5)
        p.setBrush(QColor('#ff2a4f')); p.drawRoundedRect(QRect(34, 8, 24, 20), 5, 5)
        p.setBrush(QColor('#171c27')); p.setPen(QPen(QColor('#00e5ff'), 4))
        p.drawRoundedRect(QRect(6, 20, 52, 36), 7, 7)
        p.setPen(Qt.NoPen); p.setBrush(QColor('#f2f4f8'))
        for x in (16, 28, 40):
            p.drawRoundedRect(QRect(x, 33, 8, 10), 2, 2)
        p.end(); ico.addPixmap(pm)
    return ico


def app_qss() -> str:
    a, b = THEME['accent'], THEME['accent2']
    families = ','.join(f"'{f}'" for f in ui_families())
    rad = 0 if neon() else 6
    return f"""
    QWidget {{ color:#e6e8ee; font-family:{families}; font-size:9pt; }}
    QDialog, QMessageBox, QInputDialog, QWidget#hub {{ background:#0b0d12; }}
    QLabel, QCheckBox {{ background:transparent; }}
    QToolTip {{ background:#171b24; color:#e6e8ee; border:1px solid #3a404c; padding:4px; }}
    QTreeWidget, QListView {{ background:#0f1218; border:1px solid #232834; border-radius:{rad}px; outline:none; }}
    QDialog QListView::item {{ padding:2px 6px; border:none; }}
    QDialog QListView::item:hover {{ background:#161a23; }}
    QDialog QListView::item:selected {{ background:#222a3a; color:white; }}
    QTreeWidget::item {{ padding:6px 4px; border:none; }}
    QTreeWidget::item:hover {{ background:#161a23; }}
    QTreeWidget::item:selected {{ background:#222a3a; color:white; }}
    QHeaderView {{ background:#11141b; border:none; }}
    QHeaderView::section {{ background:#11141b; color:#8b93a3; border:none; border-bottom:1px solid #2a2f3a;
                            padding:6px; font-weight:600; }}
    QPushButton {{ background:#171b24; border:1px solid #2f3541; border-radius:{rad}px; padding:6px 14px; }}
    QPushButton:hover {{ border-color:{b}; background:#1d2230; }}
    QPushButton:pressed {{ background:#0f1218; }}
    QPushButton:focus {{ border-color:{b}; }}
    QPushButton:disabled {{ color:#5b6270; border-color:#1f242e; background:#11141b; }}
    QPushButton:default, QPushButton#primary {{ border-color:{a}; }}
    QPushButton#danger:hover {{ border-color:#ff5a5a; color:#ff9a9a; }}
    QLineEdit, QComboBox {{ background:#0f1218; border:1px solid #2f3541; border-radius:{rad}px; padding:5px 8px;
                 selection-background-color:{b}; selection-color:#0b0d12; }}
    QLineEdit:focus, QComboBox:focus {{ border-color:{b}; }}
    QComboBox QAbstractItemView {{ background:#0f1218; selection-background-color:#222a3a; }}
    QSlider {{ background:transparent; min-height:22px; }}
    QSlider::groove:horizontal {{ height:4px; background:#2a303c; border-radius:2px; }}
    QSlider::sub-page:horizontal {{ background:{b}; border-radius:2px; }}
    QSlider::handle:horizontal {{ width:12px; height:12px; margin:-6px 0; background:#0b0d12; border:2px solid {b};
                                  border-radius:{0 if neon() else 7}px; }}
    QSlider::handle:horizontal:hover, QSlider::handle:horizontal:focus {{ background:{b}; }}
    QCheckBox {{ spacing:8px; }}
    QCheckBox:disabled {{ color:#5b6270; }}
    QCheckBox::indicator {{ width:14px; height:14px; border:1px solid #4a5160; background:#0f1218;
                            border-radius:{0 if neon() else 3}px; }}
    QCheckBox::indicator:hover {{ border-color:{b}; }}
    QCheckBox::indicator:checked {{ background:{b}; border-color:{b}; }}
    QCheckBox::indicator:disabled {{ background:#2a303c; border-color:#2a303c; }}
    QSlider::sub-page:horizontal:disabled {{ background:#3a4150; }}
    QSlider::handle:horizontal:disabled {{ border-color:#3a4150; background:#0b0d12; }}
    QMenu {{ background:#0f1218; border:1px solid #3a404c; padding:4px; }}
    QMenu::item {{ padding:6px 26px 6px 26px; }}
    QMenu::item:selected {{ background:#222a3a; color:white; }}
    QMenu::item:disabled {{ color:#5b6270; }}
    QMenu::separator {{ height:1px; background:#2a2f3a; margin:4px 8px; }}
    QMenu::indicator {{ width:8px; height:8px; left:9px; border:1px solid #4a5160; }}
    QMenu::indicator:checked {{ background:{b}; border-color:{b}; }}
    QLabel#title {{ color:white; font-size:14pt; font-weight:600; }}
    QLabel#hint {{ color:#8b93a3; }}
    QScrollBar:vertical {{ background:transparent; width:10px; }}
    QScrollBar::handle:vertical {{ background:#343b48; min-height:24px; border-radius:3px; margin:1px; }}
    QScrollBar::handle:vertical:hover {{ background:#4a5263; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height:0; width:0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background:transparent; }}
    """


def apply_app_style():
    app = QApplication.instance()
    if app:
        app.setStyleSheet(app_qss())


# ------------------------------------------------------------------------ lingua
_translator: list[QTranslator] = []


def system_language() -> str:
    """La lingua di Windows, se SimpleTabs la conosce; altrimenti inglese."""
    for name in QLocale.system().uiLanguages():
        if name[:2].lower() in LANGUAGES:
            return name[:2].lower()
    return 'en'


def ui_families() -> list[str]:
    """Segoe UI, poi il carattere giusto per i segni cinesi o giapponesi (hanno forme diverse)."""
    return ['Segoe UI', *LANGUAGES[lingue.code()][2]]


def ui_font(size=9) -> QFont:
    f = QFont(ui_families()); f.setPointSize(size)
    return f


def apply_language(code: str):
    code = lingue.set_code(code)
    app = QApplication.instance()
    while _translator:
        app.removeTranslator(_translator.pop())
    tr = QTranslator(app)   # testi standard di Qt, come la finestra dei colori
    if tr.load(LANGUAGES[code][1], QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(tr); _translator.append(tr)


def new_id() -> str:
    return os.urandom(6).hex()


# --------------------------------------------------------------------------- dati
def folder_title(path: str) -> str:
    return os.path.basename(os.path.normpath(path)) or path


def sort_key(how: str):
    return {
        'name': lambda p: display_name(p).lower(),
        'type': lambda p: (not os.path.isdir(p), Path(p).suffix.lower(), Path(p).name.lower()),
        'date': lambda p: -(os.path.getmtime(p) if os.path.exists(p) else 0),
    }[how]


class Box:
    """Un contenitore: un elenco scelto dall'utente oppure, con 'folder', il contenuto di una cartella."""

    def __init__(self, title=None, items=None, id=None, folder=None, sort='name', rule=None):
        self.id = id or new_id()
        self.title = title or tx('Nuovo contenitore')
        self.items: list[str] = list(items or [])
        self.folder = os.path.normpath(folder) if folder else None
        self.sort = sort if sort in ('name', 'type', 'date') else 'name'
        self.rule = None if self.folder else clean_rule(rule)   # file che entrano da soli
        self.found = True       # la cartella esiste ed e' leggibile
        if self.folder:
            self.rescan()

    def rescan(self) -> bool:
        """Rilegge la cartella; vero se qualcosa e' cambiato. I file nascosti restano fuori."""
        if not self.folder:
            return False
        rows = []
        try:
            with os.scandir(self.folder) as it:
                for e in it:
                    try:
                        st = e.stat(follow_symlinks=False)
                        if st.st_file_attributes & 6:       # nascosto o di sistema
                            continue
                        rows.append((e.path, not e.is_dir(), e.name.lower(), st.st_mtime))
                    except OSError:
                        continue
            found = True
        except OSError:
            found = False
        rows.sort(key={'name': lambda r: (r[1], r[2]), 'date': lambda r: (-r[3], r[2]),
                       'type': lambda r: (r[1], os.path.splitext(r[2])[1], r[2])}[self.sort])
        items = [r[0] for r in rows]
        changed = items != self.items or found != self.found
        self.items, self.found = items, found
        return changed

    def to_json(self):
        d = {'id': self.id, 'title': self.title, 'items': [] if self.folder else self.items}
        return ({**d, 'folder': self.folder, 'sort': self.sort} if self.folder
                else {**d, 'rule': self.rule} if self.rule else d)

    @classmethod
    def from_json(cls, d):
        return cls(d.get('title', tx('Contenitore')), d.get('items', []), d.get('id'), d.get('folder'), d.get('sort'), d.get('rule'))


# --------------------------------------------------------------------- contenuto
_icon_cache: dict[tuple, QIcon] = {}


def site_icon(path: str) -> QIcon | None:
    """Per i siti web: tessera colorata con l'iniziale (Windows mostrerebbe un foglio bianco)."""
    if not path.lower().endswith('.url'):
        return None
    try:
        text = Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    m = re.search(r'(?im)^URL=https?://([^/\r\n?#]+)', text)
    if not m or re.search(r'(?im)^IconFile=.', text):   # ha gia' un'icona sua
        return None
    letter = next((c for c in Path(path).stem if c.isalnum()), '?').upper()
    hue = sum(ord(c) * (k + 7) for k, c in enumerate(m[1].lower().removeprefix('www.'))) * 47 % 360
    return QIcon(tile_pixmap(letter, QColor.fromHsv(hue, 165, 150)))


def system_icon(path: str) -> QIcon:
    return site_icon(path) or QFileIconProvider().icon(QFileInfo(path))


def file_icon(path: str) -> QIcon:
    """Icona scelta dall'utente o di Windows, tenuta in memoria: cambiare scheda non rilegge il disco."""
    custom = ICONS.get(path)
    try:
        key = (path, custom, os.stat(path).st_mtime_ns)
    except OSError:
        key = (path, custom, None)
    if key not in _icon_cache:
        if len(_icon_cache) > 1500:
            _icon_cache.clear()
        pm = QPixmap(str(ICONS_DIR / custom)) if custom else None
        _icon_cache[key] = QIcon(pm) if pm is not None and not pm.isNull() else system_icon(path)
    return _icon_cache[key]


def display_name(path: str) -> str:
    """Nome come lo mostra il desktop: senza .lnk / .url."""
    p = Path(path)
    return (p.stem if p.suffix.lower() in ('.lnk', '.url') else p.name) or path


def open_path(path: str, parent=None):
    if not os.path.exists(path):
        QMessageBox.warning(parent, tx('File non trovato'),
                            tx('"{name}" non esiste più in questa posizione:\n{path}', name=display_name(path), path=path))
        return
    try:
        os.startfile(path)
    except OSError as e:
        if getattr(e, 'winerror', None) != 1223:  # 1223 = richiesta annullata dall'utente
            QMessageBox.warning(parent, tx('Impossibile aprire'), f'{display_name(path)}\n{e.strerror}')


# ---------------------------------------------------------------- collegamenti
LINKS_DIR = APP_DIR / 'collegamenti'   # solo i collegamenti creati da SimpleTabs


def as_url(text: str) -> str | None:
    """'youtube.com' -> 'https://youtube.com'; None se non e' un indirizzo."""
    t = text.strip()
    if not t or any(c.isspace() for c in t) or os.path.exists(t):
        return None
    if re.match(r'(?i)^[a-z][a-z0-9+.-]+:', t):        # http:, mailto:, steam:... (non C:)
        if t.lower().startswith(('javascript:', 'data:', 'file:')) or re.match(r'^[\w.-]+:\d+(/|$)', t):
            return 'http://' + t if re.match(r'^[\w.-]+:\d+(/|$)', t) else None
        return t
    return 'https://' + t if re.match(r'(?i)^([a-z0-9-]+\.)+[a-z]{2,}([/?#:].*)?$', t) \
        and Path(t).suffix.lower() not in ('.exe', '.lnk', '.bat', '.txt', '.pdf') else None


def split_command(text: str) -> tuple[str, str] | None:
    """Separa percorso e argomenti: "C:\\a b\\x.exe" -opz. None se il file non esiste."""
    t = os.path.expandvars(text.strip())

    def real(p):
        return p if os.path.isabs(p) and os.path.exists(p) else None

    if t.startswith('"'):
        path, _, args = t[1:].partition('"')
        found = real(path) or shutil.which(path)
    else:
        words = t.split(' ')
        for n in range(len(words), 0, -1):             # il percorso piu' lungo che esiste davvero
            found, args = real(' '.join(words[:n]).strip()), ' '.join(words[n:])
            if found:
                break
        else:
            found = shutil.which(words[0]) if words[0] else None   # "notepad" -> C:\Windows\...
            args = ' '.join(words[1:])
    return (os.path.normpath(found), args.strip()) if found else None


def suggest_name(text: str) -> str:
    url = as_url(text)
    if url:
        host = QUrl(url).host().removeprefix('www.')
        return host or url.split(':', 1)[1].strip('/')[:40] or url
    cmd = split_command(text)
    if not cmd:
        return ''
    return Path(cmd[0]).stem if os.path.isfile(cmd[0]) else display_name(cmd[0])


REMOVED: dict[str, tuple[bytes, str | None]] = {}   # file cancellati in questa sessione: contenuto e icona


def is_link(path: str) -> bool:
    return LINKS_DIR in Path(path).parents


def delete_link(path: str) -> bool:
    """Cancella il file di un collegamento creato da SimpleTabs; il contenuto resta in memoria per Annulla."""
    f = Path(path)
    try:
        data = f.read_bytes()
        f.unlink()
    except FileNotFoundError:
        return True
    except OSError:
        return False        # file occupato: si riprova al prossimo salvataggio
    REMOVED[path] = (data, ICONS.pop(path, None))
    if f.parent != LINKS_DIR:
        try:
            f.parent.rmdir()    # sottocartella dei nomi ripetuti, solo se vuota
        except OSError:
            pass
    return True


def revive_links(paths):
    """Annulla la cancellazione: rimette i file al loro posto, con la loro icona."""
    for p in paths:
        if p in REMOVED:
            data, icon = REMOVED[p]
            try:
                Path(p).parent.mkdir(parents=True, exist_ok=True)
                Path(p).write_bytes(data)
            except OSError:
                log_error(); continue
            del REMOVED[p]
            if icon:
                ICONS[p] = icon


def recycle(f: Path):
    QFile.moveToTrash(str(f))


def link_file(name: str, ext: str) -> Path:
    """Percorso libero nella cartella dei collegamenti, con un nome valido per Windows.
    Se il nome e' gia' usato si passa a una sottocartella (2, 3...): il nome resta quello scelto e il
    collegamento con quel nome, in uso o ancora annullabile, non viene toccato."""
    LINKS_DIR.mkdir(parents=True, exist_ok=True)
    clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', name)
    clean = ' '.join(clean.split()).strip('. ')[:80] or tx('Collegamento')
    if re.match(r'(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)', clean):
        clean = '_' + clean
    f, n = LINKS_DIR / (clean + ext), 2
    while f.exists() or str(f) in REMOVED:
        f = LINKS_DIR / str(n) / (clean + ext)
        n += 1
    f.parent.mkdir(exist_ok=True)
    return f


def create_link(target: str, name: str = '') -> str:
    """Crea il collegamento e ne restituisce il percorso. ValueError con un messaggio se non si puo'."""
    url = as_url(target)
    if url:
        q = QUrl(url)
        if not q.isValid():
            raise ValueError(tx('Questo indirizzo non è valido.'))
        f = link_file(name or suggest_name(target), '.url')
        f.write_bytes(b'[InternetShortcut]\r\nURL=' + bytes(q.toEncoded()) + b'\r\n')
        return str(f)
    cmd = split_command(target)
    if not cmd:
        raise ValueError(tx('Non trovo questo file. Controlla il percorso, oppure sceglilo con File… o Cartella…'))
    path, args = cmd
    if not args and (not name or name == suggest_name(target) or name == display_name(path)):
        return path                                    # nome normale: basta puntare al file
    f = link_file(name or suggest_name(target), '.lnk')
    tmp = LINKS_DIR / f'{new_id()}.lnk'
    # i valori passano come variabili d'ambiente: nessun testo dell'utente diventa codice
    env = dict(os.environ, DT_LNK=str(tmp), DT_TARGET=path, DT_ARGS=args,
               DT_DIR=str(Path(path).parent if os.path.isfile(path) else path))
    subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                    '$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:DT_LNK);'
                    '$s.TargetPath=$env:DT_TARGET;$s.Arguments=$env:DT_ARGS;'
                    '$s.WorkingDirectory=$env:DT_DIR;$s.Save()'],
                   env=env, creationflags=subprocess.CREATE_NO_WINDOW, timeout=20, capture_output=True)
    if not tmp.exists():
        raise ValueError(tx('Windows non è riuscito a creare il collegamento.'))
    os.replace(tmp, f)
    return str(f)


# ------------------------------------------------------ Windows: app installate e icone
ctypes.windll.ole32.CoInitialize(None)   # richiesto da collegamenti e icone; ripeterlo e' innocuo


class _GUID(ctypes.Structure):
    _fields_ = [('a', wintypes.DWORD), ('b', wintypes.WORD), ('c', wintypes.WORD), ('d', ctypes.c_ubyte * 8)]

    def __init__(self, text):
        super().__init__()
        ctypes.oledll.ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(self))


def _com(ptr, index, *types):
    """Metodo numero 'index' di un oggetto COM."""
    table = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[index])
    return lambda *a: fn(ptr, *a)


def _release(ptr):
    if ptr:
        table = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(ptr)


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('w', wintypes.LONG), ('h', wintypes.LONG), ('planes', wintypes.WORD),
                ('bits', wintypes.WORD), ('comp', wintypes.DWORD), ('image', wintypes.DWORD),
                ('x', wintypes.LONG), ('y', wintypes.LONG), ('used', wintypes.DWORD),
                ('important', wintypes.DWORD), ('colors', wintypes.DWORD * 3)]


def shell_icon(name: str, size=256) -> QPixmap | None:
    """Icona vera di un file o di un'app ('shell:AppsFolder\\...'), nitida e senza freccetta."""
    item, bmp = ctypes.c_void_p(), wintypes.HBITMAP()
    try:
        ctypes.oledll.shell32.SHCreateItemFromParsingName(
            ctypes.c_wchar_p(name), None, ctypes.byref(_GUID('{bcc18b79-ba16-442f-80c4-8a59c30c463b}')),
            ctypes.byref(item))
        _com(item, 3, wintypes.SIZE, ctypes.c_int, ctypes.c_void_p)(
            wintypes.SIZE(size, size), 0x4, ctypes.byref(bmp))      # 0x4 = solo icona, mai anteprime
    except OSError:
        return None
    finally:
        _release(item)
    gdi, user = ctypes.windll.gdi32, ctypes.windll.user32
    user.GetDC.restype = wintypes.HDC
    dc = wintypes.HDC(user.GetDC(None))
    try:
        info = _BITMAPINFO(size=40)
        gdi.GetDIBits(dc, bmp, 0, 0, None, ctypes.byref(info), 0)
        w, h = info.w, abs(info.h)
        if not w or not h:
            return None
        info = _BITMAPINFO(size=40, w=w, h=-h, planes=1, bits=32)
        buf = ctypes.create_string_buffer(w * h * 4)
        gdi.GetDIBits(dc, bmp, 0, h, buf, ctypes.byref(info), 0)
    finally:
        user.ReleaseDC(None, dc)
        gdi.DeleteObject(bmp)
    raw = buf.raw
    alpha = raw[3::4]
    if not any(alpha):
        fmt = QImage.Format_RGB32
    elif any(c > t for k in range(3) for c, t in zip(raw[k::4], alpha)):
        fmt = QImage.Format_ARGB32                  # colori non premoltiplicati
    else:
        fmt = QImage.Format_ARGB32_Premultiplied
    return QPixmap.fromImage(QImage(raw, w, h, w * 4, fmt).copy())


def create_app_link(app_id: str, name: str) -> str:
    """Collegamento a un'app installata, anche del Microsoft Store: resta valido dopo gli aggiornamenti."""
    f = link_file(name, '.lnk')
    link, store, pidl = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    try:
        ctypes.oledll.ole32.CoCreateInstance(
            ctypes.byref(_GUID('{00021401-0000-0000-c000-000000000046}')), None, 1,
            ctypes.byref(_GUID('{000214f9-0000-0000-c000-000000000046}')), ctypes.byref(link))
        ctypes.oledll.shell32.SHParseDisplayName(
            ctypes.c_wchar_p('shell:AppsFolder\\' + app_id), None, ctypes.byref(pidl), 0, None)
        _com(link, 5, ctypes.c_void_p)(pidl)                        # SetIDList
        _com(link, 0, ctypes.c_void_p, ctypes.c_void_p)(
            ctypes.byref(_GUID('{0000010b-0000-0000-c000-000000000046}')), ctypes.byref(store))
        _com(store, 6, ctypes.c_wchar_p, wintypes.BOOL)(str(f), True)   # IPersistFile::Save
    except OSError as e:
        raise ValueError(tx('Windows non è riuscito a creare il collegamento a {name}.', name=name)) from e
    finally:
        _release(store); _release(link)
        ctypes.windll.ole32.CoTaskMemFree(pidl)
    return str(f)


LIST_APPS = ('[Console]::OutputEncoding=[Text.Encoding]::UTF8;'
             'ConvertTo-Json -Compress @(Get-StartApps | Select-Object Name,AppID)')
HIDE_APPS = re.compile(r'(?i)uninstall|disinstalla|désinstall|desinstalar|удалить|деинсталл|卸载|アンインストール|readme|leggimi|release notes|^https?:')


def parse_apps(text: str) -> list[tuple[str, str]]:
    seen, out = set(), []
    for a in json.loads(text.lstrip('\ufeff') or '[]'):
        name, app = (a.get('Name') or '').strip(), a.get('AppID') or ''
        if name and app and name.lower() not in seen and not HIDE_APPS.search(name) and not HIDE_APPS.search(app):
            seen.add(name.lower())
            out.append((name, app))
    return sorted(out, key=lambda x: x[0].lower())


def paths_from_mime(md) -> list[str]:
    """File trascinati o incollati; i link del browser diventano collegamenti."""
    out = []
    for u in md.urls():
        if u.toLocalFile():
            out.append(os.path.normpath(u.toLocalFile()))
        elif u.scheme() in ('http', 'https'):
            out.append(create_link(u.toString()))
    if not out and md.hasText() and re.match(r'(?i)^https?://\S+$', md.text().strip()):
        out.append(create_link(md.text().strip()))
    return out


# ------------------------------------------------------------ icone personalizzate
ICONS_DIR = APP_DIR / 'icone'
ICONS: dict[str, str] = {}      # percorso dell'elemento -> nome del PNG in ICONS_DIR


def set_icon(paths, pixmap: QPixmap | None):
    """Assegna un'icona (una copia, cosi' l'originale si puo' spostare); None = quella di Windows."""
    name = None
    if pixmap is not None:
        ICONS_DIR.mkdir(parents=True, exist_ok=True)
        name = f'{new_id()}.png'
        if not pixmap.save(str(ICONS_DIR / name), 'PNG'):
            raise OSError(tx('Non riesco a salvare l\'icona.'))
    for p in paths:
        if name:
            ICONS[p] = name
        else:
            ICONS.pop(p, None)


def square(pm: QPixmap) -> QPixmap:
    """Porta un'immagine a 256x256 senza deformarla."""
    out = QPixmap(256, 256); out.fill(Qt.transparent)
    small = pm.scaled(256, 256, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    p = QPainter(out)
    p.drawPixmap((256 - small.width()) // 2, (256 - small.height()) // 2, small)
    p.end()
    return out


def icon_from_file(path: str) -> QPixmap | None:
    ext = Path(path).suffix.lower()
    if ext in ('.exe', '.dll', '.lnk'):
        pm = shell_icon(os.path.normpath(path))
    elif ext == '.ico':
        pm = QIcon(path).pixmap(256, 256)
    else:
        reader = QImageReader(path); reader.setAutoTransform(True)
        size = reader.size()
        if size.isValid() and max(size.width(), size.height()) > 1024:   # foto enormi: basta una copia ridotta
            reader.setScaledSize(size.scaled(1024, 1024, Qt.KeepAspectRatio))
        pm = QPixmap.fromImage(reader.read())
    return square(pm) if pm is not None and not pm.isNull() else None


def tile_pixmap(text: str, color: QColor) -> QPixmap:
    """Tessera colorata con una o due lettere, o un'emoji."""
    pm = QPixmap(256, 256); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen); p.setBrush(color)
    p.drawRoundedRect(QRect(20, 20, 216, 216), 40, 40)
    f = ui_font(); f.setPixelSize(140); f.setWeight(QFont.DemiBold)
    wide = QFontMetrics(f).horizontalAdvance(text)
    if wide > 180:
        f.setPixelSize(max(40, 140 * 180 // wide))
    p.setFont(f)
    p.setPen(QColor('#12151b' if color.lightness() > 165 else 'white'))
    p.drawText(QRect(20, 14, 216, 216), Qt.AlignCenter, text)
    p.end()
    return pm


class AppPicker(QDialog):
    """Elenco delle app installate, con le icone vere. Dopo exec() le scelte sono in .chosen."""
    cache: list[tuple[str, str]] = []
    icons: dict[str, QPixmap] = {}

    def __init__(self, parent=None, many=True):
        super().__init__(parent, Qt.WindowStaysOnTopHint)
        self.chosen: list[tuple[str, str]] = []
        self.setWindowTitle(tx('App installate'))
        self.resize(460, 540)
        lay = QVBoxLayout(self); lay.setContentsMargins(18, 16, 18, 16); lay.setSpacing(10)
        t = QLabel(tx('App installate')); t.setObjectName('title'); lay.addWidget(t)
        self.find = QLineEdit(); self.find.setPlaceholderText(tx('Cerca un\'app')); self.find.setClearButtonEnabled(True)
        lay.addWidget(self.find)
        self.list = QListWidget(); self.list.setIconSize(QSize(32, 32)); self.list.setUniformItemSizes(True)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection if many else QAbstractItemView.SingleSelection)
        lay.addWidget(self.list, 1)
        self.info = QLabel(); self.info.setObjectName('hint'); lay.addWidget(self.info)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok = bb.button(QDialogButtonBox.Ok); self.ok.setText(tx('Aggiungi') if many else tx('Usa questa icona'))
        bb.button(QDialogButtonBox.Cancel).setText(tx('Annulla'))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); lay.addWidget(bb)
        self.many = many
        self.find.textChanged.connect(self._filter)
        self.find.installEventFilter(self)
        self.list.itemSelectionChanged.connect(self._sel)
        self.list.itemDoubleClicked.connect(lambda _: self.accept())
        self._todo: list[QListWidgetItem] = []
        self._loader = QTimer(self, interval=0, timeout=self._next_icons)
        self.proc = QProcess(self)
        self.proc.finished.connect(self._loaded)
        self.proc.errorOccurred.connect(lambda _: self._loaded())
        self._fill()
        if not self.cache:
            self.info.setText(tx('Cerco le app installate…'))
        self.proc.start('powershell', ['-NoProfile', '-NonInteractive', '-Command', LIST_APPS])

    def _loaded(self, *_):
        try:
            apps = parse_apps(bytes(self.proc.readAllStandardOutput()).decode('utf-8', 'replace'))
        except (ValueError, AttributeError):
            apps = []
        if apps and apps != self.cache:
            AppPicker.cache = apps
            self._fill()
        elif not self.cache:
            self.info.setText(tx('Windows non ha restituito l\'elenco. Chiudi e riprova, oppure usa File…'))

    def _fill(self):
        keep = {it.data(Qt.UserRole) for it in self.list.selectedItems()}
        self.list.clear()
        blank = QPixmap(32, 32); blank.fill(Qt.transparent)
        for name, app in self.cache:
            it = QListWidgetItem(QIcon(self.icons.get(app, blank)), name, self.list)
            it.setData(Qt.UserRole, app)
            it.setSizeHint(QSize(0, 42))
            it.setSelected(app in keep)
        self._todo = [self.list.item(k) for k in range(self.list.count())
                      if self.list.item(k).data(Qt.UserRole) not in self.icons]
        if self._todo:
            self._loader.start()
        self._filter(self.find.text())

    def _next_icons(self):
        """Poche icone alla volta: la finestra risponde anche mentre si caricano."""
        end = time.monotonic() + 0.015
        while self._todo and time.monotonic() < end:
            it = self._todo.pop(0)
            app = it.data(Qt.UserRole)
            pm = shell_icon('shell:AppsFolder\\' + app, 48)
            if pm:
                self.icons[app] = pm
                it.setIcon(QIcon(pm))
        if not self._todo:
            self._loader.stop()

    def _filter(self, text):
        words = text.lower().split()
        first, n = None, 0
        for k in range(self.list.count()):
            it = self.list.item(k)
            hide = not all(w in it.text().lower() for w in words)
            it.setHidden(hide)
            n += not hide
            first = first or (it if not hide else None)
        if words:
            self.list.clearSelection()
            if first:
                self.list.setCurrentItem(first)
        self._sel()
        if self.list.count() and not n:
            self.info.setText(tx('Nessuna app contiene "{text}".', text=text.strip()))

    def _sel(self):
        n = len(self.list.selectedItems())
        self.ok.setEnabled(n > 0)
        if self.list.count():
            self.info.setText(tx('Ctrl+click per sceglierne più di una.') if self.many and n < 2
                              else tx('{n} app scelte.', n=n) if n > 1 else '')

    def eventFilter(self, obj, e):
        if obj is self.find and e.type() == QEvent.KeyPress and e.key() in (Qt.Key_Down, Qt.Key_Up,
                                                                             Qt.Key_PageDown, Qt.Key_PageUp):
            self.list.setFocus()
            QApplication.sendEvent(self.list, e)
            return True
        return super().eventFilter(obj, e)

    def accept(self):
        self.chosen = [(it.text(), it.data(Qt.UserRole)) for it in self.list.selectedItems()]
        if self.chosen:
            super().accept()

    def done(self, r):
        self._loader.stop()
        self.proc.blockSignals(True)
        if self.proc.state() != QProcess.NotRunning:
            self.proc.kill(); self.proc.waitForFinished(500)
        super().done(r)


class IconDialog(QDialog):
    """Cambia icona: un'immagine, l'icona di un'app, oppure una tessera con lettere o emoji."""

    def __init__(self, paths, parent=None):
        super().__init__(parent, Qt.WindowStaysOnTopHint)
        self.paths = paths
        self.pixmap = None              # None = icona originale di Windows
        self._changed = False
        self.color = QColor('#0a7ea4')
        self.setWindowTitle(tx('Cambia icona'))
        self.setMinimumWidth(440)
        self.setAcceptDrops(True)
        lay = QVBoxLayout(self); lay.setContentsMargins(18, 16, 18, 16); lay.setSpacing(12)
        name = display_name(paths[0]) if len(paths) == 1 else tx('{n} elementi', n=len(paths))
        t = QLabel(self.fontMetrics().elidedText(name, Qt.ElideRight, 230)); t.setObjectName('title')
        lay.addWidget(t)
        row = QHBoxLayout(); row.setSpacing(18); lay.addLayout(row)
        self.view = QLabel(); self.view.setFixedSize(112, 112); self.view.setAlignment(Qt.AlignCenter)
        self.view.setStyleSheet('background:#171b24;border:1px solid #2f3541;')
        row.addWidget(self.view, 0, Qt.AlignTop)
        right = QVBoxLayout(); right.setSpacing(8); row.addLayout(right, 1)
        self.b_orig = QPushButton(tx('Icona originale'))
        for b, fn in ((QPushButton(tx('Immagine o file…')), self._image), (QPushButton(tx('Icona di un\'app…')), self._app),
                      (self.b_orig, self._original)):
            b.setAutoDefault(False); b.clicked.connect(lambda _=False, fn=fn: fn()); right.addWidget(b)
        form = QFormLayout(); form.setHorizontalSpacing(14); form.setVerticalSpacing(8); lay.addLayout(form)
        self.text = QLineEdit(); self.text.setPlaceholderText(tx('Una o due lettere, oppure un\'emoji (Win + .)'))
        self.text.textEdited.connect(self._tile)
        form.addRow(tx('Tessera'), self.text)
        sw = QHBoxLayout(); sw.setSpacing(6)
        for c in ('#0a7ea4', '#1f7a4d', '#7a3fb0', '#c2304a', '#c96a12', '#d9b310', '#3b4252'):
            b = QPushButton(); b.setFixedSize(30, 24); b.setAutoDefault(False); b.setAccessibleName(c)
            b.setStyleSheet(f'QPushButton{{background:{c};border:1px solid #6b7384;padding:0;}}'
                            f'QPushButton:hover,QPushButton:focus{{border:2px solid {THEME["accent2"]};}}')
            b.clicked.connect(lambda _=False, c=c: self._set_color(QColor(c)))
            sw.addWidget(b)
        more = QPushButton(tx('Altro…')); more.setAutoDefault(False); more.clicked.connect(self._pick)
        sw.addWidget(more); sw.addStretch(1)
        form.addRow(tx('Colore'), sw)
        self.msg = QLabel(tx('Puoi anche trascinare qui un\'immagine.')); self.msg.setObjectName('hint')
        self.msg.setWordWrap(True); lay.addWidget(self.msg)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok = bb.button(QDialogButtonBox.Ok); self.ok.setText(tx('Applica'))
        bb.button(QDialogButtonBox.Cancel).setText(tx('Annulla'))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); lay.addWidget(bb)
        self.ok.setEnabled(False)
        self.b_orig.setEnabled(any(p in ICONS for p in paths))
        self.view.setPixmap(file_icon(paths[0]).pixmap(80, 80))

    def _use(self, pm, note=''):
        self.pixmap, self._changed = pm, True
        shown = pm.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation) if pm is not None \
            else system_icon(self.paths[0]).pixmap(80, 80)
        self.view.setPixmap(shown)
        self.msg.setText(note)
        self.ok.setEnabled(True)
        self.b_orig.setEnabled(pm is not None)

    def _load(self, path):
        pm = icon_from_file(path)
        if pm is None:
            self.msg.setText(tx('"{name}" non contiene un\'immagine leggibile. Prova con PNG, JPG, ICO o SVG.',
                                name=Path(path).name))
        else:
            self.text.clear()
            self._use(pm, Path(path).name)

    def _image(self):
        f, _ = QFileDialog.getOpenFileName(self, tx('Scegli un\'icona'), '', 
                                           tx('Immagini e programmi') + ' (*.png *.jpg *.jpeg *.webp *.bmp *.gif '
                                           '*.svg *.ico *.exe *.dll *.lnk);;' + tx('Tutti i file') + ' (*)')
        if f:
            self._load(f)

    def _app(self):
        d = AppPicker(self, many=False)
        d.exec()
        if d.chosen:
            name, app = d.chosen[0]
            pm = shell_icon('shell:AppsFolder\\' + app)
            if pm:
                self.text.clear()
                self._use(square(pm), tx('Icona di {name}', name=name))
            else:
                self.msg.setText(tx('Windows non fornisce un\'icona per {name}.', name=name))
        d.deleteLater()

    def _original(self):
        self.text.clear()
        self._use(None, tx('Torna l\'icona di Windows.'))

    def _tile(self, *_):
        t = self.text.text().strip()
        # due lettere al massimo; un'emoji puo' essere fatta di piu' caratteri e resta intera
        if t.isascii() and len(t) > 2:
            t = t[:2]; self.text.setText(t)
        if t:
            self._use(tile_pixmap(t[:12], self.color))

    def _set_color(self, c):
        self.color = c
        if not self.text.text().strip():
            self.text.setText(next((ch for ch in display_name(self.paths[0]) if ch.isalnum()), '?').upper())
        self._tile()

    def _pick(self):
        c = QColorDialog.getColor(self.color, self, tx('Colore della tessera'))
        if c.isValid():
            self._set_color(c)

    def dragEnterEvent(self, e):
        if any(u.toLocalFile() for u in e.mimeData().urls()):
            e.setDropAction(Qt.CopyAction); e.accept()

    def dropEvent(self, e):
        e.setDropAction(Qt.CopyAction); e.accept()
        self._load(next(u.toLocalFile() for u in e.mimeData().urls() if u.toLocalFile()))

    def accept(self):
        try:
            set_icon(self.paths, self.pixmap)
        except OSError as e:
            self.msg.setText(str(e)); return
        super().accept()


def pick_apps(parent) -> list[str]:
    """Fa scegliere una o piu' app e crea i collegamenti, ciascuno con la sua icona vera."""
    d = AppPicker(parent)
    d.exec()
    out = []
    for name, app in d.chosen:
        try:
            link = create_app_link(app, name)
            pm = shell_icon('shell:AppsFolder\\' + app)
            if pm:
                set_icon([link], square(pm))
            out.append(link)
        except (ValueError, OSError) as e:
            QMessageBox.warning(parent, tx('Collegamento non creato'), str(e))
    d.deleteLater()
    return out


class LinkDialog(QDialog):
    """Nuovo collegamento: indirizzo o percorso, e un nome proposto da solo."""

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowStaysOnTopHint)
        self.result_paths: list[str] = []
        self._named = False    # True quando il nome l'ha scritto l'utente
        self.setWindowTitle(tx('Nuovo collegamento'))
        self.setMinimumWidth(460)
        form = QFormLayout(self)
        form.setContentsMargins(18, 16, 18, 16); form.setVerticalSpacing(10); form.setHorizontalSpacing(14)
        t = QLabel(tx('Nuovo collegamento')); t.setObjectName('title'); form.addRow(t)
        self.target = QLineEdit(); self.target.setPlaceholderText(tx('Sito web, file, cartella o programma'))
        form.addRow(tx('Apre'), self.target)
        row = QHBoxLayout()
        for text, fn in ((tx('App…'), self._apps), (tx('File…'), self._file), (tx('Cartella…'), self._folder)):
            b = QPushButton(text); b.setAutoDefault(False); b.clicked.connect(lambda _=False, fn=fn: fn())
            row.addWidget(b)
        row.addStretch(1)
        form.addRow('', row)
        self.name = QLineEdit(); self.name.setMaxLength(80)
        form.addRow(tx('Nome'), self.name)
        self.msg = QLabel(); self.msg.setObjectName('hint'); self.msg.setWordWrap(True)
        self.msg.setMinimumHeight(2 * self.fontMetrics().height() + 4)
        form.addRow('', self.msg)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok = bb.button(QDialogButtonBox.Ok); self.ok.setText(tx('Crea collegamento'))
        bb.button(QDialogButtonBox.Cancel).setText(tx('Annulla'))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        form.addRow(bb)
        self.target.textChanged.connect(self._changed)
        self.name.textEdited.connect(lambda s: setattr(self, '_named', bool(s.strip())))
        clip = QApplication.clipboard().text().strip()  # link appena copiato: gia' pronto
        if re.match(r'(?i)^https?://\S+$', clip) and len(clip) < 2000:
            self.target.setText(clip); self.target.selectAll()
        self._changed()

    def _apps(self):
        self.result_paths = pick_apps(self)
        if self.result_paths:
            super().accept()

    def _file(self):
        f, _ = QFileDialog.getOpenFileName(self, tx('Scegli il file da aprire'))
        if f:
            self.target.setText(os.path.normpath(f))

    def _folder(self):
        f = QFileDialog.getExistingDirectory(self, tx('Scegli la cartella da aprire'))
        if f:
            self.target.setText(os.path.normpath(f))

    def _changed(self, *_):
        t = self.target.text()
        url, cmd = as_url(t), split_command(t)
        self.ok.setEnabled(bool(url or cmd))
        if not self._named:
            self.name.setText(suggest_name(t))
        self.msg.setText(tx('Si aprirà {target} nel browser.', target=url) if url and url.startswith('http')
                         else tx('Si aprirà {target}', target=url) if url
                         else tx('Si aprirà {target} con: {args}', target=cmd[0], args=cmd[1]) if cmd and cmd[1]
                         else tx('Si aprirà {target}', target=cmd[0]) if cmd
                         else tx('Non trovo questo file. Controlla il percorso o sceglilo con i pulsanti.') if t.strip()
                         else tx('Esempi: youtube.com, C:\\Giochi, notepad'))

    def accept(self):
        try:
            self.result_paths = [create_link(self.target.text(), self.name.text().strip())]
        except (ValueError, OSError, subprocess.SubprocessError) as e:
            self.msg.setText(str(e) if type(e) is ValueError else tx('Non riesco a creare il collegamento: {error}', error=e))
            return
        super().accept()


_scaled: dict[tuple, QPixmap] = {}


def icon_pixmap(icon: QIcon, size: int, dpr: float) -> QPixmap:
    """Icona gia' pronta alla misura giusta: chiederla a Windows a ogni ridisegno costa 2 ms l'una."""
    key = (icon.cacheKey(), size, dpr)
    pm = _scaled.get(key)
    if pm is None:
        if len(_scaled) > 400:
            _scaled.clear()
        pm = _scaled[key] = icon.pixmap(QSize(size, size), dpr)
    return pm


class ItemDelegate(QStyledItemDelegate):
    """Icona centrata e nome su massimo due righe, con ombra per restare leggibile."""

    def paint(self, p, opt, index):
        v: BoxView = self.parent()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = opt.rect.adjusted(3, 3, -3, -3)
        sel, hov = opt.state & QStyle.State_Selected, opt.state & QStyle.State_MouseOver
        if sel or hov:
            c = accent2() if sel else QColor(v.ink)
            fill = QColor(c); fill.setAlpha(55 if sel else 28)
            line = QColor(c); line.setAlpha(170 if sel else 0)
            p.setPen(QPen(line, 1)); p.setBrush(fill)
            draw_panel(p, r, 6)
        s = v.iconSize().width()
        missing = bool(index.data(Qt.UserRole + 1))
        ir = QRect(r.center().x() - s // 2, r.top() + 4, s, s)
        if missing:
            p.setOpacity(.35)
        path = index.data(Qt.UserRole)
        if path not in v.icons:         # solo quando serve: una cartella puo' avere migliaia di file
            v.icons[path] = file_icon(path)
        pm = icon_pixmap(v.icons[path], s, v.devicePixelRatioF())
        have = pm.deviceIndependentSize().toSize()
        p.drawPixmap(ir.x() + (s - have.width()) // 2, ir.y() + (s - have.height()) // 2, pm)
        p.setOpacity(1)
        tr = QRect(r.left() + 2, ir.bottom() + 4, r.width() - 4, r.bottom() - ir.bottom() - 4)
        lines = self.two_lines(index.data(Qt.DisplayRole), p.fontMetrics(), tr.width())
        light_ink = v.ink.lightness() > 128
        shadow = QColor(0, 0, 0, 170) if light_ink else QColor(255, 255, 255, 150)
        ink = QColor('#ff8c8c' if light_ink else '#a01020') if missing else v.ink
        h = p.fontMetrics().height()
        for k, t in enumerate(lines):
            line_r = QRect(tr.left(), tr.top() + k * h, tr.width(), h)
            p.setPen(shadow); p.drawText(line_r.translated(1, 1), Qt.AlignHCenter, t)
            p.setPen(ink); p.drawText(line_r, Qt.AlignHCenter, t)
        p.restore()

    def sizeHint(self, opt, index):
        return self.parent().gridSize()

    @staticmethod
    def two_lines(text, fm, w):
        if fm.horizontalAdvance(text) <= w:
            return [text]
        cut = len(text)
        while cut > 1 and fm.horizontalAdvance(text[:cut]) > w:
            cut -= 1
        space = text.rfind(' ', 1, cut + 1)
        if space > 0:
            cut = space
        else:       # "Relazione.docx": meglio a capo prima di .docx che a meta' parola
            cut = max((text.rfind(c, 1, cut + 1) for c in '._-'), default=0) if any(c in text[1:cut + 1] for c in '._-') else cut
        return [text[:cut].strip(), fm.elidedText(text[cut:].strip(), Qt.ElideRight, w)]


class BoxView(QListWidget):
    """Icone del contenitore attivo: si riordinano, si trascinano dentro e fuori."""
    changed = Signal()
    typed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.box: Box | None = None
        self.filter = ''
        self.ink = QColor('white')
        self._drop_at = -1
        self.icons: dict[str, QIcon] = {}
        self._undo: list[tuple[Box, list[str]]] = []
        self.setViewMode(QListWidget.IconMode)
        self.setResizeMode(QListWidget.Adjust)
        self.setMovement(QListWidget.Static)
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setFrameShape(QListWidget.NoFrame)
        self.setItemDelegate(ItemDelegate(self))
        self.setStyleSheet(
            'QListWidget{background:transparent;border:none;outline:none;}'
            'QScrollBar:vertical{background:transparent;width:8px;margin:0;}'
            'QScrollBar::handle:vertical{background:rgba(150,160,180,110);min-height:24px;border-radius:3px;margin:0 1px;}'
            'QScrollBar::handle:vertical:hover{background:rgba(180,190,210,190);}'
            'QScrollBar::add-line,QScrollBar::sub-line{height:0;}'
            'QScrollBar::add-page,QScrollBar::sub-page{background:transparent;}')
        self.itemActivated.connect(lambda it: open_path(it.data(Qt.UserRole), self))
        self.set_icon_size(40)

    def set_icon_size(self, s: int):
        self.setIconSize(QSize(s, s))
        self.setGridSize(QSize(max(76, s + 40), s + 14 + 2 * self.fontMetrics().height() + 4))

    def show_box(self, box: Box):
        same = box is self.box
        keep = set(self.selected_paths()) if same else set()
        scroll = self.verticalScrollBar().value() if same else 0
        self.box = box
        self.clear(); self.icons.clear()
        for p in box.items:
            name = display_name(p)
            if self.filter and self.filter.lower() not in name.lower():
                continue
            missing = not box.folder and not os.path.exists(p)
            it = QListWidgetItem(name)
            it.setData(Qt.UserRole, p)
            it.setData(Qt.UserRole + 1, missing)
            it.setToolTip(p + ('\n' + tx('(non trovato)') if missing else ''))
            self.addItem(it)
            it.setSelected(p in keep)
        self.verticalScrollBar().setValue(scroll)
        self.viewport().update()

    def selected_paths(self):
        return [it.data(Qt.UserRole) for it in self.selectedItems()]

    # ---- modifiche (tutte annullabili con Ctrl+Z)
    def _remember(self, *boxes):
        self._undo.append([(b, list(b.items)) for b in boxes])
        del self._undo[:-20]

    def undo(self):
        if self._undo:
            for box, items in self._undo.pop():
                box.items = items
                revive_links(items)
            self.window().mgr.refresh_all()
            self.changed.emit()

    def add_paths(self, paths, source: 'BoxView | None' = None, move=False, at=None):
        if not self.box or self.box.folder:
            return
        moving = (move and source is not None and source is not self and source.box is not None
                  and not source.box.folder)
        self._remember(self.box, *([source.box] if moving else []))
        items = self.box.items
        new = [p for p in dict.fromkeys(paths) if p and p not in items]
        at = len(items) if at is None else at
        items[at:at] = new
        if moving:
            gone = set(paths)
            source.box.items = [p for p in source.box.items if p not in gone]
            source.show_box(source.box)
        self.show_box(self.box)
        self.changed.emit()

    def reorder(self, paths, at):
        """Sposta le icone 'paths' prima della posizione 'at'."""
        if self.box.folder:
            return
        items = self.box.items
        moving = [p for p in items if p in set(paths)]
        before = [p for p in items[:at] if p not in moving]
        after = [p for p in items[at:] if p not in moving]
        if before + moving + after != items:
            self._remember(self.box)
            self.box.items = before + moving + after
            self.show_box(self.box)
            self.changed.emit()

    def remove_paths(self, paths):
        if not paths or self.box.folder:
            return
        self._remember(self.box)
        gone = set(paths)
        self.box.items = [p for p in self.box.items if p not in gone]
        self.show_box(self.box)
        self.changed.emit()

    # ---- trascinamento: verso l'esterno solo Copia/Collegamento, mai Sposta
    def startDrag(self, _actions):
        paths = self.selected_paths()
        if not paths:
            return
        md = QMimeData()
        md.setUrls([QUrl.fromLocalFile(p) for p in paths])
        drag = QDrag(self)
        drag.setMimeData(md)
        it = self.currentItem() or self.selectedItems()[0]
        drag.setPixmap(file_icon(it.data(Qt.UserRole)).pixmap(self.iconSize()))
        drag.setHotSpot(QPoint(self.iconSize().width() // 2, self.iconSize().height() // 2))
        drag.exec(Qt.CopyAction | Qt.LinkAction, Qt.CopyAction)

    def _index_at(self, pos) -> int:
        """Posizione di inserimento (in box.items) sotto il cursore."""
        it = self.itemAt(pos)
        if it is None:
            # spazio a destra dell'ultima icona di una riga, oppure sotto tutte
            for k in range(self.count()):
                r = self.visualItemRect(self.item(k))
                if r.top() <= pos.y() <= r.bottom() and r.left() > pos.x():
                    return self.box.items.index(self.item(k).data(Qt.UserRole))
                if r.top() > pos.y():
                    return self.box.items.index(self.item(k).data(Qt.UserRole))
            return len(self.box.items)
        k = self.box.items.index(it.data(Qt.UserRole))
        return k + (pos.x() > self.visualItemRect(it).center().x())

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and self.box and not self.box.folder:
            e.setDropAction(Qt.CopyAction); e.accept()
            self._drop_at = self._index_at(e.position().toPoint())
            self.viewport().update()
        else:
            e.ignore()

    dragMoveEvent = dragEnterEvent

    def dragLeaveEvent(self, e):
        self._drop_at = -1
        self.viewport().update()

    def dropEvent(self, e):
        at, self._drop_at = self._drop_at, -1
        self.viewport().update()
        if self.box and e.mimeData().hasUrls():
            self.take_drop(e, at)

    def take_drop(self, e, at=None):
        if self.box.folder:
            QToolTip.showText(QCursor.pos(), tx('Questo contenitore mostra una cartella: per aggiungere file, mettili lì.'), self)
            e.ignore()
            return
        try:
            paths = paths_from_mime(e.mimeData())
        except (ValueError, OSError) as err:
            QMessageBox.warning(self, tx('Collegamento non creato'), str(err))
            return
        src = e.source() if isinstance(e.source(), BoxView) else None
        if src is self:
            # icona rilasciata su un'altra scheda dello stesso gruppo: gestita dall'intestazione
            if at is not None and all(p in self.box.items for p in paths):
                self.reorder(paths, at)
        else:
            # tra contenitori sposta il collegamento; con Ctrl lo copia
            self.add_paths(paths, src, src is not None and not e.modifiers() & Qt.ControlModifier, at)
        e.setDropAction(Qt.CopyAction)
        e.accept()

    # ---- disegno: suggerimento quando e' vuoto e linea di inserimento
    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.Antialiasing)
        if not self.count():
            c = QColor(self.ink); c.setAlpha(150)
            p.setPen(c)
            msg = (tx('Nessun risultato per "{text}"', text=self.filter) if self.filter
                   else tx('Cartella non trovata:\n{path}', path=self.box.folder) if self.box.folder and not self.box.found
                   else tx('La cartella è vuota.') if self.box.folder
                   else tx('Trascina qui file, cartelle o link.\nDoppio click per creare un collegamento.'))
            r = self.viewport().rect().adjusted(8, 8, -8, -8)
            p.drawText(r, Qt.AlignCenter | Qt.TextWordWrap, msg)
            if not self.filter and not self.box.folder:
                c.setAlpha(150 if self._drop_at >= 0 else 60)
                p.setPen(QPen(accent2() if self._drop_at >= 0 else c, 1, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                draw_panel(p, r, 8)
        elif self._drop_at >= 0:
            items = self.box.items
            path = items[self._drop_at] if self._drop_at < len(items) else None
            x = y = None
            for k in range(self.count()):
                if self.item(k).data(Qt.UserRole) == path:
                    r = self.visualItemRect(self.item(k)); x, y = r.left(), r.top()
            if x is None:
                r = self.visualItemRect(self.item(self.count() - 1)); x, y = r.right(), r.top()
            p.setPen(Qt.NoPen); p.setBrush(accent2())
            p.drawRoundedRect(QRect(max(0, x - 1), y + 6, 3, r.height() - 12), 1, 1)

    def new_link(self):
        if self.box.folder:
            open_path(self.box.folder, self)    # qui i file si aggiungono nella cartella
            return
        d = LinkDialog(self.window())
        d.exec()
        self.add_new(d.result_paths)
        d.deleteLater()

    def add_new(self, paths):
        """Aggiunge ed evidenzia i collegamenti appena creati."""
        if not paths:
            return
        self.add_paths(paths)
        for k in range(self.count()):
            it = self.item(k)
            it.setSelected(it.data(Qt.UserRole) in paths)
            if it.isSelected():
                self.scrollToItem(it)

    def change_icon(self, paths):
        d = IconDialog(paths, self.window())
        if d.exec():
            self.window().mgr.refresh_all()
            self.changed.emit()
        d.deleteLater()

    def rename_link(self, path):
        """Solo per i collegamenti creati da SimpleTabs: i file dell'utente non si rinominano."""
        old = display_name(path)
        name, ok = QInputDialog.getText(self, tx('Rinomina collegamento'), tx('Nome:'), text=old)
        if ok and name.strip() and name.strip() != old:
            new = link_file(name.strip(), Path(path).suffix)
            try:
                os.rename(path, new)
            except OSError as e:
                QMessageBox.warning(self, tx('Rinomina non riuscita'), e.strerror or str(e))
                return
            mgr = self.window().mgr
            mgr.replace_path(path, str(new))

    def mouseDoubleClickEvent(self, e):
        if self.itemAt(e.position().toPoint()) is None and e.button() == Qt.LeftButton:
            self.new_link()                     # doppio click su uno spazio vuoto
        else:
            super().mouseDoubleClickEvent(e)

    def contextMenuEvent(self, e):
        it = self.itemAt(e.pos())
        if not it:
            e.ignore()  # menu del contenitore
            return
        if not it.isSelected():
            self.clearSelection(); it.setSelected(True)
        paths = self.selected_paths()
        m = QMenu(self)
        a = m.addAction(tx('Apri'), lambda: [open_path(p, self) for p in paths])
        m.setDefaultAction(a)
        m.addAction(tx('Apri percorso file'), lambda: subprocess.Popen(['explorer', '/select,', paths[0]]))
        m.addAction(tx('Copia percorso'), lambda: QApplication.clipboard().setText('\n'.join(paths)))
        if len(paths) == 1 and is_link(paths[0]):
            m.addAction(tx('Rinomina collegamento…'), lambda: self.rename_link(paths[0]))
        m.addAction(tx('Cambia icona…'), lambda: self.change_icon(paths))
        if len(paths) == 1 and os.path.isdir(paths[0]):
            m.addAction(tx('Mostra come contenitore'), lambda: self.window().mgr.create_folder(paths[0], e.globalPos()))
        others = [(g, b) for g in self.window().mgr.groups for b in g.boxes if b is not self.box and not b.folder]
        if others:
            sub = m.addMenu(tx('Aggiungi a') if self.box.folder else tx('Sposta in'))
            for g, b in others:
                sub.addAction(b.title, lambda b=b: self.window().mgr.move_items(self, paths, b))
        if not self.box.folder:
            m.addSeparator()
            m.addAction(tx('Rimuovi dal contenitore\tCanc'), lambda: self.remove_paths(paths))
        m.exec(e.globalPos())
        m.deleteLater()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Delete and self.box:
            self.remove_paths(self.selected_paths())
        elif e.key() == Qt.Key_Escape and self.window().mgr._peek:
            self.window().mgr.peek(False)
        elif e.matches(QKeySequence.Undo):
            self.undo()
        elif e.matches(QKeySequence.Paste):
            if self.box.folder:
                return
            try:
                paths = paths_from_mime(QApplication.clipboard().mimeData())
            except (ValueError, OSError) as err:
                QMessageBox.warning(self, tx('Collegamento non creato'), str(err))
                return
            if paths:
                self.add_paths(paths)
        elif e.text().strip() and e.text().isprintable() and not e.modifiers() & (Qt.ControlModifier | Qt.AltModifier):
            self.typed.emit(e.text())
        else:
            super().keyPressEvent(e)


# --------------------------------------------------------------- intestazione
class Header(QWidget):
    """Titolo (1 contenitore) o barra di schede (2+), con pulsanti + e ▾."""

    def __init__(self, group: 'GroupWindow'):
        super().__init__(group)
        self.g = group
        self.setFixedHeight(HEADER_H)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self._press: QPoint | None = None
        self._press_tab = -1
        self._mode = None  # 'move' | 'tab'
        self._moving = False
        self._hover = None  # 'add' | 'roll' | 'handle' | indice della scheda
        self.drop_hint = self.flash_on = False
        self._edit: QLineEdit | None = None

    # ---- geometria
    def btn_rect(self, which) -> QRect:
        x = self.width() - BTN_W - 2 if which == 'roll' else self.width() - 2 * BTN_W - 4
        return QRect(x, 3, BTN_W, self.height() - 6)

    def _bar_width(self):
        return self.width() - 2 * BTN_W - 6

    def tab_rects(self) -> list[QRect]:
        """La barra, dopo la maniglia, divisa in celle; ogni scheda occupa la sua cella meno lo spazio."""
        n = len(self.g.boxes)
        if n < 2:
            return []
        start, end = HANDLE_W + TAB_GAP // 2, self._bar_width()
        edges = [start + round((end - start) * i / n) for i in range(n + 1)]
        return [QRect(a, TAB_PAD, b - a - TAB_GAP, self.height() - 2 * TAB_PAD) for a, b in zip(edges, edges[1:])]

    def accent_rect(self) -> QRect:
        """Il segno colorato: accanto al titolo, oppure sotto la scheda attiva."""
        rects = self.tab_rects()
        if rects:
            r = rects[self.g.active]
            return QRect(r.left() + 6, r.bottom() - 3, r.width() - 12, 4)
        return QRect(self.title_rect().left() - 3, self.height() // 2 - 7, 5, 14)

    def title_rect(self):
        return QRect(8, 0, self._bar_width() - 8, self.height())

    def tab_at(self, pos: QPoint) -> int:
        for i, r in enumerate(self.tab_rects()):
            if r.contains(pos):
                return i
        return -1

    def btn_at(self, pos):
        for b in ('add', 'roll'):
            if self.btn_rect(b).contains(pos):
                return b
        return None

    # ---- disegno
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ink, acc = self.g.ink, accent()

        def tint(alpha):
            c = QColor(ink); c.setAlpha(alpha); return c

        if not neon():
            p.setPen(Qt.NoPen); p.setBrush(tint(22)); p.drawRoundedRect(self.rect(), 8, 8)
        f = ui_font(); f.setWeight(QFont.DemiBold); p.setFont(f)
        fm = p.fontMetrics()
        rects = self.tab_rects()
        if not rects:
            b = self.g.boxes[0]
            r = self.title_rect()
            p.setPen(Qt.NoPen); p.setBrush(acc)
            p.drawRoundedRect(QRect(r.left() - 2, self.height() // 2 - 6, 3, 12), 1, 1)
            r = r.adjusted(8, 0, 0, 0)
            count = f'{len(b.items)}' if self.g.rolled else ''
            room = r.width() - (fm.horizontalAdvance(count) + 12 if count else 0)
            title = fm.elidedText(b.title, Qt.ElideRight, room)
            p.setPen(ink); p.drawText(r, Qt.AlignVCenter | Qt.AlignLeft, title)
            if count:
                p.setPen(tint(140))
                p.drawText(r.adjusted(fm.horizontalAdvance(title) + 8, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, count)
        else:
            # maniglia: sei puntini, si afferra per spostare tutto il gruppo
            p.setPen(Qt.NoPen); p.setBrush(tint(60 if self.g.locked else 220 if self._hover == 'handle' else 120))
            for dx in (0, 5):
                for dy in (-5, 0, 5):
                    p.drawEllipse(QPoint(7 + dx, self.height() // 2 + dy), 1, 1)
        for i, r in enumerate(rects):
            active, hov = i == self.g.active, self._hover == i
            p.setPen(Qt.NoPen); p.setBrush(tint(38 if active else 24 if hov else 12))
            draw_panel(p, r.adjusted(0, 0, -1, -1), 6)
            if active:
                p.setBrush(accent(i * 0.08))
                p.drawRoundedRect(QRect(r.left() + 7, r.bottom() - 2, r.width() - 14, 2), 1, 1)
            p.setPen(ink if active or hov else tint(165))
            p.drawText(r, Qt.AlignCenter, fm.elidedText(self.g.boxes[i].title, Qt.ElideRight, r.width() - 12))
        for b in ('add', 'roll'):
            r, hov = self.btn_rect(b), self._hover == b
            if hov:
                p.setPen(Qt.NoPen); p.setBrush(tint(35)); draw_panel(p, r.adjusted(1, 0, -1, 0), 4)
            # simboli disegnati a linee: nitidi e centrati a ogni scala
            p.setPen(QPen(ink if hov else tint(180), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            c = r.center()
            if b == 'add':
                p.drawLine(c + QPoint(-4, 0), c + QPoint(4, 0)); p.drawLine(c + QPoint(0, -4), c + QPoint(0, 4))
            else:
                d = 1 if self.g.rolled else -1
                p.drawPolyline([c + QPoint(-4, -2 * d), c + QPoint(0, 2 * d), c + QPoint(4, -2 * d)])
        if self.drop_hint or self.flash_on:
            p.setPen(QPen(accent2(), 2)); p.setBrush(QColor(10, 14, 20, 225) if self.drop_hint else Qt.NoBrush)
            draw_panel(p, self.rect().adjusted(1, 1, -2, -2), 6)
            if self.drop_hint:
                p.setPen(accent2()); p.drawText(self.rect(), Qt.AlignCenter, tx('Rilascia per unire come scheda'))

    def event(self, e):
        if e.type() == QEvent.ToolTip:
            h = self._hover_at(e.pos())
            tip = {'add': tx('Nuova scheda') + ' (Ctrl+T)', 'roll': tx('Srotola') if self.g.rolled else tx('Arrotola'),
                   'handle': tx('Posizione bloccata') if self.g.locked else tx('Trascina per spostare il gruppo')}.get(h)
            if tip is None and isinstance(h, int):
                b = self.g.boxes[h]
                tip = f'{b.title} ({len(b.items)})' + (f'\n{b.folder}' if b.folder else '')
            QToolTip.showText(e.globalPos(), tip or '', self)
            return True
        return super().event(e)

    # ---- mouse
    def _hover_at(self, pos):
        b = self.btn_at(pos)
        if b:
            return b
        i = self.tab_at(pos)
        if i >= 0:
            return i
        return 'handle' if len(self.g.boxes) > 1 and pos.x() < HANDLE_W + TAB_GAP // 2 else None

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        pos = e.position().toPoint()
        btn = self.btn_at(pos)
        if btn == 'add':
            self.g.add_tab(); return
        if btn == 'roll':
            self.g.toggle_roll(); return
        self._press = pos
        self._press_gp = e.globalPosition().toPoint()
        self._moving = False
        self._press_tab = self.tab_at(pos)
        self._mode = 'tab' if self._press_tab >= 0 else 'move'
        if self._press_tab >= 0 and self._press_tab != self.g.active:
            self.g.set_active(self._press_tab)
        self._grab = self._press_gp - self.g.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        pos = e.position().toPoint()
        if self._press is None:
            h = self._hover_at(pos)
            if h != self._hover:
                self._hover = h; self.update()
            self.setCursor(Qt.SizeAllCursor if h == 'handle' and not self.g.locked else Qt.ArrowCursor)
            return
        gp = e.globalPosition().toPoint()
        if not self._moving and (gp - self._press_gp).manhattanLength() < QApplication.startDragDistance():
            return  # piccola soglia: evita spostamenti accidentali con un click
        self._moving = True
        if self._mode == 'move' or (self._mode == 'tab' and len(self.g.boxes) < 2):
            if self.g.locked:
                return
            shift = bool(QApplication.keyboardModifiers() & Qt.ShiftModifier)
            self.g.move(self.g.mgr.snap(self.g, gp - self._grab, shift))
            self.g.mgr.update_drop_hint(self.g, gp)
            self._mode = 'move'
        elif self._mode == 'tab':
            if pos.y() < -DETACH_DIST or pos.y() > self.height() + DETACH_DIST:
                new = self.g.mgr.detach(self.g, self._press_tab, gp)
                self._press = self._mode = None
                self._moving = False
                new.header.begin_external_drag(gp)
                return
            j = self.tab_at(QPoint(min(max(pos.x(), 1), self._bar_width() - 1), self.height() // 2))
            if j >= 0 and j != self._press_tab:
                self.g.move_tab(self._press_tab, j)
                self._press_tab = j

    def leaveEvent(self, _):
        if self._hover is not None:
            self._hover = None; self.update()

    def begin_external_drag(self, gp: QPoint):
        self._press = QPoint(10, 10)
        self._press_gp = gp
        self._moving = True
        self._mode = 'move'
        self._grab = QPoint(40, HEADER_H // 2)
        self.grabMouse()

    def mouseReleaseEvent(self, e):
        if self._press is None and self._mode is None:
            return
        self.releaseMouse()
        if self._mode == 'move' and self._moving:
            self.g.mgr.finish_move(self.g, e.globalPosition().toPoint())
        self._press, self._mode, self._moving = None, None, False
        self.g.mgr.save()

    def mouseDoubleClickEvent(self, e):
        pos = e.position().toPoint()
        if self.btn_at(pos):
            self.mousePressEvent(e)  # click veloci su + e sulla freccia contano tutti
            return
        self._press = self._mode = None
        i = self.tab_at(pos)
        if i >= 0:
            self.start_rename(i)
        elif len(self.g.boxes) == 1 and self.title_rect().contains(pos):
            self.start_rename(0)
        else:
            self.g.toggle_roll()

    def wheelEvent(self, e):
        n = len(self.g.boxes)
        if n > 1:
            step = -1 if e.angleDelta().y() > 0 else 1
            self.g.set_active((self.g.active + step) % n)

    # ---- file trascinati sopra le schede: la scheda sotto il cursore si apre
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.setDropAction(Qt.CopyAction); e.accept()

    def dragMoveEvent(self, e):
        i = self.tab_at(e.position().toPoint())
        if i >= 0 and i != self.g.active:
            self.g.set_active(i)
        e.setDropAction(Qt.CopyAction); e.accept()

    def dropEvent(self, e):
        v = self.g.view
        if e.source() is v:   # da una scheda a un'altra dello stesso gruppo
            paths = [os.path.normpath(u.toLocalFile()) for u in e.mimeData().urls() if u.toLocalFile()]
            origin = next((b for b in self.g.boxes if b is not v.box and all(p in b.items for p in paths)), None)
            if origin:
                self.g.mgr.move_items(v, paths, v.box, origin)
            e.setDropAction(Qt.CopyAction); e.accept()
        else:
            v.take_drop(e)

    # ---- rinomina sul posto
    def start_rename(self, i: int):
        if self._edit:
            return
        self.g.set_rolled(False)
        if i != self.g.active:
            self.g.set_active(i)
        r = self.tab_rects()[i] if len(self.g.boxes) > 1 else self.title_rect().adjusted(-4, 3, 0, -3)
        ed = QLineEdit(self.g.boxes[i].title, self)
        ed.setGeometry(r)
        ed.setMaxLength(60)
        ed.setStyleSheet('QLineEdit{background:#0b0d12;color:white;border:1px solid %s;'
                         'border-radius:3px;padding:0 4px;}' % THEME['accent2'])
        ed.selectAll()
        self._edit = ed
        box = self.g.boxes[i]

        def done(commit=True):
            if self._edit is None:
                return
            if commit and ed.text().strip():
                box.title = ed.text().strip()
                self.g.mgr.save()
            self._edit = None
            ed.deleteLater()
            self.update()

        ed.editingFinished.connect(done)
        QShortcut(QKeySequence(Qt.Key_Escape), ed, lambda: done(False))
        ed.show()
        self.g.activateWindow()
        ed.setFocus()


# ------------------------------------------------------------------- finestra
class GroupWindow(QWidget):
    def __init__(self, mgr: 'Manager', boxes: list[Box], geom=(100, 100, 300, 260),
                 active=0, rolled=False, id=None, opts=None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnBottomHint)
        self.mgr = mgr
        self.id = id or new_id()
        self.boxes = boxes
        self.active = min(active, len(boxes) - 1)
        self.rolled = rolled
        self.full_h = geom[3]
        o = opts or {}
        self.color = o.get('color', COLORS['Grafite'])
        self.opacity = o.get('opacity', 0.6)
        self.icon_size = o.get('icon_size', 40)
        self.autoroll = o.get('autoroll', False)
        self.locked = o.get('locked', False)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)  # non ruba il focus all'avvio
        self.setWindowTitle('SimpleTabs')
        self.setMouseTracking(True)
        self.setMinimumWidth(MIN_W)
        self._rs = None  # ridimensionamento in corso
        self.setGeometry(*geom)
        lay = QVBoxLayout(self)
        m0 = 10 if neon() else 6
        lay.setContentsMargins(m0, m0, m0, m0)
        lay.setSpacing(4)
        self.header = Header(self)
        self.view = BoxView(self)
        self.view.set_icon_size(self.icon_size)
        self.view.ink = self.ink
        self.view.changed.connect(mgr.save)
        self.view.typed.connect(self._start_search)
        self.search = QLineEdit(self)
        self.retranslate()
        self.search.setStyleSheet('QLineEdit{background:rgba(8,10,14,210);color:white;border:1px solid #3a404c;'
                                  'border-radius:3px;padding:3px 6px;}')
        self.search.returnPressed.connect(self._open_first)
        self.search.textChanged.connect(self._filter)
        QShortcut(QKeySequence(Qt.Key_Escape), self.search, self._end_search)
        self.search.hide()
        lay.addWidget(self.header)
        lay.addWidget(self.view, 1)
        lay.addWidget(self.search)
        self._roll_timer = QTimer(self, singleShot=True, interval=AUTOROLL_MS, timeout=self._auto_roll_up)
        for keys, fn in (('F2', lambda: self.header.start_rename(self.active)),
                         ('Ctrl+T', self.add_tab),
                         ('Ctrl+L', self.new_link),
                         ('Ctrl+Tab', lambda: self.set_active((self.active + 1) % len(self.boxes))),
                         ('Ctrl+Shift+Tab', lambda: self.set_active((self.active - 1) % len(self.boxes))),
                         ('Ctrl+F', lambda: self._start_search('')),
                         ('Ctrl+A', self.view.selectAll)):
            QShortcut(QKeySequence(keys), self, fn, context=Qt.WidgetWithChildrenShortcut)
        if rolled:
            self.view.hide()
            self._apply_compact(True)
        self.refresh()

    @property
    def ink(self) -> QColor:
        return ink_for(self.color, self.opacity)

    def _frame(self):
        """Rettangolo e taglio del bordo (nel Neon resta spazio per il bagliore)."""
        if neon():
            return self.rect().adjusted(5, 5, -6, -6), 8 if self.rolled else 14
        return self.rect().adjusted(0, 0, -1, -1), 8 if self.rolled else 12

    def border_region(self) -> QRegion:
        """Solo cio' che cambia colore: la cornice con il bagliore, gli angoli e il segno nell'intestazione."""
        r, m = self.rect(), 7 + int(.75 + .8 * THEME.get('glow', 3))
        area = QRegion(r) - QRegion(r.adjusted(m, m, -m, -m))
        c = self._frame()[1] + m
        for x in (0, r.width() - c):
            for y in (0, r.height() - c):
                area += QRect(x, y, c, c)
        return area + self.header.accent_rect().translated(self.header.pos())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QColor(self.color); c.setAlpha(max(1, int(255 * self.opacity)))  # opacity = 1 - trasparenza
        r, cut = self._frame()
        p.setPen(Qt.NoPen)
        if not neon():
            p.setBrush(c); p.drawRoundedRect(r, cut, cut)
            line = QColor(self.ink); line.setAlpha(45)
            p.setPen(QPen(line, 1)); p.setBrush(Qt.NoBrush); p.drawRoundedRect(r, cut, cut)
            return
        grad = QLinearGradient(r.topLeft(), r.bottomRight())
        top = QColor(c).lighter(125); top.setAlpha(c.alpha())
        grad.setColorAt(0, top); grad.setColorAt(1, c)
        p.setBrush(grad); draw_panel(p, r, cut)
        p.setBrush(Qt.NoBrush)
        # il bordo sfuma tra i colori: RGB in movimento, oppure principale -> secondario
        edge = QLinearGradient(r.topLeft(), r.bottomRight())
        for k in range(5):
            if THEME.get('rgb'):
                col = accent(k * 0.12)
            else:
                a, b, t = accent(), accent2(), k / 4
                col = QColor(*(round(x + (y - x) * t) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))
            edge.setColorAt(k / 4, col)
        for k in range(THEME.get('glow', 3), 0, -1):
            p.setOpacity(.10); p.setPen(QPen(QBrush(edge), 1.5 + 1.6 * k)); draw_panel(p, r, cut)
        p.setOpacity(1); p.setPen(QPen(QBrush(edge), 1.5)); draw_panel(p, r, cut)

    def set_front(self, on: bool):
        """Davanti a tutto oppure in fondo, senza prendere il focus. Il solo SetWindowPos non basta:
        finche' la finestra e' "in fondo" per Qt, Qt lo annulla."""
        h = self.windowHandle()
        if h is None:
            return
        base = h.flags() & ~(Qt.WindowStaysOnBottomHint | Qt.WindowStaysOnTopHint)
        h.setFlags(base | (Qt.WindowStaysOnTopHint if on else Qt.WindowStaysOnBottomHint))
        ctypes.windll.user32.SetWindowPos(wintypes.HWND(int(self.winId())), wintypes.HWND(-1 if on else 1),
                                          0, 0, 0, 0, 0x13)      # non sposta, non ridimensiona, non attiva

    def flash(self):
        """Lampeggia tre volte davanti alle altre finestre, per farsi trovare."""
        self.set_front(True)
        QTimer.singleShot(1300, self, lambda: self.set_front(self.mgr._raised))
        for k in range(6):
            QTimer.singleShot(180 * k, self, lambda on=k % 2 == 0: self._set_flash(on))

    def _set_flash(self, on):
        self.header.flash_on = on
        self.header.update()

    # ---- ridimensiona da qualunque bordo o angolo
    def _edges(self, pos):
        if self.locked:
            return 0
        m = 9
        e = (1 if pos.x() < m else 2 if pos.x() >= self.width() - m else 0)
        if not self.rolled:
            corner = 18
            e |= (4 if pos.y() < m else 8 if pos.y() >= self.height() - m else 0)
            if e & 3 and not e & 12:
                e |= 4 if pos.y() < corner else 8 if pos.y() >= self.height() - corner else 0
            elif e & 12 and not e & 3:
                e |= 1 if pos.x() < corner else 2 if pos.x() >= self.width() - corner else 0
        return e

    def mousePressEvent(self, e):
        edges = self._edges(e.position().toPoint())
        if e.button() == Qt.LeftButton and edges:
            self._rs = (edges, e.globalPosition().toPoint(), self.geometry())

    def mouseMoveEvent(self, e):
        if self._rs is None:
            ed = self._edges(e.position().toPoint())
            self.setCursor({0: Qt.ArrowCursor, 1: Qt.SizeHorCursor, 2: Qt.SizeHorCursor, 4: Qt.SizeVerCursor,
                            8: Qt.SizeVerCursor, 5: Qt.SizeFDiagCursor, 10: Qt.SizeFDiagCursor}
                           .get(ed, Qt.SizeBDiagCursor))
            return
        ed, start, g0 = self._rs
        d = e.globalPosition().toPoint() - start
        g = QRect(g0)
        if ed & 1: g.setLeft(min(g0.left() + d.x(), g0.right() + 1 - MIN_W))
        if ed & 2: g.setRight(max(g0.right() + d.x(), g0.left() - 1 + MIN_W))
        if ed & 4: g.setTop(min(g0.top() + d.y(), g0.bottom() + 1 - MIN_H))
        if ed & 8: g.setBottom(max(g0.bottom() + d.y(), g0.top() - 1 + MIN_H))
        self.setGeometry(g)

    def mouseReleaseEvent(self, e):
        if self._rs:
            self._rs = None
            self.mgr.save()

    def refresh(self):
        self.view.show_box(self.boxes[self.active])
        self.header.update()

    def set_active(self, i):
        self.active = i
        if self.search.text():
            self._end_search()  # la ricerca vale per una scheda alla volta
        self.refresh()
        self.mgr.save()

    def add_tab(self, title=None):
        self.boxes.append(Box(title or self.mgr.free_title(tx('Scheda'))))
        self.active = len(self.boxes) - 1
        if self.rolled:
            self.toggle_roll()
        self.refresh()
        self.mgr.save()
        if title is None:
            self.header.start_rename(self.active)

    def move_tab(self, i, j):
        b = self.boxes.pop(i)
        self.boxes.insert(j, b)
        if self.active == i:
            self.active = j
        elif i < self.active <= j:
            self.active -= 1
        elif j <= self.active < i:
            self.active += 1
        self.refresh()

    # ---- arrotola
    def set_rolled(self, rolled, save=True):
        if rolled == self.rolled:
            return
        self.rolled = rolled
        if rolled:
            self.full_h = self.height()
            if self.search.isVisible():
                self._end_search()
            self.view.hide()
            self._apply_compact(True)
        else:
            self._apply_compact(False)
            self.view.show()
            self.resize(self.width(), max(self.full_h, MIN_H))
        self.header.update()
        if save:
            self.mgr.save()

    def _apply_compact(self, rolled):
        m = (6 if neon() else 2) if rolled else (10 if neon() else 6)
        side = m + 2 if neon() else m
        self.layout().setContentsMargins(side, m, side, m)
        self.header.setFixedHeight(ROLLED_H if rolled else HEADER_H)
        self.setMinimumHeight(0)
        if rolled:
            self.resize(self.width(), ROLLED_H + 2 * m)

    def toggle_roll(self):
        self.set_rolled(not self.rolled)

    def enterEvent(self, e):
        self._roll_timer.stop()
        if self.autoroll and self.rolled:
            self.set_rolled(False, save=False)

    def leaveEvent(self, e):
        if self.autoroll and not self.rolled:
            self._roll_timer.start()

    def _auto_roll_up(self):
        if (self.autoroll and not self.underMouse() and QApplication.activePopupWidget() is None
                and QApplication.mouseButtons() == Qt.NoButton and self.header._edit is None):
            self.set_rolled(True, save=False)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if not self.rolled:
            self.full_h = self.height()
        if self.isVisible():
            self.mgr.save()

    def closeEvent(self, e):
        # Alt+F4 o simili: il contenitore viene solo nascosto, mai perso
        if self in self.mgr.groups and not QApplication.closingDown():
            e.ignore(); self.hide(); self.mgr.save()
        else:
            super().closeEvent(e)

    # ---- ricerca rapida
    def _start_search(self, text):
        if self.rolled:
            return
        self.search.show()
        self.search.setFocus()
        self.search.setText(self.search.text() + text)

    def _filter(self, t):
        self.view.filter = t
        self.view.show_box(self.boxes[self.active])

    def _end_search(self):
        self.search.clear(); self.search.hide(); self.view.setFocus()

    def _open_first(self):
        if self.view.count():
            path = self.view.item(0).data(Qt.UserRole)
            self._end_search()
            open_path(path, self)

    # ---- menu
    def contextMenuEvent(self, e):
        if self.header.geometry().contains(e.pos()):  # tasto destro su una scheda: agisce su quella
            i = self.header.tab_at(self.header.mapFrom(self, e.pos()))
            if i >= 0 and i != self.active:
                self.set_active(i)
        m = QMenu(self)
        box, many = self.boxes[self.active], len(self.boxes) > 1

        def check(menu, text, on, fn):
            a = menu.addAction(text, fn); a.setCheckable(True); a.setChecked(on)

        if box.folder:
            m.addAction(tx('Apri la cartella'), lambda: open_path(box.folder, self))
            m.addAction(tx('Aggiorna'), self.rescan)
            m.addAction(tx('Scegli un\'altra cartella…'), self.change_folder)
            m.addSeparator()
        else:
            m.addAction(tx('Nuovo collegamento…\tCtrl+L'), self.new_link)
            m.addAction(tx('Aggiungi app…'), lambda: self.view.add_new(pick_apps(self)))
            m.addAction(tx('Aggiungi file…'), self.add_files)
            m.addAction(tx('Aggiungi cartella…'), self.add_folder)
            check(m, tx('Riempi da solo…'), bool(box.rule), lambda: run_dialog(RuleDialog(self, box)))
            m.addSeparator()
        m.addAction(tx('Nuova scheda\tCtrl+T'), self.add_tab)
        m.addAction(tx('Nuovo contenitore'), lambda: self.mgr.create(e.globalPos()))
        m.addAction(tx('Contenitore da una cartella…'), lambda: self.mgr.ask_folder(e.globalPos(), self))
        m.addSeparator()
        m.addAction(tx('Rinomina\tF2'), lambda: self.header.start_rename(self.active))
        s = m.addMenu(tx('Ordina per'))
        s.setEnabled(len(box.items) > 1)
        s.addAction(tx('Nome'), lambda: self.sort('name'))
        s.addAction(tx('Tipo'), lambda: self.sort('type'))
        s.addAction(tx('Data di modifica'), lambda: self.sort('date'))
        if self.view._undo:
            m.addAction(tx('Annulla ultima modifica\tCtrl+Z'), self.view.undo)
        missing = [] if box.folder else [p for p in box.items if not os.path.exists(p)]
        if missing:
            m.addAction(tx('Rimuovi 1 collegamento non trovato') if len(missing) == 1
                        else tx('Rimuovi {n} collegamenti non trovati', n=len(missing)),
                        lambda: self.view.remove_paths(missing))
        if many:
            m.addSeparator()
            m.addAction(tx('Stacca questa scheda'), lambda: self.mgr.keep_on_screen(self.mgr.detach(
                self, self.active, self.frameGeometry().topRight() + QPoint(50, HEADER_H // 2))))
            m.addAction(tx('Separa tutte le schede'), lambda: self.mgr.ungroup(self))
        m.addSeparator()
        m.addAction(tx('Aspetto…'), lambda: run_dialog(AppearanceDialog(self)))
        m.addAction(tx('Srotola') if self.rolled else tx('Arrotola'), self.toggle_roll)
        check(m, tx('Arrotola quando esce il mouse'), self.autoroll, lambda: self.set_opt('autoroll', not self.autoroll))
        check(m, tx('Blocca posizione e dimensione'), self.locked, lambda: self.set_opt('locked', not self.locked))
        m.addSeparator()
        self.mgr.add_profile_menu(m, [self])
        m.addAction(tx('Gestisci contenitori…'), self.mgr.open_hub)
        m.addAction(tx('Elimina scheda') if many else tx('Elimina contenitore'), self.remove_box)
        m.exec(e.globalPos())
        m.deleteLater()

    def retranslate(self):
        self.search.setPlaceholderText(tx('Cerca…  Invio apre, Esc chiude'))

    def set_opt(self, key, value):
        setattr(self, key, value)
        if key == 'icon_size':
            self.view.set_icon_size(value); self.refresh()
        if key == 'autoroll' and not value and self.rolled:
            self.set_rolled(False)
        self.view.ink = self.ink
        self.update(); self.header.update(); self.view.viewport().update()
        self.mgr.save()

    def new_link(self):
        if self.boxes[self.active].folder:
            return
        self.set_rolled(False)
        self.view.new_link()

    def rescan(self):
        self.boxes[self.active].rescan()
        self.refresh()
        self.mgr.watch_folders()

    def change_folder(self):
        box = self.boxes[self.active]
        d = QFileDialog.getExistingDirectory(self, tx('Scegli la cartella da mostrare'), box.folder)
        if d:
            if box.title == folder_title(box.folder):
                box.title = folder_title(d)
            box.folder = os.path.normpath(d)
            self.rescan()
            self.mgr.save()

    def add_folder(self):
        d = QFileDialog.getExistingDirectory(self, tx('Aggiungi cartella al contenitore'))
        if d:
            self.view.add_paths([os.path.normpath(d)])

    def add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, tx('Aggiungi file al contenitore'))
        if files:
            self.view.add_paths([os.path.normpath(f) for f in files])

    def sort(self, how):
        box = self.boxes[self.active]
        if box.folder:
            box.sort = how
            self.rescan()
            self.mgr.save()
            return
        self.view._remember(box)
        box.items.sort(key=sort_key(how))
        self.refresh()
        self.mgr.save()

    def remove_box(self, confirm=True):
        box = self.boxes[self.active]
        if confirm and box.items and not ask(
                self, tx('Elimina'), tx('Eliminare "{name}"?', name=box.title), tx('I tuoi file restano dove sono. Finché SimpleTabs è '
                'aperto puoi annullare da "Ripristina ultimo eliminato", nel menu dell\'icona vicino all\'orologio.'),
                tx('Elimina')):
            return
        d = self.to_json()
        self.mgr.trash.append((box, (d['x'], d['y'], d['w'], d['h']), d['opts']))
        self.boxes.pop(self.active)
        if not self.boxes:
            self.mgr.groups.remove(self)
            self.close(); self.deleteLater()
        else:
            self.active = min(self.active, len(self.boxes) - 1)  # come RemoveTab: destra, poi sinistra
            self.refresh()
        self.mgr.save()

    def to_json(self):
        g = self.geometry()
        return {'id': self.id, 'x': g.x(), 'y': g.y(), 'w': g.width(),
                'h': self.full_h if self.rolled else g.height(),
                'active': self.active, 'rolled': self.rolled,
                'opts': {'color': self.color, 'opacity': self.opacity, 'icon_size': self.icon_size,
                         'autoroll': self.autoroll, 'locked': self.locked,
                         'hidden': not self.isVisible() and self not in self.mgr._veiled},
                'boxes': [b.to_json() for b in self.boxes]}


# ------------------------------------------------------------- finestra Aspetto
class AppearanceDialog(QDialog):
    """Colore RGB, trasparenza 0-1 e dimensione icone con anteprima dal vivo."""

    def __init__(self, g: 'GroupWindow', targets=None, parent=None):
        super().__init__(parent or g, Qt.WindowStaysOnTopHint)
        self.g = g
        self.targets = targets or [g]
        n = len(self.targets)
        self.setWindowTitle(tx('Aspetto'))
        self.setMinimumWidth(400)
        self._orig = [(t, (t.color, t.opacity, t.icon_size)) for t in g.mgr.groups]
        c = QColor(g.color)
        form = QFormLayout(self)
        form.setContentsMargins(18, 16, 18, 16); form.setVerticalSpacing(8); form.setHorizontalSpacing(14)
        t = QLabel(g.boxes[g.active].title if n == 1 else tx('{n} contenitori', n=n)); t.setObjectName('title')
        form.addRow(t)

        sw = QHBoxLayout(); sw.setSpacing(6)
        for name, hexv in COLORS.items():
            b = QPushButton(); b.setFixedSize(30, 24); b.setToolTip(tx(name)); b.setAutoDefault(False)
            b.setStyleSheet(f'QPushButton{{background:{hexv};border:1px solid #6b7384;padding:0;}}'
                            f'QPushButton:hover,QPushButton:focus{{border:2px solid {THEME["accent2"]};}}')
            b.clicked.connect(lambda _=False, h=hexv: self._set_rgb(QColor(h)))
            sw.addWidget(b)
        self.swatch = QPushButton(tx('Altro…')); self.swatch.setAutoDefault(False)
        self.swatch.clicked.connect(self._pick)
        sw.addWidget(self.swatch, 1)
        form.addRow(tx('Colore'), sw)

        self.rgb = []
        for name, v in ((tx('Rosso'), c.red()), (tx('Verde'), c.green()), (tx('Blu'), c.blue())):
            self.rgb.append(self._slider(form, name, 0, 255, v, str))
        self.trasp = self._slider(form, tx('Trasparenza'), 0, 100, round((1 - g.opacity) * 100),
                                  lambda v: f'{v / 100:.2f}')
        self.icons = self._slider(form, tx('Dimensione icone'), 16, 128, g.icon_size, lambda v: f'{v} px')

        self.all = QCheckBox(tx('Applica a tutti i contenitori'))
        self.all.toggled.connect(self._preview)
        form.addRow(self.all)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.RestoreDefaults)
        bb.button(QDialogButtonBox.Ok).setText(tx('Applica'))
        bb.button(QDialogButtonBox.Cancel).setText(tx('Annulla'))
        bb.button(QDialogButtonBox.RestoreDefaults).setText(tx('Predefiniti'))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        bb.button(QDialogButtonBox.RestoreDefaults).clicked.connect(self._defaults)
        form.addRow(bb)
        self._update_swatch()

    def _set_rgb(self, c):
        for s, v in zip(self.rgb, (c.red(), c.green(), c.blue())):
            s.setValue(v)

    def _slider(self, form, label, lo, hi, val, fmt):
        row = QHBoxLayout(); row.setSpacing(12)
        s = QSlider(Qt.Horizontal); s.setRange(lo, hi); s.setValue(val)
        lab = QLabel(fmt(val)); lab.setMinimumWidth(48)
        s.valueChanged.connect(lambda v: (lab.setText(fmt(v)), self._preview()))
        row.addWidget(s, 1); row.addWidget(lab)
        form.addRow(label, row)
        return s

    def _color(self):
        return QColor(*(s.value() for s in self.rgb))

    def _update_swatch(self):
        c = self._color()
        fg = 'black' if c.lightness() > 140 else 'white'
        self.swatch.setStyleSheet(f'QPushButton{{background:{c.name()};color:{fg};padding:4px;}}')

    def _pick(self):
        c = QColorDialog.getColor(self._color(), self, tx('Colore contenitore'))
        if c.isValid():
            self._set_rgb(c)

    def _defaults(self):
        self._set_rgb(QColor(COLORS['Grafite']))
        self.trasp.setValue(40)
        self.icons.setValue(40)

    def _apply(self, g, color, opacity, size):
        g.color, g.opacity = color, opacity
        g.view.ink = g.ink
        if g.icon_size != size:
            g.icon_size = size
            g.view.set_icon_size(size)
            g.refresh()
        g.update(); g.header.update(); g.view.viewport().update()

    def _preview(self, *_):
        """Anteprima su tutto cio' che verra' cambiato; gli altri tornano com'erano."""
        self._update_swatch()
        vals = (self._color().name(), 1 - self.trasp.value() / 100, self.icons.value())
        for g, orig in self._orig:
            self._apply(g, *(vals if self.all.isChecked() or g in self.targets else orig))

    def accept(self):
        self._preview()
        self.g.mgr.save()
        super().accept()

    def reject(self):
        for g, orig in self._orig:
            self._apply(g, *orig)
        super().reject()


# ------------------------------------------------------------------ finestra Tema
class ThemeDialog(QDialog):
    def __init__(self, mgr: 'Manager', parent=None):
        super().__init__(parent, Qt.WindowStaysOnTopHint)
        self.mgr = mgr
        self._orig = dict(THEME)
        self.setWindowTitle(tx('Tema'))
        form = QFormLayout(self)
        form.setContentsMargins(18, 16, 18, 16); form.setVerticalSpacing(8); form.setHorizontalSpacing(14)
        t = QLabel(tx('Tema')); t.setObjectName('title'); form.addRow(t)
        self.style_box = QComboBox(); self.style_box.addItems([tx('Neon'), tx('Classico')])
        self.style_box.setCurrentIndex(0 if neon() else 1)
        self.style_box.currentIndexChanged.connect(self._preview)
        form.addRow(tx('Stile'), self.style_box)
        self.b1 = QPushButton(); self.b1.clicked.connect(lambda: self._pick('accent'))
        self.b2 = QPushButton(); self.b2.clicked.connect(lambda: self._pick('accent2'))
        form.addRow(tx('Colore principale'), self.b1)
        form.addRow(tx('Colore secondario'), self.b2)
        self.rgb = QCheckBox(tx('Bordi RGB in movimento')); self.rgb.setChecked(THEME['rgb'])
        self.rgb.toggled.connect(self._preview)
        form.addRow(self.rgb)
        self.speed = QSlider(Qt.Horizontal); self.speed.setRange(5, 200); self.speed.setValue(THEME['speed'])
        self.speed.valueChanged.connect(self._preview)
        form.addRow(tx('Velocità RGB'), self.speed)
        self.glow = QSlider(Qt.Horizontal); self.glow.setRange(0, 6); self.glow.setValue(THEME['glow'])
        self.glow.valueChanged.connect(self._preview)
        form.addRow(tx('Bagliore'), self.glow)
        pr = QHBoxLayout()
        for name, a1, a2 in ((tx('Rosso/Ciano'), '#ff2a4f', '#00e5ff'), (tx('Viola/Rosa'), '#b026ff', '#ff4fd8'),
                             (tx('Verde acido'), '#39ff14', '#00e5ff'), (tx('Arancio'), '#ff7a00', '#ffd400')):
            b = QPushButton(name); b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, a1=a1, a2=a2: self._preset(a1, a2))
            pr.addWidget(b)
        form.addRow(tx('Combinazioni'), pr)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tx('Applica'))
        bb.button(QDialogButtonBox.Cancel).setText(tx('Annulla'))
        for b in (self.b1, self.b2):
            b.setAutoDefault(False)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        form.addRow(bb)
        self._swatches()
        self._enable()

    def _enable(self):
        """Le opzioni che non hanno effetto con la scelta attuale sono disattivate."""
        self.rgb.setEnabled(neon()); self.glow.setEnabled(neon())
        self.speed.setEnabled(neon() and THEME['rgb'])

    def _swatches(self):
        for b, k in ((self.b1, 'accent'), (self.b2, 'accent2')):
            b.setText(THEME[k]); b.setStyleSheet(
                f'QPushButton{{background:{THEME[k]};font-weight:600;'
                f'color:{"black" if QColor(THEME[k]).lightness() > 90 else "white"};}}')

    def _pick(self, key):
        c = QColorDialog.getColor(QColor(THEME[key]), self)
        if c.isValid():
            THEME[key] = c.name(); self._preview()

    def _preset(self, a1, a2):
        THEME['accent'], THEME['accent2'] = a1, a2
        self.rgb.setChecked(False)
        self._preview()

    def _preview(self, *_):
        THEME.update(style='neon' if self.style_box.currentIndex() == 0 else 'classic',
                     rgb=self.rgb.isChecked(), speed=self.speed.value(), glow=self.glow.value())
        self._swatches()
        self._enable()
        self.mgr.apply_theme()

    def accept(self):
        self.mgr.save()
        super().accept()

    def reject(self):
        THEME.clear(); THEME.update(self._orig)
        self.mgr.apply_theme()
        super().reject()


# --------------------------------------------------------------------------- hub
# ------------------------------------------------------- contenitori che si riempiono da soli
KINDS = {       # tipo: (nome, estensioni)
    'doc': ('Documenti', 'pdf doc docx odt rtf txt md xls xlsx xlsm ods csv ppt pptx odp epub pages numbers'),
    'image': ('Immagini', 'jpg jpeg png gif webp bmp tif tiff svg ico heic heif avif psd ai raw cr2 nef dng'),
    'video': ('Video', 'mp4 mkv avi mov wmv webm m4v mpg mpeg flv ts'),
    'music': ('Musica', 'mp3 wav flac m4a aac ogg wma opus aiff mid'),
    'zip': ('Archivi', 'zip rar 7z tar gz bz2 xz iso cab'),
    'app': ('Programmi e collegamenti', 'lnk url exe msi msix appx appref-ms bat cmd'),
    'dir': ('Cartelle', ''),
}
EXT = {'.' + e: k for k, (_, exts) in KINDS.items() for e in exts.split()}
PARTIAL = ('.crdownload', '.part', '.partial', '.download', '.tmp', '.opdownload')     # scaricamenti in corso


def place(key: str) -> list[str]:
    """Le cartelle vere di "desktop" e "download", anche se spostate (per esempio in OneDrive)."""
    if key == 'desktop':
        found = [QStandardPaths.writableLocation(QStandardPaths.DesktopLocation),
                 os.path.join(os.environ.get('PUBLIC', ''), 'Desktop')]
    elif key == 'download':
        found = [QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)]
    else:
        found = [key]
    return [os.path.normpath(p) for p in found if os.path.isabs(p)]


def clean_rule(r) -> dict | None:
    """La regola letta dal file salvato, oppure None se manca o e' rovinata."""
    if not isinstance(r, dict):
        return None
    texts = {k: [x for x in r[k] if isinstance(x, str)] if isinstance(r.get(k), list) else [] for k in ('from', 'types', 'seen')}
    names = r['names'] if isinstance(r.get('names'), str) else ''
    texts['types'] = [k for k in texts['types'] if k in KINDS]
    return {**texts, 'names': names} if texts['from'] and (texts['types'] or names.strip()) else None


def rule_dirs(rule) -> list[str]:
    return list(dict.fromkeys(p for key in rule['from'] for p in place(key)))


def rule_match(rule, name: str, is_dir: bool) -> bool:
    """'seen' non conta: dice solo se il file e' del tipo o ha il nome richiesto."""
    if is_dir:
        return 'dir' in rule['types']
    name = name.lower()
    if name.endswith(PARTIAL) or name.startswith('~$'):
        return False
    if EXT.get(os.path.splitext(name)[1]) in rule['types']:
        return True
    for t in re.split('[,;]', rule['names'].lower()):
        t = t.strip()
        if t and fnmatch.fnmatchcase(name, t if '*' in t or '?' in t else '*' + t if t.startswith('.') else f'*{t}*'):
            return True
    return False


def rule_files(rule) -> tuple[list[str], set[str], set[str]]:
    """(file richiesti, tutto quello che c'e', cartelle lette davvero)."""
    files, here, read = [], set(), set()
    for d in rule_dirs(rule):
        try:
            with os.scandir(d) as it:
                for e in it:
                    here.add(e.path)
                    try:
                        if not e.stat(follow_symlinks=False).st_file_attributes & 6 and rule_match(rule, e.name, e.is_dir()):
                            files.append(e.path)
                    except OSError:
                        continue
            read.add(d)
        except OSError:
            continue
    return files, here, read


class RuleDialog(QDialog):
    """Quali file devono comparire da soli in un contenitore."""

    def __init__(self, g: 'GroupWindow', box: Box):
        super().__init__(g, Qt.WindowStaysOnTopHint)
        self.g, self.box = g, box
        rule = box.rule or {'from': ['desktop'], 'types': [], 'names': '', 'seen': []}
        self.setWindowTitle(tx('Riempi da solo'))
        self.setMinimumWidth(500)
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 18, 20, 18); lay.setSpacing(10)
        t = QLabel(tx('Riempi da solo') + f': {box.title}'); t.setObjectName('title'); lay.addWidget(t)
        hint = QLabel(tx('I file che scegli compaiono qui da soli, anche quelli che arriveranno. Restano dove sono: '
                         'non vengono spostati. Se ne togli uno dal contenitore, non torna.'))
        hint.setObjectName('hint'); hint.setWordWrap(True); lay.addWidget(hint)

        def head(text):
            lay.addSpacing(4); h = QLabel(text); h.setStyleSheet('font-weight:600;'); lay.addWidget(h)
        head(tx('Da dove'))
        row = QHBoxLayout(); row.setSpacing(18); lay.addLayout(row)
        self.places = {'desktop': QCheckBox(tx('Desktop')), 'download': QCheckBox(tx('Download'))}
        for k, c in self.places.items():
            c.setChecked(k in rule['from']); c.toggled.connect(self._later); row.addWidget(c)
        row.addStretch(1)
        row = QHBoxLayout(); lay.addLayout(row)
        self.other = QLineEdit(next((x for x in rule['from'] if x not in self.places), ''))
        self.other.setPlaceholderText(tx('Un\'altra cartella (facoltativa)')); self.other.setClearButtonEnabled(True)
        self.other.textChanged.connect(self._later); row.addWidget(self.other, 1)
        b = QPushButton(tx('Sfoglia…')); b.setAutoDefault(False); b.clicked.connect(self._browse); row.addWidget(b)
        head(tx('Quali file'))
        grid = QGridLayout(); grid.setHorizontalSpacing(18); lay.addLayout(grid)
        self.types = {}
        for n, (k, (name, exts)) in enumerate(KINDS.items()):
            c = self.types[k] = QCheckBox(tx(name)); c.setChecked(k in rule['types']); c.toggled.connect(self._later)
            if exts:
                c.setToolTip(exts.replace(' ', ', '))
            grid.addWidget(c, n // 3, n % 3)
        self.names = QLineEdit(rule['names']); self.names.setPlaceholderText(tx('Oppure per nome, per esempio: fattura, *.psd'))
        self.names.setClearButtonEnabled(True); self.names.textChanged.connect(self._later); lay.addWidget(self.names)
        self.info = QLabel(); self.info.setObjectName('hint'); self.info.setWordWrap(True); lay.addWidget(self.info)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok = bb.button(QDialogButtonBox.Ok)
        self.ok.setText(tx('Applica')); bb.button(QDialogButtonBox.Cancel).setText(tx('Annulla'))
        if box.rule:
            off = bb.addButton(tx('Disattiva'), QDialogButtonBox.ResetRole); off.setAutoDefault(False)
            off.clicked.connect(self._off)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); lay.addWidget(bb)
        self._wait = QTimer(self, singleShot=True, interval=250, timeout=self._count)
        self._count()

    def _later(self, *_):
        self._wait.start()      # mentre si scrive non rilegge la cartella a ogni lettera

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, tx('Scegli la cartella'), self.other.text())
        if d:
            self.other.setText(os.path.normpath(d))

    def rule(self) -> dict | None:
        other = os.path.expandvars(self.other.text().strip().strip('"'))
        return clean_rule({'from': [k for k, c in self.places.items() if c.isChecked()] + ([os.path.normpath(other)] if other else []),
                           'types': [k for k, c in self.types.items() if c.isChecked()], 'names': self.names.text().strip(),
                           'seen': (self.box.rule or {}).get('seen', [])})

    def _count(self):
        """Dice subito quanti file corrispondono. Vero se la regola si puo' usare."""
        rule = self.rule()
        other = rule and next((x for x in rule['from'] if x not in self.places), None)
        good = bool(rule) and (not other or os.path.isabs(other) and os.path.isdir(other))
        self.info.setText(tx('Scegli almeno una cartella e un tipo di file.') if not rule
                          else tx('Cartella non trovata:\n{path}', path=other) if not good
                          else tx('File che corrispondono adesso: {n}', n=len(rule_files(rule)[0])))
        self.ok.setEnabled(good)
        return good

    def _off(self):
        self.box.rule = None        # quello che c'e' resta nel contenitore
        self._apply()

    def accept(self):
        if self._count():
            self.box.rule = self.rule()
            self._apply()

    def _apply(self):
        self.g.mgr.run_rules()
        self.g.mgr.save()
        super().accept()


# ----------------------------------------------------------------- doppio click sul desktop
class DesktopClicks:
    """Riconosce il doppio click su un punto vuoto del desktop. Windows avvisa quando il desktop diventa la
    finestra attiva; solo da quel momento, e finche' lo resta, si ricevono i click. Altrove non costa niente."""
    DESKTOP = ('Progman', 'WorkerW')

    def __init__(self, hwnd: int, fn):
        self.u = ctypes.WinDLL('user32')
        self.u.WindowFromPoint.argtypes = [wintypes.POINT]
        self.u.WindowFromPoint.restype = self.u.GetForegroundWindow.restype = self.u.GetAncestor.restype = wintypes.HWND
        self.u.SetWinEventHook.restype = wintypes.HANDLE
        self.hwnd, self.fn, self.last, self.listening = hwnd, fn, None, False
        kind = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND, wintypes.LONG, wintypes.LONG,
                                  wintypes.DWORD, wintypes.DWORD)
        self._cb = kind(lambda _h, _e, hwnd, *_: self.foreground(hwnd))     # va tenuto vivo
        self.hook = self.u.SetWinEventHook(3, 3, None, self._cb, 0, 0, 0)   # EVENT_SYSTEM_FOREGROUND
        self.foreground(self.u.GetForegroundWindow())

    def stop(self):
        self.u.UnhookWinEvent(wintypes.HANDLE(self.hook))
        self._listen(False)

    def _class(self, hwnd) -> str:
        name = ctypes.create_unicode_buffer(64)
        self.u.GetClassNameW(wintypes.HWND(hwnd), name, 64)
        return name.value

    def _listen(self, on: bool):
        if on != self.listening:
            class Device(ctypes.Structure):     # RAWINPUTDEVICE
                _fields_ = [('page', wintypes.USHORT), ('usage', wintypes.USHORT), ('flags', wintypes.DWORD), ('hwnd', wintypes.HWND)]
            d = Device(1, 2, 0x100 if on else 1, self.hwnd if on else None)     # mouse; INPUTSINK / REMOVE
            if self.u.RegisterRawInputDevices(ctypes.byref(d), 1, ctypes.sizeof(d)):
                self.listening = on
            self.last = None

    def foreground(self, hwnd):
        on = bool(hwnd) and self._class(hwnd) in self.DESKTOP
        first = on and not self.listening
        self._listen(on)
        if first and self.u.GetAsyncKeyState(1) & 0x8001:     # e' stato questo click ad attivare il desktop
            self.press()

    def raw(self, lparam):
        """WM_INPUT: interessano solo le pressioni del pulsante principale."""
        buf, size = (ctypes.c_ubyte * 64)(), wintypes.UINT(64)
        if self.u.GetRawInputData(wintypes.HANDLE(lparam), 0x10000003, buf, ctypes.byref(size), 24) >= 32:
            main = 4 if self.u.GetSystemMetrics(23) else 1      # pulsanti scambiati (mancini)
            if buf[28] & main:
                self.press()

    def _spot(self) -> tuple[int, int, int] | None:
        """(x, y, finestra) se il puntatore e' sul desktop e non su un contenitore o un programma."""
        pt = wintypes.POINT()
        self.u.GetCursorPos(ctypes.byref(pt))
        h = self.u.WindowFromPoint(pt)
        return (pt.x, pt.y, h) if h and self._class(self.u.GetAncestor(wintypes.HWND(h), 2)) in self.DESKTOP else None

    def _on_icon(self, h) -> bool:
        """Dopo il primo click un'icona resta selezionata, un punto vuoto toglie la selezione."""
        n = ctypes.c_size_t()
        return (self._class(h) == 'SysListView32'
                and (not self.u.SendMessageTimeoutW(wintypes.HWND(h), 0x1032, 0, 0, 2, 200, ctypes.byref(n)) or n.value > 0))

    def press(self):
        now, spot, before = time.monotonic(), self._spot(), self.last
        self.last = (now, spot) if spot else None
        if (spot and before and now - before[0] <= self.u.GetDoubleClickTime() / 1000
                and all(abs(a - b) <= self.u.GetSystemMetrics(m) for a, b, m in zip(spot, before[1][:2], (36, 37)))
                and not self._on_icon(spot[2])):
            self.last = None
            self.fn()


# ------------------------------------------------------------ ricerca ovunque
def plain(text: str) -> str:
    """Minuscole e senza accenti: "caffe" trova "Caffè"."""
    return ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))


def rank(query: str, name: str, where: str) -> int | None:
    """Quanto e' buono un risultato (0 = migliore), None se non c'entra."""
    q, n, w = plain(query).split(), plain(name), plain(where)
    if not all(t in n or t in w for t in q):
        return None
    if not q or n.startswith(' '.join(q)):
        return 0
    if all(re.search(r'(^|[\W_])' + re.escape(t), n) for t in q):
        return 1
    return 2 if all(t in n for t in q) else 3


def key_codes(seq: QKeySequence) -> tuple[int, int] | None:
    """Combinazione -> (modificatori, tasto) per Windows; None se non adatta a una scorciatoia globale."""
    if seq.isEmpty():
        return None
    key, m = int(seq[0].key()), seq[0].keyboardModifiers()
    mods = (1 * bool(m & Qt.AltModifier) | 2 * bool(m & Qt.ControlModifier) | 4 * bool(m & Qt.ShiftModifier)
            | 8 * bool(m & Qt.MetaModifier))
    if int(Qt.Key_F1) <= key <= int(Qt.Key_F24):
        return mods, 0x70 + key - int(Qt.Key_F1)
    if (key == 0x20 or 0x30 <= key <= 0x39 or 0x41 <= key <= 0x5a) and mods & 11:
        return mods, key
    return None


class HotKeys(QWidget):
    """Scorciatoie valide in tutto Windows. Le segnala Windows: a riposo non costano niente."""
    pressed = Signal(int)

    def __init__(self):
        super().__init__(None, Qt.Tool)
        self._hwnd = wintypes.HWND(int(self.winId()))
        self.active: set[int] = set()
        self.mouse: DesktopClicks | None = None

    def set(self, id: int, keys: str) -> bool:
        """Registra una scorciatoia al posto della precedente. False se la usa gia' un altro programma."""
        u = ctypes.windll.user32
        if id in self.active:
            u.UnregisterHotKey(self._hwnd, id)
            self.active.discard(id)
        codes = key_codes(QKeySequence(keys))
        if codes and u.RegisterHotKey(self._hwnd, id, codes[0] | 0x4000, codes[1]):    # senza ripetizione
            self.active.add(id)
        return id in self.active

    def nativeEvent(self, kind, message):
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == 0x312:        # WM_HOTKEY
            self.pressed.emit(int(msg.wParam))
        elif msg.message == 0xFF and self.mouse:      # WM_INPUT
            self.mouse.raw(msg.lParam)
        return False, 0


class HotkeyDialog(QDialog):
    """Sceglie le combinazioni valide in tutto Windows. Dopo exec() sono gia' attive e salvate."""

    def __init__(self, mgr: 'Manager', parent=None):
        super().__init__(parent, Qt.WindowStaysOnTopHint)
        self.mgr = mgr
        self.setWindowTitle(tx('Scorciatoie'))
        self.setMinimumWidth(440)
        lay = QVBoxLayout(self); lay.setContentsMargins(18, 16, 18, 16); lay.setSpacing(12)
        t = QLabel(tx('Scorciatoie')); t.setObjectName('title'); lay.addWidget(t)
        form = QFormLayout(); form.setSpacing(10); lay.addLayout(form)
        self.edit, self.peek = QKeySequenceEdit(QKeySequence(mgr.hotkey)), QKeySequenceEdit(QKeySequence(mgr.peek_key))
        for e, name in ((self.edit, tx('Cerca ovunque')), (self.peek, tx('Contenitori in primo piano'))):
            e.setMaximumSequenceLength(1); e.setClearButtonEnabled(True); form.addRow(name, e)
        self.msg = QLabel(tx('Fai click su un campo e premi la combinazione. Per disattivarla, svuota il campo.'))
        self.msg.setObjectName('hint'); self.msg.setWordWrap(True); lay.addWidget(self.msg)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(tx('Applica')); bb.button(QDialogButtonBox.Cancel).setText(tx('Annulla'))
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); lay.addWidget(bb)
        self._free()

    def _free(self):
        if self.mgr.hotkeys:            # altrimenti premerle qui le farebbe scattare
            self.mgr.hotkeys.set(1, ''); self.mgr.hotkeys.set(2, '')

    def accept(self):
        seqs = [self.edit.keySequence(), self.peek.keySequence()]
        texts = [q.toString(QKeySequence.PortableText) for q in seqs]
        if any(not q.isEmpty() and key_codes(q) is None for q in seqs):
            self.msg.setText(tx('Usa Ctrl, Alt o Win insieme a una lettera, un numero o Spazio, oppure un tasto F1-F24.'))
            return
        if texts[0] and texts[0] == texts[1]:
            self.msg.setText(tx('Scegli due combinazioni diverse.'))
            return
        for id, (text, e) in enumerate(zip(texts, (self.edit, self.peek)), 1):
            if text and self.mgr.hotkeys and not self.mgr.hotkeys.set(id, text):
                self._free()
                e.setFocus()
                self.msg.setText(tx('Questa combinazione è già usata da un altro programma. Provane un\'altra.') + f' ({text})')
                return
        self.mgr.hotkey, self.mgr.peek_key = texts
        super().accept()

    def done(self, r):
        super().done(r)
        self.mgr.apply_hotkeys()
        self.mgr.save()


class ResultDelegate(QStyledItemDelegate):
    """Riga di risultato: icona, nome e, a destra, il contenitore in cui si trova."""

    def paint(self, p, opt, index):
        name, path, where = index.data(Qt.UserRole)
        r = opt.rect
        p.save()
        if opt.state & QStyle.State_Selected:
            p.fillRect(r, QColor('#222a3a')); p.fillRect(QRect(r.left(), r.top(), 3, r.height()), accent2())
        p.drawPixmap(r.left() + 14, r.center().y() - 13, icon_pixmap(file_icon(path), 28, self.parent().devicePixelRatioF()))
        fm = p.fontMetrics()
        side = fm.elidedText(where, Qt.ElideRight, r.width() // 3)
        w = fm.horizontalAdvance(side)
        p.setPen(QColor('#8b93a3'))
        p.drawText(r.adjusted(0, 0, -14, 0), Qt.AlignVCenter | Qt.AlignRight, side)
        room = r.width() - 54 - 14 - w - 16
        p.setPen(QColor('white'))
        p.drawText(QRect(r.left() + 54, r.top(), room, r.height()), Qt.AlignVCenter | Qt.AlignLeft,
                   fm.elidedText(name, Qt.ElideRight, room))
        p.restore()

    def sizeHint(self, opt, index):
        return QSize(100, 40)


class SearchPanel(QDialog):
    """Cerca in tutti i contenitori e in tutti i profili, da qualunque programma."""
    MAX = 60

    def __init__(self, mgr: 'Manager'):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.mgr = mgr
        self.setWindowTitle('SimpleTabs')
        self.entries = mgr.everything()
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 20, 20, 14); lay.setSpacing(10)
        self.find = QLineEdit(); self.find.setPlaceholderText(tx('Cerca in tutti i contenitori'))
        self.find.setStyleSheet('font-size:14pt;padding:8px 10px;')
        self.find.installEventFilter(self); lay.addWidget(self.find)
        self.list = QListWidget(); self.list.setItemDelegate(ResultDelegate(self.list))
        self.list.setUniformItemSizes(True); self.list.setFocusPolicy(Qt.NoFocus)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        lay.addWidget(self.list, 1)
        foot = QHBoxLayout(); lay.addLayout(foot)
        self.info = QLabel(); self.info.setObjectName('hint'); foot.addWidget(self.info, 1)
        b = QPushButton(tx('Scorciatoie…')); b.setAutoDefault(False); b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(self._keys); foot.addWidget(b)
        self.find.textChanged.connect(self._fill)
        self.list.itemClicked.connect(lambda _: self.launch())
        self._fill('')
        self.resize(600, 440)
        a = (QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()).availableGeometry()
        self.move(a.center().x() - self.width() // 2, a.top() + (a.height() - self.height()) // 3)

    def _fill(self, text):
        found = []
        for k, (name, path, where, here) in enumerate(self.entries):
            r = rank(text, name, where)
            if r is not None:
                found.append((r, not here, k if not text.strip() else 0, plain(name), k))
        found.sort()
        self.list.clear()
        seen = set()
        for *_, k in found:
            name, path, where, _ = self.entries[k]
            if path in seen:
                continue
            seen.add(path)
            it = QListWidgetItem(name, self.list); it.setData(Qt.UserRole, (name, path, where)); it.setToolTip(path)
            if len(seen) == self.MAX:
                break
        self.list.setCurrentRow(0)
        self.info.setText(tx('Invio apre, Ctrl+Invio mostra nella cartella, Esc chiude') if self.list.count()
                          else tx('Nessun risultato per "{text}"', text=text.strip()) if text.strip()
                          else tx('I contenitori sono vuoti.'))

    def launch(self, folder=False):
        it = self.list.currentItem()
        if it:
            path = it.data(Qt.UserRole)[1]
            self.close()
            if folder and os.path.exists(path):
                subprocess.Popen(['explorer', '/select,', path])
            else:
                open_path(path)

    def _keys(self):
        self.close()
        self.mgr.choose_hotkey()

    def eventFilter(self, obj, e):
        if obj is self.find and e.type() == QEvent.KeyPress:
            if e.key() in (Qt.Key_Down, Qt.Key_Up, Qt.Key_PageDown, Qt.Key_PageUp):
                QApplication.sendEvent(self.list, e); return True
            if e.key() in (Qt.Key_Return, Qt.Key_Enter):
                self.launch(bool(e.modifiers() & Qt.ControlModifier)); return True
        return super().eventFilter(obj, e)

    def event(self, e):
        if e.type() == QEvent.WindowDeactivate and self.isVisible():
            self.close()                # un click altrove la chiude
        return super().event(e)

    def reject(self):                   # Esc: chiude e libera la memoria
        self.close()

    def closeEvent(self, e):
        if self.mgr.panel is self:
            self.mgr.panel = None
        super().closeEvent(e)

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(5, 5, -6, -6)
        edge = QLinearGradient(r.topLeft(), r.bottomRight())
        edge.setColorAt(0, QColor(THEME['accent'])); edge.setColorAt(1, accent2())
        p.setPen(Qt.NoPen); p.setBrush(QColor('#0b0d12')); draw_panel(p, r, 14)
        p.setBrush(Qt.NoBrush)
        for k in range(THEME.get('glow', 3) if neon() else 0, 0, -1):
            p.setOpacity(.10); p.setPen(QPen(QBrush(edge), 1.5 + 1.6 * k)); draw_panel(p, r, 14)
        p.setOpacity(1); p.setPen(QPen(QBrush(edge), 1.5)); draw_panel(p, r, 14)


class LanguageBox(QComboBox):
    """Elenca le lingue solo quando si apre: scrivere i nomi cinese e giapponese carica 20 MB di caratteri."""

    def __init__(self):
        super().__init__()
        self.addItem(LANGUAGES[lingue.code()][0], lingue.code())
        self.setMinimumContentsLength(8)

    def showPopup(self):
        if self.count() == 1:
            self.clear()
            for code, (label, *_) in LANGUAGES.items():
                self.addItem(label, code)
            self.setCurrentIndex(self.findData(lingue.code()))
        super().showPopup()


class Hub(QWidget):
    """Pannello di gestione: tutti i gruppi e le loro schede in un unico posto."""

    def __init__(self, mgr: 'Manager'):
        super().__init__(None, Qt.Window)
        self.setObjectName('hub')
        self.setAttribute(Qt.WA_StyledBackground)
        self.mgr = mgr
        self.setWindowTitle('SimpleTabs')
        self.resize(640, 520)
        self.setMinimumSize(540, 380)
        self._loading = False
        self._rows: dict[str, tuple] = {}   # chiave della riga -> (gruppo, indice scheda | None)
        self._dirty = QTimer(self, singleShot=True, interval=150, timeout=self.reload)
        mgr.listeners.append(self.on_change)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)
        self.buttons: dict[str, QPushButton] = {}

        def button(row, key, text, tip, fn, name=None):
            b = QPushButton(text); b.setToolTip(tip); b.clicked.connect(lambda: fn())
            b.setAutoDefault(False)
            if name:
                b.setObjectName(name)
            row.addWidget(b); self.buttons[key] = b

        top = QHBoxLayout()
        t = QLabel(tx('I tuoi contenitori')); t.setObjectName('title')
        top.addWidget(t); top.addStretch(1)
        self.lang = LanguageBox(); self.lang.setToolTip(tx('Lingua')); self.lang.setAccessibleName(tx('Lingua'))
        # dopo il click: cambiando lingua questa finestra viene ricreata
        self.lang.activated.connect(lambda i: QTimer.singleShot(0, lambda c=self.lang.itemData(i): mgr.set_language(c)))
        top.addWidget(self.lang)
        button(top, 'backup', tx('Backup…'), tx('Recupera contenitori da un salvataggio precedente'),
               lambda: restore_dialog(mgr, self))
        button(top, 'theme', tx('Tema…'), tx('Stile, colori ed effetti di tutta l\'app'),
               lambda: run_dialog(ThemeDialog(mgr, self)))
        button(top, 'new', tx('Nuovo contenitore'), 'Ctrl+N', self.new_group, 'primary')
        lay.addLayout(top)

        prof = QHBoxLayout(); prof.setSpacing(10)
        prof.addWidget(QLabel(tx('Profilo')))
        self.profile = QComboBox(); self.profile.setAccessibleName(tx('Profilo'))
        self.profile.activated.connect(lambda i: mgr.switch_profile(self.profile.itemData(i)))
        prof.addWidget(self.profile, 1)
        b = QPushButton(tx('Modifica profili')); b.setAutoDefault(False)
        b.clicked.connect(lambda: self._profiles_menu(b))
        prof.addWidget(b)
        lay.addLayout(prof)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tx('Nome'), tx('Elementi'), tx('Stato')])
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(2, QHeaderView.Fixed)
        self.tree.setColumnWidth(2, 190)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setEditTriggers(QAbstractItemView.EditKeyPressed | QAbstractItemView.DoubleClicked)
        self.tree.itemChanged.connect(self._renamed)
        self.tree.itemSelectionChanged.connect(self._sel_changed)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._menu)
        lay.addWidget(self.tree, 1)

        self.info = QLabel(); self.info.setObjectName('hint'); self.info.setWordWrap(True)
        lay.addWidget(self.info)
        r1, r2 = QHBoxLayout(), QHBoxLayout()
        button(r1, 'find', tx('Trova'), tx('Lo porta in vista e lo evidenzia sul desktop'), self.locate)
        button(r1, 'vis', tx('Nascondi'), tx('Nasconde o mostra senza eliminare'), self.toggle_visible)
        button(r1, 'roll', tx('Arrotola'), tx('Riduce alla sola barra del titolo'), self.toggle_roll)
        button(r1, 'look', tx('Aspetto…'), tx('Colore, trasparenza e dimensione delle icone'), self.appearance)
        button(r2, 'tab', tx('Aggiungi scheda'), tx('Nuova scheda nel gruppo selezionato'), self.new_tab)
        button(r2, 'merge', tx('Unisci in schede'), tx('Seleziona due o più contenitori con Ctrl+click'), self.merge)
        button(r2, 'split', tx('Separa schede'), tx('Divide il gruppo in contenitori singoli'), self.split)
        button(r2, 'del', tx('Elimina'), tx('I file non vengono toccati'), self.delete, 'danger')
        lay.addLayout(r1); lay.addLayout(r2)
        self.ensurePolished()
        self.setMinimumWidth(max(540, lay.minimumSize().width()))   # in alcune lingue i pulsanti sono piu' larghi
        self.tree.setFocus()
        QShortcut(QKeySequence('Delete'), self.tree, self.delete, context=Qt.WidgetShortcut)
        QShortcut(QKeySequence('Ctrl+N'), self, self.new_group)
        QShortcut(QKeySequence('Escape'), self.tree, self.close, context=Qt.WidgetShortcut)

    def _profiles_menu(self, b):
        m = QMenu(self)
        self.mgr.fill_profiles(m, self, switch=False)
        m.exec(b.mapToGlobal(QPoint(0, b.height())))
        m.deleteLater()

    def on_change(self):
        if self.isVisible():
            self._dirty.start()

    def closeEvent(self, e):
        """Chiusa, la finestra di gestione non resta in memoria."""
        super().closeEvent(e)
        if self.mgr.hub is self:
            self.mgr.hub = None
            self.mgr.listeners.remove(self.on_change)
            self.deleteLater()

    # ---- modello
    def reload(self):
        if self.tree.state() == QAbstractItemView.EditingState:
            self._dirty.start(); return   # non interrompere chi sta rinominando
        self.profile.clear()
        for p in self.mgr.profiles:
            self.profile.addItem(p['name'], p['id'])
        self.profile.setCurrentIndex(self.profile.findData(self.mgr.profile))
        sel = {it.data(0, Qt.UserRole) for it in self.tree.selectedItems()}
        closed = {it.data(0, Qt.UserRole) for it in self._items() if it.childCount() and not it.isExpanded()}
        scroll = self.tree.verticalScrollBar().value()
        self._loading = True
        self.tree.clear(); self._rows.clear()

        def row(key, target, texts, editable):
            it = QTreeWidgetItem(texts)
            it.setData(0, Qt.UserRole, key)
            self._rows[key] = target
            if editable:
                it.setFlags(it.flags() | Qt.ItemIsEditable)
            return it

        for g in self.mgr.groups:
            state = ', '.join(s for s, on in ((tx('nascosto'), not g.isVisible()), (tx('arrotolato'), g.rolled),
                                              (tx('bloccato'), g.locked), (tx('cartella'), any(b.folder for b in g.boxes)),
                                              (tx('automatico'), any(b.rule for b in g.boxes))) if on)
            if len(g.boxes) == 1:
                b = g.boxes[0]
                top = row(b.id, (g, 0), [b.title, str(len(b.items)), state], True)
            else:
                total = sum(len(b.items) for b in g.boxes)
                top = row(g.id, (g, None), [tx('Gruppo di {n} schede', n=len(g.boxes)), str(total), state], False)
                for i, b in enumerate(g.boxes):
                    ch = row(b.id, (g, i), [b.title, str(len(b.items)),
                                            tx('scheda aperta') if i == g.active else ''], True)
                    top.addChild(ch)
            self.tree.addTopLevelItem(top)
            top.setExpanded(top.data(0, Qt.UserRole) not in closed)
        for it in self._items():
            it.setSelected(it.data(0, Qt.UserRole) in sel)
        self._loading = False
        self.tree.verticalScrollBar().setValue(scroll)
        self._sel_changed()

    def _items(self):
        for k in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(k)
            yield top
            for j in range(top.childCount()):
                yield top.child(j)

    def selected(self):
        return [self._rows[it.data(0, Qt.UserRole)] for it in self.tree.selectedItems()]

    def selected_groups(self):
        return list(dict.fromkeys(g for g, _ in self.selected()))

    def _sel_changed(self):
        if self._loading:
            return
        gs = self.selected_groups()
        for k in ('find', 'vis', 'roll', 'look', 'del'):
            self.buttons[k].setEnabled(bool(gs))
        self.buttons['tab'].setEnabled(len(gs) == 1)
        self.buttons['merge'].setEnabled(len(gs) >= 2)
        self.buttons['split'].setEnabled(any(len(g.boxes) > 1 for g in gs))
        self.buttons['vis'].setText(tx('Mostra') if gs and not any(g.isVisible() for g in gs) else tx('Nascondi'))
        self.buttons['roll'].setText(tx('Srotola') if gs and all(g.rolled for g in gs) else tx('Arrotola'))
        n = sum(len(g.boxes) for g in self.mgr.groups)
        self.info.setText(tx('Contenitori: {n}. Doppio click su un nome per rinominarlo, Ctrl+click per '
                             'sceglierne più di uno.', n=n)
                          if n else tx('Non hai contenitori. Creane uno con "Nuovo contenitore".'))

    def _menu(self, pos):
        m = QMenu(self)
        for k in ('find', 'vis', 'roll', 'look', None, 'tab', 'merge', 'split', None, 'del'):
            if k is None:
                m.addSeparator()
            else:
                b = self.buttons[k]
                m.addAction(b.text(), b.click).setEnabled(b.isEnabled())
        if self.selected_groups():
            self.mgr.add_profile_menu(m, self.selected_groups())
        m.exec(self.tree.viewport().mapToGlobal(pos))
        m.deleteLater()

    # ---- azioni
    def _renamed(self, it, col):
        if self._loading or col != 0:
            return
        g, i = self._rows[it.data(0, Qt.UserRole)]
        t = it.text(0).strip()
        if i is not None and t:
            g.boxes[i].title = t
            g.header.update()
            self.mgr.save()
        elif i is not None:
            self._dirty.start()  # nome vuoto: torna quello di prima

    def new_group(self):
        at = QApplication.primaryScreen().availableGeometry().center() - QPoint(150, 130)
        g = self.mgr.create(at, self.mgr.free_title(tx('Contenitore')))
        self.reload()
        for it in self._items():
            if self._rows[it.data(0, Qt.UserRole)][0] is g:
                self.tree.setCurrentItem(it)
                self.tree.editItem(it, 0)

    def new_tab(self):
        for g in self.selected_groups()[:1]:
            g.add_tab(self.mgr.free_title(tx('Scheda')))

    def locate(self):
        for g, i in self.selected():
            g.show()
            g.set_rolled(False)
            if i is not None and i != g.active:
                g.set_active(i)
            g.flash()
        self.mgr.save()

    def toggle_visible(self):
        gs = self.selected_groups()
        show = not any(g.isVisible() for g in gs)
        for g in gs:
            g.setVisible(show)
        self.mgr.save()
        self.reload()

    def toggle_roll(self):
        gs = self.selected_groups()
        roll = not all(g.rolled for g in gs)
        for g in gs:
            g.show(); g.set_rolled(roll)
        self.reload()

    def appearance(self):
        gs = self.selected_groups()
        if gs:
            run_dialog(AppearanceDialog(gs[0], gs, self))
            self.reload()

    def merge(self):
        gs = self.selected_groups()
        for src in gs[1:]:
            self.mgr.merge(src, gs[0])
        if gs:
            gs[0].show()

    def split(self):
        for g in self.selected_groups():
            if len(g.boxes) > 1:
                self.mgr.ungroup(g, self)

    def delete(self):
        targets = []
        for g, i in self.selected():
            for b in (g.boxes if i is None else [g.boxes[i]]):
                if (g, b) not in targets:
                    targets.append((g, b))
        if not targets:
            return
        names = [b.title for _, b in targets]
        what = (tx('Eliminare "{name}"?', name=names[0]) if len(names) == 1
                else tx('Eliminare {n} contenitori?', n=len(names)))
        if not ask(self, tx('Elimina'), what,
                   ('' if len(names) == 1 else ', '.join(names[:8]) + ('…' if len(names) > 8 else '') + '\n\n')
                   + tx('I tuoi file restano dove sono. Finché SimpleTabs è aperto puoi annullare da '
                   '"Ripristina ultimo eliminato", nel menu dell\'icona vicino all\'orologio.'), tx('Elimina')):
            return
        for g, b in targets:
            g.active = g.boxes.index(b)
            g.remove_box(confirm=False)
        self.reload()


def ask(parent, title, text, detail, yes) -> bool:
    """Conferma con pulsanti che dicono cosa succede (Annulla e' la scelta predefinita)."""
    mb = QMessageBox(QMessageBox.NoIcon, title, text, parent=parent)
    mb.setInformativeText(detail)
    ok = mb.addButton(yes, QMessageBox.AcceptRole)
    mb.setDefaultButton(mb.addButton(tx('Annulla'), QMessageBox.RejectRole))
    mb.exec()
    res = mb.clickedButton() is ok
    mb.deleteLater()
    return res


def run_dialog(d: QDialog):
    d.exec()
    d.deleteLater()


# ------------------------------------------------------------------- gestore
class Manager:
    def __init__(self):
        self.groups: list[GroupWindow] = []
        self.trash: list[tuple[Box, tuple, dict]] = []
        self._hint: GroupWindow | None = None
        self._save_timer = QTimer(singleShot=True, interval=300, timeout=self._write)
        self.listeners = []
        self.hub = None
        self._links: set[str] = set()   # collegamenti nei contenitori all'ultimo salvataggio
        self.profiles: list[dict] = [{'id': new_id(), 'name': tx('Principale'), 'groups': []}]
        self.profile = self.profiles[0]['id']   # dei profili non in uso si tiene solo il JSON: niente finestre
        self.hotkey = 'Ctrl+Alt+F'
        self._first_run = True          # nessuna scorciatoia salvata: se e' occupata se ne prova un'altra
        self.peek_key = 'Ctrl+Alt+D'
        self._first_peek = True
        self._peek = 0                  # finestra attiva prima di portare i contenitori in primo piano
        self._peek_got = False
        self.desk_click = True          # doppio click sul desktop: nasconde e mostra
        self.tips: list[str] = []       # suggerimenti gia' mostrati
        self.notify = None              # messaggio vicino all'orologio
        self._veiled: list[GroupWindow] = []
        self._absent: set[str] = set()  # cartelle delle regole che ora non ci sono (chiavetta scollegata)
        self.hotkeys: HotKeys | None = None
        self.panel: SearchPanel | None = None
        self._folders = QFileSystemWatcher()
        self._folders.directoryChanged.connect(self._folder_changed)
        self._changed: set[str] = set()
        self._rescan = QTimer(singleShot=True, interval=400, timeout=self._rescan_changed)
        self.on_language = []       # chi deve riscrivere i propri testi
        self._anim = QTimer(timeout=self._tick)
        self._seen: list[GroupWindow] = []
        self._last_tick = self._beat = 0
        self._raised = False
        self._desk = QTimer(interval=250, timeout=self._watch)

    # ---- persistenza
    def load(self):
        """Ricrea all'avvio tutti i contenitori salvati. Se il file principale e' rovinato
        usa automaticamente il backup piu' recente."""
        data = None
        failed = False
        for f in [LAYOUT] + self.backups():
            try:
                data = json.loads(f.read_text(encoding='utf-8'))
                if isinstance(data, dict):
                    break
                data = None
            except (OSError, ValueError):
                continue
        if data and isinstance(data.get('theme'), dict):
            THEME.update(data['theme'])
        self._load_icons(data)
        self._restore_links(data)
        apply_language((data or {}).get('lang') or system_language())
        failed = not self._load_profiles(data or {})
        if isinstance((data or {}).get('hotkey'), str):
            self.hotkey, self._first_run = data['hotkey'], False
        if isinstance((data or {}).get('peek'), str):
            self.peek_key, self._first_peek = data['peek'], False
        self.desk_click = (data or {}).get('desk_click') is not False
        self.tips = [t for t in (data or {}).get('tips') or [] if isinstance(t, str)]
        self._loading = True
        for d in (data or {}).get('groups', []):
            try:
                self.add_from_json(d)
            except (TypeError, ValueError, KeyError, AttributeError):
                failed = True
                log_error()  # una voce rovinata non deve bloccare le altre
        self._loading = False
        self.run_rules()
        self.watch_folders()
        self._links = self.links_in_use()
        if self.groups and f == LAYOUT and not failed:    # solo se il layout e' stato letto per intero
            self._tidy_links()
        if not self.groups:
            self.create(QPoint(120, 120), tx('Benvenuto'))
        self._backup()

    # ---- file dei collegamenti: esistono solo finche' stanno in un contenitore
    def links_in_use(self) -> set[str]:
        """Anche quelli dei profili non in uso: altrimenti cambiando profilo verrebbero cancellati."""
        live = {p for g in self.groups for b in g.boxes if not b.folder for p in b.items}
        return {p for p in live.union(*(b.get('items', []) for _, b in self.stored_boxes())) if is_link(p)}

    # ---- profili
    def _load_profiles(self, data) -> bool:
        """Falso se qualche voce era rovinata (in quel caso non si cancella nessun file)."""
        rows = data.get('profiles')
        if rows is None:
            self.profiles[0]['name'] = tx('Principale')
            return True
        good = [p for p in rows if isinstance(p, dict) and p.get('id') and isinstance(p.get('name'), str)
                and isinstance(p.get('groups'), list) and all(
                    isinstance(g, dict) and isinstance(g.get('boxes'), list) and all(isinstance(b, dict) for b in g['boxes'])
                    for g in p['groups'])] if isinstance(rows, list) else []
        if good:
            self.profiles = good
            ids = [p['id'] for p in good]
            self.profile = data['profile'] if data.get('profile') in ids else ids[0]
        return bool(good) and len(good) == len(rows) and self.profile == data.get('profile')

    def stored_boxes(self):
        """(nome del profilo, contenitore in JSON) per i profili non in uso."""
        for p in self.profiles:
            if p['id'] != self.profile:
                for g in p['groups']:
                    for b in g['boxes']:
                        yield p['name'], b

    def _profiles_changed(self):
        self.apply_hotkeys()
        for fn in self.on_language:     # anche il menu vicino all'orologio elenca i profili
            fn()
        self.save()

    def switch_profile(self, pid):
        if pid == self.profile or pid not in [p['id'] for p in self.profiles]:
            return
        now = next(p for p in self.profiles if p['id'] == self.profile)
        now['groups'] = [g.to_json() for g in self.groups]
        old, self.groups, self._hint, self._veiled = self.groups, [], None, []
        for g in old:
            g.hide(); g.deleteLater()
        self.profile = pid
        new = next(p for p in self.profiles if p['id'] == pid)
        for d in new['groups']:
            try:
                g = self.add_from_json(d)
                if g and (d.get('opts') or {}).get('hidden'):
                    g.hide()
            except (TypeError, ValueError, KeyError, AttributeError):
                log_error()
        new['groups'] = []
        if not self.groups:
            self.create(QApplication.primaryScreen().availableGeometry().center() - QPoint(150, 130), tx('Contenitore') + ' 1')
        self.run_rules()
        self.watch_folders()
        self._check_animation()
        self._profiles_changed()

    def add_profile(self, name):
        p = {'id': new_id(), 'name': name, 'groups': []}
        self.profiles.append(p)
        self.switch_profile(p['id'])

    def delete_profile(self, pid):
        """I contenitori si recuperano con Ripristina ultimo eliminato."""
        if len(self.profiles) < 2:
            return
        if pid == self.profile:
            k = [p['id'] for p in self.profiles].index(pid)
            self.switch_profile(self.profiles[k - 1 if k else 1]['id'])
        p = next(p for p in self.profiles if p['id'] == pid)
        for g in p['groups']:
            geom = tuple(g.get(k, v) for k, v in (('x', 120), ('y', 120), ('w', 300), ('h', 260)))
            self.trash += [(Box.from_json(b), geom, dict(g.get('opts') or {})) for b in g['boxes']]
        self.profiles.remove(p)
        self._profiles_changed()

    def move_to_profile(self, groups, pid):
        target = next(p for p in self.profiles if p['id'] == pid)
        for g in groups:
            target['groups'].append(g.to_json())
            self.groups.remove(g)
            g.hide(); g.deleteLater()
        if not self.groups:
            self.create(QApplication.primaryScreen().availableGeometry().center() - QPoint(150, 130), tx('Contenitore') + ' 1')
        self.save()

    def add_profile_menu(self, m, groups):
        """Voce 'Sposta nel profilo', solo se c'e' piu' di un profilo."""
        if len(self.profiles) > 1:
            sub = m.addMenu(tx('Sposta nel profilo'))
            for p in self.profiles:
                if p['id'] != self.profile:
                    sub.addAction(p['name'], lambda pid=p['id']: self.move_to_profile(groups, pid))

    def fill_profiles(self, m, parent=None, switch=True):
        """Voci per cambiare e modificare i profili. Le azioni partono a menu chiuso, perche' lo ricreano."""
        def later(fn):
            return lambda: QTimer.singleShot(0, fn)
        cur = next(p for p in self.profiles if p['id'] == self.profile)
        if switch:
            for k, p in enumerate(self.profiles, 1):
                keys = f'\tCtrl+Alt+F{k}' if self.hotkeys and 10 + k in self.hotkeys.active else ''
                a = m.addAction(p['name'].replace('&', '&&') + keys, later(lambda pid=p['id']: self.switch_profile(pid)))
                a.setCheckable(True); a.setChecked(p is cur)
            m.addSeparator()

        def named(title, text, fn):
            name, ok = QInputDialog.getText(parent, title, tx('Nome:'), text=text)
            if ok and name.strip():
                fn(name.strip()[:40])

        def rename(name):
            cur['name'] = name
            self._profiles_changed()

        def delete():
            if ask(parent, tx('Elimina profilo'), tx('Eliminare il profilo "{name}"?', name=cur['name']),
                   tx('I tuoi file restano dove sono. Finché SimpleTabs è aperto puoi recuperare i contenitori uno alla '
                      'volta con "Ripristina ultimo eliminato", nel menu dell\'icona vicino all\'orologio.'), tx('Elimina')):
                self.delete_profile(cur['id'])
        m.addAction(tx('Nuovo profilo…'), later(lambda: named(tx('Nuovo profilo'), '', self.add_profile)))
        m.addAction(tx('Rinomina profilo…'), later(lambda: named(tx('Rinomina profilo'), cur['name'], rename)))
        m.addAction(tx('Elimina profilo'), later(delete)).setEnabled(len(self.profiles) > 1)

    # ---- contenitori collegati a una cartella
    def watch_folders(self):
        """Chiede a Windows di avvisare quando le cartelle mostrate cambiano: nessun controllo periodico."""
        rules = {d for g in self.groups for b in g.boxes if b.rule for d in rule_dirs(b.rule)}
        self._absent = {d for d in rules if not os.path.isdir(d)}
        want = {b.folder for g in self.groups for b in g.boxes if b.folder and b.found} | rules - self._absent
        have = set(self._folders.directories())
        if have - want:
            self._folders.removePaths(list(have - want))
        if want - have:
            self._folders.addPaths(list(want - have))

    def _folder_changed(self, path):
        self._changed.add(os.path.normcase(os.path.normpath(path)))
        self._rescan.start()        # un download o una copia producono molti avvisi: se ne tiene conto una volta

    def _rescan_changed(self):
        dirs, self._changed = self._changed, set()
        self._refresh_folders(lambda b: os.path.normcase(b.folder) in dirs)
        self.run_rules(dirs)

    def run_rules(self, dirs=None):
        """Mette nei contenitori automatici i file nuovi e toglie quelli spariti. 'seen' ricorda i file gia'
        sistemati: uno tolto o spostato a mano non torna, e un file va in un solo contenitore."""
        todo = [(g, i, b) for g in self.groups for i, b in enumerate(g.boxes) if b.rule
                and (dirs is None or any(os.path.normcase(d) in dirs for d in rule_dirs(b.rule)))]
        if not todo:
            return
        todo.sort(key=lambda t: not t[2].rule['names'])     # le regole per nome sono piu' precise: hanno la precedenza
        taken = {p for g in self.groups for b in g.boxes if b.rule for p in b.rule['seen']}
        changed = False
        for g, i, b in todo:
            files, here, read = rule_files(b.rule)
            dirs_now, seen = set(rule_dirs(b.rule)), b.rule['seen']
            gone = {p for p in seen if os.path.dirname(p) in read and p not in here}
            new = [p for p in files if p not in taken]
            keep = [p for p in seen if p not in gone and os.path.dirname(p) in dirs_now]
            if not new and len(keep) == len(seen):
                continue
            taken.update(new)
            b.rule['seen'] = keep + new
            add = [p for p in new if p not in set(b.items)]

            def update(items):
                have = set(items)
                return [p for p in items if p not in gone] + [p for p in add if p not in have]
            b.items = update(b.items)
            for v in (x.view for x in self.groups):         # Annulla non deve far sparire i file arrivati dopo
                v._undo = [[(x, update(it) if x is b else it) for x, it in step] for step in v._undo]
            changed = True
            if i == g.active:
                g.refresh()
            g.header.update()
        if changed:
            self.save()
            for cb in self.listeners:
                cb()

    def _refresh_folders(self, which):
        changed = False
        for g in self.groups:
            for i, b in enumerate(g.boxes):
                if b.folder and which(b) and b.rescan():
                    changed = True
                    if i == g.active:
                        g.refresh()
                    g.header.update()
        if changed:
            self.watch_folders()
            for cb in self.listeners:
                cb()

    def ask_folder(self, at: QPoint, parent=None):
        d = QFileDialog.getExistingDirectory(parent, tx('Scegli la cartella da mostrare'))
        if d:
            self.create_folder(d, at)

    def create_folder(self, path, at: QPoint):
        g = self._add(GroupWindow(self, [Box(folder_title(path), folder=path)], (at.x(), at.y(), 380, 300)))
        self.keep_on_screen(g)
        self.watch_folders()
        self.save()
        return g

    # ---- ricerca ovunque
    def everything(self) -> list[tuple[str, str, str, bool]]:
        """(nome, percorso, dove si trova, e' nel profilo in uso) per ogni elemento."""
        out = [(display_name(p), p, b.title, True) for g in self.groups for b in g.boxes for p in b.items]
        for name, d in self.stored_boxes():
            b = Box.from_json(d)
            out += [(display_name(p), p, f'{name} › {b.title}', False) for p in b.items]
        return out

    def open_search(self):
        if self.panel:
            self.panel.close()      # la stessa scorciatoia la richiude
            return
        self.panel = SearchPanel(self)
        self.panel.show(); self.panel.raise_(); self.panel.activateWindow()
        ctypes.windll.user32.SetForegroundWindow(wintypes.HWND(int(self.panel.winId())))
        self.panel.find.setFocus()

    def choose_hotkey(self, parent=None):
        run_dialog(HotkeyDialog(self, parent))
        for fn in self.on_language:
            fn()

    def start_hotkeys(self):
        self.hotkeys = HotKeys()
        self.hotkeys.pressed.connect(self._hotkey)
        if self._first_run:
            self.hotkey = next((k for k in ('Ctrl+Alt+F', 'Ctrl+Alt+Space', 'Ctrl+Shift+Space') if self.hotkeys.set(1, k)),
                               self.hotkey)
        if self._first_peek:
            self.peek_key = next((k for k in ('Ctrl+Alt+D', 'Ctrl+Alt+G', 'Ctrl+Shift+Alt+D') if self.hotkeys.set(2, k)),
                                 self.peek_key)
        self.apply_hotkeys()
        self.set_desk_click(self.desk_click)

    def set_desk_click(self, on: bool):
        self.desk_click = on
        if self.hotkeys:
            if self.hotkeys.mouse:
                self.hotkeys.mouse.stop()
            self.hotkeys.mouse = DesktopClicks(int(self.hotkeys.winId()), lambda: QTimer.singleShot(120, self.toggle_desktop)) if on else None

    def toggle_desktop(self):
        """Doppio click sul desktop: nasconde i contenitori visibili, poi rimostra proprio quelli."""
        shown = [g for g in self.groups if g.isVisible()]
        if shown:
            self._veiled = shown
            for g in shown:
                g.hide()
            if 'desk' not in self.tips and self.notify:
                self.tips.append('desk')
                self.notify(tx('Contenitori nascosti. Per rivederli fai di nuovo doppio click sul desktop.'))
        else:
            for g in [g for g in self._veiled if g in self.groups] or self.groups:
                g.show(); g.set_front(self._raised)
            self._veiled = []
        self._check_animation()
        self.save()
        for cb in self.listeners:
            cb()

    def peek(self, on: bool | None = None):
        """Porta i contenitori davanti a tutto; tornano al loro posto con la stessa scorciatoia, con Esc o
        appena si usa un'altra finestra."""
        on = not self._peek if on is None else on
        u = ctypes.windll.user32
        if on == bool(self._peek) or not self.groups:
            return
        if on:
            if not any(g.isVisible() for g in self.groups):
                self.toggle_desktop()
            if self._raised:        # gia' in vista con Win+D
                return
            self._peek, self._peek_got = u.GetForegroundWindow() or 1, False
        else:
            back, self._peek = self._peek, 0
        self._raised = on
        shown = [g for g in self.groups if g.isVisible()]
        for g in shown:
            g.set_front(on)
        if on:          # riceve la tastiera: frecce, Invio e lettere funzionano subito
            g = next((g for g in shown if g.geometry().contains(QCursor.pos())), shown[0])
            u.SetForegroundWindow(wintypes.HWND(int(g.winId())))
            g.activateWindow(); g.view.setFocus()
        elif self._own(u.GetForegroundWindow()):
            u.SetForegroundWindow(wintypes.HWND(back))
        self._check_animation()

    @staticmethod
    def _own(hwnd) -> bool:
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        return pid.value == os.getpid()

    def apply_hotkeys(self):
        """Ctrl+Alt+F1...F9 cambiano profilo; con un solo profilo restano libere."""
        if self.hotkeys:
            self.hotkeys.set(1, self.hotkey)
            self.hotkeys.set(2, self.peek_key)
            for k in range(1, 10):
                self.hotkeys.set(10 + k, f'Ctrl+Alt+F{k}' if 1 < len(self.profiles) >= k else '')

    def _hotkey(self, id):
        if id == 1:
            self.open_search()
        elif id == 2:
            self.peek()
        elif 0 < id - 10 <= len(self.profiles):
            self.switch_profile(self.profiles[id - 11]['id'])

    def _sync_links(self):
        """Cancella i file dei collegamenti tolti da tutti i contenitori."""
        now = self.links_in_use()
        self._links = now | {p for p in self._links - now if not delete_link(p)}

    def _tidy_links(self):
        """All'avvio manda nel Cestino i collegamenti rimasti da cancellazioni precedenti."""
        for f in list(LINKS_DIR.rglob('*')) if LINKS_DIR.exists() else []:
            if f.suffix.lower() in ('.lnk', '.url') and str(f) not in self._links:
                recycle(f)

    @staticmethod
    def _restore_links(data) -> dict[str, str]:
        """Ricrea i file salvati in un backup che oggi mancano. Se al loro posto c'e' un collegamento
        diverso con lo stesso nome lo lascia stare e usa un altro percorso: {vecchio: nuovo}."""
        moved = {}
        for path, text in ((data or {}).get('links') or {}).items():
            try:
                body, f = base64.b64decode(text), Path(path)
                if not is_link(path) or '..' in f.parts:
                    continue
                if f.exists():
                    if f.read_bytes() == body:
                        continue
                    f = link_file(f.stem, f.suffix); moved[path] = str(f)
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(body)
                REMOVED.pop(str(f), None)
            except (OSError, ValueError, TypeError):
                log_error()
        return moved

    @staticmethod
    def _load_icons(data):
        for path, name in ((data or {}).get('icons') or {}).items():
            if isinstance(name, str) and Path(name).name == name:
                ICONS.setdefault(path, name)

    def add_from_json(self, d):
        boxes = [Box.from_json(b) for b in d.get('boxes', [])]
        if not boxes:
            return None
        opts = dict(d.get('opts') or {}); opts.pop('hidden', None)  # all'avvio si vedono tutti
        g = self._add(GroupWindow(self, boxes, (d.get('x', 120), d.get('y', 120), d.get('w', 300),
                                                d.get('h', 260)),
                                  d.get('active', 0), d.get('rolled', False), d.get('id'), opts))
        self.keep_on_screen(g)
        return g

    # ---- backup: copie con data in SimpleTabs\backup, solo quando il contenuto cambia
    BACKUP_DIR = APP_DIR / 'backup'
    KEEP = 15

    def backups(self):
        try:
            return sorted(self.BACKUP_DIR.glob('layout-*.json'), reverse=True)
        except OSError:
            return []

    @staticmethod
    def all_groups(data) -> list[dict]:
        """Tutti i gruppi di un file salvato: quelli del profilo in uso e quelli degli altri."""
        return list(data.get('groups', [])) + [g for p in data.get('profiles') or [] for g in p.get('groups', [])]

    @staticmethod
    def _content(data) -> str:
        return json.dumps([[p.get('name') for p in data.get('profiles') or []],
                           sorted(json.dumps(g.get('boxes'), sort_keys=True) for g in Manager.all_groups(data))])

    def _backup(self):
        if not self.groups:
            return
        try:
            self.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            cur = self._content(self._snapshot())
            old = self.backups()
            if old:
                prev = json.loads(old[0].read_text(encoding='utf-8'))
                if 'links' in prev and self._content(prev) == cur:
                    return
            name = self.BACKUP_DIR / time.strftime('layout-%Y%m%d-%H%M%S.json')
            links = {p: base64.b64encode(Path(p).read_bytes()).decode()
                     for p in sorted(self.links_in_use()) if os.path.exists(p)}
            name.write_text(json.dumps({**self._snapshot(), 'links': links}, ensure_ascii=False, indent=1), encoding='utf-8')
            for f in self.backups()[self.KEEP:]:
                f.unlink()
        except (OSError, ValueError):
            pass

    def restore_backup(self, path: Path):
        """Aggiunge i contenitori del backup che oggi mancano (non cancella niente)."""
        data = json.loads(path.read_text(encoding='utf-8'))
        have = {b.id for g in self.groups for b in g.boxes} | {b.get('id') for _, b in self.stored_boxes()}
        wanted = {p for d in self.all_groups(data) for b in d.get('boxes', []) if b.get('id') not in have
                  for p in b.get('items', [])}        # solo cio' che serve ai contenitori da ricreare
        moved = self._restore_links({'links': {p: t for p, t in (data.get('links') or {}).items() if p in wanted}})
        self._load_icons({'icons': {moved.get(p, p): i for p, i in (data.get('icons') or {}).items() if p in wanted}})
        n = 0
        for d in self.all_groups(data):
            d = dict(d); d['boxes'] = [b for b in d.get('boxes', []) if b.get('id') not in have]
            d['boxes'] = [{**b, 'items': [moved.get(p, p) for p in b.get('items', [])]} for b in d['boxes']]
            d['id'] = None
            if self.add_from_json(d):
                n += len(d['boxes'])
        self.save()
        return n

    # ---- animazione: solo i contenitori che si vedono, e solo se qualcuno e' al computer
    IDLE_MS = 180_000

    def _tick(self):
        now = time.monotonic()
        _hue[0] = (_hue[0] + THEME.get('speed', 40) / 1000 * min(.5, now - self._last_tick)) % 1.0
        self._last_tick = now
        for g in self._seen:
            if g in self.groups and g.isVisible():
                g.update(g.border_region())

    def _check_animation(self):
        """Ferma del tutto l'animazione quando non la vedrebbe nessuno; riparte da sola."""
        on = neon() and THEME.get('rgb') and animations_on() and idle_ms() < self.IDLE_MS
        self._seen = [g for g in self.groups if g.isVisible() and on_top(g)] if on else []
        if self._seen and not self._anim.isActive():
            self._last_tick = time.monotonic()
            self._anim.start()
        elif not self._seen:
            self._anim.stop()

    event = None    # si accende quando SimpleTabs viene avviato una seconda volta
    quit_event = None   # lo accende l'installer, per aggiornare o rimuovere SimpleTabs senza perdere modifiche

    def _watch(self):
        if self.event and ctypes.windll.kernel32.WaitForSingleObject(wintypes.HANDLE(self.event), 0) == 0:
            self.open_hub()
        if self.quit_event and ctypes.windll.kernel32.WaitForSingleObject(wintypes.HANDLE(self.quit_event), 0) == 0:
            QApplication.exit()     # salva tutto, come Esci
        self._watch_desktop()
        self._beat = (self._beat + 1) % 40
        if not self._beat % 4:
            self._check_animation()
        if not self._beat:      # ogni 10 secondi: una chiavetta ricollegata riappare (non i percorsi di rete, lenti)
            self._refresh_folders(lambda b: not b.found and not b.folder.startswith('\\\\'))
            if any(not d.startswith('\\\\') and os.path.isdir(d) for d in self._absent):
                self.run_rules()
                self.watch_folders()

    # ---- resta visibile con "Mostra desktop" (Win+D)
    def _watch_desktop(self):
        """Win+D porta il desktop davanti a tutto: in quel momento i contenitori salgono sopra al
        desktop, e tornano sotto alle altre finestre appena se ne usa una."""
        u = ctypes.windll.user32
        fg = u.GetForegroundWindow()
        if self._peek:          # in primo piano finche' non si usa un'altra finestra
            if self._own(fg):
                self._peek_got = True
            elif fg and (self._peek_got or fg != self._peek):
                self.peek(False)
            return
        shown = False
        if fg and self.groups:
            name = ctypes.create_unicode_buffer(64)
            u.GetClassNameW(fg, name, 64)
            if name.value in ('WorkerW', 'Progman'):
                if self._raised:
                    return
                mine = {int(g.winId()) for g in self.groups if g.isVisible()}
                h = u.GetTopWindow(None)
                while h and h != fg and h not in mine:
                    h = u.GetWindow(h, 2)  # GW_HWNDNEXT
                shown = bool(mine) and h == fg
        if shown != self._raised:
            self._raised = shown
            for g in self.groups:
                if g.isVisible():
                    g.set_front(shown)
            self._check_animation()

    def free_title(self, base):
        used = {b.title for g in self.groups for b in g.boxes}
        return next(t for t in (f'{base} {n}' for n in range(1, 10000)) if t not in used)

    def replace_path(self, old, new):
        if old in ICONS:
            ICONS[new] = ICONS.pop(old)

        def swap(items):
            return [new if p == old else p for p in items]
        for g in self.groups:
            for b in g.boxes:
                if not b.folder:
                    b.items = swap(b.items)
            g.view._undo = [[(b, swap(i)) for b, i in step] for step in g.view._undo]
        for _, b in self.stored_boxes():
            b['items'] = swap(b.get('items', []))
        self.refresh_all()
        self.save()

    def refresh_all(self):
        for g in self.groups:
            g.refresh()

    def move_items(self, view, paths, dst: Box, src: Box = None):
        """Sposta collegamenti tra due contenitori qualsiasi (anche schede dello stesso gruppo)."""
        src = src or view.box
        if dst.folder:
            return
        view._remember(*([dst] if src.folder else [src, dst]))
        if not src.folder:
            src.items = [p for p in src.items if p not in set(paths)]
        dst.items += [p for p in paths if p not in dst.items]
        self.refresh_all()
        self.save()

    def apply_theme(self):
        apply_app_style()
        # un passo di colore troppo piccolo non si vede: con il ciclo lento bastano 8 fotogrammi al secondo
        self._anim.setInterval(max(50, min(250, 5000 // max(1, THEME.get('speed', 40)))))
        self._check_animation()
        for g in self.groups:
            g._apply_compact(g.rolled)
            g.update(); g.header.update(); g.view.viewport().update()
        if self.hub:
            self.hub.reload()

    def save(self):
        self._save_timer.start()
        for cb in self.listeners:
            cb()

    def _snapshot(self):
        return {'version': 3, 'saved': time.time(), 'theme': THEME, 'icons': ICONS, 'lang': lingue.code(),
                'hotkey': self.hotkey, 'peek': self.peek_key, 'desk_click': self.desk_click, 'tips': self.tips, 'profile': self.profile,
                'profiles': [{**p, 'groups': []} if p['id'] == self.profile else p for p in self.profiles],
                'groups': [g.to_json() for g in self.groups]}

    def _write(self):
        if getattr(self, '_loading', False):
            return
        # mai sovrascrivere un layout con "nessun contenitore" se l'utente non ne ha eliminati
        if not self.groups and not self.trash:
            return
        self.watch_folders()
        self._sync_links()
        APP_DIR.mkdir(parents=True, exist_ok=True)
        tmp = LAYOUT.with_suffix('.tmp')
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(self._snapshot(), f, ensure_ascii=False, indent=1)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, LAYOUT)

    def _add(self, g: GroupWindow):
        self.groups.append(g)
        g.show()
        if self._raised:
            g.set_front(True)
        return g

    # ---- operazioni
    def create(self, at: QPoint, title=None):
        """Crea subito il contenitore e apre la rinomina sul posto (niente finestre di dialogo)."""
        g = self._add(GroupWindow(self, [Box(title or self.free_title(tx('Contenitore')))],
                                  (at.x(), at.y(), 300, 260)))
        self.keep_on_screen(g)
        self.save()
        if title is None:
            g.header.start_rename(0)
        return g

    def open_hub(self):
        if self.hub is None:
            self.hub = Hub(self)
        self.hub.reload()
        self.hub.show(); self.hub.raise_(); self.hub.activateWindow()

    def set_language(self, code):
        """Cambia lingua subito, senza riavviare. I nomi dati ai contenitori non si toccano."""
        if code == lingue.code():
            return
        apply_language(code)
        for g in self.groups:
            g.retranslate()
        self.apply_theme()
        for fn in self.on_language:
            fn()
        if self.hub:
            old, self.hub = self.hub, None
            self.listeners.remove(old.on_change)
            geom, shown = old.geometry(), old.isVisible()
            old.hide(); old.deleteLater()
            if shown:
                self.open_hub()
                self.hub.setGeometry(geom)
        self.save()

    def restore_last(self):
        if not self.trash:
            return
        box, geom, opts = self.trash.pop()
        revive_links(box.items)
        box.rescan()
        self.keep_on_screen(self._add(GroupWindow(self, [box], geom, opts=opts)))
        self.run_rules()
        self.save()

    def set_visible_all(self, visible):
        for g in self.groups:
            g.setVisible(visible)
            if visible:
                g.set_front(self._raised)
        self._veiled = []
        self.save()

    def group_under(self, gp: QPoint, exclude: GroupWindow):
        for g in reversed(self.groups):
            if g is not exclude and g.isVisible():
                hdr = QRect(g.header.mapToGlobal(QPoint(0, 0)), g.header.size())
                if hdr.contains(gp):
                    return g
        return None

    def snap(self, g: GroupWindow, pos: QPoint, disabled=False) -> QPoint:
        """Aggancio ai bordi dello schermo e degli altri contenitori (Shift lo disattiva)."""
        if disabled:
            return pos
        w, h = g.width(), g.height()
        scr = QApplication.screenAt(pos + QPoint(w // 2, 10)) or QApplication.primaryScreen()
        a = scr.availableGeometry()
        xs = [a.left(), a.right() + 1 - w]
        ys = [a.top(), a.bottom() + 1 - h]
        for o in self.groups:
            if o is g or not o.isVisible():
                continue
            r = o.geometry()
            xs += [r.left(), r.right() + 1 - w, r.right() + 1 + 6, r.left() - w - 6]
            ys += [r.top(), r.bottom() + 1 - h, r.bottom() + 1 + 6, r.top() - h - 6]

        def best(v, cands):
            c = min(cands, key=lambda c: abs(c - v))
            return c if abs(c - v) <= SNAP else v

        return QPoint(best(pos.x(), xs), best(pos.y(), ys))

    def update_drop_hint(self, moving: GroupWindow, gp: QPoint):
        target = self.group_under(gp, moving)
        if target is not self._hint:
            if self._hint:
                self._hint.header.drop_hint = False
                self._hint.header.update()
            self._hint = target
            if target:
                target.header.drop_hint = True
                target.header.update()

    def finish_move(self, moving: GroupWindow, gp: QPoint):
        target = self.group_under(gp, moving)
        if self._hint:
            self._hint.header.drop_hint = False
            self._hint.header.update()
            self._hint = None
        if target:
            self.merge(moving, target)
        else:
            self.keep_on_screen(moving)

    def merge(self, src: GroupWindow, dst: GroupWindow):
        """Come AddGroup: ogni contenitore di src diventa una scheda di dst;
        il primo contenitore aggiunto diventa la scheda attiva."""
        first = len(dst.boxes)
        dst.boxes.extend(src.boxes)
        dst.active = first
        if dst.rolled:
            dst.set_rolled(False, save=False)
        dst.resize(max(dst.width(), src.width()), max(dst.height(), src.height()))
        self.groups.remove(src)
        src.close(); src.deleteLater()
        dst.refresh()
        self.save()

    def detach(self, g: GroupWindow, i: int, gp: QPoint) -> GroupWindow:
        box = g.boxes.pop(i)
        g.active = g.active if g.active < i else (g.active - 1 if g.active > i else min(i, len(g.boxes) - 1))
        g.refresh()
        opts = g.to_json()['opts']
        new = self._add(GroupWindow(self, [box], (gp.x() - 40, gp.y() - HEADER_H // 2,
                                                  g.width(), g.full_h), opts=opts))
        self.save()
        return new

    def ungroup(self, g: GroupWindow, parent=None):
        if not ask(parent or g, tx('Separa schede'), tx('Separare le {n} schede in contenitori singoli?', n=len(g.boxes)),
                   tx('Per riunirle dovrai trascinarle di nuovo una sull\'altra.'), tx('Separa')):
            return
        base = g.pos()
        opts = g.to_json()['opts']
        for k, box in enumerate(g.boxes[1:], 1):
            n = self._add(GroupWindow(self, [box], (base.x() + 30 * k, base.y() + 30 * k,
                                                    g.width(), g.full_h), opts=opts))
            self.keep_on_screen(n)
        g.boxes = g.boxes[:1]
        g.active = 0
        g.refresh()
        self.save()

    def keep_on_screen(self, g: GroupWindow):
        scr = QApplication.screenAt(g.frameGeometry().center()) or QApplication.primaryScreen()
        a = scr.availableGeometry()
        x = max(a.left(), min(g.x(), a.right() + 1 - g.width()))
        y = max(a.top(), min(g.y(), a.bottom() + 1 - min(g.height(), a.height())))
        g.move(x, y)


def restore_dialog(mgr: 'Manager', parent=None):
    files = mgr.backups()
    if not files:
        QMessageBox.information(parent, tx('Backup'), tx('Nessun backup disponibile.'))
        return
    labels = []
    for f in files:
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
            names = [b['title'] for g in Manager.all_groups(d) for b in g.get('boxes', [])]
        except (OSError, ValueError):
            names = [tx('(illeggibile)')]
        try:
            when = time.strftime('%d/%m %H:%M:%S' if lingue.code() == 'it' else '%Y-%m-%d %H:%M:%S', time.strptime(f.stem[7:], '%Y%m%d-%H%M%S'))
        except ValueError:
            when = f.stem
        labels.append(f'{when}  -  {len(names)}: ' + ', '.join(names)[:90])
    choice, ok = QInputDialog.getItem(parent, tx('Ripristina da backup'),
                                      tx('Aggiunge i contenitori mancanti (non cancella niente):'),
                                      labels, 0, False)
    if ok:
        n = mgr.restore_backup(files[labels.index(choice)])
        QMessageBox.information(parent, tx('Backup'), tx('Non mancava nessun contenitore di quel backup.') if not n
                                else tx('Ripristinato 1 contenitore.') if n == 1 else tx('Ripristinati {n} contenitori.', n=n))


# ------------------------------------------------------------- avvio automatico
INSTANCE_NAME = 'SimpleTabs-' + os.environ.get('USERNAME', 'user')
RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'


def autostart_enabled() -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, 'SimpleTabs')
            return True
    except OSError:
        return False


def set_autostart(on: bool):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            exe = Path(sys.executable)      # SimpleTabs.exe nella versione autonoma
            if exe.name.lower().startswith('python'):
                exe = exe.with_name('pythonw.exe')
            winreg.SetValueEx(k, 'SimpleTabs', 0, winreg.REG_SZ,
                              f'"{exe}" "{Path(__file__).resolve().with_name("avvia.py")}"')
        else:
            try:
                winreg.DeleteValue(k, 'SimpleTabs')
            except OSError:
                pass


def log_error(*exc):
    """Gli errori imprevisti finiscono in simpletabs.log: senza console andrebbero persi."""
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        log = APP_DIR / 'simpletabs.log'
        if log.exists() and log.stat().st_size > 200_000:
            log.unlink()
        with open(log, 'a', encoding='utf-8') as f:
            f.write(time.strftime('\n[%Y-%m-%d %H:%M:%S]\n'))
            import traceback     # serve solo se qualcosa va storto
            traceback.print_exception(*(exc or sys.exc_info()), file=f)
    except OSError:
        pass


def adopt_old():
    """Fino alla 1.1 l'app si chiamava DeskTabs: al primo avvio copia i suoi contenitori nella cartella nuova.
    Quella vecchia resta com'e'; un segno evita di ricopiarla se poi i dati nuovi vengono eliminati."""
    old = APP_DIR.with_name('DeskTabs')
    mark = old / 'copiato_in_SimpleTabs.txt'
    if LAYOUT.exists() or mark.exists() or not (old / 'layout.json').exists():
        return
    start = str(old).lower() + os.sep

    def move(x):        # i collegamenti creati dall'app stanno nella sua cartella: cambia il percorso
        if isinstance(x, str):
            return str(APP_DIR) + x[len(str(old)):] if x.lower().startswith(start) else x
        if isinstance(x, dict):
            return {move(k): move(v) for k, v in x.items()}
        return [move(v) for v in x] if isinstance(x, list) else x
    try:
        shutil.copytree(old, APP_DIR, dirs_exist_ok=True, ignore=shutil.ignore_patterns('layout*', '*.log', '*.tmp'))
        for f in [*(old / 'backup').glob('layout-*.json'), old / 'layout.json']:     # quello principale per ultimo
            try:
                data = json.loads(f.read_text(encoding='utf-8'))
            except ValueError:
                continue
            dst = APP_DIR / f.relative_to(old)
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_suffix('.tmp')
            tmp.write_text(json.dumps(move(data), ensure_ascii=False, indent=1), encoding='utf-8')
            os.replace(tmp, dst)
        mark.write_text(time.strftime('%Y-%m-%d %H:%M:%S'), encoding='utf-8')
    except OSError:
        log_error()


def first_copy() -> int | None:
    """Una sola copia alla volta. La prima crea un evento di Windows e ne riceve il riferimento; le
    altre lo accendono, cosi' la prima mostra la finestra di gestione, e ricevono None."""
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateEventW.restype = wintypes.HANDLE
    h = k.CreateEventW(None, False, False, 'Local\\' + INSTANCE_NAME)
    if ctypes.get_last_error() == 183:      # ERROR_ALREADY_EXISTS
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
        k.SetEvent(wintypes.HANDLE(h))
        return None
    return h


def main():
    sys.excepthook = log_error
    event = first_copy()
    if event is None:
        return
    adopt_old()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('SimpleTabs.App')
    app = QApplication(sys.argv)
    app.setApplicationName('SimpleTabs')
    app.setStyle('Fusion')  # stessa resa su ogni versione di Windows
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)
    apply_app_style()
    mgr = Manager()
    mgr.load()
    mgr.apply_theme()
    mgr._desk.start()

    mgr.event = event
    k = ctypes.windll.kernel32
    k.CreateEventW.restype = wintypes.HANDLE
    mgr.quit_event = k.CreateEventW(None, False, False, f'Local\\{INSTANCE_NAME}.esci')

    tray = QSystemTrayIcon(app_icon())
    menu = QMenu()
    act = {}

    def fill_menu():
        for sub in menu.findChildren(QMenu):
            sub.deleteLater()
        menu.clear()
        menu.setDefaultAction(menu.addAction(tx('Gestisci contenitori…'), mgr.open_hub))
        key = QKeySequence(mgr.hotkey).toString(QKeySequence.NativeText) if mgr.hotkeys and 1 in mgr.hotkeys.active else ''
        menu.addAction(tx('Cerca ovunque…') + ('\t' + key if key else ''), mgr.open_search)
        menu.addAction(tx('Scorciatoie…'), lambda: QTimer.singleShot(0, mgr.choose_hotkey))
        key = QKeySequence(mgr.peek_key).toString(QKeySequence.NativeText) if mgr.hotkeys and 2 in mgr.hotkeys.active else ''
        menu.addAction(tx('Porta in primo piano') + ('\t' + key if key else ''), lambda: QTimer.singleShot(0, lambda: mgr.peek(True)))
        mgr.fill_profiles(menu.addMenu(tx('Profili')))
        menu.addSeparator()
        center = QApplication.primaryScreen().availableGeometry().center() - QPoint(150, 130)
        menu.addAction(tx('Nuovo contenitore'), lambda: mgr.create(center))
        menu.addAction(tx('Contenitore da una cartella…'), lambda: mgr.ask_folder(center))
        act['restore'] = menu.addAction(tx('Ripristina ultimo eliminato'), mgr.restore_last)
        menu.addSeparator()
        act['show'] = menu.addAction(tx('Nascondi tutti'), lambda: toggle_all())
        act['roll'] = menu.addAction(tx('Arrotola tutti'), lambda: roll_all())
        menu.addSeparator()
        menu.addAction(tx('Tema…'), lambda: run_dialog(ThemeDialog(mgr)))
        menu.addAction(tx('Ripristina da backup…'), lambda: restore_dialog(mgr))
        auto = menu.addAction(tx('Avvia con Windows'))
        auto.setCheckable(True)
        auto.setChecked(autostart_enabled())
        auto.toggled.connect(set_autostart)
        desk = menu.addAction(tx('Doppio click sul desktop: nascondi e mostra'))
        desk.setCheckable(True)
        desk.setChecked(mgr.desk_click)
        desk.toggled.connect(lambda on: (mgr.set_desk_click(on), mgr.save()))
        menu.addSeparator()
        langs = menu.addMenu(tx('Lingua') + ('' if lingue.code() == 'en' else ' / Language'))
        for code, (label, *_) in LANGUAGES.items():
            a = langs.addAction(label, lambda c=code: QTimer.singleShot(0, lambda: mgr.set_language(c)))
            a.setCheckable(True); a.setChecked(code == lingue.code())
        menu.addSeparator()
        menu.addAction(tx('Esci'), app.quit)
        tray.setToolTip('SimpleTabs\n' + tx('Click: gestisci  -  Doppio click: mostra/nascondi'))

    def toggle_all():
        mgr.set_visible_all(not any(g.isVisible() for g in mgr.groups))

    def roll_all():
        target = not all(g.rolled for g in mgr.groups)
        for g in mgr.groups:
            g.set_rolled(target)

    def before_menu():
        act['restore'].setEnabled(bool(mgr.trash))
        act['show'].setText(tx('Nascondi tutti') if any(g.isVisible() for g in mgr.groups) else tx('Mostra tutti'))
        act['roll'].setText(tx('Srotola tutti') if mgr.groups and all(g.rolled for g in mgr.groups) else tx('Arrotola tutti'))
    mgr.start_hotkeys()
    fill_menu()
    mgr.on_language.append(fill_menu)
    menu.aboutToShow.connect(before_menu)
    tray.setContextMenu(menu)

    # il click singolo aspetta un attimo: con un doppio click l'Hub non deve aprirsi
    single = QTimer(singleShot=True, interval=app.doubleClickInterval(), timeout=mgr.open_hub)

    def on_tray(reason):
        if reason == QSystemTrayIcon.Trigger:
            single.start()
        elif reason == QSystemTrayIcon.DoubleClick:
            single.stop()
            toggle_all()
    tray.activated.connect(on_tray)
    tray.show()
    mgr.notify = lambda text: tray.showMessage('SimpleTabs', text)
    if mgr.hotkey and 1 not in mgr.hotkeys.active or mgr.peek_key and 2 not in mgr.hotkeys.active:
        mgr.notify(tx('Una scorciatoia è già usata da un altro programma: cambiala da "Scorciatoie…", in questo menu.'))

    def save_now(*_):
        mgr._write()
        mgr._backup()
    app.commitDataRequest.connect(save_now)  # spegnimento / disconnessione
    app.aboutToQuit.connect(save_now)
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
