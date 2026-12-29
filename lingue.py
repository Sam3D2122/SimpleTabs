"""Traduzioni di SimpleTabs.

Ogni riga: testo italiano -> (inglese, francese, spagnolo, russo, cinese, giapponese).
Le parti tra graffe, come {n}, vanno lasciate identiche. Per aggiungere una lingua: una voce
in LANGUAGES e una colonna in piu' in ogni riga (i test segnalano se manca qualcosa).
"""

# codice: (nome mostrato, traduzione dei testi standard di Qt, caratteri di riserva)
LANGUAGES = {
    'it': ('Italiano', 'qtbase_it', ()),
    'en': ('English', 'qtbase_en', ()),
    'fr': ('Français', 'qtbase_fr', ()),
    'es': ('Español', 'qtbase_es', ()),
    'ru': ('Русский', 'qtbase_ru', ()),
    'zh': ('简体中文', 'qtbase_zh_CN', ('Microsoft YaHei UI',)),
    'ja': ('日本語', 'qtbase_ja', ('Yu Gothic UI', 'Meiryo UI')),
}
_COLUMNS = ('en', 'fr', 'es', 'ru', 'zh', 'ja')

T = {
    # --- parole comuni
    'Annulla': ('Cancel', 'Annuler', 'Cancelar', 'Отмена', '取消', 'キャンセル'),
    'Applica': ('Apply', 'Appliquer', 'Aplicar', 'Применить', '应用', '適用'),
    'Aggiungi': ('Add', 'Ajouter', 'Añadir', 'Добавить', '添加', '追加'),
    'Elimina': ('Delete', 'Supprimer', 'Eliminar', 'Удалить', '删除', '削除'),
    'Separa': ('Split', 'Séparer', 'Separar', 'Разделить', '拆分', '分割'),
    'Apri': ('Open', 'Ouvrir', 'Abrir', 'Открыть', '打开', '開く'),
    'Apre': ('Opens', 'Ouvre', 'Abre', 'Открывает', '打开', '開く対象'),
    'Nome': ('Name', 'Nom', 'Nombre', 'Имя', '名称', '名前'),
    'Nome:': ('Name:', 'Nom :', 'Nombre:', 'Имя:', '名称：', '名前：'),
    'Tipo': ('Type', 'Type', 'Tipo', 'Тип', '类型', '種類'),
    'Data di modifica': ('Date modified', 'Date de modification', 'Fecha de modificación', 'Дата изменения', '修改日期', '更新日時'),
    'Colore': ('Color', 'Couleur', 'Color', 'Цвет', '颜色', '色'),
    'Altro…': ('More…', 'Autre…', 'Más…', 'Другой…', '更多…', 'その他…'),
    'App…': ('App…', 'Application…', 'Aplicación…', 'Приложение…', '应用…', 'アプリ…'),
    'File…': ('File…', 'Fichier…', 'Archivo…', 'Файл…', '文件…', 'ファイル…'),
    'Cartella…': ('Folder…', 'Dossier…', 'Carpeta…', 'Папка…', '文件夹…', 'フォルダー…'),
    'Canc': ('Del', 'Suppr', 'Supr', 'Del', 'Del', 'Del'),
    'Benvenuto': ('Welcome', 'Bienvenue', 'Bienvenida', 'Добро пожаловать', '欢迎', 'ようこそ'),
    'Contenitore': ('Container', 'Conteneur', 'Contenedor', 'Контейнер', '收纳盒', 'ボックス'),
    'Scheda': ('Tab', 'Onglet', 'Pestaña', 'Вкладка', '标签', 'タブ'),
    'Collegamento': ('Shortcut', 'Raccourci', 'Acceso directo', 'Ярлык', '快捷方式', 'ショートカット'),

    # --- contenitori e schede
    'Nuovo contenitore': ('New container', 'Nouveau conteneur', 'Nuevo contenedor', 'Новый контейнер', '新建收纳盒', '新しいボックス'),
    'Nuova scheda': ('New tab', 'Nouvel onglet', 'Nueva pestaña', 'Новая вкладка', '新建标签', '新しいタブ'),
    'Rinomina': ('Rename', 'Renommer', 'Cambiar nombre', 'Переименовать', '重命名', '名前の変更'),
    'Arrotola': ('Collapse', 'Replier', 'Contraer', 'Свернуть', '折叠', '折りたたむ'),
    'Srotola': ('Expand', 'Déplier', 'Expandir', 'Развернуть', '展开', '広げる'),
    'Posizione bloccata': ('Position locked', 'Position verrouillée', 'Posición bloqueada', 'Положение закреплено', '位置已锁定', '位置は固定されています'),
    'Trascina per spostare il gruppo': ('Drag to move the group', 'Faites glisser pour déplacer le groupe', 'Arrastra para mover el grupo', 'Перетащите, чтобы переместить группу', '拖动以移动整组', 'ドラッグしてグループを移動'),
    'Rilascia per unire come scheda': ('Drop to add as a tab', 'Déposez pour ajouter en onglet', 'Suelta para unir como pestaña', 'Отпустите, чтобы добавить вкладку', '松开以合并为标签', 'ドロップしてタブに追加'),
    'Trascina qui file, cartelle o link.\nDoppio click per creare un collegamento.': (
        'Drag files, folders or links here.\nDouble-click to create a shortcut.',
        'Déposez ici des fichiers, dossiers ou liens.\nDouble-cliquez pour créer un raccourci.',
        'Arrastra aquí archivos, carpetas o enlaces.\nHaz doble clic para crear un acceso directo.',
        'Перетащите сюда файлы, папки или ссылки.\nДважды щёлкните, чтобы создать ярлык.',
        '将文件、文件夹或链接拖到这里。\n双击可创建快捷方式。',
        'ファイル、フォルダー、リンクをここにドラッグ。\nダブルクリックでショートカットを作成。'),
    'Nessun risultato per "{text}"': ('No results for "{text}"', 'Aucun résultat pour « {text} »', 'Sin resultados para "{text}"', 'Ничего не найдено: «{text}»', '没有找到“{text}”', '「{text}」は見つかりません'),
    'Cerca…  Invio apre, Esc chiude': ('Search…  Enter opens, Esc closes', 'Rechercher…  Entrée ouvre, Échap ferme', 'Buscar…  Intro abre, Esc cierra', 'Поиск…  Enter — открыть, Esc — закрыть', '搜索…  回车打开，Esc 关闭', '検索…  Enterで開く、Escで閉じる'),
    'Aggiungi app…': ('Add apps…', 'Ajouter des applications…', 'Añadir aplicaciones…', 'Добавить приложения…', '添加应用…', 'アプリを追加…'),
    'Aggiungi file…': ('Add files…', 'Ajouter des fichiers…', 'Añadir archivos…', 'Добавить файлы…', '添加文件…', 'ファイルを追加…'),
    'Aggiungi cartella…': ('Add folder…', 'Ajouter un dossier…', 'Añadir carpeta…', 'Добавить папку…', '添加文件夹…', 'フォルダーを追加…'),
    'Aggiungi file al contenitore': ('Add files to the container', 'Ajouter des fichiers au conteneur', 'Añadir archivos al contenedor', 'Добавить файлы в контейнер', '向收纳盒添加文件', 'ボックスにファイルを追加'),
    'Aggiungi cartella al contenitore': ('Add a folder to the container', 'Ajouter un dossier au conteneur', 'Añadir una carpeta al contenedor', 'Добавить папку в контейнер', '向收纳盒添加文件夹', 'ボックスにフォルダーを追加'),
    'Ordina per': ('Sort by', 'Trier par', 'Ordenar por', 'Сортировать по', '排序方式', '並べ替え'),
    'Annulla ultima modifica': ('Undo last change', 'Annuler la dernière modification', 'Deshacer el último cambio', 'Отменить последнее изменение', '撤销上次更改', '直前の変更を元に戻す'),
    'Rimuovi 1 collegamento non trovato': ('Remove 1 missing item', 'Retirer 1 élément introuvable', 'Quitar 1 elemento no encontrado', 'Убрать ненайденные элементы: 1', '移除 1 个找不到的项目', '見つからない項目を1件外す'),
    'Rimuovi {n} collegamenti non trovati': ('Remove {n} missing items', 'Retirer {n} éléments introuvables', 'Quitar {n} elementos no encontrados', 'Убрать ненайденные элементы: {n}', '移除 {n} 个找不到的项目', '見つからない項目を{n}件外す'),
    'Stacca questa scheda': ('Detach this tab', 'Détacher cet onglet', 'Separar esta pestaña', 'Открепить эту вкладку', '分离此标签', 'このタブを切り離す'),
    'Separa tutte le schede': ('Split all tabs', 'Séparer tous les onglets', 'Separar todas las pestañas', 'Разделить все вкладки', '拆分所有标签', 'すべてのタブを分割'),
    'Aspetto…': ('Appearance…', 'Apparence…', 'Apariencia…', 'Внешний вид…', '外观…', '外観…'),
    'Arrotola quando esce il mouse': ('Collapse when the mouse leaves', 'Replier quand la souris sort', 'Contraer al salir el ratón', 'Сворачивать, когда мышь уходит', '鼠标移开时折叠', 'マウスが離れたら折りたたむ'),
    'Blocca posizione e dimensione': ('Lock position and size', 'Verrouiller la position et la taille', 'Bloquear posición y tamaño', 'Закрепить положение и размер', '锁定位置和大小', '位置とサイズを固定'),
    'Gestisci contenitori…': ('Manage containers…', 'Gérer les conteneurs…', 'Gestionar contenedores…', 'Управление контейнерами…', '管理收纳盒…', 'ボックスの管理…'),
    'Elimina scheda': ('Delete tab', 'Supprimer l\'onglet', 'Eliminar pestaña', 'Удалить вкладку', '删除标签', 'タブを削除'),
    'Elimina contenitore': ('Delete container', 'Supprimer le conteneur', 'Eliminar contenedor', 'Удалить контейнер', '删除收纳盒', 'ボックスを削除'),
    'Eliminare "{name}"?': ('Delete "{name}"?', 'Supprimer « {name} » ?', '¿Eliminar "{name}"?', 'Удалить «{name}»?', '要删除“{name}”吗？', '「{name}」を削除しますか？'),
    'Eliminare {n} contenitori?': ('Delete {n} containers?', 'Supprimer {n} conteneurs ?', '¿Eliminar {n} contenedores?', 'Удалить контейнеры ({n})?', '要删除 {n} 个收纳盒吗？', '{n}個のボックスを削除しますか？'),
    'I tuoi file restano dove sono. Finché SimpleTabs è aperto puoi annullare da "Ripristina ultimo eliminato", nel menu dell\'icona vicino all\'orologio.': (
        'Your files stay where they are. While SimpleTabs is open you can undo this with "Restore last deleted", in the menu of the icon near the clock.',
        'Vos fichiers restent à leur place. Tant que SimpleTabs est ouvert, vous pouvez annuler avec « Restaurer le dernier supprimé », dans le menu de l\'icône près de l\'horloge.',
        'Tus archivos se quedan donde están. Mientras SimpleTabs esté abierto puedes deshacerlo con "Restaurar el último eliminado", en el menú del icono junto al reloj.',
        'Ваши файлы останутся на месте. Пока SimpleTabs открыт, это можно отменить: «Восстановить последний удалённый» в меню значка рядом с часами.',
        '您的文件会保留在原处。在 SimpleTabs 运行期间，可以通过时钟旁图标菜单中的“恢复上次删除的收纳盒”撤销。',
        'ファイルは元の場所に残ります。SimpleTabsの起動中は、時計のそばにあるアイコンのメニューの「最後に削除したものを復元」で元に戻せます。'),
    'Separa schede': ('Split tabs', 'Séparer les onglets', 'Separar pestañas', 'Разделить вкладки', '拆分标签', 'タブを分割'),
    'Separare le {n} schede in contenitori singoli?': ('Split the {n} tabs into separate containers?', 'Séparer les {n} onglets en conteneurs distincts ?', '¿Separar las {n} pestañas en contenedores individuales?', 'Разделить вкладки ({n}) на отдельные контейнеры?', '要将 {n} 个标签拆分为单独的收纳盒吗？', '{n}個のタブを別々のボックスに分割しますか？'),
    'Per riunirle dovrai trascinarle di nuovo una sull\'altra.': ('To join them again you will have to drag them onto each other.', 'Pour les réunir, il faudra les faire glisser à nouveau l\'un sur l\'autre.', 'Para volver a unirlas tendrás que arrastrarlas una sobre otra.', 'Чтобы снова объединить их, перетащите один контейнер на другой.', '若要重新合并，需要将它们再次拖到一起。', 'もう一度まとめるには、互いに重ねるようにドラッグします。'),

    # --- icone e collegamenti
    'Apri percorso file': ('Open file location', 'Ouvrir l\'emplacement du fichier', 'Abrir ubicación del archivo', 'Открыть расположение файла', '打开文件所在位置', 'ファイルの場所を開く'),
    'Copia percorso': ('Copy path', 'Copier le chemin', 'Copiar ruta', 'Копировать путь', '复制路径', 'パスをコピー'),
    'Sposta in': ('Move to', 'Déplacer vers', 'Mover a', 'Переместить в', '移动到', '移動先'),
    'Rimuovi dal contenitore': ('Remove from container', 'Retirer du conteneur', 'Quitar del contenedor', 'Убрать из контейнера', '从收纳盒中移除', 'ボックスから外す'),
    '(non trovato)': ('(not found)', '(introuvable)', '(no encontrado)', '(не найдено)', '（找不到）', '（見つかりません）'),
    'File non trovato': ('File not found', 'Fichier introuvable', 'Archivo no encontrado', 'Файл не найден', '找不到文件', 'ファイルが見つかりません'),
    '"{name}" non esiste più in questa posizione:\n{path}': ('"{name}" is no longer at this location:\n{path}', '« {name} » n\'existe plus à cet emplacement :\n{path}', '"{name}" ya no está en esta ubicación:\n{path}', '«{name}» больше нет в этом месте:\n{path}', '“{name}”已不在此位置：\n{path}', '「{name}」はこの場所にありません：\n{path}'),
    'Impossibile aprire': ('Cannot open', 'Ouverture impossible', 'No se puede abrir', 'Не удалось открыть', '无法打开', '開けません'),
    'Nuovo collegamento': ('New shortcut', 'Nouveau raccourci', 'Nuevo acceso directo', 'Новый ярлык', '新建快捷方式', '新しいショートカット'),
    'Nuovo collegamento…': ('New shortcut…', 'Nouveau raccourci…', 'Nuevo acceso directo…', 'Новый ярлык…', '新建快捷方式…', '新しいショートカット…'),
    'Crea collegamento': ('Create shortcut', 'Créer le raccourci', 'Crear acceso directo', 'Создать ярлык', '创建快捷方式', 'ショートカットを作成'),
    'Rinomina collegamento': ('Rename shortcut', 'Renommer le raccourci', 'Cambiar nombre del acceso directo', 'Переименовать ярлык', '重命名快捷方式', 'ショートカットの名前を変更'),
    'Rinomina collegamento…': ('Rename shortcut…', 'Renommer le raccourci…', 'Cambiar nombre del acceso directo…', 'Переименовать ярлык…', '重命名快捷方式…', 'ショートカットの名前を変更…'),
    'Rinomina non riuscita': ('Could not rename', 'Impossible de renommer', 'No se pudo cambiar el nombre', 'Не удалось переименовать', '重命名失败', '名前を変更できません'),
    'Sito web, file, cartella o programma': ('Website, file, folder or program', 'Site web, fichier, dossier ou programme', 'Sitio web, archivo, carpeta o programa', 'Сайт, файл, папка или программа', '网站、文件、文件夹或程序', 'Webサイト、ファイル、フォルダー、プログラム'),
    'Scegli il file da aprire': ('Choose the file to open', 'Choisissez le fichier à ouvrir', 'Elige el archivo que se abrirá', 'Выберите файл', '选择要打开的文件', '開くファイルを選択'),
    'Scegli la cartella da aprire': ('Choose the folder to open', 'Choisissez le dossier à ouvrir', 'Elige la carpeta que se abrirá', 'Выберите папку', '选择要打开的文件夹', '開くフォルダーを選択'),
    'Si aprirà {target} nel browser.': ('Will open {target} in the browser.', 'Ouvrira {target} dans le navigateur.', 'Se abrirá {target} en el navegador.', 'Откроется в браузере: {target}', '将在浏览器中打开 {target}', '{target} をブラウザーで開きます。'),
    'Si aprirà {target}': ('Will open {target}', 'Ouvrira {target}', 'Se abrirá {target}', 'Откроется: {target}', '将打开 {target}', '{target} を開きます'),
    'Si aprirà {target} con: {args}': ('Will open {target} with: {args}', 'Ouvrira {target} avec : {args}', 'Se abrirá {target} con: {args}', 'Откроется: {target}, параметры: {args}', '将打开 {target}，参数：{args}', '{target} を開きます（引数：{args}）'),
    'Esempi: youtube.com, C:\\Giochi, notepad': ('Examples: youtube.com, C:\\Games, notepad', 'Exemples : youtube.com, C:\\Jeux, notepad', 'Ejemplos: youtube.com, C:\\Juegos, notepad', 'Примеры: youtube.com, C:\\Games, notepad', '例如：youtube.com、C:\\Games、notepad', '例：youtube.com、C:\\Games、notepad'),
    'Non trovo questo file. Controlla il percorso o sceglilo con i pulsanti.': ('This file cannot be found. Check the path or choose it with the buttons.', 'Ce fichier est introuvable. Vérifiez le chemin ou choisissez-le avec les boutons.', 'No se encuentra este archivo. Revisa la ruta o elígelo con los botones.', 'Файл не найден. Проверьте путь или выберите файл кнопками.', '找不到此文件。请检查路径，或使用按钮选择。', 'ファイルが見つかりません。パスを確認するか、ボタンで選んでください。'),
    'Non trovo questo file. Controlla il percorso, oppure sceglilo con File… o Cartella…': ('This file cannot be found. Check the path, or choose it with File… or Folder…', 'Ce fichier est introuvable. Vérifiez le chemin, ou choisissez-le avec Fichier… ou Dossier…', 'No se encuentra este archivo. Revisa la ruta o elígelo con Archivo… o Carpeta…', 'Файл не найден. Проверьте путь или нажмите «Файл…» либо «Папка…».', '找不到此文件。请检查路径，或使用“文件…”或“文件夹…”选择。', 'ファイルが見つかりません。パスを確認するか、「ファイル…」「フォルダー…」で選んでください。'),
    'Questo indirizzo non è valido.': ('This address is not valid.', 'Cette adresse n\'est pas valide.', 'Esta dirección no es válida.', 'Недопустимый адрес.', '此地址无效。', 'このアドレスは正しくありません。'),
    'Collegamento non creato': ('Shortcut not created', 'Raccourci non créé', 'Acceso directo no creado', 'Ярлык не создан', '未创建快捷方式', 'ショートカットを作成できません'),
    'Windows non è riuscito a creare il collegamento.': ('Windows could not create the shortcut.', 'Windows n\'a pas pu créer le raccourci.', 'Windows no pudo crear el acceso directo.', 'Windows не удалось создать ярлык.', 'Windows 无法创建快捷方式。', 'Windowsがショートカットを作成できませんでした。'),
    'Windows non è riuscito a creare il collegamento a {name}.': ('Windows could not create the shortcut to {name}.', 'Windows n\'a pas pu créer le raccourci vers {name}.', 'Windows no pudo crear el acceso directo a {name}.', 'Windows не удалось создать ярлык для {name}.', 'Windows 无法创建 {name} 的快捷方式。', 'Windowsが{name}のショートカットを作成できませんでした。'),
    'Non riesco a creare il collegamento: {error}': ('Could not create the shortcut: {error}', 'Impossible de créer le raccourci : {error}', 'No se pudo crear el acceso directo: {error}', 'Не удалось создать ярлык: {error}', '无法创建快捷方式：{error}', 'ショートカットを作成できません：{error}'),

    # --- app installate
    'App installate': ('Installed apps', 'Applications installées', 'Aplicaciones instaladas', 'Установленные приложения', '已安装的应用', 'インストール済みのアプリ'),
    'Cerca un\'app': ('Search for an app', 'Rechercher une application', 'Buscar una aplicación', 'Найти приложение', '搜索应用', 'アプリを検索'),
    'Usa questa icona': ('Use this icon', 'Utiliser cette icône', 'Usar este icono', 'Использовать значок', '使用此图标', 'このアイコンを使う'),
    'Cerco le app installate…': ('Looking for installed apps…', 'Recherche des applications installées…', 'Buscando aplicaciones instaladas…', 'Поиск установленных приложений…', '正在查找已安装的应用…', 'インストール済みのアプリを検索中…'),
    'Windows non ha restituito l\'elenco. Chiudi e riprova, oppure usa File…': ('Windows did not return the list. Close and try again, or use File…', 'Windows n\'a pas renvoyé la liste. Fermez et réessayez, ou utilisez Fichier…', 'Windows no devolvió la lista. Cierra e inténtalo de nuevo, o usa Archivo…', 'Windows не вернул список. Закройте окно и повторите попытку или нажмите «Файл…».', 'Windows 未返回列表。请关闭后重试，或使用“文件…”。', 'Windowsから一覧を取得できませんでした。閉じてやり直すか、「ファイル…」を使ってください。'),
    'Nessuna app contiene "{text}".': ('No app contains "{text}".', 'Aucune application ne contient « {text} ».', 'Ninguna aplicación contiene "{text}".', 'Нет приложений с «{text}».', '没有包含“{text}”的应用。', '「{text}」を含むアプリはありません。'),
    'Ctrl+click per sceglierne più di una.': ('Ctrl+click to choose more than one.', 'Ctrl+clic pour en choisir plusieurs.', 'Ctrl+clic para elegir más de una.', 'Ctrl+щелчок — выбрать несколько.', 'Ctrl+单击可选择多个。', 'Ctrl+クリックで複数選択できます。'),
    '{n} app scelte.': ('{n} apps selected.', '{n} applications choisies.', '{n} aplicaciones elegidas.', 'Выбрано приложений: {n}.', '已选择 {n} 个应用。', '{n}個のアプリを選択中。'),

    # --- cambia icona
    'Cambia icona': ('Change icon', 'Changer l\'icône', 'Cambiar icono', 'Сменить значок', '更改图标', 'アイコンの変更'),
    'Cambia icona…': ('Change icon…', 'Changer l\'icône…', 'Cambiar icono…', 'Сменить значок…', '更改图标…', 'アイコンの変更…'),
    '{n} elementi': ('{n} items', '{n} éléments', '{n} elementos', 'Элементы: {n}', '{n} 个项目', '{n}個の項目'),
    'Icona originale': ('Original icon', 'Icône d\'origine', 'Icono original', 'Исходный значок', '原始图标', '元のアイコン'),
    'Immagine o file…': ('Image or file…', 'Image ou fichier…', 'Imagen o archivo…', 'Изображение или файл…', '图片或文件…', '画像またはファイル…'),
    'Icona di un\'app…': ('Icon of an app…', 'Icône d\'une application…', 'Icono de una aplicación…', 'Значок приложения…', '应用的图标…', 'アプリのアイコン…'),
    'Icona di {name}': ('Icon of {name}', 'Icône de {name}', 'Icono de {name}', 'Значок: {name}', '{name} 的图标', '{name}のアイコン'),
    'Una o due lettere, oppure un\'emoji (Win + .)': ('One or two letters, or an emoji (Win + .)', 'Une ou deux lettres, ou un emoji (Win + .)', 'Una o dos letras, o un emoji (Win + .)', 'Одна-две буквы или эмодзи (Win + .)', '一两个字符，或表情符号 (Win + .)', '1～2文字、または絵文字 (Win + .)'),
    'Tessera': ('Tile', 'Tuile', 'Ficha', 'Плитка', '色块', 'タイル'),
    'Colore della tessera': ('Tile color', 'Couleur de la tuile', 'Color de la ficha', 'Цвет плитки', '色块颜色', 'タイルの色'),
    'Puoi anche trascinare qui un\'immagine.': ('You can also drag an image here.', 'Vous pouvez aussi déposer une image ici.', 'También puedes arrastrar aquí una imagen.', 'Можно также перетащить сюда изображение.', '也可以将图片拖到这里。', '画像をここにドラッグすることもできます。'),
    '"{name}" non contiene un\'immagine leggibile. Prova con PNG, JPG, ICO o SVG.': ('"{name}" does not contain a readable image. Try PNG, JPG, ICO or SVG.', '« {name} » ne contient pas d\'image lisible. Essayez PNG, JPG, ICO ou SVG.', '"{name}" no contiene una imagen legible. Prueba con PNG, JPG, ICO o SVG.', 'В «{name}» нет подходящего изображения. Попробуйте PNG, JPG, ICO или SVG.', '“{name}”中没有可读取的图片。请尝试 PNG、JPG、ICO 或 SVG。', '「{name}」から画像を読み込めません。PNG、JPG、ICO、SVGをお試しください。'),
    'Scegli un\'icona': ('Choose an icon', 'Choisissez une icône', 'Elige un icono', 'Выберите значок', '选择图标', 'アイコンを選択'),
    'Immagini e programmi': ('Images and programs', 'Images et programmes', 'Imágenes y programas', 'Изображения и программы', '图片和程序', '画像とプログラム'),
    'Tutti i file': ('All files', 'Tous les fichiers', 'Todos los archivos', 'Все файлы', '所有文件', 'すべてのファイル'),
    'Windows non fornisce un\'icona per {name}.': ('Windows does not provide an icon for {name}.', 'Windows ne fournit pas d\'icône pour {name}.', 'Windows no ofrece un icono para {name}.', 'Windows не предоставляет значок для {name}.', 'Windows 未提供 {name} 的图标。', 'Windowsに{name}のアイコンがありません。'),
    'Torna l\'icona di Windows.': ('The Windows icon will be used again.', 'L\'icône de Windows sera rétablie.', 'Se volverá a usar el icono de Windows.', 'Вернётся значок Windows.', '将恢复 Windows 图标。', 'Windowsのアイコンに戻します。'),
    'Non riesco a salvare l\'icona.': ('Could not save the icon.', 'Impossible d\'enregistrer l\'icône.', 'No se pudo guardar el icono.', 'Не удалось сохранить значок.', '无法保存图标。', 'アイコンを保存できません。'),

    # --- aspetto
    'Aspetto': ('Appearance', 'Apparence', 'Apariencia', 'Внешний вид', '外观', '外観'),
    '{n} contenitori': ('{n} containers', '{n} conteneurs', '{n} contenedores', 'Контейнеры: {n}', '{n} 个收纳盒', '{n}個のボックス'),
    'Colore contenitore': ('Container color', 'Couleur du conteneur', 'Color del contenedor', 'Цвет контейнера', '收纳盒颜色', 'ボックスの色'),
    'Rosso': ('Red', 'Rouge', 'Rojo', 'Красный', '红', '赤'),
    'Verde': ('Green', 'Vert', 'Verde', 'Зелёный', '绿', '緑'),
    'Blu': ('Blue', 'Bleu', 'Azul', 'Синий', '蓝', '青'),
    'Trasparenza': ('Transparency', 'Transparence', 'Transparencia', 'Прозрачность', '透明度', '透明度'),
    'Dimensione icone': ('Icon size', 'Taille des icônes', 'Tamaño de iconos', 'Размер значков', '图标大小', 'アイコンのサイズ'),
    'Applica a tutti i contenitori': ('Apply to all containers', 'Appliquer à tous les conteneurs', 'Aplicar a todos los contenedores', 'Применить ко всем контейнерам', '应用到所有收纳盒', 'すべてのボックスに適用'),
    'Predefiniti': ('Defaults', 'Par défaut', 'Predeterminados', 'По умолчанию', '默认值', '既定値'),
    'Grafite': ('Graphite', 'Graphite', 'Grafito', 'Графит', '石墨', 'グラファイト'),
    'Blu notte': ('Midnight blue', 'Bleu nuit', 'Azul noche', 'Тёмно-синий', '午夜蓝', 'ミッドナイトブルー'),
    'Verde bosco': ('Forest green', 'Vert forêt', 'Verde bosque', 'Лесной зелёный', '森林绿', 'フォレストグリーン'),
    'Viola': ('Purple', 'Violet', 'Morado', 'Фиолетовый', '紫色', 'パープル'),
    'Rosso vino': ('Wine red', 'Bordeaux', 'Rojo vino', 'Винный', '酒红', 'ワインレッド'),
    'Ambra': ('Amber', 'Ambre', 'Ámbar', 'Янтарный', '琥珀色', 'アンバー'),

    # --- tema
    'Tema': ('Theme', 'Thème', 'Tema', 'Тема', '主题', 'テーマ'),
    'Tema…': ('Theme…', 'Thème…', 'Tema…', 'Тема…', '主题…', 'テーマ…'),
    'Stile': ('Style', 'Style', 'Estilo', 'Стиль', '样式', 'スタイル'),
    'Neon': ('Neon', 'Néon', 'Neón', 'Неон', '霓虹', 'ネオン'),
    'Classico': ('Classic', 'Classique', 'Clásico', 'Классический', '经典', 'クラシック'),
    'Colore principale': ('Main color', 'Couleur principale', 'Color principal', 'Основной цвет', '主色', 'メインの色'),
    'Colore secondario': ('Secondary color', 'Couleur secondaire', 'Color secundario', 'Дополнительный цвет', '辅色', 'サブの色'),
    'Bordi RGB in movimento': ('Animated RGB borders', 'Bordures RGB animées', 'Bordes RGB animados', 'Анимация RGB-рамок', '动态 RGB 边框', '動くRGBの枠線'),
    'Velocità RGB': ('RGB speed', 'Vitesse RGB', 'Velocidad RGB', 'Скорость RGB', 'RGB 速度', 'RGBの速さ'),
    'Bagliore': ('Glow', 'Lueur', 'Resplandor', 'Свечение', '发光', '光の強さ'),
    'Combinazioni': ('Combinations', 'Combinaisons', 'Combinaciones', 'Сочетания', '配色', '配色'),
    'Rosso/Ciano': ('Red/Cyan', 'Rouge/Cyan', 'Rojo/Cian', 'Красный/голубой', '红/青', '赤/シアン'),
    'Viola/Rosa': ('Purple/Pink', 'Violet/Rose', 'Morado/Rosa', 'Фиолетовый/розовый', '紫/粉', '紫/ピンク'),
    'Verde acido': ('Acid green', 'Vert acide', 'Verde ácido', 'Кислотный', '荧光绿', 'ライム'),
    'Arancio': ('Orange', 'Orange', 'Naranja', 'Оранжевый', '橙色', 'オレンジ'),

    # --- finestra di gestione
    'I tuoi contenitori': ('Your containers', 'Vos conteneurs', 'Tus contenedores', 'Ваши контейнеры', '我的收纳盒', 'ボックス一覧'),
    'Backup…': ('Backup…', 'Sauvegarde…', 'Copia…', 'Копии…', '备份…', 'バックアップ…'),
    'Recupera contenitori da un salvataggio precedente': ('Recover containers from an earlier save', 'Récupérer des conteneurs d\'une sauvegarde précédente', 'Recuperar contenedores de una copia anterior', 'Вернуть контейнеры из прежней копии', '从以前的备份中恢复收纳盒', '以前のバックアップからボックスを復元'),
    'Stile, colori ed effetti di tutta l\'app': ('Style, colors and effects for the whole app', 'Style, couleurs et effets de toute l\'application', 'Estilo, colores y efectos de toda la aplicación', 'Стиль, цвета и эффекты всего приложения', '整个应用的样式、颜色和效果', 'アプリ全体のスタイル、色、効果'),
    'Lingua': ('Language', 'Langue', 'Idioma', 'Язык', '语言', '言語'),
    'Elementi': ('Items', 'Éléments', 'Elementos', 'Элементы', '项目', '項目数'),
    'Stato': ('Status', 'État', 'Estado', 'Состояние', '状态', '状態'),
    'Trova': ('Find', 'Localiser', 'Localizar', 'Найти', '定位', '見つける'),
    'Lo porta in vista e lo evidenzia sul desktop': ('Brings it into view and highlights it on the desktop', 'L\'affiche et le met en évidence sur le bureau', 'Lo muestra y lo resalta en el escritorio', 'Показывает и выделяет его на рабочем столе', '在桌面上显示并高亮', 'デスクトップに表示して目立たせます'),
    'Nascondi': ('Hide', 'Masquer', 'Ocultar', 'Скрыть', '隐藏', '隠す'),
    'Mostra': ('Show', 'Afficher', 'Mostrar', 'Показать', '显示', '表示'),
    'Nasconde o mostra senza eliminare': ('Hides or shows it without deleting', 'Masque ou affiche sans supprimer', 'Oculta o muestra sin eliminar', 'Скрывает или показывает, не удаляя', '隐藏或显示，不会删除', '削除せずに表示を切り替えます'),
    'Riduce alla sola barra del titolo': ('Shrinks it to just the title bar', 'Réduit à la seule barre de titre', 'Lo reduce a la barra de título', 'Оставляет только заголовок', '仅保留标题栏', 'タイトルバーだけにします'),
    'Colore, trasparenza e dimensione delle icone': ('Color, transparency and icon size', 'Couleur, transparence et taille des icônes', 'Color, transparencia y tamaño de iconos', 'Цвет, прозрачность и размер значков', '颜色、透明度和图标大小', '色、透明度、アイコンのサイズ'),
    'Aggiungi scheda': ('Add tab', 'Ajouter un onglet', 'Añadir pestaña', 'Добавить вкладку', '添加标签', 'タブを追加'),
    'Nuova scheda nel gruppo selezionato': ('New tab in the selected group', 'Nouvel onglet dans le groupe sélectionné', 'Nueva pestaña en el grupo seleccionado', 'Новая вкладка в выбранной группе', '在所选组中新建标签', '選択したグループに新しいタブを追加'),
    'Unisci in schede': ('Join as tabs', 'Réunir en onglets', 'Unir en pestañas', 'Объединить', '合并为标签', 'タブにまとめる'),
    'Seleziona due o più contenitori con Ctrl+click': ('Select two or more containers with Ctrl+click', 'Sélectionnez au moins deux conteneurs avec Ctrl+clic', 'Selecciona dos o más contenedores con Ctrl+clic', 'Выберите два или больше контейнеров: Ctrl+щелчок', '用 Ctrl+单击选择两个或更多收纳盒', 'Ctrl+クリックで2つ以上のボックスを選択'),
    'Divide il gruppo in contenitori singoli': ('Splits the group into separate containers', 'Divise le groupe en conteneurs distincts', 'Divide el grupo en contenedores individuales', 'Делит группу на отдельные контейнеры', '将组拆分为单独的收纳盒', 'グループを別々のボックスに分けます'),
    'I file non vengono toccati': ('Your files are not touched', 'Vos fichiers ne sont pas touchés', 'Tus archivos no se tocan', 'Файлы не затрагиваются', '不会影响您的文件', 'ファイルには影響しません'),
    'nascosto': ('hidden', 'masqué', 'oculto', 'скрыт', '已隐藏', '非表示'),
    'arrotolato': ('collapsed', 'replié', 'contraído', 'свёрнут', '已折叠', '折りたたみ'),
    'bloccato': ('locked', 'verrouillé', 'bloqueado', 'закреплён', '已锁定', '固定'),
    'scheda aperta': ('open tab', 'onglet ouvert', 'pestaña abierta', 'открытая вкладка', '当前标签', '表示中のタブ'),
    'Gruppo di {n} schede': ('Group of {n} tabs', 'Groupe de {n} onglets', 'Grupo de {n} pestañas', 'Группа, вкладок: {n}', '{n} 个标签的组', '{n}個のタブのグループ'),
    'Contenitori: {n}. Doppio click su un nome per rinominarlo, Ctrl+click per sceglierne più di uno.': (
        'Containers: {n}. Double-click a name to rename it, Ctrl+click to choose more than one.',
        'Conteneurs : {n}. Double-cliquez sur un nom pour le modifier, Ctrl+clic pour en choisir plusieurs.',
        'Contenedores: {n}. Doble clic en un nombre para cambiarlo, Ctrl+clic para elegir varios.',
        'Контейнеры: {n}. Двойной щелчок по имени — переименовать, Ctrl+щелчок — выбрать несколько.',
        '收纳盒：{n} 个。双击名称可重命名，Ctrl+单击可多选。',
        'ボックス：{n}個。名前をダブルクリックで変更、Ctrl+クリックで複数選択。'),
    'Non hai contenitori. Creane uno con "Nuovo contenitore".': ('You have no containers. Create one with "New container".', 'Vous n\'avez aucun conteneur. Créez-en un avec « Nouveau conteneur ».', 'No tienes contenedores. Crea uno con "Nuevo contenedor".', 'Контейнеров нет. Создайте первый кнопкой «Новый контейнер».', '还没有收纳盒。点击“新建收纳盒”创建一个。', 'ボックスがありません。「新しいボックス」で作成してください。'),

    # --- backup e icona vicino all'orologio
    'Backup': ('Backup', 'Sauvegarde', 'Copia de seguridad', 'Резервная копия', '备份', 'バックアップ'),
    'Nessun backup disponibile.': ('No backups available.', 'Aucune sauvegarde disponible.', 'No hay copias de seguridad.', 'Резервных копий нет.', '没有可用的备份。', 'バックアップはありません。'),
    '(illeggibile)': ('(unreadable)', '(illisible)', '(ilegible)', '(не читается)', '（无法读取）', '（読み取り不可）'),
    'Ripristina da backup': ('Restore from backup', 'Restaurer une sauvegarde', 'Restaurar desde una copia', 'Восстановить из копии', '从备份恢复', 'バックアップから復元'),
    'Ripristina da backup…': ('Restore from backup…', 'Restaurer une sauvegarde…', 'Restaurar desde una copia…', 'Восстановить из копии…', '从备份恢复…', 'バックアップから復元…'),
    'Aggiunge i contenitori mancanti (non cancella niente):': ('Adds the missing containers (nothing is deleted):', 'Ajoute les conteneurs manquants (rien n\'est supprimé) :', 'Añade los contenedores que faltan (no borra nada):', 'Добавит недостающие контейнеры (ничего не удаляет):', '添加缺少的收纳盒（不会删除任何内容）：', '足りないボックスを追加します（何も削除しません）：'),
    'Non mancava nessun contenitore di quel backup.': ('No container from that backup was missing.', 'Aucun conteneur de cette sauvegarde ne manquait.', 'No faltaba ningún contenedor de esa copia.', 'Все контейнеры из этой копии уже на месте.', '该备份中的收纳盒都已存在。', 'そのバックアップのボックスはすべてそろっています。'),
    'Ripristinato 1 contenitore.': ('1 container restored.', '1 conteneur restauré.', '1 contenedor restaurado.', 'Восстановлено контейнеров: 1.', '已恢复 1 个收纳盒。', '1個のボックスを復元しました。'),
    'Ripristinati {n} contenitori.': ('{n} containers restored.', '{n} conteneurs restaurés.', '{n} contenedores restaurados.', 'Восстановлено контейнеров: {n}.', '已恢复 {n} 个收纳盒。', '{n}個のボックスを復元しました。'),
    'Ripristina ultimo eliminato': ('Restore last deleted', 'Restaurer le dernier supprimé', 'Restaurar el último eliminado', 'Восстановить последний удалённый', '恢复上次删除的收纳盒', '最後に削除したものを復元'),
    'Nascondi tutti': ('Hide all', 'Tout masquer', 'Ocultar todos', 'Скрыть все', '全部隐藏', 'すべて隠す'),
    'Mostra tutti': ('Show all', 'Tout afficher', 'Mostrar todos', 'Показать все', '全部显示', 'すべて表示'),
    'Arrotola tutti': ('Collapse all', 'Tout replier', 'Contraer todos', 'Свернуть все', '全部折叠', 'すべて折りたたむ'),
    'Srotola tutti': ('Expand all', 'Tout déplier', 'Expandir todos', 'Развернуть все', '全部展开', 'すべて広げる'),
    'Avvia con Windows': ('Start with Windows', 'Démarrer avec Windows', 'Iniciar con Windows', 'Запускать вместе с Windows', '随 Windows 启动', 'Windowsと同時に起動'),
    'Esci': ('Quit', 'Quitter', 'Salir', 'Выход', '退出', '終了'),
    'Click: gestisci  -  Doppio click: mostra/nascondi': ('Click: manage  -  Double-click: show/hide', 'Clic : gérer  -  Double-clic : afficher/masquer', 'Clic: gestionar  -  Doble clic: mostrar/ocultar', 'Щелчок: управление  -  Двойной: показать/скрыть', '单击：管理  -  双击：显示/隐藏', 'クリック：管理  -  ダブルクリック：表示/非表示'),

    # --- ricerca ovunque
    'Cerca ovunque…': ('Search everywhere…', 'Rechercher partout…', 'Buscar en todo…', 'Искать везде…', '全局搜索…', 'すべてを検索…'),
    'Cerca in tutti i contenitori': ('Search all containers', 'Rechercher dans tous les conteneurs', 'Buscar en todos los contenedores', 'Поиск по всем контейнерам', '搜索所有收纳盒', 'すべてのボックスを検索'),
    'Invio apre, Ctrl+Invio mostra nella cartella, Esc chiude': ('Enter opens, Ctrl+Enter shows in folder, Esc closes', 'Entrée ouvre, Ctrl+Entrée affiche le dossier, Échap ferme', 'Intro abre, Ctrl+Intro muestra en la carpeta, Esc cierra', 'Enter — открыть, Ctrl+Enter — показать в папке, Esc — закрыть', '回车打开，Ctrl+回车在文件夹中显示，Esc 关闭', 'Enterで開く、Ctrl+Enterでフォルダーを表示、Escで閉じる'),
    'I contenitori sono vuoti.': ('The containers are empty.', 'Les conteneurs sont vides.', 'Los contenedores están vacíos.', 'Контейнеры пусты.', '收纳盒是空的。', 'ボックスは空です。'),
    'Disattiva': ('Turn off', 'Désactiver', 'Desactivar', 'Отключить', '停用', '無効にする'),
    'Usa Ctrl, Alt o Win insieme a una lettera, un numero o Spazio, oppure un tasto F1-F24.': ('Use Ctrl, Alt or Win with a letter, a number or Space, or a key from F1 to F24.', 'Utilisez Ctrl, Alt ou Win avec une lettre, un chiffre ou Espace, ou une touche F1 à F24.', 'Usa Ctrl, Alt o Win con una letra, un número o Espacio, o una tecla F1-F24.', 'Используйте Ctrl, Alt или Win с буквой, цифрой или пробелом либо клавишу F1–F24.', '请将 Ctrl、Alt 或 Win 与字母、数字或空格组合，或使用 F1-F24。', 'Ctrl、Alt、Winのいずれかと文字、数字、Spaceを組み合わせるか、F1～F24を使ってください。'),
    'Questa combinazione è già usata da un altro programma. Provane un\'altra.': ('Another program already uses this combination. Try a different one.', 'Cette combinaison est déjà utilisée par un autre programme. Essayez-en une autre.', 'Otro programa ya usa esta combinación. Prueba con otra.', 'Это сочетание уже занято другой программой. Попробуйте другое.', '此组合键已被其他程序使用，请换一个。', 'この組み合わせは他のプログラムが使用中です。別のものをお試しください。'),

    # --- contenitori collegati a una cartella
    'Contenitore da una cartella…': ('Container from a folder…', 'Conteneur à partir d\'un dossier…', 'Contenedor desde una carpeta…', 'Контейнер из папки…', '从文件夹创建收纳盒…', 'フォルダーからボックスを作成…'),
    'Mostra come contenitore': ('Show as container', 'Afficher comme conteneur', 'Mostrar como contenedor', 'Показать как контейнер', '显示为收纳盒', 'ボックスとして表示'),
    'Scegli la cartella da mostrare': ('Choose the folder to show', 'Choisissez le dossier à afficher', 'Elige la carpeta que se mostrará', 'Выберите папку для показа', '选择要显示的文件夹', '表示するフォルダーを選択'),
    'Apri la cartella': ('Open the folder', 'Ouvrir le dossier', 'Abrir la carpeta', 'Открыть папку', '打开文件夹', 'フォルダーを開く'),
    'Aggiorna': ('Refresh', 'Actualiser', 'Actualizar', 'Обновить', '刷新', '更新'),
    'Scegli un\'altra cartella…': ('Choose another folder…', 'Choisir un autre dossier…', 'Elegir otra carpeta…', 'Выбрать другую папку…', '选择其他文件夹…', '別のフォルダーを選択…'),
    'Aggiungi a': ('Add to', 'Ajouter à', 'Añadir a', 'Добавить в', '添加到', '追加先'),
    'La cartella è vuota.': ('The folder is empty.', 'Le dossier est vide.', 'La carpeta está vacía.', 'Папка пуста.', '文件夹是空的。', 'フォルダーは空です。'),
    'Cartella non trovata:\n{path}': ('Folder not found:\n{path}', 'Dossier introuvable :\n{path}', 'Carpeta no encontrada:\n{path}', 'Папка не найдена:\n{path}', '找不到文件夹：\n{path}', 'フォルダーが見つかりません：\n{path}'),
    'Questo contenitore mostra una cartella: per aggiungere file, mettili lì.': ('This container shows a folder: to add files, put them there.', 'Ce conteneur affiche un dossier : pour ajouter des fichiers, placez-les dedans.', 'Este contenedor muestra una carpeta: para añadir archivos, ponlos allí.', 'Этот контейнер показывает папку: чтобы добавить файлы, поместите их туда.', '此收纳盒显示的是文件夹：要添加文件，请放入该文件夹。', 'このボックスはフォルダーを表示しています。ファイルはそのフォルダーに入れてください。'),
    'cartella': ('folder', 'dossier', 'carpeta', 'папка', '文件夹', 'フォルダー'),

    # --- profili
    'Principale': ('Main', 'Principal', 'Principal', 'Основной', '默认', 'メイン'),
    'Profilo': ('Profile', 'Profil', 'Perfil', 'Профиль', '配置', 'プロファイル'),
    'Profili': ('Profiles', 'Profils', 'Perfiles', 'Профили', '配置', 'プロファイル'),
    'Modifica profili': ('Edit profiles', 'Modifier les profils', 'Editar perfiles', 'Изменить профили', '编辑配置', 'プロファイルを編集'),
    'Nuovo profilo': ('New profile', 'Nouveau profil', 'Nuevo perfil', 'Новый профиль', '新建配置', '新しいプロファイル'),
    'Nuovo profilo…': ('New profile…', 'Nouveau profil…', 'Nuevo perfil…', 'Новый профиль…', '新建配置…', '新しいプロファイル…'),
    'Rinomina profilo': ('Rename profile', 'Renommer le profil', 'Cambiar nombre del perfil', 'Переименовать профиль', '重命名配置', 'プロファイル名を変更'),
    'Rinomina profilo…': ('Rename profile…', 'Renommer le profil…', 'Cambiar nombre del perfil…', 'Переименовать профиль…', '重命名配置…', 'プロファイル名を変更…'),
    'Elimina profilo': ('Delete profile', 'Supprimer le profil', 'Eliminar perfil', 'Удалить профиль', '删除配置', 'プロファイルを削除'),
    'Eliminare il profilo "{name}"?': ('Delete the profile "{name}"?', 'Supprimer le profil « {name} » ?', '¿Eliminar el perfil "{name}"?', 'Удалить профиль «{name}»?', '要删除配置“{name}”吗？', 'プロファイル「{name}」を削除しますか？'),
    'Sposta nel profilo': ('Move to profile', 'Déplacer vers le profil', 'Mover al perfil', 'Переместить в профиль', '移动到配置', 'プロファイルへ移動'),
    'I tuoi file restano dove sono. Finché SimpleTabs è aperto puoi recuperare i contenitori uno alla volta con "Ripristina ultimo eliminato", nel menu dell\'icona vicino all\'orologio.': (
        'Your files stay where they are. While SimpleTabs is open you can recover the containers one at a time with "Restore last deleted", in the menu of the icon near the clock.',
        'Vos fichiers restent à leur place. Tant que SimpleTabs est ouvert, vous pouvez récupérer les conteneurs un par un avec « Restaurer le dernier supprimé », dans le menu de l\'icône près de l\'horloge.',
        'Tus archivos se quedan donde están. Mientras SimpleTabs esté abierto puedes recuperar los contenedores uno a uno con "Restaurar el último eliminado", en el menú del icono junto al reloj.',
        'Ваши файлы останутся на месте. Пока SimpleTabs открыт, контейнеры можно вернуть по одному: «Восстановить последний удалённый» в меню значка рядом с часами.',
        '您的文件会保留在原处。在 SimpleTabs 运行期间，可以通过时钟旁图标菜单中的“恢复上次删除的收纳盒”逐个恢复。',
        'ファイルは元の場所に残ります。SimpleTabsの起動中は、時計のそばにあるアイコンのメニューの「最後に削除したものを復元」でボックスを1つずつ元に戻せます。'),

    # --- scorciatoie, primo piano e desktop
    'Cerca ovunque': ('Search everywhere', 'Rechercher partout', 'Buscar en todo', 'Искать везде', '全局搜索', 'すべてを検索'),
    'Scorciatoie': ('Shortcut keys', 'Raccourcis clavier', 'Atajos', 'Сочетания клавиш', '快捷键', 'ショートカットキー'),
    'Scorciatoie…': ('Shortcut keys…', 'Raccourcis clavier…', 'Atajos…', 'Сочетания клавиш…', '快捷键…', 'ショートカットキー…'),
    'Contenitori in primo piano': ('Containers to the front', 'Conteneurs au premier plan', 'Contenedores en primer plano', 'Контейнеры поверх окон', '收纳盒置于最前', 'ボックスを最前面に表示'),
    'Porta in primo piano': ('Bring to the front', 'Mettre au premier plan', 'Traer al primer plano', 'Показать поверх окон', '置于最前', '最前面に表示'),
    'Fai click su un campo e premi la combinazione. Per disattivarla, svuota il campo.': ('Click a field and press the combination. To turn it off, clear the field.', 'Cliquez sur un champ et appuyez sur la combinaison. Pour la désactiver, videz le champ.', 'Haz clic en un campo y pulsa la combinación. Para desactivarla, vacía el campo.', 'Щёлкните поле и нажмите сочетание. Чтобы отключить его, очистите поле.', '点击输入框并按下组合键。清空输入框即可停用。', '欄をクリックしてキーの組み合わせを押してください。無効にするには欄を空にします。'),
    'Scegli due combinazioni diverse.': ('Choose two different combinations.', 'Choisissez deux combinaisons différentes.', 'Elige dos combinaciones distintas.', 'Выберите два разных сочетания.', '请选择两个不同的组合键。', '別々の組み合わせを選んでください。'),
    'Una scorciatoia è già usata da un altro programma: cambiala da "Scorciatoie…", in questo menu.': ('Another program already uses one of the shortcut keys: change it from "Shortcut keys…" in this menu.', 'Un raccourci clavier est déjà utilisé par un autre programme : changez-le dans « Raccourcis clavier… », dans ce menu.', 'Otro programa ya usa uno de los atajos: cámbialo en "Atajos…", en este menú.', 'Одно из сочетаний занято другой программой: измените его в пункте «Сочетания клавиш…» этого меню.', '某个快捷键已被其他程序使用：请在此菜单的“快捷键…”中更改。', 'ショートカットキーの1つを他のプログラムが使用中です。このメニューの「ショートカットキー…」で変更してください。'),
    'Doppio click sul desktop: nascondi e mostra': ('Double-click the desktop: hide and show', 'Double-clic sur le bureau : masquer et afficher', 'Doble clic en el escritorio: ocultar y mostrar', 'Двойной щелчок по рабочему столу: скрыть и показать', '双击桌面：隐藏和显示', 'デスクトップをダブルクリック：非表示／表示'),
    'Contenitori nascosti. Per rivederli fai di nuovo doppio click sul desktop.': ('Containers hidden. To see them again, double-click the desktop once more.', 'Conteneurs masqués. Pour les revoir, double-cliquez à nouveau sur le bureau.', 'Contenedores ocultos. Para verlos de nuevo, vuelve a hacer doble clic en el escritorio.', 'Контейнеры скрыты. Чтобы вернуть их, снова дважды щёлкните рабочий стол.', '收纳盒已隐藏。再次双击桌面即可重新显示。', 'ボックスを非表示にしました。もう一度デスクトップをダブルクリックすると表示されます。'),

    # --- contenitori che si riempiono da soli
    'Riempi da solo': ('Fill automatically', 'Remplissage automatique', 'Llenar automáticamente', 'Автозаполнение', '自动填充', '自動で追加'),
    'Riempi da solo…': ('Fill automatically…', 'Remplissage automatique…', 'Llenar automáticamente…', 'Автозаполнение…', '自动填充…', '自動で追加…'),
    'I file che scegli compaiono qui da soli, anche quelli che arriveranno. Restano dove sono: non vengono spostati. Se ne togli uno dal contenitore, non torna.': (
        'The files you choose appear here by themselves, including future ones. They stay where they are: nothing is moved. If you remove one from the container, it does not come back.',
        'Les fichiers choisis apparaissent ici tout seuls, y compris les prochains. Ils restent à leur place : rien n\'est déplacé. Si vous en retirez un du conteneur, il ne revient pas.',
        'Los archivos que elijas aparecen aquí solos, también los que lleguen. Se quedan donde están: no se mueven. Si quitas uno del contenedor, no vuelve.',
        'Выбранные файлы появляются здесь сами, в том числе новые. Они остаются на месте: ничего не перемещается. Если убрать файл из контейнера, он не вернётся.',
        '您选择的文件会自动显示在这里，包括以后新增的文件。文件保留在原处，不会被移动。从收纳盒中移除的文件不会再次出现。',
        '選んだファイルが、今後追加されるものも含めて自動で表示されます。ファイルは元の場所のままで、移動しません。ボックスから外したものは戻りません。'),
    'Da dove': ('From where', 'Depuis', 'Desde dónde', 'Откуда', '来源', '場所'),
    'Desktop': ('Desktop', 'Bureau', 'Escritorio', 'Рабочий стол', '桌面', 'デスクトップ'),
    'Download': ('Downloads', 'Téléchargements', 'Descargas', 'Загрузки', '下载', 'ダウンロード'),
    'Un\'altra cartella (facoltativa)': ('Another folder (optional)', 'Un autre dossier (facultatif)', 'Otra carpeta (opcional)', 'Другая папка (необязательно)', '其他文件夹（可选）', '別のフォルダー（省略可）'),
    'Sfoglia…': ('Browse…', 'Parcourir…', 'Examinar…', 'Обзор…', '浏览…', '参照…'),
    'Scegli la cartella': ('Choose the folder', 'Choisissez le dossier', 'Elige la carpeta', 'Выберите папку', '选择文件夹', 'フォルダーを選択'),
    'Quali file': ('Which files', 'Quels fichiers', 'Qué archivos', 'Какие файлы', '哪些文件', '対象のファイル'),
    'Documenti': ('Documents', 'Documents', 'Documentos', 'Документы', '文档', 'ドキュメント'),
    'Immagini': ('Pictures', 'Images', 'Imágenes', 'Изображения', '图片', '画像'),
    'Video': ('Videos', 'Vidéos', 'Vídeos', 'Видео', '视频', '動画'),
    'Musica': ('Music', 'Musique', 'Música', 'Музыка', '音乐', '音楽'),
    'Archivi': ('Archives', 'Archives', 'Comprimidos', 'Архивы', '压缩文件', '圧縮ファイル'),
    'Programmi e collegamenti': ('Programs and shortcuts', 'Programmes et raccourcis', 'Programas y accesos', 'Программы и ярлыки', '程序和快捷方式', 'アプリとショートカット'),
    'Cartelle': ('Folders', 'Dossiers', 'Carpetas', 'Папки', '文件夹', 'フォルダー'),
    'Oppure per nome, per esempio: fattura, *.psd': ('Or by name, for example: invoice, *.psd', 'Ou par nom, par exemple : facture, *.psd', 'O por nombre, por ejemplo: factura, *.psd', 'Или по имени, например: счёт, *.psd', '或按名称，例如：发票, *.psd', 'または名前で（例：請求書, *.psd）'),
    'Scegli almeno una cartella e un tipo di file.': ('Choose at least one folder and one file type.', 'Choisissez au moins un dossier et un type de fichier.', 'Elige al menos una carpeta y un tipo de archivo.', 'Выберите хотя бы одну папку и один тип файлов.', '请至少选择一个文件夹和一种文件类型。', 'フォルダーとファイルの種類を1つ以上選んでください。'),
    'File che corrispondono adesso: {n}': ('Files matching now: {n}', 'Fichiers correspondants : {n}', 'Archivos que coinciden ahora: {n}', 'Подходящих файлов сейчас: {n}', '当前匹配的文件：{n}', '現在一致するファイル：{n}'),
    'automatico': ('automatic', 'automatique', 'automático', 'автоматический', '自动', '自動'),
}

_current = 'it'


def set_code(code: str) -> str:
    """Cambia lingua; un codice sconosciuto diventa inglese."""
    global _current
    _current = code if code in LANGUAGES else 'en'
    return _current


def code() -> str:
    return _current


def tx(text: str, /, **values) -> str:
    """Testo italiano -> lingua scelta, con i valori al posto delle graffe.
    La scorciatoia dopo un tab ("Rinomina\\tF2") resta com'e', a parte il nome del tasto Canc."""
    text, tab, keys = text.partition('\t')
    if _current != 'it':
        k = _COLUMNS.index(_current)
        text = T[text][k] if text in T else text
        keys = T[keys][k] if keys in T else keys
    if values:
        text = text.format(**values)
    return text + tab + keys
