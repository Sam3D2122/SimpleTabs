// Installer e disinstallatore di SimpleTabs. Con l'archivio del programma incorporato installa, senza disinstalla.
// Tutto nella cartella dell'utente: niente permessi di amministratore. Si compila con crea_installer.py.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("SimpleTabs")]
[assembly: AssemblyProduct("SimpleTabs")]

static class T
{
    static readonly string[] Codes = { "it", "en", "fr", "es", "ru", "zh", "ja" };
    static int lang = 1;

    public static void Use(string code)
    {
        int i = Array.IndexOf(Codes, (code ?? "").ToLowerInvariant());
        lang = i < 0 ? 1 : i;
    }

    static readonly Dictionary<string, string[]> Rows = new Dictionary<string, string[]> {
        {"title", new[]{"Installa SimpleTabs","Install SimpleTabs","Installer SimpleTabs","Instalar SimpleTabs","Установка SimpleTabs","安装 SimpleTabs","SimpleTabsをインストール"}},
        {"titleUp", new[]{"Aggiorna SimpleTabs","Update SimpleTabs","Mettre à jour SimpleTabs","Actualizar SimpleTabs","Обновление SimpleTabs","更新 SimpleTabs","SimpleTabsを更新"}},
        {"sub", new[]{"Contenitori con schede per il tuo desktop. Versione {0}","Tabbed containers for your desktop. Version {0}","Des conteneurs à onglets pour votre bureau. Version {0}","Contenedores con pestañas para tu escritorio. Versión {0}","Контейнеры с вкладками для рабочего стола. Версия {0}","带标签页的桌面收纳盒。版本 {0}","デスクトップ用のタブ付きボックス。バージョン {0}"}},
        {"subUp", new[]{"I tuoi contenitori restano come sono. Versione {0}","Your containers stay as they are. Version {0}","Vos conteneurs ne changent pas. Version {0}","Tus contenedores se quedan como están. Versión {0}","Ваши контейнеры не изменятся. Версия {0}","您的收纳盒保持不变。版本 {0}","ボックスはそのまま残ります。バージョン {0}"}},
        {"folder", new[]{"Cartella di installazione","Installation folder","Dossier d'installation","Carpeta de instalación","Папка установки","安装文件夹","インストール先フォルダー"}},
        {"browse", new[]{"Sfoglia…","Browse…","Parcourir…","Examinar…","Обзор…","浏览…","参照…"}},
        {"auto", new[]{"Vuoi avviare SimpleTabs all'accensione del PC?","Start SimpleTabs when the PC turns on?","Lancer SimpleTabs au démarrage du PC ?","¿Iniciar SimpleTabs al encender el PC?","Запускать SimpleTabs при включении компьютера?","是否在电脑开机时启动 SimpleTabs？","PCの起動時にSimpleTabsを開始しますか？"}},
        {"yes", new[]{"Sì, avvialo da solo","Yes, start it for me","Oui, automatiquement","Sí, automáticamente","Да, автоматически","是，自动启动","はい、自動で開始"}},
        {"no", new[]{"No, lo apro io","No, I'll open it","Non, je l'ouvrirai","No, lo abriré yo","Нет, открою сам(а)","否，我自己打开","いいえ、自分で開く"}},
        {"autoHint", new[]{"Puoi cambiare scelta quando vuoi, dal menu dell'icona vicino all'orologio.","You can change this at any time from the menu of the icon near the clock.","Modifiable à tout moment dans le menu de l'icône près de l'horloge.","Puedes cambiarlo cuando quieras en el menú del icono junto al reloj.","Это можно изменить в любой момент в меню значка рядом с часами.","可随时在时钟旁图标的菜单中更改。","時計のそばのアイコンのメニューからいつでも変更できます。"}},
        {"desk", new[]{"Crea un'icona sul desktop","Create a desktop icon","Créer une icône sur le bureau","Crear un icono en el escritorio","Создать значок на рабочем столе","创建桌面图标","デスクトップにアイコンを作成"}},
        {"install", new[]{"Installa","Install","Installer","Instalar","Установить","安装","インストール"}},
        {"update", new[]{"Aggiorna","Update","Mettre à jour","Actualizar","Обновить","更新","更新"}},
        {"cancel", new[]{"Annulla","Cancel","Annuler","Cancelar","Отмена","取消","キャンセル"}},
        {"working", new[]{"Installazione in corso…","Installing…","Installation en cours…","Instalando…","Установка…","正在安装…","インストール中…"}},
        {"removing", new[]{"Disinstallazione in corso…","Uninstalling…","Désinstallation en cours…","Desinstalando…","Удаление…","正在卸载…","アンインストール中…"}},
        {"done", new[]{"SimpleTabs è installato","SimpleTabs is installed","SimpleTabs est installé","SimpleTabs está instalado","SimpleTabs установлен","SimpleTabs 已安装","SimpleTabsをインストールしました"}},
        {"doneHint", new[]{"Lo trovi nel menu Start. La sua icona sta vicino all'orologio.","You'll find it in the Start menu. Its icon is near the clock.","Il se trouve dans le menu Démarrer. Son icône est près de l'horloge.","Lo encontrarás en el menú Inicio. Su icono está junto al reloj.","Он находится в меню «Пуск». Его значок — рядом с часами.","可在“开始”菜单中找到，其图标位于时钟旁。","スタートメニューにあります。アイコンは時計のそばに表示されます。"}},
        {"open", new[]{"Apri SimpleTabs ora","Open SimpleTabs now","Ouvrir SimpleTabs maintenant","Abrir SimpleTabs ahora","Открыть SimpleTabs сейчас","立即打开 SimpleTabs","今すぐSimpleTabsを開く"}},
        {"finish", new[]{"Fine","Finish","Terminer","Finalizar","Готово","完成","完了"}},
        {"unTitle", new[]{"Disinstalla SimpleTabs","Uninstall SimpleTabs","Désinstaller SimpleTabs","Desinstalar SimpleTabs","Удаление SimpleTabs","卸载 SimpleTabs","SimpleTabsをアンインストール"}},
        {"unSub", new[]{"I file e i programmi che hai messo nei contenitori restano dove sono.","The files and programs in your containers stay where they are.","Les fichiers et programmes de vos conteneurs restent à leur place.","Los archivos y programas de tus contenedores se quedan donde están.","Файлы и программы из контейнеров останутся на своих местах.","收纳盒中的文件和程序会保留在原处。","ボックス内のファイルやプログラムは元の場所に残ります。"}},
        {"data", new[]{"Sposta nel Cestino anche contenitori, collegamenti e icone personalizzate","Also move containers, links and custom icons to the Recycle Bin","Mettre aussi à la corbeille les conteneurs, liens et icônes personnalisées","Mover también a la papelera contenedores, enlaces e iconos personalizados","Также переместить в корзину контейнеры, ссылки и свои значки","同时将收纳盒、链接和自定义图标移到回收站","ボックス、リンク、カスタムアイコンもごみ箱に移動"}},
        {"dataHint", new[]{"Se non la selezioni, reinstallando SimpleTabs ritrovi tutto.","If you leave this off, everything comes back when you reinstall SimpleTabs.","Sinon, vous retrouverez tout en réinstallant SimpleTabs.","Si no lo marcas, lo recuperarás todo al reinstalar SimpleTabs.","Если не отмечать, после переустановки SimpleTabs всё вернётся.","如果不勾选，重新安装 SimpleTabs 后一切都会恢复。","オフのままなら、再インストール後にすべて元に戻ります。"}},
        {"uninstall", new[]{"Disinstalla","Uninstall","Désinstaller","Desinstalar","Удалить","卸载","アンインストール"}},
        {"unDone", new[]{"SimpleTabs è stato rimosso","SimpleTabs has been removed","SimpleTabs a été supprimé","SimpleTabs se ha eliminado","SimpleTabs удалён","SimpleTabs 已移除","SimpleTabsを削除しました"}},
        {"kept", new[]{"I tuoi contenitori sono ancora salvati.","Your containers are still saved.","Vos conteneurs sont toujours enregistrés.","Tus contenedores siguen guardados.","Ваши контейнеры сохранены.","您的收纳盒仍已保存。","ボックスは保存されたままです。"}},
        {"binned", new[]{"I tuoi contenitori sono nel Cestino.","Your containers are in the Recycle Bin.","Vos conteneurs sont dans la corbeille.","Tus contenedores están en la papelera.","Ваши контейнеры в корзине.","您的收纳盒已移到回收站。","ボックスはごみ箱にあります。"}},
        {"close", new[]{"SimpleTabs è aperto e non si chiude da solo. Tasto destro sulla sua icona vicino all'orologio, scegli Esci e riprova.","SimpleTabs is open and won't close by itself. Right-click its icon near the clock, choose Quit and try again.","SimpleTabs est ouvert et ne se ferme pas tout seul. Clic droit sur son icône près de l'horloge, choisissez Quitter et réessayez.","SimpleTabs está abierto y no se cierra solo. Clic derecho en su icono junto al reloj, elige Salir y reinténtalo.","SimpleTabs открыт и не закрывается сам. Щёлкните правой кнопкой его значок рядом с часами, выберите «Выход» и повторите.","SimpleTabs 正在运行且无法自动关闭。请右键单击时钟旁的图标，选择“退出”，然后重试。","SimpleTabsが開いていて自動で終了できません。時計のそばのアイコンを右クリックして終了し、もう一度お試しください。"}},
        {"badDir", new[]{"Scegli una cartella valida, per esempio {0}","Choose a valid folder, for example {0}","Choisissez un dossier valide, par exemple {0}","Elige una carpeta válida, por ejemplo {0}","Выберите правильную папку, например {0}","请选择有效的文件夹，例如 {0}","有効なフォルダーを選んでください（例：{0}）"}},
        {"busyDir", new[]{"Questa cartella contiene già altri file. Scegline un'altra:\n{0}","This folder already contains other files. Choose another one:\n{0}","Ce dossier contient déjà d'autres fichiers. Choisissez-en un autre :\n{0}","Esta carpeta ya contiene otros archivos. Elige otra:\n{0}","В этой папке уже есть другие файлы. Выберите другую:\n{0}","此文件夹中已有其他文件，请另选一个：\n{0}","このフォルダーには他のファイルがあります。別の場所を選んでください：\n{0}"}},
        {"failed", new[]{"Non è stato possibile completare l'operazione.\n{0}","The operation could not be completed.\n{0}","L'opération n'a pas pu être terminée.\n{0}","No se pudo completar la operación.\n{0}","Не удалось завершить операцию.\n{0}","无法完成操作。\n{0}","操作を完了できませんでした。\n{0}"}},
    };

