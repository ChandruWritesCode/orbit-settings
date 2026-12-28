# User guide

## Before opening Orbit

Orbit edits an existing Caelestia desktop. It does not install a compositor, replace GNOME, set up a display manager or create a login session. Use an unlocked desktop under your own account. Keep a separate backup of your shell and Hyprland files before trying the full editor. Do not run Orbit with sudo.

The reference build uses Python 3.15, PyQt6 6.12, Fedora 45 and the Caelestia 2.5 configuration format. The project uses conventional paths under `~/.config` and `~/.local`. A custom XDG configuration layout, an immutable system configuration or symlink-managed dotfiles may require adaptations.

### Dependencies

| Purpose | Requirements |
|---|---|
| Basic GUI | Python 3, PyQt6 Core, Gui and Widgets. Use the system Python if PyQt6 is installed by your package manager. |
| Full editor | Lua-based Caelestia dotfiles, Hyprland with `--verify-config`, hyprctl for live operations and libxkbcommon for named keys. |
| App shortcuts | PyGObject with Gio, gtk-launch, desktop entries and xdg-open. |
| Shell actions | Caelestia CLI, Quickshell (`qs`) and a working user session bus. |
| Video and colour tools | ffmpeg, ffprobe, mpv for preview, NumPy for the optional sample, Pillow, materialyoucolor and the compatible caelestia Python module. |
| Editing QML | Qt 6 qmlcachegen. Some overview operations also need qmlformat. |
| Device buttons | wlr-randr, brightnessctl, tlpctl, pavucontrol and an appropriate hardware or service configuration. |
| Optional integrations | See [module matrix](MODULES.md). |

