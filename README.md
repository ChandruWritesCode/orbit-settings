# Orbit Settings

Orbit is a graphical settings editor for [Caelestia Shell](https://github.com/caelestia-dots/shell) and the [Caelestia Hyprland dotfiles](https://github.com/caelestia-dots/caelestia). Tune how windows scroll, change what appears on the dashboard, and review the configuration changes before you save them.

[Install](#install-on-fedora) · [User guide](docs/USAGE.md) · [Feature status](docs/STUDIO.md) · [Troubleshooting](docs/USAGE.md#troubleshooting)

![Orbit Studio showing settings, profiles, recovery tools and Hyprland controls](docs/studio.png)

## Desktop update

[Setup, compatibility and rollback](docs/DESKTOP.md) · [Five overview styles](#workspace-motion)

- Open **Studio → Desktop → Workspace motion** for icon-only layouts, proximity zoom, special workspaces and optional overview shortcuts.
- Choose **Screen time** for an opt-in dashboard summary, per-app graphs and a private JSON export. Installation leaves tracking off until you enable it.
- Reuse your normal swipe sensitivity in a special workspace with the Scrolling page. The wallpaper editor can cache optimised playback copies.
- See the [optional integrations](docs/DESKTOP.md#optional-integrations-for-existing-setups) for Bluetooth, shared Wi-Fi mirroring, HDR and battery-aware widgets.

## What you can change

| Area | Examples |
|---|---|
| Desktop | Adjust transparency, panel visibility, dashboard order, notifications and launcher behaviour. Preview images and GIFs. |
| Windows and input | Set scrolling column widths and gaps, tune the touchpad, edit gestures and define per-app rules on compatible Lua setups. |
| Shortcuts | Browse bindings and assign a key combination to an installed app, such as Super + O for Obsidian. |
| Studio | Search 306 Caelestia properties, favourite frequent edits, compare changes and save profiles. Optional profile switching runs while Orbit is open. |
| Recovery | Preview supported visual changes for 15 seconds, compare snapshots and restore settings. |
| Optional integrations | Control compatible desktop widgets, wallpaper colours, overview animations and phone mirroring. Check the [module requirements](docs/MODULES.md) first. |

**Preview build.** Orbit edits an existing desktop. It does not install Hyprland, Caelestia or the optional integrations. The reference setup uses Fedora 45, Caelestia Shell 2.5.0, CLI 1.1.3 and Hyprland 0.57.2. Other versions may use different configuration formats.

## Install on Fedora

Save a setting in Caelestia first so that `~/.config/caelestia/shell.json` exists. Close older Orbit windows and back up your dotfiles. Only the dependency installation needs sudo.

```bash
sudo dnf install git python3 python3-pyqt6 python3-gobject
git clone https://github.com/ChandruWritesCode/orbit-settings.git
cd orbit-settings
/usr/bin/python3 install.py --check
/usr/bin/python3 install.py --open
```

If you downloaded the source ZIP, extract it and run the last two commands inside the extracted folder. **Check** reads the current configuration and tests the editor offscreen. **Open** installs the app for your account and opens Studio. Launch **Orbit Settings** from the application menu thereafter.

To try the editor without installing it, run `/usr/bin/python3 orbit.py --shell-only`. Shell-only mode exposes 68 direct JSON controls. Orbit automatically enables additional pages when it finds the [expected Lua files](docs/USAGE.md#configuration-detection). Available fields depend on your installed modules. The Studio catalogue overlaps these controls.

## First edit

1. Open **Studio → Compatibility** to see which integrations are available.
2. Change one setting, such as panel transparency, then choose **Review** to see the file differences.
3. Choose **Discard** to cancel or **Apply** to save with a snapshot. Actions marked **Now** take effect immediately.

## Update or roll back

Close Orbit. In the cloned repository, run `git pull --ff-only` followed by `/usr/bin/python3 install.py --open`. Keep the checkout for recovery.

- **Restore settings** from **Backups** inside Orbit before rolling back the application.
- **Restore the previous app** with `/usr/bin/python3 install.py --undo`. This checks file hashes and stops if installed files have changed. It cannot reverse external device actions.

## Suggested preset

![Orbit preset picker with separate sections for appearance, windows, input and motion](docs/presets.png)


[Chandru’s setup](docs/PRESET.md) uses half-width scrolling columns, a dark palette, a delayed sidebar and staggered widget entrances. The preset adapts to available settings. It never activates itself. Gesture handlers, media, a connected phone and an installed widget host are separate dependencies.

## Documentation

| Task | Guide |
|---|---|
| Explore Studio and current limitations | [Studio guide](docs/STUDIO.md) |
| Develop and test Orbit | [Architecture](docs/ARCHITECTURE.md) · [Contributing](CONTRIBUTING.md) |
| Install, operate, recover, uninstall or troubleshoot | [User guide and command reference](docs/USAGE.md) |
| Understand the suggested profile and skipped settings | [Preset guide](docs/PRESET.md) |
| Look up a field, its range or preset value | [All Orbit controls](docs/SETTINGS.md) |
| Check support for native Caelestia properties | [Shell coverage](docs/SHELL.md) |
| Understand required integrations and version limits | [Module matrix](docs/MODULES.md) |
| Explore future work | [64 proposals](docs/OPTIONS.md) · [Offline feature planner](docs/Orbit-Feature-Planner.html) |

Download the planner and open it in a browser. It works locally and can export a plain-text selection. Proposed features are listed separately from existing controls.

## Credits and licence

Orbit is maintained by ChandruWritesCode. It integrates with Caelestia, Hyprland, Quickshell and third-party tools. The optional widget host is [Desktop Widget Control](https://github.com/lunanoir21/desktop-widget-control). Orbit code and documentation are distributed under the [GNU General Public License version 3 only](LICENSE).

## Workspace motion

Open **Studio → Desktop → Workspace motion**. Choose a style and **Apply for next overview**. Open the overview with your existing gesture or run `qs -n -c orbit-overview`. This optional feature needs Quickshell, Hyprland and the Caelestia QML modules. Applying a style preserves key bindings. Reopen the dialog to add the optional shortcuts and blur rule.

| Style | Interaction |
|---|---|
| Material rows | Browse a vertical list of workspaces with staggered icon entry. |
| Magnifying dock | Lift an icon and gently enlarge its neighbours on hover. |
| Workspace groups | Arrange each workspace as a compact grid. |
| Radial switcher | Fan icons out around a workspace number. |
| Radial dock | Combine radial entry with outward magnification. This is the suggested style. |

Each window has its own icon. Hover for the title, click to focus or drag onto another workspace. The numbered centres open workspaces. Use Up and Down to change workspace selection, Left and Right to page through windows, Enter to focus and Escape to cancel. Shift + wheel also browses windows. The overview never requests window screenshots.

A first application can create a missing overview or adapt Orbit’s Material overview. Other layouts are left untouched. Back up custom edits to the window list before converting it. Choose **Restore previous overview** in the same dialog to restore the saved file or remove the file Orbit created. The backup is stored in `~/.local/state/orbit-settings/workspace-motion.json`. Restore before rolling back the app. Orbit refuses to overwrite later edits during restoration.