    public static string x(string key, params object[] a)
    {
        string s = Rows[key][lang];
        return a.Length == 0 ? s : string.Format(s, a);
    }
}

class Problem : Exception { public Problem(string m) : base(m) { } }

/// <summary>Le operazioni vere e proprie, senza finestre.</summary>
static class Setup
{
    public const string List = "installati.txt";       // file messi dall'installer: si toglie solo questi
    static readonly Encoding Utf8 = new UTF8Encoding(false);
#if PROVA
    // compilazione di prova: registro e cartelle separati, non tocca l'installazione vera
    const string Reg = @"Software\SimpleTabsProva\";
    static string Place(Environment.SpecialFolder f)
    {
        string d = Path.Combine(Environment.GetEnvironmentVariable("DT_PROVA"), f.ToString());
        Directory.CreateDirectory(d); return d;
    }
#else
    const string Reg = @"Software\";
    static string Place(Environment.SpecialFolder f) { return Environment.GetFolderPath(f); }
#endif
    const string Run = Reg + @"Microsoft\Windows\CurrentVersion\Run";
    const string Approved = Reg + @"Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run";
    const string Un = Reg + @"Microsoft\Windows\CurrentVersion\Uninstall\SimpleTabs";

    public static string DefaultDir { get { return Path.Combine(Place(Environment.SpecialFolder.LocalApplicationData), "Programs", "SimpleTabs"); } }
    static string StartLink { get { return Path.Combine(Place(Environment.SpecialFolder.Programs), "SimpleTabs.lnk"); } }
    static string DeskLink { get { return Path.Combine(Place(Environment.SpecialFolder.DesktopDirectory), "SimpleTabs.lnk"); } }
    static string DataDir { get { return Path.Combine(Environment.GetEnvironmentVariable("APPDATA"), "SimpleTabs"); } }
    public static string Version { get { return FileVersionInfo.GetVersionInfo(Assembly.GetExecutingAssembly().Location).ProductVersion; } }