See [Linux installation](../README.md#install-on-linux) for Arch, Fedora and Debian-family commands. To check your interpreter, run `python3 -c 'from PyQt6 import QtCore, QtGui, QtWidgets'`.

Orbit looks in Qt’s reported directories, standard Qt 6 folders (including Arch, Fedora and multiarch paths), then PATH. For a custom Qt installation, set `ORBIT_QMLCACHEGEN` and `ORBIT_QMLFORMAT` to the full executable paths in the environment used to launch Orbit. Missing tools leave basic JSON editing available. Keep the checkout together when running optional integration scripts so they can import `orbit_platform.py`.

The package installation uses administrative privileges. Run every Orbit command as your normal user. Package names and optional dependency availability vary by distribution.

### Configuration detection

The normal entry point is `python3 orbit.py` from the project directory. The launcher and source both expect a JSON object at `~/.config/caelestia/shell.json`. If it does not exist, first save a setting in Caelestia. Alternatively, this creates an empty object only if the file is absent.

```bash
python3 -c 'from pathlib import Path; p=Path.home()/".config/caelestia/shell.json"; p.parent.mkdir(parents=True, exist_ok=True); p.open("x").write("{}\n")'
```

A pre-existing file causes that command to stop. Never replace an existing JSON configuration with an empty object.

Full mode also expects these paths under `~/.config`.

- `caelestia/hypr-user.lua` and `caelestia/hypr-vars.lua`
- `hypr/hyprland.lua` and `hypr/variables.lua`
- `hypr/hyprland/keybinds.lua` and `hypr/hyprland/gestures.lua`

If any are absent, Orbit opens in shell-only mode. Use `--shell-only` explicitly for another compositor or a custom dotfile layout. A complete path list does not guarantee compatible Lua. Full mode assumes trusted local files and their expected structure.

## Installation

Close existing Orbit windows. Follow the [Linux installation steps](../README.md#install-on-linux). Run these commands inside the source directory as your desktop user.

| Command | Effect |
|---|---|
| `python3 install.py --check` | Open the editor offscreen and verify that an unchanged configuration renders identically. |
| `python3 install.py --open` | Check compatibility, back up any existing app, install and open Studio. Omit `--open` to install without launching. |
| `python3 install.py --undo` | Restore the previous app files from the latest intact installation backup. |
| `python3 orbit.py --shell-only` | Open JSON-only controls without installing. |
| `python3 orbit.py --presets` | Open the suggested profile. |
| `python3 orbit.py --shortcuts` | Open Shortcuts when full mode is available. |

The installer writes Python modules, presets, reference data, documentation, licence and an icon under `~/.local/share/orbit-settings/`. The launcher lives at `~/.local/share/applications/orbit-settings.desktop`. Installation history lives under `~/.local/state/orbit-settings/install-history/`. The installer leaves shell preferences untouched. Legacy `orbit.py --install` bypasses this backup system and can create an overview file. Prefer `install.py`.

## Everyday use

- **Presets** opens the suggested profile. [Review the original setup](PRESET.md) before selecting Windows, Shortcuts or input changes.
- **Search** accepts action names, configuration keys and key combinations. Ctrl+F focuses search. Ctrl+S applies pending edits.
- **Apply** saves staged changes after checks. **Discard** clears the draft. **Reload** rereads disk after confirming the loss of unsaved changes. Use Reload if another editor changed a file.
- **Immediate actions** can change the running desktop independently of Apply. They include setting a palette or wallpaper, updating the profile image, restarting the shell, invoking widget controls and changing brightness, display mode or power profile. Discard does not reverse these.
- **Images & GIFs** previews animation in the session menu and dashboard media player. Empty notification illustrations and the profile picture use a still frame. Choosing a profile picture separately replaces `~/.face` after confirmation. Save personal GIFs outside this project.
- **Windows** controls the layout and column sizes. Select scrolling explicitly to use scrolling options. The normal Hyprland layout and Orbit's custom finger-following code are separate. The preset cannot supply missing gesture handlers.
- **Display & power** contains hardware-specific controls. The existing display test targets eDP-1 and offers a 15-second confirmation. Its brightness buttons target intel_backlight. Do not use these actions for a different output. If TLP is absent, leave its buttons alone.

### Desktop actions

- [Workspace motion](DESKTOP.md#overview) changes how the overview presents windows. **Scrolling** controls how tiled windows move within a workspace. **Gestures** assigns swipe actions. Changing an overview layout leaves your gesture assignments alone.
- [Screen Time](DESKTOP.md#private-screen-time) adds a dashboard summary and a detailed tab. Use **Export usage history** to keep a private copy of the current seven-day window.
- [Live wallpaper](DESKTOP.md#live-wallpaper) uses a local video cache. Keep source videos and exports outside your checkout.

### Example shortcut

1. Open **Shortcuts → Add shortcut**.
2. Choose **Launch an app**, select Obsidian and record Super+O. A typed combination also works.
3. Check the conflict message. Resolve a collision by editing the owner or choosing a different key.
4. Save the shortcut, click **Apply** and test it from your Hyprland session.

The same editor supports files, folders, websites, shell commands, workspace actions and desktop actions. Review shell commands before saving. They run when the binding fires and may be stored in local snapshots. Never enter secrets. Workspace modifiers cover 1 through 9 and 0 together. Plain-text rows are reference entries. The live list requires a working Hyprland socket.

## Backups and recovery

1. Before major changes open **Backups → Save restore point**. This records all detected supported modules. Automatic snapshots contain the base files and changed modules.
2. After a bad edit, use **Discard** if changes are pending. Otherwise select a dated restore point under **Backups**. Confirm and reload the shell when indicated.
3. Restore in the same mode that created the snapshot. A missing optional module may need to be reinstalled at the matching version first.
4. If the GUI cannot open, use a terminal or another desktop session. Review `~/.local/state/orbit-settings/history/` and compare files before copying. The map is in [Architecture](ARCHITECTURE.md). Save the broken version separately before replacing any file. Check the restored JSON with `python3 -m json.tool ~/.config/caelestia/shell.json >/dev/null`. For trusted Lua, use `Hyprland --verify-config -c ~/.config/hypr/hyprland.lua` before a reload.

Profile images have a separate `asset-backups` directory when a prior image existed. Wallpaper and colour installers have separate backup directories and undo options. External actions, application installations and live hardware changes are outside settings history.

## Troubleshooting

| Symptom | Check |
|---|---|
| Overview opens with the old layout | Apply a style and reopen the overview. Custom five-style files retain their own animation code. See [updating an existing setup](DESKTOP.md#updating-an-existing-setup). |
| Super+Up does nothing | Test `qs -n -c orbit-overview` in Hyprland. If it opens, check live bindings and the optional shortcut action in **Workspace motion**. |
| Special workspace missing | Open the overlay, put a window on it and inspect `hyprctl -j workspaces`. The overview lists workspaces Hyprland reports. |
| Screen time tab missing | The app installer leaves tracking off. Run `python3 screen_time.py --check` from the checkout, install the module if compatible and reload Caelestia. |
| Yesterday is blank or a total looks low | History begins when tracking starts. Check idle time, lock state and the [counting rules](DESKTOP.md#what-gets-saved). Background apps do not accrue focused time. |
| Export refused | Pick a new filename in a writable directory. The exporter will not replace a previous report. |
| Missing PyQt6 or Gio | Check the Python executable. Try python3 with distribution packages. |
| Only a few pages | Read the shell-only notice and check the required paths. Keep this mode when using unrelated dotfiles. |
| Missing widget, phone or gesture options | The corresponding integration is absent or does not match the expected structure. Check [Modules](MODULES.md). |
| Preset and app versions differ | Restore the matching JSON and Python files from one release. Reinstall both together. |
| Managed Lua block edited | Back up the file, compare with a restore point and keep manual code outside generated markers. Do not delete the block blindly. |
| Shortcut shows in Orbit but does nothing | Confirm the app is installed and the active session is Hyprland. Inspect `hyprctl configerrors` and check for conflicting live bindings. |
| Invalid JSON or changed configuration | Fix JSON syntax or reload after preserving other edits. Check that the target is an ordinary writable file. |
| Missing qmlcachegen or unknown QML snippet | Check the paths printed by `python3 install.py --check` and confirm the module version. Stop the optional patch if validation fails. |
| Session bus, portal or display unavailable | Run inside the same graphical session as the shell. An offscreen test cannot validate IPC. |
| Colour or video preview fails | Choose an accessible local file and check Qt image codecs, ffprobe, ffmpeg and the optional Python dependencies. |

## Uninstall

Undo any optional integrations you explicitly enabled, in reverse order, before removing the app. Restore a pre-Orbit snapshot if you also want to revert saved settings. Close Orbit. Remove only the Orbit launcher and dedicated app directory listed above, or restore their previous versions. Remove the overview file only if Orbit created it and no gesture depends on it. Keep history and asset backups until you confirm recovery. Do not delete the Caelestia, Hyprland or Quickshell configuration trees.
