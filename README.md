# Orbit Settings

A graphical editor for [Caelestia Shell](https://github.com/caelestia-dots/shell) and the [Hyprland Lua dotfiles](https://github.com/caelestia-dots/caelestia). Tune scrolling, switch between windows by icon, and see where your screen time goes. Review staged edits before applying them and restore earlier settings from local snapshots.

[Install](#install-on-linux) · [Update](#update-or-roll-back) · [Desktop guide](docs/DESKTOP.md) · [Troubleshooting](docs/USAGE.md#troubleshooting) · [Contribute](CONTRIBUTING.md)

![Orbit Studio with profile, recovery and desktop controls](docs/studio.png)

**Preview build for existing Caelestia installations.** The reference setup uses Fedora 45, Caelestia Shell 2.5.0, CLI 1.1.3 and Hyprland 0.57.2. The installer adds the editor and launcher to your account. It leaves your shell configuration, shortcuts and tracking preferences alone.

## What’s new

| Feature | Where to start |
|---|---|
| [Workspace motion](#workspace-motion) | Choose one of five icon layouts. Move the pointer near an icon to enlarge it, click to focus that window, or drag it to another workspace. |
| [Special workspaces](docs/DESKTOP.md#three-finger-scrolling) | Browse overlays alongside numbered workspaces. Compatible Orbit scrolling setups can share swipe sensitivity across both. |
| [Screen Time](#screen-time) | Add a dashboard summary and an app breakdown for today, yesterday and the last seven days. Export a private JSON copy on demand. |
| [Live wallpaper](docs/DESKTOP.md#live-wallpaper) | Cache a silent, optimised video for lock and unlock playback. Keep the source file unchanged. |
| [Optional tools](docs/DESKTOP.md#optional-integrations-for-existing-setups) | Check Bluetooth, shared Wi-Fi phone mirroring, Intel HDR and battery-aware widget support before applying individual helpers. |

## Install on Linux

Start with a working Caelestia desktop. Save one setting to create `~/.config/caelestia/shell.json`, close older Orbit windows and back up your dotfiles. Choose the dependency command for your system.

**Arch Linux and Arch derivatives** (including EndeavourOS and CachyOS)

```bash
sudo pacman -S --needed git python python-pyqt6 python-gobject qt6-declarative
```

**Fedora**

```bash
sudo dnf install git python3 python3-pyqt6 python3-gobject qt6-qtdeclarative-devel
```

**Debian and Ubuntu** with an existing compatible Caelestia installation

```bash
sudo apt install git python3 python3-pyqt6 python3-gi qt6-declarative-dev-tools
```

**Other distributions** can use the same installer with Git, a recent Python 3 (3.12+ recommended) and PyQt6. Add PyGObject for app discovery and Qt 6 declarative tools for QML edits. The installer checks the running interpreter and reports optional tools. It never runs a package manager.

### Install as your desktop user

Use the Python environment that provides PyQt6. Keep it available after installation because the application launcher uses that interpreter.

```bash
git clone https://github.com/ChandruWritesCode/orbit-settings.git
cd orbit-settings
python3 install.py --check
python3 install.py --open
```

If you downloaded the source ZIP, extract it and run the last two commands inside the extracted folder. **Check** reads the current configuration and tests the editor offscreen. **Open** installs the app for your account and opens Studio. Launch **Orbit Settings** from the application menu thereafter.

Orbit targets the Caelestia 2.5 configuration layout. Distribution support depends on compatible versions and paths. Packaged or read-only shell trees can use JSON settings. Optional QML patches require matching writable user files under `~/.config/quickshell/caelestia`. See [dependencies and paths](docs/USAGE.md#dependencies).

To try the editor without installing it, run `python3 orbit.py --shell-only`. Shell-only mode exposes 68 direct JSON controls. Orbit automatically enables additional pages when it finds the [expected Lua files](docs/USAGE.md#configuration-detection). Available fields depend on your installed modules. The Studio catalogue overlaps these controls.

## First edit

1. Open **Studio → Compatibility** to see which integrations are available.
2. Change one setting, such as panel transparency, then choose **Review** to see the file differences.
3. Choose **Discard** to cancel or **Apply** to save with a snapshot. Actions marked **Now** take effect immediately.

## Workspace motion

Open **Studio → Desktop → Workspace motion**, choose a layout and select **Apply for next overview**. Test with `qs -n -c orbit-overview` in Hyprland. Reopen the dialog to add **Super+↑ / Super+↓** and the blur rule if those keys are free. Existing gesture bindings stay in place.

| Layout | Best for |
|---|---|
| Material rows | Scanning workspaces from top to bottom |
| Magnifying dock | Following the pointer along a row of icons |
| Workspace groups | Fitting many windows into compact grids |
| Radial switcher | Finding a workspace by its centre number |
| Radial dock | Combining the revolving entrance with proximity zoom |

Every open window gets its own icon, including multiple windows from the same app. Orbit uses app icons without capturing window previews. [Navigation, dragging and recovery](docs/DESKTOP.md#overview)

## Screen Time

In full mode, open **Studio → Desktop → Screen time → Check compatibility**. Select **Install or update dashboard tracking** and reload Caelestia. Click the summary on **Dashboard** to open the detailed **Screen time** tab.

Tracking starts when you enable the module. It records focused app identifiers and time totals locally. You can [export the saved history or remove tracking](docs/DESKTOP.md#private-screen-time) independently of the app.

## Other controls

- **Appearance and layout** — panels, launcher, notifications, palette, GIFs and dashboard order.
- **Windows and input** — column widths, gaps, touchpad settings, gestures, per-app rules and [custom shortcuts](docs/USAGE.md#example-shortcut).
- **Studio** — browse the 306-entry Caelestia catalogue, save profiles, compare changes and manage snapshots. Automatic profile switching runs while Orbit is open.

## Update or roll back

Close Orbit and run these commands from a checkout on `main`.

```bash
git pull --ff-only
python3 install.py --check
python3 install.py --open
```

An app update leaves existing shell modules in place. [Update or restore them separately](docs/DESKTOP.md#updating-an-existing-setup). For settings, use **Backups**. For the previous app version, close Orbit and run `python3 install.py --undo` from the checkout used to install the update.

## Suggested preset

![Orbit preset picker with separate sections for appearance, windows, input and motion](docs/presets.png)


[Chandru’s setup](docs/PRESET.md) uses half-width scrolling columns, a dark palette, a delayed sidebar and staggered widget entrances. The preset adapts to available settings. It never activates itself. Gesture handlers, media, a connected phone and an installed widget host are separate dependencies.

## Documentation

| Task | Guide |
|---|---|
| Configure the overview, Screen Time and optional tools | [Desktop guide](docs/DESKTOP.md) |
| Explore Studio and current limitations | [Studio guide](docs/STUDIO.md) |
| Develop and test Orbit | [Architecture](docs/ARCHITECTURE.md) · [Contributing](CONTRIBUTING.md) |
| Install, operate, recover, uninstall or troubleshoot | [User guide and command reference](docs/USAGE.md) |
| Understand the suggested profile and skipped settings | [Preset guide](docs/PRESET.md) |
| Look up a field, its range or preset value | [Settings reference](docs/SETTINGS.md) |
| Check support for native Caelestia properties | [Shell coverage](docs/SHELL.md) |
| Understand required integrations and version limits | [Module matrix](docs/MODULES.md) |
| Explore future work | [64 proposals](docs/OPTIONS.md) · [Offline feature planner](docs/Orbit-Feature-Planner.html) |

Download the planner and open it in a browser. It works locally and can export a plain-text selection. Proposed features are listed separately from existing controls.

## Credits and licence

Orbit is maintained by ChandruWritesCode. It integrates with Caelestia, Hyprland, Quickshell and third-party tools. The optional widget host is [Desktop Widget Control](https://github.com/lunanoir21/desktop-widget-control). Orbit code and documentation are distributed under the [GNU General Public License version 3 only](LICENSE).