    static string Value(string key, string name)
    {
        using (var k = Registry.CurrentUser.OpenSubKey(key)) return k == null ? null : k.GetValue(name) as string;
    }

    /// <summary>Cartella di un'installazione precedente ancora presente, oppure null.</summary>
    public static string Installed()
    {
        string d = Value(Un, "InstallLocation");
        return d != null && File.Exists(Path.Combine(d, List)) ? d : null;
    }
    public static bool Autostart { get { return Value(Run, "SimpleTabs") != null || Value(Run, OldName) != null; } }

    // fino alla 1.1 il programma si chiamava DeskTabs: installando questa versione la si sostituisce
    const string OldName = "DeskTabs";
    const string OldUn = Reg + @"Microsoft\Windows\CurrentVersion\Uninstall\" + OldName;
    public static string OldInstalled()
    {
        string d = Value(OldUn, "InstallLocation");
        return d != null && File.Exists(Path.Combine(d, List)) ? d : null;
    }
    static void RemoveOld()
    {
        string d = OldInstalled();
        if (d != null)
        {
            foreach (string l in new[] { StartLink, DeskLink })
            {
                string old = Path.Combine(Path.GetDirectoryName(l), OldName + ".lnk");
                if (Owned(old, d)) Quiet(() => File.Delete(old));
            }
            Quiet(() => RemoveFiles(d));
            Quiet(() => Registry.CurrentUser.DeleteSubKeyTree(OldUn, false));
        }
        using (var k = Registry.CurrentUser.CreateSubKey(Run)) k.DeleteValue(OldName, false);
    }
    public static bool HasDeskLink { get { return File.Exists(DeskLink); } }

