"""Test di SimpleTabs: dati, mouse, salvataggio. Usa una cartella temporanea, mai i dati veri."""
import json
import os
import sys
import tempfile
import time

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['APPDATA'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simpletabs as d
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

app = QApplication([])
d.system_language = lambda: 'it'      # i test controllano i testi italiani
recycled = []
d.recycle = lambda f: (recycled.append(f.name), f.unlink())     # mai nel Cestino vero
d.ask = lambda *a, **k: True           # nessuna finestra modale durante i test
errors = []
sys.excepthook = lambda *e: (errors.append(e), sys.__excepthook__(*e))
HERE = os.path.dirname(os.path.abspath(__file__))
F = [os.path.join(HERE, n) for n in ('simpletabs.py', 'README.md', 'test_simpletabs.py', 'Avvia_SimpleTabs.bat')]
saved = lambda: json.loads(d.LAYOUT.read_text(encoding='utf-8'))
titles = lambda m: [b.title for g in m.groups for b in g.boxes]


def drag(w, a, b):
    QTest.mousePress(w, Qt.LeftButton, Qt.NoModifier, a)
    for k in range(1, 6):
        QTest.mouseMove(w, a + (b - a) * k / 5)
        app.processEvents()
    QTest.mouseRelease(w, Qt.LeftButton, Qt.NoModifier, b)


def wait(cond, sec=20):
    end = time.monotonic() + sec
    while not cond() and time.monotonic() < end:
        app.processEvents(); time.sleep(.01)
    return cond()


# --- schede
m = d.Manager(); m.load()
a = m.groups[0]; assert titles(m) == ['Benvenuto']
m.merge(m.create(QPoint(400, 100), 'Lavoro'), a); m.merge(m.create(QPoint(400, 300), 'Giochi'), a)
assert titles(m) == ['Benvenuto', 'Lavoro', 'Giochi'] and a.active == 2 and len(m.groups) == 1
rs = a.header.tab_rects()
ws = [r.width() for r in rs]; assert max(ws) - min(ws) <= 1 and rs[1].left() - rs[0].right() - 1 == d.TAB_GAP
assert all(a.header.rect().contains(r) for r in rs)
a.set_rolled(True); assert all(a.header.rect().contains(r) for r in a.header.tab_rects()); a.set_rolled(False)
a.move_tab(2, 0); assert a.boxes[0].title == 'Giochi' and a.active == 0
a.set_active(1); a.remove_box(); assert a.boxes[a.active].title == 'Lavoro'   # scheda a destra
a.remove_box(); assert a.boxes[a.active].title == 'Giochi'                    # poi a sinistra
m.restore_last(); assert 'Lavoro' in titles(m) and len(m.groups) == 2

# --- mouse: clic, maniglia del gruppo, ridimensionamento, blocco
g = m.create(QPoint(200, 200), 'Uno'); g.add_tab('Due'); app.processEvents()
QTest.mouseClick(g.header, Qt.LeftButton, Qt.NoModifier, g.header.tab_rects()[0].center()); assert g.active == 0
p0 = g.pos(); drag(g.header, QPoint(8, 12), QPoint(68, 52)); assert g.pos() != p0 and len(g.boxes) == 2
QTest.mouseClick(g.header, Qt.LeftButton, Qt.NoModifier, g.header.btn_rect('roll').center()); assert g.rolled
QTest.mouseClick(g.header, Qt.LeftButton, Qt.NoModifier, g.header.btn_rect('roll').center()); assert not g.rolled
w, h = g.width(), g.height()
br = QPoint(w - 3, h - 3); drag(g, br, br + QPoint(50, 40)); assert g.width() > w and g.height() > h
g.resize(300, 260); g.set_opt('locked', True); p0, s0 = g.pos(), g.size()
drag(g.header, QPoint(8, 12), QPoint(68, 52)); drag(g, QPoint(297, 257), QPoint(340, 300))
assert g.pos() == p0 and g.size() == s0
g.set_opt('locked', False)
assert m.snap(g, QPoint(5, 300)).x() == 0 and m.snap(g, QPoint(5, 300), True).x() == 5

# --- rinomina sul posto: Invio conferma, Esc annulla
g.header.start_rename(0); g.header._edit.setText('Nuovo'); QTest.keyClick(g.header._edit, Qt.Key_Return)
assert g.boxes[0].title == 'Nuovo' and g.header._edit is None
g.header.start_rename(0); g.header._edit.setText('No'); g.header._edit.findChildren(d.QShortcut)[0].activated.emit()
assert g.boxes[0].title == 'Nuovo'

# --- icone: aggiunta, ordine, annulla, ricerca, spostamento tra schede
g.set_active(0); v = g.view
v.add_paths(F); assert v.count() == 4
v.reorder([F[3]], 0); assert v.box.items == [F[3], F[0], F[1], F[2]]
v.reorder([F[3]], 4); assert v.box.items == F
v.undo(); assert v.box.items[0] == F[3]
v.remove_paths([F[0]]); v.undo(); assert len(v.box.items) == 4
g._start_search('read'); assert v.count() == 1
g.set_active(1); assert v.filter == ''; g.set_active(0)
m.move_items(v, [F[1]], g.boxes[1]); assert g.boxes[1].items == [F[1]] and F[1] not in g.boxes[0].items
v.undo(); assert F[1] in g.boxes[0].items and not g.boxes[1].items
md = QMimeData(); md.setUrls([QUrl.fromLocalFile(HERE)])
v._drop_at = 0
v.dropEvent(QDropEvent(QPointF(5, 5), Qt.CopyAction, md, Qt.LeftButton, Qt.NoModifier))
assert v.box.items[0] == os.path.normpath(HERE)
assert d.display_name('C:/x/Gioco.lnk') == 'Gioco' and d.display_name('C:/x/a.txt') == 'a.txt'

# --- collegamenti creati nel contenitore
assert d.as_url('youtube.com') == 'https://youtube.com' and d.as_url('steam://run/1') == 'steam://run/1'
assert d.as_url('localhost:8080/x') == 'http://localhost:8080/x'
assert all(d.as_url(x) is None for x in ('C:/Windows', 'notepad.exe', 'ciao', 'due parole.it', 'javascript:x', ''))
web = d.create_link('https://www.esempio.it/a b?x=è'.replace(' ', '%20'), 'Sito: "mio"/è')
assert d.Path(web).name == 'Sito mio è.url' and b'URL=https://www.esempio.it/a%20b?x=%C3%A8' in open(web, 'rb').read()
assert d.create_link('https://www.esempio.it', 'Sito mio è') != web              # nomi uguali non si sovrascrivono
assert d.create_link(F[0]) == os.path.normpath(F[0])                             # file: nessuna copia
sp = os.path.join(tempfile.mkdtemp(), 'con spazi'); os.mkdir(sp)
assert d.split_command(f'"{sp}" -a') == (sp, '-a') and d.split_command(sp + ' -a b') == (sp, '-a b')
lnk = d.create_link('notepad C:\\è.txt', 'Note $(x); è'); assert lnk.endswith('Note $(x); è.lnk') and os.path.exists(lnk)
try:
    d.create_link('C:/non/esiste.exe'); assert False
except ValueError:
    pass
app.clipboard().setText('https://github.com/x'); ld = d.LinkDialog(g)
assert ld.name.text() == 'github.com' and ld.ok.isEnabled()
ld.target.setText('boh'); assert not ld.ok.isEnabled()
ld.name.setText('Mio'); ld._named = True; ld.target.setText('youtube.com'); assert ld.name.text() == 'Mio'
ld.accept(); assert ld.result_paths[0].endswith('Mio.url')
n0 = len(v.box.items); md = QMimeData(); md.setUrls([QUrl('https://www.python.org/doc')])
v.dropEvent(QDropEvent(QPointF(5, 5), Qt.CopyAction, md, Qt.LeftButton, Qt.NoModifier))
assert len(v.box.items) == n0 + 1 and any(d.display_name(p) == 'python.org' for p in v.box.items)
app.clipboard().setText('https://docs.python.org'); QTest.keyClick(v, Qt.Key_V, Qt.ControlModifier)
new = next(p for p in v.box.items if d.display_name(p) == 'docs.python.org')
d.QInputDialog.getText = staticmethod(lambda *a, **k: ('Guida', True)); v.rename_link(new)
assert any(d.display_name(p) == 'Guida' and os.path.exists(p) for p in v.box.items) and new not in v.box.items

# --- app installate e icone personalizzate
assert d.parse_apps('[{"Name":"Zeta","AppID":"z!z"},{"Name":"Alfa","AppID":"a!a"},{"Name":"Uninstall X","AppID":"u"},'
                    '{"Name":"Sito","AppID":"http://x"},{"Name":null,"AppID":"n"}]') == [('Alfa', 'a!a'), ('Zeta', 'z!z')]
ap = d.AppPicker(g)
assert wait(lambda: ap.list.count() > 5), ap.info.text()
esplora = next((n, i) for n, i in ap.cache if i == 'Microsoft.Windows.Explorer')
ap.find.setText(esplora[0].lower()); assert ap.list.selectedItems() and ap.ok.isEnabled()
ap.find.setText('qqqzzz'); assert not ap.ok.isEnabled() and 'Nessuna' in ap.info.text()
ap.reject()
link = d.create_app_link(esplora[1], esplora[0]); assert os.path.exists(link)
pm = d.shell_icon('shell:AppsFolder\\' + esplora[1]); assert pm and pm.width() > 0
assert d.shell_icon('shell:AppsFolder\\non!esiste') is None
v.add_new([link]); assert v.selected_paths() == [link]
idl = d.IconDialog([link], g); assert not idl.ok.isEnabled() and not idl.b_orig.isEnabled()
QTest.keyClicks(idl.text, 'ABC'); assert idl.text.text() == 'AB'; idl.accept()
assert link in d.ICONS and (d.ICONS_DIR / d.ICONS[link]).exists()
png = os.path.join(tempfile.mkdtemp(), 'foto.png'); q = d.QPixmap(3000, 900); q.fill(d.QColor('red')); q.save(png)
ic = d.icon_from_file(png); assert (ic.width(), ic.height()) == (256, 256)
assert ic.toImage().pixelColor(128, 128).red() > 250 and ic.toImage().pixelColor(128, 5).alpha() == 0
assert d.icon_from_file(F[1]) is None
idl = d.IconDialog([link, F[0]], g); idl._load(png); os.remove(png); idl.accept()
assert d.file_icon(F[0]).pixmap(64, 64).toImage().pixelColor(32, 32).red() > 250       # copia: l'originale non serve
v.rename_link(link); moved = next(p for p in v.box.items if p.endswith('Guida.lnk')); assert moved in d.ICONS
m._write(); kept = dict(d.ICONS); d.ICONS.clear(); mi = d.Manager(); mi.load(); assert d.ICONS == kept
idl = d.IconDialog([F[0]], g); idl._original(); idl.accept(); assert F[0] not in d.ICONS

# --- cancellare un collegamento cancella anche il file; Ctrl+Z e i backup lo riportano
ex = os.path.exists
before_items = list(v.box.items); m._write()
one = d.create_link('uno.example', 'Doppio'); v.add_new([one]); m._write(); assert ex(one)
d.set_icon([one], d.tile_pixmap('A', d.QColor('red')))
v.remove_paths([one]); m._write(); assert not ex(one) and one not in d.ICONS
two = d.create_link('due.example', 'Doppio'); v.add_new([two]); m._write()
assert v.item(v.count() - 1).text() == 'Doppio' and two not in d.ICONS          # stesso nome, nessun numero
v.undo(); m._write(); assert not ex(two)
v.undo(); m._write(); assert ex(one) and one in d.ICONS and b'uno.example' in open(one, 'rb').read()
other = m.create(QPoint(300, 300), 'Altro')
m.move_items(v, [one], other.boxes[0]); m._write(); assert ex(one)               # spostare non cancella
v.add_paths([one]); m._write(); other.view.remove_paths([one]); m._write(); assert ex(one)   # usato altrove
v.remove_paths([one]); m._write(); assert not ex(one)
own = os.path.join(tempfile.mkdtemp(), 'mio.lnk'); open(own, 'w').close()
v.add_paths([own]); m._write(); v.remove_paths([own]); m._write(); assert ex(own)            # i file dell'utente mai
other.view.add_paths([d.create_link('tre.example', 'Tre')]); tre = other.boxes[0].items[-1]; m._write()
other.remove_box(); m._write(); assert not ex(tre)
m.restore_last(); assert ex(tre); m._write(); assert ex(tre)
other = m.groups[-1]; time.sleep(1.1); m._backup(); bk = m.backups()[0]                      # backup con i file dentro
other.remove_box(); m._write(); assert not ex(tre); d.REMOVED.clear(); m.trash.clear()       # come dopo un riavvio
new3 = d.create_link('quattro.example', 'Tre'); assert new3 == tre; v.add_new([new3]); m._write()
assert m.restore_backup(bk) == 1; back = m.groups[-1].boxes[0].items[-1]
assert back != tre and d.display_name(back) == 'Tre' and b'tre.example' in open(back, 'rb').read()
assert b'quattro.example' in open(tre, 'rb').read()                                         # quello nuovo resta
left = d.LINKS_DIR / 'Vecchio.url'; left.write_text('x'); m._write()
mt = d.Manager(); mt.load(); assert 'Vecchio.url' in recycled and not left.exists(), recycled
assert all(ex(p) for p in m.links_in_use()) and ex(tre) and ex(back); [x.close() for x in mt.groups]
m.groups[-1].remove_box(); v.remove_paths([p for p in v.box.items if p not in before_items]); m._write()
d.QInputDialog.getText = staticmethod(lambda *a, **k: ('Doppio', True))
z = d.create_link('z.example', 'Zeta'); v.add_new([z]); m._write(); v.rename_link(z); m._write()
assert ex(v.box.items[-1]) and not ex(z); v.remove_paths([v.box.items[-1]]); m._write()

# --- finestre: anteprima, annulla, applica a tutti
o = [(x.color, x.opacity, x.icon_size) for x in m.groups]
dl = d.AppearanceDialog(g); dl.all.setChecked(True); dl.trasp.setValue(75); dl.icons.setValue(96)
assert all(x.icon_size == 96 and abs(x.opacity - .25) < 1e-9 for x in m.groups)
dl.reject(); assert o == [(x.color, x.opacity, x.icon_size) for x in m.groups]
dl = d.AppearanceDialog(g); dl._set_rgb(d.QColor('#ffffff')); dl.trasp.setValue(0); dl.accept()
assert g.color == '#ffffff' and g.ink.lightness() < 60          # testo scuro su sfondo chiaro
t = dict(d.THEME); td = d.ThemeDialog(m); td.style_box.setCurrentIndex(1); assert not d.neon()
g.grab(); td.reject(); assert d.THEME == t

# --- Hub
m.open_hub(); hub = m.hub; hub.new_group(); app.processEvents(); n = len(m.groups)
hub.tree.setCurrentItem(None); hub.reload(); hub.tree.selectAll(); hub.merge(); hub.reload()
assert len(m.groups) == 1 and n > 1
hub.tree.clearSelection(); hub.tree.topLevelItem(0).child(1).setText(0, 'Rinominato')
assert m.groups[0].boxes[1].title == 'Rinominato'
k = len(m.groups[0].boxes); hub.tree.topLevelItem(0).child(0).setSelected(True); hub.delete()
assert len(m.groups[0].boxes) == k - 1
hub.tree.clearSelection(); hub.tree.topLevelItem(0).setSelected(True); hub.toggle_visible()
assert not m.groups[0].isVisible() and hub.buttons['vis'].text() == 'Mostra'
hub.split(); assert len(m.groups) == k - 1

# --- lingue: tabella completa, cambio immediato, scelta ricordata
import ast, re
import lingue
for it, row in lingue.T.items():
    assert len(row) == len(lingue.LANGUAGES) - 1 and all(row), it
    for text in row:
        assert sorted(re.findall(r'{\w+}', text)) == sorted(re.findall(r'{\w+}', it)), (it, text)
        assert text.count('\n') == it.count('\n') and (len(it) > 45 or text.endswith('…') == it.endswith('…')), (it, text)
tree = ast.parse(open(F[0], encoding='utf-8').read())
for n in ast.walk(tree):                         # ogni testo passato a tx deve avere la traduzione
    if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'tx' and isinstance(n.args[0], ast.Constant):
        assert n.args[0].value.partition('\t')[0] in lingue.T, n.args[0].value
names = titles(m); hub.show(); m.hub = hub
for code, (label, qm, fonts) in lingue.LANGUAGES.items():
    m.set_language(code); app.processEvents()
    assert m.hub.isVisible() and m.hub.lang.currentText() == label
    assert m.hub.buttons['new'].text() == d.tx('Nuovo contenitore') and titles(m) == names
    assert m.groups[0].search.placeholderText() == d.tx('Cerca…  Invio apre, Esc chiude')
    assert code == 'it' or m.hub.buttons['new'].text() != 'Nuovo contenitore'
    assert len(m.listeners) == 1 and d._translator
    m._write(); assert saved()['lang'] == code
m.hub.lang.showPopup(); assert m.hub.lang.count() == 7 and m.hub.lang.currentData() == 'ja'; m.hub.lang.hidePopup()
assert d.tx('Rimuovi dal contenitore\tCanc') == 'ボックスから外す\tDel'
assert d.tx('Eliminare "{name}"?', name='{x}') == '「{x}」を削除しますか？'
mj = d.Manager(); mj.load(); assert lingue.code() == 'ja'; [x.close() for x in mj.groups]
assert lingue.set_code('xx') == 'en'
m.set_language('it'); hub = m.hub

# --- contenitore collegato a una cartella: si aggiorna da solo e non tocca mai i file
from PySide6.QtGui import QKeySequence
D = tempfile.mkdtemp(); mk = lambda n: open(os.path.join(D, n), 'w').close()
mk('b.txt'); mk('a.pdf'); os.mkdir(os.path.join(D, 'zeta')); names = lambda b: [os.path.basename(p) for p in b.items]
fg = m.create_folder(D, QPoint(50, 50)); fb = fg.boxes[0]
assert names(fb) == ['zeta', 'a.pdf', 'b.txt'] and fb.title == os.path.basename(D)
mk('c.txt'); assert wait(lambda: 'c.txt' in names(fb) and fg.view.count() == 4, 5)          # avviso di Windows
os.remove(os.path.join(D, 'c.txt')); assert wait(lambda: 'c.txt' not in names(fb), 5)
fg.sort('type'); assert names(fb) == ['zeta', 'a.pdf', 'b.txt'] and fb.sort == 'type'; fg.sort('name')
fg.view.remove_paths(list(fb.items)); fg.view.add_paths([F[0]]); fg.view.reorder([fb.items[2]], 0)
assert names(fb) == ['zeta', 'a.pdf', 'b.txt'] and len(os.listdir(D)) == 3
plain_g = m.create(QPoint(300, 300), 'Scelti'); m.move_items(fg.view, [fb.items[1]], plain_g.boxes[0])
assert len(fb.items) == 3 and len(plain_g.boxes[0].items) == 1                               # si aggiunge, non si toglie
plain_g.view.add_paths([fb.items[2]], fg.view, True); assert len(fb.items) == 3
m.move_items(plain_g.view, list(plain_g.boxes[0].items), fb); assert len(fb.items) == 3 and len(plain_g.boxes[0].items) == 2
js = fb.to_json(); assert js['items'] == [] and d.Box.from_json(js).items == fb.items
gone = d.Box(folder=os.path.join(D, 'manca')); assert not gone.found and gone.items == []
os.mkdir(os.path.join(D, 'manca')); assert gone.rescan() and gone.found
big = tempfile.mkdtemp()
for k in range(3000): open(os.path.join(big, f'{k}.dat'), 'w').close()
t0 = time.monotonic(); bg = m.create_folder(big, QPoint(0, 0)); bg.grab(); assert time.monotonic() - t0 < 2, time.monotonic() - t0
assert bg.view.count() == 3000 and len(bg.view.icons) < 200; bg.remove_box()                 # icone solo se visibili

# --- ricerca ovunque
assert d.rank('caf', 'Caffè', '') == 0 and d.rank('studio vis', 'Visual Studio', '') == 1 and d.rank('sual', 'Visual', '') == 2
assert d.rank('scelti', 'x', 'Scelti') == 3 and d.rank('zz', 'x', 'y') is None and d.rank('', 'x', 'y') == 0
assert d.key_codes(QKeySequence('Ctrl+Alt+Space')) == (3, 0x20) and d.key_codes(QKeySequence('F5')) == (0, 0x74)
assert d.key_codes(QKeySequence('A')) is None and d.key_codes(QKeySequence('Ctrl+Left')) is None and d.key_codes(QKeySequence('')) is None
opened = []; real_open = d.open_path; d.open_path = lambda p, *a: opened.append(p)
m.open_search(); sp = m.panel; QTest.keyClicks(sp.find, 'b.txt'); assert sp.list.count() == 1   # stesso file in due contenitori
QTest.keyClick(sp.find, Qt.Key_Return); assert opened == [fb.items[2]] and m.panel is None
m.open_search(); m.open_search(); assert m.panel is None                                     # la scorciatoia la richiude
m.open_search(); m.panel.find.setText('qqqzz'); m.panel.launch(); assert m.panel and len(opened) == 1
QTest.keyClick(m.panel.find, Qt.Key_Escape); assert m.panel is None
hk = d.HotkeyDialog(m); hk.edit.setKeySequence(QKeySequence('A')); hk.accept(); assert m.hotkey == 'Ctrl+Alt+F'
hk.edit.setKeySequence(QKeySequence('Ctrl+Alt+K')); hk.accept(); assert m.hotkey == 'Ctrl+Alt+K'

# --- profili
fg.remove_box(); m._write(); base = sorted(titles(m)); first = m.profile
lk = d.create_link('profilo.example', 'Del profilo'); plain_g.view.add_paths([lk]); m._write()
m.add_profile('Gioco'); second = m.profile; m._write()
assert first != second and titles(m) == ['Contenitore 1'] and ex(lk)                         # i suoi file restano
assert any(p == lk and 'Principale' in w for _, p, w, _ in m.everything())                   # si trova anche da qui
m.groups[0].boxes[0].title = 'Steam'; m._write(); m._backup(); bk = m.backups()[0]
mp = d.Manager(); mp.load(); assert mp.profile == second and titles(mp) == ['Steam'] and len(mp.profiles) == 2
assert mp.hotkey == 'Ctrl+Alt+K' and ex(lk); mp.switch_profile(first); assert sorted(titles(mp)) == base
[x.close() for x in mp.groups]
m.switch_profile(first); app.processEvents(); assert sorted(titles(m)) == base
pg = next(x for x in m.groups if x.boxes[0].title == 'Scelti'); m.move_to_profile([pg], second); m._write()
assert 'Scelti' not in titles(m) and ex(lk)
m.replace_path(lk, lk + 'x'); assert any(b['items'][-1:] == [lk + 'x'] for _, b in m.stored_boxes()); m.replace_path(lk + 'x', lk)
assert m.restore_backup(bk) == 0                                                             # niente doppioni tra profili
m._hotkey(12); assert m.profile == second and sorted(titles(m)) == ['Scelti', 'Steam']
m.open_hub(); assert m.hub.profile.count() == 2 and m.hub.profile.currentData() == second; m.hub.close()
m.delete_profile(second); m._write(); assert m.profile == first and len(m.profiles) == 1 and not ex(lk)
m.restore_last(); m.restore_last(); assert ex(lk) and {'Scelti', 'Steam'} <= set(titles(m))
m.delete_profile(first); assert len(m.profiles) == 1                                         # l'ultimo non si elimina
d.LAYOUT.write_text(json.dumps({**saved(), 'profiles': [5, {'id': 'x', 'name': 'Y', 'groups': []}]}), encoding='utf-8')
n_rec = len(recycled); mr = d.Manager(); mr.load(); assert len(mr.profiles) == 1 and len(recycled) == n_rec   # voce rovinata
[x.close() for x in mr.groups]; m._write(); d.open_path = real_open

# --- finestra dei backup (nella versione autonoma mancava un modulo) e chiusura chiesta dall'installer
m._write(); m._backup(); asked, told, quits = [], [], []
real_in, real_mb, real_exit = d.QInputDialog, d.QMessageBox, d.QApplication.exit
d.QInputDialog = type('I', (), {'getItem': staticmethod(lambda p, t, l, items, *a: (asked.append(items), (items[0], True))[1])})
d.QMessageBox = type('B', (), {'information': staticmethod(lambda *a: told.append(a[-1]))})
d.restore_dialog(m); assert asked and '/' in asked[0][0] + '/' and len(told) == 1
d.QInputDialog, d.QMessageBox = real_in, real_mb
import ctypes
ev = ctypes.windll.kernel32.CreateEventW(None, False, False, None); m.quit_event = ev; m._watch(); assert not quits
d.QApplication.exit = staticmethod(lambda *a: quits.append(1)); ctypes.windll.kernel32.SetEvent(ev)
m._watch(); m._watch(); assert quits == [1]; d.QApplication.exit = real_exit; m.quit_event = None

# --- contenitori che si riempiono da soli
assert all(n in lingue.T for n, _ in d.KINDS.values())
A, B = tempfile.mkdtemp(), tempfile.mkdtemp(); d.place, real_place = (lambda k: [{'desktop': A, 'download': B}.get(k, k)]), d.place
assert all(os.path.isabs(p) for k in ('desktop', 'download') for p in real_place(k)) and real_place('pippo') == []
touch = lambda n, w=A: (open(os.path.join(w, n), 'w').close(), os.path.join(w, n))[1]
R = lambda types=(), names='', src=('desktop',): d.clean_rule({'from': list(src), 'types': list(types), 'names': names})
for r, n, isdir, want in ((R(['doc']), 'A.PDF', 0, 1), (R(['doc']), 'a.png', 0, 0), (R(['doc']), 'x.pdf', 1, 0), (R(['dir']), 'x', 1, 1),
                          (R(names='fattura'), 'La Fattura 3.txt', 0, 1), (R(names='*.psd; .xyz'), 'q.xyz', 0, 1), (R(names='*.psd'), 'psd.txt', 0, 0),
                          (R(names='a'), 'a.crdownload', 0, 0), (R(['doc']), '~$a.docx', 0, 0), (R(names=' , '+'z'), 'b', 0, 0)):
    assert d.rule_match(r, n, bool(isdir)) == bool(want), (r, n)
assert [d.clean_rule(x) for x in (None, 5, {}, {'from': ['desktop'], 'types': ['boh']}, {'from': 'x', 'types': ['doc']})] == [None] * 5
one, two = touch('uno.pdf'), touch('due.docx'); touch('foto.png'); os.mkdir(os.path.join(A, 'Dir'))
ag = m.create(QPoint(200, 200), 'Auto'); ab = ag.boxes[0]; rd = d.RuleDialog(ag, ab)
assert not rd.ok.isEnabled(); rd.types['doc'].setChecked(True); assert wait(lambda: rd.ok.isEnabled(), 2) and '2' in rd.info.text()
rd.other.setText('C:\\non esiste'); assert wait(lambda: not rd.ok.isEnabled(), 2); rd.other.clear(); rd.accept()
assert sorted(ab.items) == sorted([one, two]) and ex(one) and ag.view.count() == 2
m.watch_folders(); three = touch('tre.pdf'); assert wait(lambda: three in ab.items, 5)       # arriva da solo
ag.view.remove_paths([one]); m.run_rules(); assert one not in ab.items and ex(one)           # tolto a mano: non torna
ag.view.undo(); assert one in ab.items and three in ab.items
ag.view.remove_paths([one]); four = touch('quattro.pdf'); m.run_rules(); ag.view.undo(); assert {one, four} <= set(ab.items)
os.remove(two); m.run_rules(); assert two not in ab.items                                    # cancellato: sparisce
other = m.create(QPoint(400, 200), 'Altro'); m.move_items(ag.view, [three], other.boxes[0]); m.run_rules()
assert three not in ab.items and three in other.boxes[0].items                               # spostato a mano: resta di la'
other.boxes[0].rule = R(names='fattura'); f5 = touch('fattura.pdf'); m.run_rules()
assert f5 in other.boxes[0].items and f5 not in ab.items                                     # vince la regola per nome
m._write(); mz = d.Manager(); mz.load(); zb = next(b for g in mz.groups for b in g.boxes if b.title == 'Auto')
assert zb.rule == ab.rule and zb.items == ab.items; [x.close() for x in mz.groups]
gone_dir = A + '_via'; os.rename(A, gone_dir); m.run_rules(); assert four in ab.items; m.watch_folders(); assert m._absent
os.rename(gone_dir, A); m._beat = 39; m._watch(); assert not m._absent                       # chiavetta scollegata e ricollegata
rd = d.RuleDialog(ag, ab); rd._off(); n = len(ab.items); touch('sei.pdf'); m.run_rules(); assert ab.rule is None and len(ab.items) == n
for k in range(2000): touch(f'{k}.jpg', B)
ab.rule = R(['image'], src=['download']); t0 = time.monotonic(); m.run_rules(); assert len(ab.items) == n + 2000 and time.monotonic() - t0 < 3
t0 = time.monotonic(); m.run_rules(); assert time.monotonic() - t0 < .5
ag.remove_box(); other.remove_box(); d.place = real_place

# --- doppio click sul desktop
fired = []; dc = d.DesktopClicks.__new__(d.DesktopClicks); dc.u, dc.last, dc.fn = ctypes.WinDLL('user32'), None, lambda: fired.append(1)
spot, icon = [(10, 10, 5)], [False]; dc._spot, dc._on_icon = (lambda: spot[0]), (lambda h: icon[0])
dc.press(); assert not fired; dc.press(); assert len(fired) == 1; dc.press(); assert len(fired) == 1     # il terzo click non conta
spot[0] = (200, 10, 5); dc.press(); assert len(fired) == 1                                    # due punti diversi
icon[0] = True; dc.press(); assert len(fired) == 1; icon[0] = False                           # su un'icona: la apre Windows
spot[0] = None; dc.press(); spot[0] = (200, 10, 5); dc.press(); assert len(fired) == 1        # prima su un altro programma
dc.last = (time.monotonic() - 5, spot[0]); dc.press(); assert len(fired) == 1                 # troppo lento
told = []; m.notify = told.append; m.tips = []; m.groups[0].hide(); vis = [g for g in m.groups if g.isVisible()]; assert vis and len(m.groups) > 1
m.toggle_desktop(); assert not any(g.isVisible() for g in m.groups) and len(told) == 1 and not vis[0].to_json()['opts']['hidden']
m.toggle_desktop(); assert [g for g in m.groups if g.isVisible()] == vis; m.toggle_desktop(); assert len(told) == 1
m.set_visible_all(True); assert all(g.isVisible() for g in m.groups) and not m._veiled

# --- contenitori in primo piano
front = []; real_front = d.GroupWindow.set_front; d.GroupWindow.set_front = lambda g, on: (front.append(on), real_front(g, on))[1]
m.peek(); assert m._peek and front and all(front); front.clear(); m.peek(); assert not m._peek and front and not any(front)
m.toggle_desktop(); m.peek(); assert all(g.isVisible() for g in m.groups); QTest.keyClick(m.groups[0].view, Qt.Key_Escape); assert not m._peek
own = d.Manager._own; m.peek(); m._own = lambda h: True; m._watch_desktop(); assert m._peek; m._own = lambda h: False
m._watch_desktop(); assert not m._peek and not m._raised; del m._own; d.GroupWindow.set_front = real_front   # si usa un'altra finestra
hk = d.HotkeyDialog(m); hk.edit.setKeySequence(QKeySequence('Ctrl+Alt+K')); hk.peek.setKeySequence(QKeySequence('Ctrl+Alt+K')); hk.accept()
assert not hk.result(); hk.peek.clear(); hk.accept(); assert (m.hotkey, m.peek_key) == ('Ctrl+Alt+K', '')
m.desk_click = False; m._write(); mz = d.Manager(); mz.load(); assert (mz.peek_key, mz.desk_click, mz.tips) == ('', False, ['desk'])
[x.close() for x in mz.groups]; m.desk_click = True

# --- passaggio da DeskTabs, il nome usato fino alla 1.1
keep = d.APP_DIR, d.LAYOUT; root = d.Path(tempfile.mkdtemp()); od = root / 'DeskTabs'; (od / 'collegamenti').mkdir(parents=True); (od / 'backup').mkdir()
lk = od / 'collegamenti' / 'Sito.url'; lk.write_text('x'); mine = root / 'DeskTabs2.txt'; mine.write_text('y')
js = {'version': 3, 'icons': {str(lk): 'a.png'}, 'groups': [{'boxes': [{'id': '1', 'title': 'Uno', 'items': [str(lk), str(mine)]}]}]}
(od / 'layout.json').write_text(json.dumps(js), encoding='utf-8'); (od / 'backup' / 'layout-20260101-000000.json').write_text(json.dumps({**js, 'links': {str(lk): 'eA=='}}), encoding='utf-8')
d.APP_DIR = root / 'SimpleTabs'; d.LAYOUT = d.APP_DIR / 'layout.json'; d.adopt_old(); nl = str(d.APP_DIR / 'collegamenti' / 'Sito.url')
got = json.loads(d.LAYOUT.read_text(encoding='utf-8')); assert got['groups'][0]['boxes'][0]['items'] == [nl, str(mine)] and ex(nl) and ex(lk)
assert got['icons'] == {nl: 'a.png'} and nl in json.loads(next((d.APP_DIR / 'backup').glob('*.json')).read_text(encoding='utf-8'))['links']
assert json.loads((od / 'layout.json').read_text(encoding='utf-8')) == js                    # i dati vecchi restano
d.LAYOUT.unlink(); d.adopt_old(); assert not d.LAYOUT.exists()                               # una volta sola
d.APP_DIR, d.LAYOUT = keep

# --- consumi: niente animazione se non si vede nulla, icone chieste a Windows una volta sola
g0 = m.groups[0]; g0.show()
real = d.on_top, d.idle_ms, d.animations_on
d.on_top, d.idle_ms, d.animations_on = lambda w: True, lambda: 0, lambda: True
m._check_animation(); assert m._anim.isActive() and g0 in m._seen
h0 = d._hue[0]; m._last_tick -= .1; m._tick(); assert d._hue[0] != h0
d.on_top = lambda w: False; m._check_animation(); assert not m._anim.isActive()          # coperto
d.on_top = lambda w: True; d.idle_ms = lambda: 10**6; m._check_animation(); assert not m._anim.isActive()   # nessuno al PC
d.on_top, d.idle_ms, d.animations_on = real
g0.set_rolled(False); g0.resize(400, 300); app.processEvents()
assert not g0.border_region().contains(g0.view.geometry().center())                       # le icone non si ridisegnano
g0.grab(); n = len(d._scaled); g0.grab(); assert len(d._scaled) == n
ic = d.file_icon(F[0]); assert d.icon_pixmap(ic, 40, 1.5) is d.icon_pixmap(ic, 40, 1.5)
m.open_hub(); m.hub.close(); assert m.hub is None and not m.listeners                    # chiusa non resta in memoria

# --- salvataggio e riavvio
m._write(); before = sorted(titles(m))
m2 = d.Manager(); m2.load(); assert sorted(titles(m2)) == before and all(x.isVisible() for x in m2.groups)
m2.groups[0].close(); assert m2.groups[0] in m2.groups                         # Alt+F4 nasconde soltanto
d.Manager()._write(); assert saved()['groups']                                  # il vuoto non sovrascrive
m2._backup(); lost = m2.groups[-1].boxes[0].title; m2.groups[-1].remove_box()
assert m2.restore_backup(m2.backups()[0]) == 1 and lost in titles(m2)
d.LAYOUT.write_text('{rovinato', encoding='utf-8')
m3 = d.Manager(); m3.load(); assert sorted(titles(m3)) == before               # file rovinato: usa il backup
d.LAYOUT.write_text(json.dumps({'groups': [{'boxes': [{'title': 'Buono'}]}, {'boxes': 5}]}), encoding='utf-8')
m4 = d.Manager(); m4.load(); assert titles(m4) == ['Buono']                    # una voce rovinata non blocca le altre
app.processEvents()
assert not errors
print('OK tutti i test passati')
