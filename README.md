# SimpleTabs

A light desktop organizer for Windows: tabbed containers with animated RGB borders for your files, apps and websites.
Your files are never moved: a container only holds shortcuts to them.

**To use it**, download `SimpleTabs_Setup.exe` from the [latest release](https://github.com/Sam3D2122/SimpleTabs/releases/latest) and open it.

Available in 7 languages: English, Italian, French, Spanish, Russian, Simplified Chinese and Japanese.

## Install and uninstall
Open **SimpleTabs_Setup.exe**. It asks where to install SimpleTabs, **whether to start it when the PC turns on**, and whether to
create a desktop icon. No Python or administrator rights needed. For 64-bit Windows 10 and 11 (so far tested on Windows 11 only).
- **Update**: open the new SimpleTabs_Setup.exe. It closes SimpleTabs, updates it and leaves your containers as they are.
- **Uninstall**: Windows Settings > Apps > SimpleTabs. Your files are not touched; you choose whether to remove your containers too.
- The installer is not digitally signed, so Windows may show a warning.

## Containers and tabs
| What you want to do | How |
|---|---|
| Move a container | drag its title bar; with several tabs, use the dots on the left |
| Resize | drag any edge or corner |
| Merge into tabs | drag a container onto another one's bar |
| Detach a tab | drag it off the bar |
| Reorder tabs | drag them along the bar |
| Switch tab | click, mouse wheel over the bar, or Ctrl+Tab |
| New tab | + or Ctrl+T |
| Rename | double-click the name or press F2 (Esc cancels) |
| Collapse | the arrow on the right of the bar |
| Don't snap to edges | hold Shift while moving |

## Icons
| What you want to do | How |
|---|---|
| Add | drag in files or folders, press Ctrl+V, or right-click and choose one of the Add options |
| Create a shortcut | double-click an empty area, press Ctrl+L, or right-click > New shortcut… |
| Add installed apps | right-click > Add apps…, or App… in the New shortcut window |
| Change an icon | right-click the icon > Change icon…: an image, an app's icon, letters or emoji |
| Save a website | drag the link from your browser, or copy it and press Ctrl+V |
| Rename a shortcut created here | right-click the icon > Rename shortcut… |
| Reorder | drag the icon: a line shows where it will land |
| Move to another container | drag it there (Ctrl = copy the shortcut) or right-click > Move to |
| Search | start typing; Enter opens the first result, Esc closes |
| Remove | Delete. Shortcuts created by SimpleTabs are also deleted from its `collegamenti` folder; your own files are not |
| Undo | Ctrl+Z |

## Search from anywhere
Press **Ctrl+Alt+F** in any program, type a few letters and press Enter. It searches every container, including those in other
profiles, and ignores accents. Ctrl+Enter shows the file in its folder, Esc closes.
To change or turn off the shortcut: menu of the icon near the clock > Shortcut keys….

## Containers that fill themselves
Right-click a container > **Fill automatically…**: choose where from (Desktop, Downloads or another folder) and which files, by
type or by name. Matching files, including new ones, show up on their own but **stay where they are**: their icons are still on the
desktop. A file you remove by hand does not come back; a deleted file also disappears from the container. If two rules match the
same file, the one by name wins.

## Hide and recall containers
- **Double-click an empty spot on the desktop** to hide them, and again to show them. You can turn this off from the menu of the
  icon near the clock.
- **Ctrl+Alt+D** brings them in front of other windows. They go back with the same keys, with Esc, or when you use another
  window. Change it under Shortcut keys…, in the same menu.

## Containers linked to a folder
Right-click > **Container from a folder…**, or right-click a folder > Show as container.
The contents update by themselves. It is read-only: SimpleTabs does not move, copy or delete the files.

## Profiles
Each profile has its own containers (for example Work and Gaming). Create and switch them from the manager window, from the menu
of the icon near the clock, or with **Ctrl+Alt+F1…F9**. To move a container: right-click > Move to profile.

## Manager and appearance
- Click the icon near the clock to open the manager window. Double-click it to show or hide everything.
- **Appearance…** (right-click a container): color, transparency from 0 to 1, icon size.
- **Theme…**: Neon or Classic, colors, RGB borders, glow.
- **Language**: choose it in the manager window or from the menu of the icon near the clock; it changes at once. On first run it
  follows the Windows language.
- RGB borders pause by themselves when a container is covered by other windows or the PC has been idle for 3 minutes.
  To use even less power: **Theme…** > untick "Animated RGB borders".
- If animation effects are turned off in Windows, the RGB borders stay still.

## Saving
Everything is saved automatically in `%APPDATA%\SimpleTabs\layout.json` and restored at every start.
The `backup` folder keeps up to 15 previous versions (icon menu > Restore from backup…).
Shortcuts created by SimpleTabs are normal files in the `collegamenti` folder; icons you choose are copied to `icone`.
Unexpected errors are logged in `simpletabs.log`, in the same folder.

## For developers
You need 64-bit Windows 10 or 11, Python 3.14 and PySide6 (`pip install pyside6`). Code comments and script names are in Italian.
- `python test_simpletabs.py` runs the tests on temporary data.
- `python crea_autonoma.py` builds the standalone `SimpleTabs` folder. Your data in `%APPDATA%` is not touched.
- `python crea_installer.py` then builds `SimpleTabs_Setup.exe`, using the C# compiler already included in Windows.
- Translations are in `lingue.py`: one row per text, one column per language. The tests report missing ones.

## License
SimpleTabs is free software under the [GPL v3](LICENSE), with no warranty. The installer includes Python (PSF license) and
Qt/PySide6 (LGPL v3). The code is original; some behaviors are inspired by other desktop organizers.