    /// <summary>La cartella scelta, sempre con una sottocartella SimpleTabs tutta sua.</summary>
    public static string Resolve(string text)
    {
        try
        {
            string d = Environment.ExpandEnvironmentVariables(text.Trim().Trim('"'));
            if (d.Length > 3 && Path.IsPathRooted(d) && (d[1] == ':' || d.StartsWith(@"\\")) || d.Length == 3 && d.EndsWith(@":\"))
            {
                d = Path.GetFullPath(d);
                if (d.Length > 3) d = d.TrimEnd('\\');
                if (!Path.GetFileName(d).Equals("SimpleTabs", StringComparison.OrdinalIgnoreCase)) d = Path.Combine(d, "SimpleTabs");
                if (Directory.Exists(d) && !File.Exists(Path.Combine(d, List)) && Directory.EnumerateFileSystemEntries(d).Any())
                    throw new Problem(T.x("busyDir", d));
                return d;
            }
        }
        catch (ArgumentException) { }
        catch (NotSupportedException) { }
        catch (PathTooLongException) { }
        throw new Problem(T.x("badDir", DefaultDir));
    }

    static bool Exists(string name)
    {
        EventWaitHandle h;
        if (!EventWaitHandle.TryOpenExisting(name, out h)) return false;
        h.Dispose(); return true;
    }

    /// <summary>Chiede a SimpleTabs di salvare e chiudersi. Non lo termina mai con la forza.</summary>
    public static void CloseApp()
    {
        foreach (string app in new[] { "SimpleTabs-", OldName + "-" }) CloseOne(@"Local\" + app + (Environment.GetEnvironmentVariable("USERNAME") ?? "user"));
    }

    static void CloseOne(string name)
    {
        if (!Exists(name)) return;
        for (int i = 0; Exists(name); i++)
        {
            EventWaitHandle h;
            if (i == 0 && EventWaitHandle.TryOpenExisting(name + ".esci", out h)) { h.Set(); h.Dispose(); }
            else if (i == 0 || i > 100) throw new Problem(T.x("close"));
            Thread.Sleep(100);
        }
        Thread.Sleep(200);
    }

    /// <summary>Un programma aperto si lascia spostare ma non aprire in scrittura: cosi' si scopre se e' ancora in uso.</summary>
    static void CheckFree(string dir, string name)
    {
        string exe = Path.Combine(dir, name);
        if (!File.Exists(exe)) return;
        for (int i = 0; ; i++)
            try { using (File.Open(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) return; }
            catch (IOException) { if (i == 20) throw new Problem(T.x("close")); Thread.Sleep(100); }
            catch (UnauthorizedAccessException) { if (i == 20) throw new Problem(T.x("close")); Thread.Sleep(100); }
    }

    static IEnumerable<string> Listed(string dir)
    {
        string f = Path.Combine(dir, List);
        if (!File.Exists(f)) return new string[0];
        // solo percorsi interni alla cartella, qualunque cosa ci sia scritto nel file
        return File.ReadAllLines(f, Utf8).Where(x => x.Length > 0 && !Path.IsPathRooted(x) && !x.Split('\\', '/').Contains("..")).ToArray();
    }

    static void MoveInto(string from, string to, string rel)
    {
        string dst = Path.Combine(to, rel);
        Directory.CreateDirectory(Path.GetDirectoryName(dst));
        File.Move(Path.Combine(from, rel), dst);
    }

    static void RemoveEmpty(string dir)
    {
        if (!Directory.Exists(dir)) return;
        foreach (string d in Directory.GetDirectories(dir))
            if ((File.GetAttributes(d) & FileAttributes.ReparsePoint) == 0) RemoveEmpty(d);
        if (!Directory.EnumerateFileSystemEntries(dir).Any()) Directory.Delete(dir);
    }

    public static Stream Payload { get { return Assembly.GetExecutingAssembly().GetManifestResourceStream("programma.zip"); } }

    public static void Install(string dir, bool autostart, bool desktop, Action<int> progress)
    {
        CloseApp(); CheckFree(dir, "SimpleTabs.exe");
        if (OldInstalled() != null) CheckFree(OldInstalled(), OldName + ".exe");
        string tag = Guid.NewGuid().ToString("N").Substring(0, 8);
        string fresh = dir + ".nuova-" + tag, old = dir + ".prima-" + tag;
        var added = new List<string>(); var saved = new List<string>();
        try
        {
            // 1. tutto in una cartella a parte: se manca spazio, l'installazione attuale resta intatta
            var files = new List<string>();
            Directory.CreateDirectory(fresh);
            using (var zip = new ZipArchive(Payload, ZipArchiveMode.Read))
            {
                long total = zip.Entries.Sum(e => e.Length), done = 0;
                foreach (var e in zip.Entries)
                {
                    string rel = e.FullName.Replace('/', '\\'), dst = Path.Combine(fresh, rel);
                    Directory.CreateDirectory(Path.GetDirectoryName(dst));
                    e.ExtractToFile(dst);
                    files.Add(rel); done += e.Length;
                    progress((int)(done * 90 / Math.Max(1, total)));
                }
            }
            files.Add(List);
            File.WriteAllLines(Path.Combine(fresh, List), files, Utf8);
            // 2. scambio, annullabile
            foreach (string rel in Listed(dir))
                if (File.Exists(Path.Combine(dir, rel))) { MoveInto(dir, old, rel); saved.Add(rel); }
            foreach (string rel in files) { MoveInto(fresh, dir, rel); added.Add(rel); }
        }
        catch
        {
            foreach (string rel in added) Quiet(() => File.Delete(Path.Combine(dir, rel)));
            foreach (string rel in saved) Quiet(() => MoveInto(old, dir, rel));
            Quiet(() => RemoveEmpty(old)); Quiet(() => RemoveEmpty(dir));
            Quiet(() => Directory.Delete(fresh, true));
            throw;
        }
        Quiet(() => Directory.Delete(fresh, true));
        if (Directory.Exists(old)) Quiet(() => Directory.Delete(old, true));
        RemoveEmpty(dir);
        progress(95);

        // 3. collegamenti, avvio automatico, elenco delle app di Windows
        string prev = Installed();
        Link(StartLink, dir);
        if (desktop) Link(DeskLink, dir); else if (Owned(DeskLink, prev ?? dir)) Quiet(() => File.Delete(DeskLink));
        SetAutostart(dir, autostart);
        using (var k = Registry.CurrentUser.CreateSubKey(Un))
        {
            string un = Path.Combine(dir, "Disinstalla.exe");
            k.SetValue("DisplayName", "SimpleTabs");
            k.SetValue("DisplayVersion", Version);
            k.SetValue("DisplayIcon", Path.Combine(dir, "SimpleTabs.ico"));
            k.SetValue("Publisher", "SimpleTabs");
            k.SetValue("InstallLocation", dir);
            k.SetValue("UninstallString", "\"" + un + "\"");
            k.SetValue("QuietUninstallString", "\"" + un + "\" /S");
            k.SetValue("EstimatedSize", (int)(Listed(dir).Sum(x => new FileInfo(Path.Combine(dir, x)).Length) / 1024), RegistryValueKind.DWord);
            k.SetValue("NoModify", 1, RegistryValueKind.DWord); k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
        }
        if (prev != null && !prev.Equals(dir, StringComparison.OrdinalIgnoreCase)) Quiet(() => RemoveFiles(prev));   // spostata altrove
        RemoveOld();
        progress(100);
    }

    static string Command(string dir) { return "\"" + Path.Combine(dir, "SimpleTabs.exe") + "\" \"" + Path.Combine(dir, "avvia.py") + "\""; }

    static void SetAutostart(string dir, bool on)
    {
        using (var k = Registry.CurrentUser.CreateSubKey(Run))
            if (on) k.SetValue("SimpleTabs", Command(dir)); else k.DeleteValue("SimpleTabs", false);
        using (var k = Registry.CurrentUser.OpenSubKey(Approved, true))      // spento in passato da Gestione attivita'
            if (k != null) k.DeleteValue("SimpleTabs", false);
    }

    public static void Start(string dir)
    {
        Process.Start(new ProcessStartInfo(Path.Combine(dir, "SimpleTabs.exe"), "\"" + Path.Combine(dir, "avvia.py") + "\"") { UseShellExecute = false, WorkingDirectory = dir });
    }

    static void RemoveFiles(string dir)
    {
        var files = Listed(dir).Where(x => x != List).ToList();
        foreach (string rel in files) File.Delete(Path.Combine(dir, rel));
        File.Delete(Path.Combine(dir, List));       // per ultimo: se qualcosa va storto si puo' riprovare
        RemoveEmpty(dir);
    }

    public static void Uninstall(string dir, bool data)
    {
        if (!File.Exists(Path.Combine(dir, List))) throw new Problem(T.x("failed", dir));
        CloseApp(); CheckFree(dir, "SimpleTabs.exe");
        RemoveFiles(dir);
        foreach (string l in new[] { StartLink, DeskLink }) if (Owned(l, dir)) Quiet(() => File.Delete(l));
        string run = Value(Run, "SimpleTabs");
        if (run != null && run.StartsWith("\"" + dir + "\\", StringComparison.OrdinalIgnoreCase)) SetAutostart(dir, false);
        Registry.CurrentUser.DeleteSubKeyTree(Un, false);
        if (data && Directory.Exists(DataDir))
            Microsoft.VisualBasic.FileIO.FileSystem.DeleteDirectory(DataDir, Microsoft.VisualBasic.FileIO.UIOption.OnlyErrorDialogs, Microsoft.VisualBasic.FileIO.RecycleOption.SendToRecycleBin);
    }

    public static void Quiet(Action a) { try { a(); } catch (Exception) { } }

    // ---- collegamenti (interfaccia di Windows, corretta anche con percorsi cinesi o russi)
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class ShellLink { }
    [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
    interface IShellLinkW
    {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int n, IntPtr fd, uint flags);
        void GetIDList(out IntPtr p); void SetIDList(IntPtr p);
        void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetHotkey(out short k); void SetHotkey(short k);
        void GetShowCmd(out int c); void SetShowCmd(int c);
        void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, out int i); void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, uint r); void Resolve(IntPtr h, uint f); void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
    }

    static void Link(string file, string dir)
    {
        var l = (IShellLinkW)new ShellLink();
        l.SetPath(Path.Combine(dir, "SimpleTabs.exe"));
        l.SetArguments("\"" + Path.Combine(dir, "avvia.py") + "\"");
        l.SetWorkingDirectory(dir);
        l.SetIconLocation(Path.Combine(dir, "SimpleTabs.ico"), 0);
        l.SetDescription("SimpleTabs");
        ((System.Runtime.InteropServices.ComTypes.IPersistFile)l).Save(file, true);
    }

    static bool Owned(string file, string dir)
    {
        if (!File.Exists(file)) return false;
        try
        {
            var l = (IShellLinkW)new ShellLink(); var s = new StringBuilder(1024);
            ((System.Runtime.InteropServices.ComTypes.IPersistFile)l).Load(file, 0);
            l.GetPath(s, s.Capacity, IntPtr.Zero, 4);
            return s.ToString().StartsWith(dir + "\\", StringComparison.OrdinalIgnoreCase);
        }
        catch (COMException) { return false; }
    }
}

// ------------------------------------------------------------------ aspetto
static class Look
{
    public static readonly Color Back = Color.FromArgb(11, 13, 18), Field = Color.FromArgb(23, 28, 39), Edge = Color.FromArgb(46, 54, 71),
        Text = Color.FromArgb(230, 232, 238), Dim = Color.FromArgb(150, 158, 174), Red = Color.FromArgb(255, 42, 79), Cyan = Color.FromArgb(0, 229, 255);
}

class FlatBtn : Button
{
    public bool Primary; bool hot;
    public FlatBtn() { SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true); }
    protected override void OnMouseEnter(EventArgs e) { hot = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { hot = false; Invalidate(); base.OnMouseLeave(e); }
    protected override void OnPaint(PaintEventArgs e)
    {
        var r = new Rectangle(0, 0, Width - 1, Height - 1);
        using (var b = new SolidBrush(hot && Enabled ? Look.Edge : Look.Field)) e.Graphics.FillRectangle(b, r);
        using (var p = new Pen(Primary ? Look.Red : Focused && ShowFocusCues ? Look.Cyan : Look.Edge)) e.Graphics.DrawRectangle(p, r);
        if (Primary && Focused && ShowFocusCues) { r.Inflate(-3, -3); using (var p = new Pen(Look.Cyan)) e.Graphics.DrawRectangle(p, r); }
        TextRenderer.DrawText(e.Graphics, Text, Font, ClientRectangle, Enabled ? Look.Text : Look.Dim, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter);
    }
}

/// <summary>Una delle due risposte: riquadro intero cliccabile, bordo acceso se scelta.</summary>
class Answer : RadioButton
{
    public Answer() { SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true); AutoSize = false; }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias; float s = g.DpiX / 96;
        g.Clear(Checked ? Look.Field : Look.Back);
        using (var p = new Pen(Checked ? Look.Cyan : Look.Edge, Checked ? 2 * s : s)) g.DrawRectangle(p, s, s, Width - 2 * s - 1, Height - 2 * s - 1);
        float d = 14 * s, y = (Height - d) / 2, x = 14 * s;
        using (var p = new Pen(Checked ? Look.Cyan : Look.Dim, 1.5f * s)) g.DrawEllipse(p, x, y, d, d);
        if (Checked) using (var b = new SolidBrush(Look.Cyan)) g.FillEllipse(b, x + 4 * s, y + 4 * s, d - 8 * s, d - 8 * s);
        int left = (int)(38 * s); var tr = new Rectangle(left, 0, Width - left - (int)(6 * s), Height);
        TextRenderer.DrawText(g, Text, Font, tr, Look.Text, TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.EndEllipsis);
        if (Focused && ShowFocusCues) ControlPaint.DrawFocusRectangle(g, Rectangle.Inflate(ClientRectangle, -5, -5), Look.Text, Look.Back);
    }
}

class Check : CheckBox
{
    public Check() { SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true); AutoSize = false; }
    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics; float s = g.DpiX / 96; g.Clear(Look.Back); g.SmoothingMode = SmoothingMode.AntiAlias;
        float d = 15 * s, y = (Height - d) / 2;
        if (Checked) using (var b = new SolidBrush(Look.Cyan)) g.FillRectangle(b, 1, y, d, d);
        using (var p = new Pen(Checked ? Look.Cyan : Look.Dim, 1.3f * s)) g.DrawRectangle(p, 1, y, d, d);
        if (Checked) using (var p = new Pen(Look.Back, 2 * s)) g.DrawLines(p, new[] { new PointF(1 + 3.5f * s, y + 7.5f * s), new PointF(1 + 6.5f * s, y + 10.5f * s), new PointF(1 + 11.5f * s, y + 4.5f * s) });
        int left = (int)(25 * s); var tr = new Rectangle(left, 0, Width - left, Height);
        TextRenderer.DrawText(g, Text, Font, tr, Look.Text, TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.WordBreak);
        if (Focused && ShowFocusCues) ControlPaint.DrawFocusRectangle(g, new Rectangle(left - 3, 1, Width - left + 2, Height - 2), Look.Text, Look.Back);
    }
}

class Bar : Control
{
    int v; public int Value { get { return v; } set { v = value; Invalidate(); } }
    public Bar() { DoubleBuffered = true; }
    protected override void OnPaint(PaintEventArgs e)
    {
        e.Graphics.Clear(Look.Field);
        int w = Width * v / 100;
        if (w > 0) using (var b = new LinearGradientBrush(new Rectangle(0, 0, Width, Height), Look.Red, Look.Cyan, 0f)) e.Graphics.FillRectangle(b, 0, 0, w, Height);
    }
}

// ------------------------------------------------------------------ finestra
class Wizard : Form
{
    const int W = 540, M = 28;
    readonly bool remove; readonly string removeDir;
    readonly Panel ask = new Panel(), work = new Panel(), end = new Panel();
    readonly Label title = new Label(), sub = new Label(), endInfo = new Label();
    readonly TextBox dir = new TextBox();
    readonly Answer yes = new Answer(), no = new Answer();
    readonly Check desk = new Check(), data = new Check(), open = new Check();
    readonly FlatBtn go = new FlatBtn { Primary = true }, cancel = new FlatBtn();
    readonly Bar bar = new Bar();
    bool busy, finished; string target;

    public Wizard(string uninstallDir)
    {
        remove = uninstallDir != null; removeDir = uninstallDir;
        string prev = remove ? null : Setup.Installed(); bool up = prev != null, had = up || !remove && Setup.OldInstalled() != null;
        SuspendLayout();
        AutoScaleDimensions = new SizeF(96, 96); AutoScaleMode = AutoScaleMode.Dpi;
        Text = T.x(remove ? "unTitle" : up ? "titleUp" : "title");
        Icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
        BackColor = Look.Back; ForeColor = Look.Text; Font = new Font("Segoe UI", 9.75f);
        FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen;
        int body = remove ? 100 : 268, H = 100 + body + 72;
        ClientSize = new Size(W, H);

        var pic = new PictureBox { Bounds = new Rectangle(M, 24, 52, 52), SizeMode = PictureBoxSizeMode.Zoom, BackColor = Look.Back };
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("logo.png")) pic.Image = Image.FromStream(new MemoryStream(Read(s)));
        Put(this, title, Text, 94, 22, W - 94 - M, 32); title.Font = new Font("Segoe UI Semibold", 15f);
        Put(this, sub, remove ? T.x("unSub") : T.x(had ? "subUp" : "sub", Setup.Version), 95, 54, W - 95 - M, 22, Look.Dim);
        Controls.Add(pic);
        foreach (var p in new[] { ask, work, end }) { p.Bounds = new Rectangle(0, 100, W, body); p.BackColor = Look.Back; p.Visible = p == ask; Controls.Add(p); }

        if (remove)
        {
            data.Text = T.x("data"); data.Bounds = new Rectangle(M, 2, W - 2 * M, 40); ask.Controls.Add(data);
            Put(ask, new Label(), T.x("dataHint"), M + 25, 44, W - 2 * M - 25, 22, Look.Dim);
        }
        else
        {
            Put(ask, new Label(), T.x("folder"), M, 0, W - 2 * M, 22, Look.Dim);
            var box = new Panel { Bounds = new Rectangle(M, 24, W - 2 * M - 112, 32), BackColor = Look.Field };
            dir.BorderStyle = BorderStyle.None; dir.BackColor = Look.Field; dir.ForeColor = Look.Text; dir.Bounds = new Rectangle(10, 7, box.Width - 20, 20);
            dir.Text = prev ?? Setup.DefaultDir; dir.AccessibleName = T.x("folder"); box.Controls.Add(dir); ask.Controls.Add(box);
            var br = new FlatBtn { Text = T.x("browse"), Bounds = new Rectangle(W - M - 102, 24, 102, 32) }; br.Click += Browse; ask.Controls.Add(br);
            Put(ask, new Label(), T.x("auto"), M, 78, W - 2 * M, 24).Font = new Font("Segoe UI Semibold", 11f);
            int w = (W - 2 * M - 12) / 2;
            yes.Text = T.x("yes"); yes.Bounds = new Rectangle(M, 110, w, 48); no.Text = T.x("no"); no.Bounds = new Rectangle(M + w + 12, 110, w, 48);
            bool on = !had || Setup.Autostart; yes.Checked = on; no.Checked = !on;
            yes.AccessibleDescription = no.AccessibleDescription = T.x("auto");
            ask.Controls.Add(yes); ask.Controls.Add(no);
            Put(ask, new Label(), T.x("autoHint"), M, 166, W - 2 * M, 22, Look.Dim);
            desk.Text = T.x("desk"); desk.Bounds = new Rectangle(M, 208, W - 2 * M, 28); desk.Checked = !up || Setup.HasDeskLink; ask.Controls.Add(desk);
        }
        bar.Bounds = new Rectangle(M, 24, W - 2 * M, 6); work.Controls.Add(bar);
        Put(end, endInfo, T.x("doneHint"), M, 4, W - 2 * M, 44);
        open.Text = T.x("open"); open.Checked = true; open.Bounds = new Rectangle(M, 56, W - 2 * M, 28); open.Visible = !remove; end.Controls.Add(open);

        go.Text = T.x(remove ? "uninstall" : up ? "update" : "install"); go.Bounds = new Rectangle(W - M - 130, H - 54, 130, 34); go.Click += Go;
        cancel.Text = T.x("cancel"); cancel.Bounds = new Rectangle(W - M - 130 - 12 - 110, H - 54, 110, 34); cancel.Click += delegate { Close(); };
        Controls.Add(go); Controls.Add(cancel);
        AcceptButton = go; CancelButton = cancel; ActiveControl = go;
        ResumeLayout(false); PerformAutoScale();
    }

    static byte[] Read(Stream s) { var m = new MemoryStream(); s.CopyTo(m); return m.ToArray(); }

    static Label Put(Control parent, Label l, string text, int x, int y, int w, int h, Color? c = null)
    {
        l.Text = text; l.Bounds = new Rectangle(x, y, w, h); l.ForeColor = c ?? Look.Text; l.UseMnemonic = false; l.AutoEllipsis = true;
        parent.Controls.Add(l); return l;
    }

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        int on = 1; Setup.Quiet(() => DwmSetWindowAttribute(Handle, 20, ref on, 4));     // barra del titolo scura
    }

    void Browse(object s, EventArgs e)
    {
        using (var d = new FolderBrowserDialog { Description = T.x("folder") })
            if (d.ShowDialog(this) == DialogResult.OK)
                dir.Text = Path.GetFileName(d.SelectedPath).Equals("SimpleTabs", StringComparison.OrdinalIgnoreCase) ? d.SelectedPath : Path.Combine(d.SelectedPath, "SimpleTabs");
    }

    void Show(Panel p) { ask.Visible = p == ask; work.Visible = p == work; end.Visible = p == end; }

    void Go(object s, EventArgs e)
    {
        if (finished)
        {
            if (!remove && open.Checked) Setup.Quiet(() => Setup.Start(target));
            Close(); return;
        }
        if (!remove)
            try { target = Setup.Resolve(dir.Text); dir.Text = target; }
            catch (Exception x) { Complain(x); dir.Focus(); return; }
        string before = title.Text; bool auto = yes.Checked, link = desk.Checked, wipe = data.Checked;
        title.Text = T.x(remove ? "removing" : "working"); busy = true; go.Enabled = cancel.Enabled = false; Show(work);
        var w = new BackgroundWorker { WorkerReportsProgress = true };
        w.DoWork += delegate { if (remove) Setup.Uninstall(removeDir, wipe); else Setup.Install(target, auto, link, w.ReportProgress); };
        w.ProgressChanged += (_, a) => bar.Value = a.ProgressPercentage;
        w.RunWorkerCompleted += (_, a) =>
        {
            busy = false; go.Enabled = cancel.Enabled = true;
            if (a.Error != null) { title.Text = before; Show(ask); Complain(a.Error); return; }
            Finished(wipe);
        };
        w.RunWorkerAsync();
    }

    public void Finished(bool wipe)
    {
        finished = true; title.Text = T.x(remove ? "unDone" : "done"); sub.Text = remove ? "" : target;
        if (remove) endInfo.Text = T.x(wipe ? "binned" : "kept");
        cancel.Visible = false; go.Text = T.x("finish"); Show(end); go.Focus();
    }

    void Complain(Exception x)
    {
        MessageBox.Show(this, x is Problem ? x.Message : T.x("failed", x.Message), Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
    }

    protected override void OnFormClosing(FormClosingEventArgs e) { if (busy) e.Cancel = true; base.OnFormClosing(e); }
#if PROVA
    public void Photo(string file)
    {
        StartPosition = FormStartPosition.Manual; Location = new Point(-5000, 0); ShowInTaskbar = false; Show(); target = Setup.DefaultDir;
        foreach (string n in new[] { "1", "2" })
        {
            Application.DoEvents();
            foreach (Control c in All(this))
                if (c is Label && c.Visible && c.Text != "")
                {
                    var z = TextRenderer.MeasureText(c.Text, c.Font, new Size(c.Width, 9999), TextFormatFlags.WordBreak);
                    if (z.Height > c.Height || z.Width > c.Width + 2) Console.WriteLine("TAGLIATO " + z + " in " + c.Size + ": " + c.Text);
                }
                else if (c is ButtonBase && c.Visible)
                {
                    float k = c.CreateGraphics().DpiX / 96; int room = c.Width - (int)((c is Answer ? 46 : c is Check ? 25 : 12) * k);
                    var z = TextRenderer.MeasureText(c.Text, c.Font, new Size(room, 9999), c is Check ? TextFormatFlags.WordBreak : 0);
                    if (z.Width > room + 2 || z.Height > c.Height) Console.WriteLine("TAGLIATO bottone " + z + " in " + room + "x" + c.Height + ": " + c.Text);
                }
            using (var b = new Bitmap(Width, Height)) { DrawToBitmap(b, new Rectangle(0, 0, Width, Height)); b.Save(file + n + ".png"); }
            Finished(false);
        }
    }
    static IEnumerable<Control> All(Control c) { return c.Controls.Cast<Control>().SelectMany(x => new[] { x }.Concat(All(x))); }
#endif
}

static class Program
{
    static string Arg(string[] a, string name)
    {
        string p = "/" + name + "=", x = a.FirstOrDefault(s => s.StartsWith(p, StringComparison.OrdinalIgnoreCase));
        return x == null ? null : x.Substring(p.Length);
    }

    [STAThread]
    static int Main(string[] a)
    {
        T.Use(Arg(a, "lingua") ?? CultureInfo.CurrentUICulture.TwoLetterISOLanguageName);
        bool quiet = a.Any(s => s.Equals("/S", StringComparison.OrdinalIgnoreCase));
        bool install; using (var s = Setup.Payload) install = s != null;
        string me = Assembly.GetExecutingAssembly().Location, dir = Arg(a, "rimuovi");
        try
        {
            if (!install && dir == null)
            {
                // un programma aperto non puo' cancellare se stesso: continua da una copia temporanea
                string tmp = Path.Combine(Path.GetTempPath(), "SimpleTabs-" + Guid.NewGuid().ToString("N").Substring(0, 8));
                Directory.CreateDirectory(tmp); string copy = Path.Combine(tmp, "Disinstalla.exe"); File.Copy(me, copy);
                var p = Process.Start(new ProcessStartInfo(copy, "\"/rimuovi=" + Path.GetDirectoryName(me) + "\" /attendi=" + Process.GetCurrentProcess().Id
                    + string.Concat(a.Select(s => " \"" + s + "\""))) { UseShellExecute = false, WorkingDirectory = Path.GetTempPath() });
                return 0;
            }
            string wait = Arg(a, "attendi");
            if (wait != null) Setup.Quiet(() => Process.GetProcessById(int.Parse(wait)).WaitForExit(10000));
            Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
#if PROVA
            if (Arg(a, "foto") != null) { new Wizard(install ? null : dir).Photo(Arg(a, "foto")); return 0; }
#endif
            if (!quiet) Application.Run(new Wizard(install ? null : dir));
            else if (!install) Setup.Uninstall(dir, Arg(a, "dati") == "si");
            else
            {
                string prev = Setup.Installed(), auto = Arg(a, "avvio");
                Setup.Install(Setup.Resolve(Arg(a, "cartella") ?? prev ?? Setup.DefaultDir), auto == null ? (prev ?? Setup.OldInstalled()) != null && Setup.Autostart : auto == "si", Arg(a, "desktop") != "no", delegate { });
            }
        }
        catch (Exception x)
        {
            if (quiet) { Console.Error.WriteLine(x.Message); return 1; }
            MessageBox.Show(x is Problem ? x.Message : T.x("failed", x.Message), "SimpleTabs", MessageBoxButtons.OK, MessageBoxIcon.Warning); return 1;
        }
        finally
        {
            if (!install && dir != null)        // toglie la copia temporanea appena chiusa
                Setup.Quiet(() => Process.Start(new ProcessStartInfo("cmd.exe", "/c ping -n 3 127.0.0.1 >nul & del \"" + me + "\" & rmdir \"" + Path.GetDirectoryName(me) + "\"") { UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = Path.GetTempPath() }));
        }
        return 0;
    }
}
