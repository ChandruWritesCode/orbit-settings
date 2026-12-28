#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
"""Orbit • Personal settings for Caelestia 2.5 and Hyprland 0.57.
No service, network client, elevated privileges or changes to system files.
"""

import sys, os, shutil, json, re, tempfile, subprocess, datetime, math
from pathlib import Path
from orbit_platform import qt_tool
from studio import Studio, read_rules, write_rules, START as RULE_START
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *

os.umask(0o077)
HOME = Path.home()
CFG = HOME / ".config"
STATE = HOME / ".local/state/orbit-settings"
APP = HOME / ".local/share/orbit-settings"
WALL = HOME / ".local/state/caelestia/wallpaper/current"
FILES = dict(
    u="caelestia/hypr-user.lua",
    v="caelestia/hypr-vars.lua",
    j="caelestia/shell.json",
    g="hypr/hyprland/gestures.lua",
)


def read():
    shell = CFG / FILES["j"]
    check(shell.is_file(), "Open Caelestia settings and save a setting first, or create ~/.config/caelestia/shell.json containing {}.")
    data = {"j":shell.read_text()}
    check(isinstance(json.loads(data["j"]),dict),"Expected a JSON object in shell.json.")
    required = [*FILES.values(),"hypr/variables.lua","hypr/hyprland/keybinds.lua","hypr/hyprland.lua"]
    if "--shell-only" in sys.argv or not all((CFG / path).is_file() for path in required):
        return data
    return {k: (CFG / v).read_text() for k, v in FILES.items()}


def atomic(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=p.parent, delete=False) as f:
        f.write(s)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, p)


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def cmd(*args, timeout=7):
    x = subprocess.run(args, text=True, capture_output=True, timeout=timeout)
    check(not x.returncode, (x.stderr or x.stdout or args[0] + " failed")[-650:])
    return x.stdout.strip()


def dump(v):
    return json.dumps(v, ensure_ascii=False)


def num(s, d):
    try:
        return json.loads(s)
    except Exception:
        return d


def at(o, k, d):
    try:
        for a in k.split("."):
            o = o[a]
        return o
    except (KeyError, TypeError):
        return d


def setat(o, k, v):
    keys = k.split(".")
    for a in keys[:-1]:
        o = o.setdefault(a, {})
    o[keys[-1]] = v


# Page, icon, descriptions and settings. Only explicitly edited fields are written.
pages = {}
fields = {}


def page(name, icon, desc):
    global pg
    pg = name
    pages[name] = (icon, desc)


def add(k, title, default, control=None, hint=""):
    fields[k] = (pg, group, title, default, control, hint)


def flags(prefix, items):
    for name, title, d in items:
        add("j." + prefix + "." + name, title, bool(d))


page("Appearance", "applications-graphics", "Window shape, glass and shell colours")
group = "Window style"
add("windowRounding", "Corner radius", 15, (0, 36, 1, " px"))
add("windowRoundingPower", "Corner smoothness", 2, (1, 5, 0.1, ""))
add("windowOpacity", "Window opacity", 1, (0.65, 1, 0.01, "%"))
add("windowBorderSize", "Border width", 1, (0, 6, 1, " px"))
add("shadowEnabled", "Window shadows", True)
add("shadowRange", "Shadow spread", 12, (0, 40, 1, " px"))
add(
    "activeWindowBorderColour",
    "Active border",
    "rgba(c2c1ffe6)",
    "colour",
    "Choose a fixed colour or follow the palette",
)
add("inactiveWindowBorderColour", "Inactive border", "rgba(c8c5d111)", "colour")
add("decoration.dim_inactive", "Dim unfocused windows", False)
add("decoration.dim_strength", "Dimming strength", 0.5, (0, 1, 0.05, "%"))
group = "Glass and shell"
add("j.appearance.transparency.enabled", "Translucent panels", True)
add("j.appearance.transparency.base", "Panel opacity", 0.85, (0.35, 1, 0.01, "%"))
add("j.appearance.transparency.layers", "Layer opacity", 0.7, (0.25, 1, 0.01, "%"))
add("blurEnabled", "Background blur", True)
add("blurSize", "Blur radius on AC", 6, (1, 16, 1, " px"))
add("blurPasses", "Blur passes on AC", 2, (1, 4, 1, ""))
add("blurPopups", "Blur pop-ups", True)
add("j.appearance.font.scale", "Shell text scale", 1, (0.8, 1.5, 0.05, "%"))
add("j.appearance.rounding.scale", "Shell corner scale", 1, (0, 2, 0.05, "%"))
page("Windows", "view-dual", "Scrolling columns and workspace spacing")
group = "Scrolling layout"
add("general.layout", "Layout", "dwindle", ["dwindle","master","scrolling"],"Use scrolling to arrange columns side by side")
# Stock Caelestia lacks Orbit's literal overrides. Use a managed config block for them.
NATIVE_KEYS = {key:"scrolling."+key for key in ("column_width","fullscreen_on_one_column","direction",
    "focus_fit_method","wrap_focus","wrap_swapcol")}
NATIVE_KEYS.update({key:"input.touchpad."+key for key in ("natural_scroll","tap_to_click")})
NATIVE_KEYS.update({"follow_mouse":"input.follow_mouse","resize_on_border":"general.resize_on_border",
    "move_snap_to_grid":"gestures.scrolling.move_snap_to_grid","move_snap_cursor":"gestures.scrolling.move_snap_cursor"})
add("column_width", "Column width", 0.5, (0.5, 1, 0.05, "%"), "Minimum 50% of the available area")
add("fullscreen_on_one_column", "Expand a single window", True)
add("direction", "New windows appear on", "right", ["right", "left"])
add(
    "focus_fit_method", "Bring focused column into view", 1, {1: "Fit", 0: "Center", 2: "Clamped center"}
)
add("wrap_focus", "Wrap at the last column", False)
add("wrap_swapcol", "Wrap when reordering", False)
add("move_snap_to_grid", "Snap after swiping", True)
add("move_snap_cursor", "Move pointer with columns", False)
add(
    "follow_mouse",
    "Focus behaviour",
    0,
    {0: "Click to focus", 1: "Follow pointer", 2: "Loose follow", 3: "Strict click"},
)
add("misc.focus_on_activate", "Focus apps requesting attention", True)
add("general.snap.enabled", "Snap floating windows", False)
group = "Space between windows"
for k, t, d in [
    ("windowGapsIn", "Inner gaps", 2),
    ("windowGapsOut", "Outer gaps", 4),
    ("singleWindowGapsOut", "Single window", 5),
    ("workspaceGaps", "Workspace gaps", 8),
]:
    add(k, t, d, (0, 40, 1, " px"))
page("Touchpad", "input-touchpad", "Independent pointer and scroll speeds")
group = "Pointing"
add("sensitivity", "Pointer sensitivity", 0.3, (-1, 1, 0.05, ""))
add("accel_profile", "Acceleration", "adaptive", ["adaptive", "flat"])
add("touchpadScrollFactor", "Two-finger scroll speed", 1, (0.1, 2.5, 0.05, "×"))
add("natural_scroll", "Natural scrolling", True)
add("touchpadDisableTyping", "Disable while typing", True, None, "Helps prevent accidental palm input")
group = "Taps and clicks"
add("tap_to_click", "Tap to click", True)
add("input.touchpad.tap_and_drag", "Tap and drag", True)
add("input.touchpad.clickfinger_behavior", "Click with two fingers for right click", False)
add("input.touchpad.middle_button_emulation", "Emulate middle button", False)
page("Gestures", "object-flip-horizontal", "Assign actions to three- and four-finger swipes")
GEST = {
    "Disabled": "",
    "Scroll windows": "scroll_move",
    "Switch workspaces": "workspace",
    "All panels": "showall",
    "Dashboard": "dashboard",
    "App launcher": "launcher",
    "Notifications": "sidebar",
    "Quick controls": "utilities",
    "Settings": "nexus",
    "Special workspace": "special",
    "Fullscreen": "fullscreen",
    "Open overview": "overview_open",
    "Close overview": "overview_close",
}
for n in [3, 4]:
    group = str(n) + " fingers"
    for dr in ["horizontal", "up", "down"]:
        add(
            f"gesture{n}{dr}",
            {"horizontal": "Swipe sideways", "up": "Swipe up", "down": "Swipe down"}[dr],
            "Disabled",
            list(GEST) if dr == "horizontal" else list(GEST)[3:] + ["Disabled"],
        )
group = "Workspace swipe"
add("gestures.workspace_swipe_invert", "Reverse swipe direction", True)
add("workspace_swipe_min_speed_to_force", "Flick speed threshold", 5, (0, 40, 1, ""))
add(
    "workspace_swipe_distance",
    "Swipe distance",
    350,
    (100, 1100, 10, " px"),
    "Lower values switch desktops sooner",
)
add("workspace_swipe_cancel_ratio", "Cancel threshold", 0.15, (0, 0.9, 0.05, "%"))
add("workspace_swipe_direction_lock", "Lock direction", True)
add("workspace_swipe_create_new", "Create new workspaces", True)
page("Mouse & keys", "input-mouse", "External pointer and typing behaviour")
group = "Mouse"
add(
    "input.sensitivity",
    "Pointer sensitivity",
    0,
    (-1, 1, 0.05, ""),
    "The touchpad keeps its device override",
)
add("input.accel_profile", "Acceleration", "adaptive", ["adaptive", "flat"])
add("input.scroll_factor", "Wheel speed", 1, (0.1, 3, 0.1, "×"))
add("input.natural_scroll", "Reverse wheel direction", False)
add("input.left_handed", "Swap mouse buttons", False)
group = "Cursor"
add("cursorSize", "Cursor size at login", 24, (16, 64, 4, " px"))
add("cursor.hide_on_key_press", "Hide when typing", False)
add(
    "cursor.inactive_timeout",
    "Hide after inactivity",
    0,
    (0, 30, 1, " s"),
    "Zero keeps the cursor visible",
)
add("cursor.no_warps", "Prevent automatic cursor jumps", False)
group = "Keyboard"
add("input.repeat_delay", "Key repeat delay", 250, (150, 900, 10, " ms"))
add("input.repeat_rate", "Key repeat rate", 35, (5, 65, 1, " /s"))
add("input.numlock_by_default", "Num Lock on startup", False)
page("Animations", "media-playback-start", "Window, workspace, shell and widget motion")
group = "Transitions"
add("animations.enabled", "Hyprland animations", True)
add("duration", "Window and workspace duration", 3, (1, 10, 0.5, "ds"), "One unit equals 100 ms")
add(
    "curve",
    "Easing",
    "standard",
    ["standard", "emphasizedDecel", "emphasizedAccel", "specialWorkSwitch"],
)
add("misc.animate_manual_resizes", "Animate manual resize", False)
add("misc.animate_mouse_windowdragging", "Animate window dragging", False)
group = "On battery"
add("batduration", "Transition duration", 2, (1, 10, 0.5, "ds"))
add("batblur", "Blur radius", 3, (1, 10, 1, " px"))
add("batpasses", "Blur passes", 1, (1, 3, 1, ""))
add("batshadow", "Show shadows on battery", False)
page("Panels", "view-list-details", "Bar, workspace indicators and desktop widgets")
group = "Bar and clock"
flags(
    "bar",
    [
        ("persistent", "Always show bar", 0),
        ("showOnHover", "Reveal on hover", 1),
        ("activeWindow.compact", "Compact window title", 0),
        ("activeWindow.showOnHover", "Title on hover", 1),
        ("clock.showSeconds", "Show seconds", 1),
        ("clock.showDate", "Show date", 1),
        ("clock.background", "Clock background", 1),
        ("tray.compact", "Compact tray", 1),
        ("tray.recolour", "Tint tray icons", 1),
        ("tray.background", "Tray background", 1),
    ],
)
group = "Workspaces"
flags(
    "bar.workspaces",
    [
        ("occupiedBg", "Highlight occupied workspaces", 1),
        ("showWindows", "Show app icons", 1),
        ("showUnoccupied", "Show empty workspaces", 1),
        ("activeTrail", "Active indicator trail", 1),
    ],
)
add("j.bar.workspaces.shown", "Workspace count", 5, (1, 12, 1, ""))
group = "Status icons"
for name in ["network", "bluetooth", "lockStatus", "audio", "microphone", "battery"]:
    add("icon." + name, name.replace("lockStatus", "Lock status").capitalize(), True)
group = "Frame"
add("j.border.thickness", "Desktop frame width", 10, (0, 30, 1, " px"))
add("j.border.rounding", "Desktop frame radius", 25, (0, 60, 1, " px"))
group = "Dashboard"
flags(
    "dashboard",
    [
        ("enabled", "Dashboard", 1),
        ("showOnHover", "Open on hover", 1),
        ("showMedia", "Media tab", 1),
        ("showPerformance", "Performance tab", 1),
        ("showWeather", "Weather tab", 1),
        ("showClockSeconds", "Clock seconds", 0),
    ],
)
add("j.services.weatherLocation", "Weather location", "", "text", "City name or blank for automatic")
flags(
    "background",
    [("wallpaperEnabled", "Show wallpaper", 1), ("visualiser.enabled", "Desktop visualiser", 0)],
)
page("Launcher", "system-search", "Search, notifications and on-screen controls")
group = "Launcher"
flags(
    "launcher",
    [
        ("showOnHover", "Open on hover", 1),
        ("vimKeybinds", "Vim navigation", 0),
        ("useFuzzy.apps", "Fuzzy app search", 1),
        ("useFuzzy.wallpapers", "Fuzzy wallpaper search", 1),
        ("useFuzzy.actions", "Fuzzy action search", 1),
    ],
)
add("j.launcher.maxShown", "Visible results", 7, (3, 14, 1, ""))
group = "Notifications and quick controls"
add("j.notifs.defaultExpireTimeout", "Notification timeout", 5000, (1000, 30000, 500, "ms"))
add("j.osd.hideDelay", "Indicator timeout", 2000, (500, 6000, 100, "ms"))
add("j.utilities.maxToasts", "Visible toasts", 4, (1, 8, 1, ""))
add("j.services.visualiserBars", "Spectrum bars", 60, (10, 100, 1, ""))
flags("sidebar", [("enabled", "Notification sidebar", 1), ("showOnHover", "Reveal on hover", 1)])
flags(
    "notifs",
    [
        ("expire", "Dismiss automatically", 1),
        ("openExpanded", "Open expanded", 0),
        ("actionOnClick", "Activate on click", 1),
    ],
)
flags(
    "osd",
    [
        ("enabled", "On-screen indicators", 1),
        ("enableBrightness", "Brightness indicator", 1),
        ("enableMicrophone", "Microphone indicator", 1),
    ],
)
add("j.services.audioIncrement", "Volume step", 0.05, (0.01, 0.2, 0.01, "%"))
add("j.services.brightnessIncrement", "Brightness step", 0.05, (0.01, 0.2, 0.01, "%"))
page("Display & power", "video-display", "Built-in display, TLP and idle behaviour")
group = "Display"
add("debug.vfr", "Variable frame scheduling", True, None, "Avoid unnecessary frames while idle")
add("j.services.smartScheme", "Match colours to wallpaper", True)
group = "Automatic lock"
add("idle.lock", "Lock after", 300, (60, 3600, 60, "min"))
add("idle.dpms off", "Turn screen off after", 420, (60, 3600, 60, "min"))
flags(
    "general.idle",
    [
        ("lockBeforeSleep", "Lock before sleep", 1),
        ("inhibitWhenAudio", "Pause timers during media", 0),
        ("inhibitWhenCharging", "Pause timers while plugged in", 0),
    ],
)
group = "Lock screen"
flags(
    "lock",
    [
        ("hideNotifs", "Hide notifications", 0),
        ("useWallpaper", "Show wallpaper", 1),
        ("enableHowdy", "Gaze face recognition", 1),
        ("triggerHowdyOnWake", "Try face recognition on wake", 0),
    ],
)
page("Shortcuts", "input-keyboard", "Find a shortcut by key or action, or add your own")
group = "Applications"
for name, t in [
    ("Terminal", "Terminal"),
    ("Browser", "Browser"),
    ("Editor", "Editor"),
    ("FileExplorer", "File manager"),
    ("AudioSettings", "Audio controls"),
    ("ShowPanels", "All panels"),
    ("ShowSidebar", "Sidebar"),
    ("Clipboard", "Clipboard history"),
    ("ScreenshotFreeze", "Freeze screenshot"),
    ("ScreenshotRegion", "Region screenshot"),
    ("Record", "Screen recording"),
    ("Emoji", "Emoji picker"),
    ("ColorPicker", "Colour picker"),
    ("SystemMonitorWs", "System monitor"),
    ("SpecialWs", "Special workspace"),
    ("CloseWindow", "Close window"),
    ("WindowBorderedFullscreen", "Maximize"),
    ("WindowFullscreen", "Fullscreen"),
    ("ToggleWindowFloating", "Toggle floating"),
]:
    if name == "ShowPanels":
        group = "Shell and windows"
    add("kb" + name, t, "", "key")
page("Apps & startup", "system-run", "Preferred apps and Hyprland login actions")
group = "Preferred apps"
for k, t, options in [
    ("terminal", "Terminal", ["foot", "ptyxis", "ptyxis --new-window", "kitty", "alacritty"]),
    ("editor", "Editor", ["code", "codium", "gedit", "gnome-text-editor"]),
    ("browser", "Browser", ["firefox", "flatpak run app.zen_browser.zen", "google-chrome", "chromium"]),
    ("fileExplorer", "File manager", ["thunar", "nautilus", "nautilus --new-window", "dolphin"]),
    ("audioSettings", "Audio settings", ["pavucontrol", "pwvucontrol"]),
]:
    add(k, t, options[0], [a for a in options if shutil.which(a.split()[0])])
group = "Start at next login"
add("phone", "Start GSConnect", True)
START = {
    "VS Code": "code",
    "Android Studio": "gtk-launch android-studio",
    "Zen Browser": "flatpak run app.zen_browser.zen",
    "Terminal": "foot",
    "File manager": "thunar",
}
for title in START:
    add("start." + title, title, False)
page("Backups", "document-revert", "Restore points and desktop tools")
# Defaults reported by Caelestia 2.5 when the JSON has no override.
SHELL_DEFAULTS = {
    "j.appearance.transparency.enabled": False,
    "j.appearance.transparency.layers": 0.4,
    "j.bar.persistent": True,
    "j.bar.clock.showSeconds": False,
    "j.bar.clock.showDate": False,
    "j.bar.clock.background": False,
    "j.bar.tray.compact": False,
    "j.bar.tray.recolour": False,
    "j.bar.tray.background": False,
    "j.bar.workspaces.occupiedBg": False,
    "j.launcher.showOnHover": False,
    "j.launcher.useFuzzy.apps": False,
    "j.launcher.useFuzzy.wallpapers": False,
    "j.launcher.useFuzzy.actions": False,
    "j.sidebar.showOnHover": False,
    "j.notifs.actionOnClick": False,
    "j.osd.enableMicrophone": False,
    "j.services.audioIncrement": 0.1,
    "j.services.brightnessIncrement": 0.1,
    "j.general.idle.inhibitWhenAudio": True,
    "j.lock.useWallpaper": False,
    "j.lock.triggerHowdyOnWake": True,
}
VARS = set(
    "activeWindowBorderColour inactiveWindowBorderColour cursorSize windowRounding windowRoundingPower windowOpacity windowBorderSize shadowEnabled shadowRange blurEnabled blurSize blurPasses blurPopups windowGapsIn windowGapsOut singleWindowGapsOut workspaceGaps touchpadScrollFactor touchpadDisableTyping terminal editor browser fileExplorer audioSettings".split()
) | {k for k in fields if k.startswith("kb")}
MARK = "-- Orbit managed settings "



# These optional modules are installed independently of the core settings.
# Keep read() compatible with existing standalone Orbit installers.
DRAWERS = "quickshell/caelestia/modules/drawers/"
DWC = "quickshell/desktop-widget-control/ui/"

LIVE_FILE = "caelestia/orbit-live.json"
LIVE_DEFAULTS = dict(enabled=False, video="", battery="", automatic=True, frame=40, batteryFrame=40,
                     seconds=4, speed=1, blur=0.22, fade=650, freezeFade=1000, saver=False)
LIVE_SERVICE = """pragma Singleton
import QtQuick
import QtMultimedia
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower
import qs.services

Singleton {
    id: live
    property var options: ({})
    property bool off: false
    property bool asleep: false
    property bool preparing: false
    property bool tail: false
    property string still: ""
    property real resumeAt: -1
    property int generation: 0
    readonly property bool automatic: options.automatic ?? true
    readonly property real startAt: automatic && resumeAt>=0 ? resumeAt : (clip?.start ?? 0)
    signal freeze()
    readonly property bool locked: ShellState.orbitSecure
    readonly property bool battery: UPower.onBattery
    readonly property var clip: battery && options.alternate ? options.alternate : options.main
    readonly property bool configured: !!options.enabled && !!clip?.poster
    readonly property bool awake: configured && !off && !asleep && !(battery && options.saver)
    readonly property int fade: options.fade ?? 650
    readonly property int tailMs: Math.round((options.seconds ?? 4)*1000)
    readonly property string poster: configured ? (automatic && still ? still : clip.poster) : ""
    // Alternate two session-local images so a failed seek never overwrites the visible one.
    function capture(ms) {
        if (extract.running || !awake || locked || !automatic) return
        const dir=Quickshell.env("XDG_RUNTIME_DIR")
        if (!dir || !clip.url.startsWith("file:///")) return
        extract.epoch=generation
        extract.at=Math.max(0,ms)
        extract.dest=dir+"/orbit-wall-"+(still.includes("orbit-wall-a.png") ? "b" : "a")+".png"
        const file=clip.optimized || (battery && options.alternate ? options.battery : options.video)
        extract.command=["/usr/bin/ffmpeg","-nostdin","-v","error","-y","-protocol_whitelist","file",
            "-threads","4","-filter_threads","1","-ss",String(Math.max(0,ms-1)/1000),"-i",file,
            "-map","0:V:0","-an","-sn","-dn","-frames:v","1","-vf","scale='min(iw,3840)':-2",
            "-threads","2","-compression_level","1","-abort_on","empty_output",
            "-update","1","-atomic_writing","1",extract.dest]
        extract.running=true
        limit.restart()
    }
    Timer {
        id: limit
        interval: 5000
        onTriggered: extract.running=false
    }
    Process {
        id: extract
        property int epoch: -1
        property real at: 0
        property string dest: ""
        onExited: code => {
            limit.stop()
            if (epoch!==live.generation || !live.awake || live.locked) return
            if (code===0) {
                live.resumeAt=at
                live.still="file://"+dest+"#"+Date.now()
            }
            live.generation++
        }
    }
    // One decoder per display. Only the video sink moves between surfaces.
    property var channels: ({})
    function attach(key, output, lockView) {
        const player = channels[key] || channel.createObject(live)
        channels[key] = player
        if (lockView) player.secureOutput = output
        else player.desktop = output
        return player
    }
    function detach(key, output) {
        const player = channels[key]
        if (!player) return
        if (player.desktop === output) player.desktop = null
        if (player.secureOutput === output) player.secureOutput = null
        if (!player.desktop && !player.secureOutput) {
            delete channels[key]
            player.destroy()
        }
    }
    Component {
        id: channel
        MediaPlayer {
            id: movie
            property var desktop: null
            property var secureOutput: null
            property bool loaded: false
            property real motion: 1
            property bool holding: false
            readonly property bool running: live.awake && (live.locked || live.preparing || live.tail)
            videoOutput: live.locked && !live.preparing ? (secureOutput || desktop) : (desktop || secureOutput)
            source: live.awake ? live.clip.url : ""
            loops: MediaPlayer.Infinite
            playbackRate: (live.options.speed ?? 1) * motion
            function syncPlayback() {
                if (!loaded || !live.awake) return
                if (running) {
                    coast.stop()
                    motion = 1
                    holding = false
                    if (!playing) play()
                } else if (!holding) {
                    pause()
                    if (seekable && live.automatic && live.resumeAt < 0)
                        position = live.startAt
                }
            }
            function freezePoint(ms) {
                const at = position >= duration ? 0 : position
                holding = true
                if (ms > 0) {
                    coast.duration = ms
                    coast.restart()
                } else pause()
                return at
            }
            function finishFreeze() {
                holding = false
                if (!running && loaded) {
                    pause()
                    if (seekable && live.resumeAt >= 0 && Math.abs(position-live.resumeAt)>45)
                        position = live.resumeAt
                }
            }
            property NumberAnimation coastAnimation: NumberAnimation {
                id: coast
                target: movie
                property: "motion"
                to: 0.15
                easing.type: Easing.OutCubic
            }
            onSourceChanged: {
                loaded = false
                holding = false
                coast.stop()
                motion = 1
            }
            onMediaStatusChanged: {
                if (mediaStatus === MediaPlayer.LoadedMedia && !loaded) {
                    loaded = true
                    activeAudioTrack = -1
                    if (seekable) position = live.startAt
                    syncPlayback()
                }
            }
            property Timer rewindStill: Timer {
                interval: Math.max(1, live.fade)
                running: movie.loaded && !movie.running && !live.automatic
                onTriggered: if (movie.seekable) movie.position = live.startAt
            }
            property Connections settingsChanges: Connections {
                target: live
                function onStartAtChanged() {
                    if (movie.loaded && !movie.running && !movie.holding && movie.seekable)
                        movie.position = live.startAt
                }
            }
            onRunningChanged: Qt.callLater(syncPlayback)
            onErrorOccurred: {
                loaded = false
                console.warn("Orbit wallpaper", errorString)
            }
        }
    }
    function reset() {
        generation++
        if (extract.running) extract.running=false
        settle.stop()
        preparing=false
        tail=false
    }
    function prepare() {
        if (locked && awake && (automatic || tailMs>0)) preparing=true
    }
    onLockedChanged: {
        if (locked) reset()
        else {
            if (awake && (automatic || tailMs>0)) {
                tail=true
                settle.restart()
            }
            preparing=false
        }
    }
    onAwakeChanged: if (!awake) reset()
    readonly property string clipId: clip?.url ?? ""
    onClipIdChanged: {
        reset()
        still=""
        resumeAt=-1
    }
    Timer {
        id: settle
        interval: Math.max(1,live.tailMs)
        onTriggered: {
            if (live.automatic && live.awake && !live.locked) live.freeze()
            live.tail=false
        }
    }
    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME")+"/.config")+"/caelestia/orbit-live.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try { live.options=JSON.parse(text()) }
            catch (e) { live.options=({}) }
        }
        onLoadFailed: live.options=({})
    }
}
"""
LIVE_SCENE = """pragma ComponentBehavior: Bound
import QtQuick
import QtMultimedia
import qs.services

Item {
    id: scene
    property bool lockView: false
    property string registered: ""
    property var movie: null
    readonly property string displayKey: "output:" + (Window.window?.screen?.name ?? "")
    function registerOutput() {
        if (registered === displayKey) return
        if (registered) OrbitLive.detach(registered, output)
        registered = displayKey
        movie = OrbitLive.attach(registered, output, lockView)
    }
    Component.onCompleted: registerOutput()
    onDisplayKeyChanged: if (registered) registerOutput()
    Component.onDestruction: if (registered) OrbitLive.detach(registered, output)
    property bool capturing: false
    property int blendMs: 0
    function finish() {
        if (!capturing) return
        watchdog.stop()
        capturing = false
        movie?.finishFreeze()
    }
    Timer { id: watchdog; interval: 5300; onTriggered: scene.finish() }
    Connections {
        target: OrbitLive
        function onGenerationChanged() {
            if (OrbitLive.locked || !OrbitLive.awake) scene.blendMs = 0
            scene.finish()
        }
        function onFreeze() {
            if (scene.lockView || !scene.visible || !scene.movie?.loaded) return
            scene.blendMs = OrbitLive.tailMs > 0 ? Math.max(0, OrbitLive.options.freezeFade ?? 1000) : 0
            scene.capturing = true
            watchdog.restart()
            OrbitLive.capture(scene.movie.freezePoint(scene.blendMs))
        }
        function onClipIdChanged() { output.ready = false; output.clearOutput() }
    }
    Image {
        anchors.fill: parent
        source: OrbitLive.poster
        asynchronous: scene.lockView || !OrbitLive.still
        retainWhileLoading: true
        cache: !OrbitLive.still
        fillMode: Image.PreserveAspectCrop
    }
    VideoOutput {
        id: output
        anchors.fill: parent
        property bool ready: false
        readonly property bool showVideo: OrbitLive.awake && ready && scene.movie?.loaded &&
            (scene.lockView ? OrbitLive.locked : (OrbitLive.preparing || OrbitLive.tail || scene.capturing))
        opacity: showVideo ? 1 : 0
        endOfStreamPolicy: VideoOutput.KeepLastFrame
        fillMode: VideoOutput.PreserveAspectCrop
        Behavior on opacity {
            NumberAnimation {
                duration: output.showVideo || !OrbitLive.awake || OrbitLive.locked ? 0 :
                          (OrbitLive.automatic ? scene.blendMs : OrbitLive.fade)
                easing.type: Easing.InOutSine
            }
        }
        Connections {
            target: output.videoSink
            function onVideoFrameChanged() {
                if (scene.movie?.hasVideo && scene.movie.videoOutput === output) output.ready = true
            }
        }
    }
}
"""


def live_video(path):
    p = Path(path).expanduser().resolve()
    check(p.is_file() and p.suffix.lower() in (".mov", ".mp4", ".webm", ".mkv", ".m4v"),
          "Choose a local MP4, MOV, WebM or MKV video.")
    probe = json.loads(cmd("ffprobe", "-v", "error", "-protocol_whitelist", "file",
                           "-select_streams", "V:0", "-show_entries",
                           "format=duration:stream=width,height,duration", "-of", "json", str(p)))
    check(probe.get("streams"), "No video track was found.")
    stream = probe["streams"][0]
    length = float(stream.get("duration", probe.get("format", {}).get("duration", 0)))
    check(0.25 <= length <= 86400, "Choose a seekable local video with a known duration.")
    return p, length


def live_frame(path, percent, preview=False):
    p, length = live_video(path)
    moment = round((length - min(.12, length/4)) * percent / 100, 3)
    args = ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file", "-ss", str(moment),
            "-i", str(p), "-map", "0:V:0", "-an", "-sn", "-dn", "-frames:v", "1",
            "-vf", "scale='min(iw," + ("960" if preview else "3840") + ")':-2", "-threads", "2",
            "-c:v", "png", "-f", "image2pipe", "pipe:1"]
    if preview:
        return args
    import hashlib
    key = hashlib.sha256(f"{p}|{p.stat().st_mtime_ns}|{moment}".encode()).hexdigest()[:24]
    folder = STATE / "live"
    folder.mkdir(parents=True, exist_ok=True)
    poster = folder / (key + ".png")
    if not poster.exists():
        result = subprocess.run(args, capture_output=True, timeout=20)
        check(not result.returncode and result.stdout.startswith(b"\x89PNG"),
              "Could not extract that frame. Choose another position or video.")
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            tmp.write(result.stdout)
        os.replace(tmp.name, poster)
    return dict(url=QUrl.fromLocalFile(str(p)).toString(QUrl.ComponentFormattingOption.FullyEncoded),
                poster=QUrl.fromLocalFile(str(poster)).toString(), start=round(moment * 1000))


def orbit_encode(args, name):
    """Keep the settings window responsive while FFmpeg works."""
    if not isinstance(QApplication.instance(), QApplication):
        print(f"Optimizing {name}…", flush=True)
        result = subprocess.run(args, capture_output=True)
        check(not result.returncode, result.stderr.decode(errors="replace")[-800:])
        return
    dialog = QProgressDialog(f"Optimizing {name} for smooth locking…", "Cancel", 0, 0,
                             QApplication.activeWindow())
    dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
    dialog.setMinimumDuration(0)
    proc = QProcess()
    loop = QEventLoop()
    proc.finished.connect(loop.quit)
    proc.errorOccurred.connect(loop.quit)
    dialog.canceled.connect(proc.kill)
    try:
        dialog.show()
        proc.start(args[0], args[1:])
        if proc.state() != QProcess.ProcessState.NotRunning:
            loop.exec()
        check(not dialog.wasCanceled(), "Optimization cancelled. Wallpaper unchanged.")
        check(proc.error() == QProcess.ProcessError.UnknownError and proc.exitCode() == 0,
              bytes(proc.readAllStandardError()).decode(errors="replace")[-800:] or proc.errorString())
    finally:
        if proc.state() != QProcess.ProcessState.NotRunning:
            proc.kill()
            proc.waitForFinished()
        dialog.close()
        dialog.deleteLater()


def orbit_proxy(source):
    import hashlib
    path, duration = live_video(source)
    def identity():
        st = path.stat()
        return f"orbit-v1-1920x1200|{path}|{st.st_size}|{st.st_mtime_ns}"
    original = identity()
    folder = STATE / "live" / "optimized"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (hashlib.sha256(original.encode()).hexdigest() + ".mp4")
    def valid(file):
        try:
            return file.is_file() and abs(live_video(file)[1] - duration) <= max(.25, duration*.001)
        except (ValueError, OSError, subprocess.SubprocessError):
            return False
    if valid(target):
        return target
    # Centre crop as PreserveAspectCrop does on the 16:10 panel. Never enlarge small clips.
    scale = ("scale=w='min(1920,iw)':h='min(1200,ih)':force_original_aspect_ratio=increase:"
             "force_divisible_by=2:reset_sar=1,crop='min(1920,iw)':'min(1200,ih)',format=yuv420p")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        dest = Path(temp) / "video.mp4"
        orbit_encode(["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
                      "-threads", "4", "-filter_threads", "2", "-i", str(path),
                      "-map", "0:V:0", "-an", "-sn", "-dn", "-map_metadata", "-1",
                      "-map_chapters", "-1", "-vf", scale, "-c:v", "libx264", "-threads", "4",
                      "-preset", "veryfast", "-crf", "17", "-force_key_frames", "expr:gte(t,n_forced*0.5)",
                      "-movflags", "+faststart", str(dest)], path.name)
        check(identity() == original and valid(dest), "Video changed or conversion was incomplete. Please retry.")
        os.replace(dest, target)
    return target


def orbit_clip(source, percent):
    path = orbit_proxy(source)
    return live_frame(path, percent) | {"optimized": str(path)}


def live_json(settings):
    data = dict(settings)
    if data["enabled"]:
        data["main"] = orbit_clip(data["video"], data["frame"])
        if data["battery"]:
            data["alternate"] = orbit_clip(data["battery"], data["batteryFrame"])
    return json.dumps(data, indent=2) + "\n"



def make_aurora(path):
    """A silent 8-second periodic animation. No external images or recordings."""
    import numpy as np
    w, h = 960, 600
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        target = Path(tmp) / "jade.mp4"
        args = ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                "-video_size", f"{w}x{h}", "-framerate", "24", "-i", "pipe:0",
                "-an", "-vf", "scale=1600:1000:flags=bicubic,format=yuv420p", "-c:v", "libx264",
                "-threads", "4", "-preset", "veryfast", "-crf", "16", "-g", "24", str(target)]
        x = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
        y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        with subprocess.Popen(args, stdin=subprocess.PIPE) as enc:
            for i in range(192):
                t = 2 * math.pi * i / 192
                haze = np.exp(-2.1 * ((x - .5) ** 2 + (y - .28) ** 2))
                rgb = [5 + haze * 21, 16 + haze * 55, 30 + haze * 41]
                for j, (width, color) in enumerate([
                        (.17, (50, 130, 92)), (.13, (128, 190, 130)),
                        (.085, (22, 143, 121)), (.12, (68, 128, 116)), (.09, (16, 68, 85))]):
                    phase = t + .65 * j
                    ridge = .32 + j*.118 + .13*np.sin(2.45*x + .72*j + .45*math.sin(phase))
                    ridge += .07*np.cos(3.7*x - phase) - .16*x
                    z = y - ridge
                    glow = np.exp(-np.abs(z) / width)
                    crest = np.exp(-np.abs(z) * 280)
                    strength = .68 + .28*np.sin(x*3 + phase)
                    for c in range(3):
                        above = rgb[c] + color[c]*glow*.24
                        below = (5, 17, 26)[c] + strength*color[c]*(glow+.35*crest)
                        rgb[c] = np.where(z < 0, above, below)
                enc.stdin.write(np.clip(np.stack(rgb, axis=-1), 0, 255).astype("uint8").tobytes())
            enc.stdin.close()
            check(enc.wait(timeout=40) == 0, "Could not encode Jade. Choose a local video instead.")
        os.replace(target, path)



def live_plan(undo=False):
    root = CFG / "quickshell/caelestia"
    patches = {
        "modules/background/Background.qml": [
            ("            Visualiser {", """            OrbitScene {
                anchors.fill: parent
                visible: Config.background.wallpaperEnabled
            }

            Visualiser {""")],
        "modules/lock/LockSurface.qml": [
            ("    readonly property alias unlocking: unlockAnim.running",
             "    readonly property alias unlocking: unlockAnim.running\n    onUnlockingChanged: if (unlocking) OrbitLive.prepare()"),
            ("            blur: 1\n", "            blur: OrbitLive.configured && Config.lock.useWallpaper ? OrbitLive.options.blur : 1\n"),
            ("""        CachingImage {
            path: Wallpapers.current
        }""", """        Item {
            CachingImage { anchors.fill: parent; path: Wallpapers.current }
            OrbitScene { anchors.fill: parent; lockView: true }
        }""")],
        "modules/IdleMonitors.qml": [
            ('        if (action === "lock")',
             '        if (action === "dpms off" || action === "dpms on") OrbitLive.off = action === "dpms off"\n        if (action === "lock")'),
            ('        function onAboutToSleep(): void {',
             '        function onResumed(): void { OrbitLive.asleep=false; OrbitLive.off=false }\n        function onAboutToSleep(): void {\n            OrbitLive.asleep=true')],
    }
    old = 'source: "file://" + Quickshell.env("HOME") + "/.local/state/caelestia/wallpaper/current"'
    new = old.replace("source: ", "source: OrbitLive.poster || ")
    zoom = "modules/drawers/OrbitZoom.qml"
    if (root / zoom).is_file():
        patches[zoom] = [(old, new)]
    before, after = {}, {}
    for name, pairs in patches.items():
        file = root / name
        check(file.is_file() and not file.is_symlink(), f"Missing local shell module {name}")
        text = before[file] = file.read_text()
        for a, b in pairs:
            if undo:
                a, b = b, a
            count = 2 if name == zoom else 1
            if text.count(b) == count:
                # Some replacements retain the original marker.
                if undo and a in text:
                    pass
                else:
                    continue
            check(text.count(a) == count, f"Unexpected {name}. Left your settings intact.")
            text = text.replace(a, b)
        after[file] = text
    for name, body in [("services/OrbitLive.qml", LIVE_SERVICE), ("components/OrbitScene.qml", LIVE_SCENE)]:
        file = root / name
        check(not file.is_symlink(), f"Found a linked module at {file}")
        before[file] = file.read_text() if file.exists() else None
        import hashlib
        prior = {"services/OrbitLive.qml": "c9749734b1a41bafc92b2b7b8c19951a71ddf2dcb03b3255b5971e6c1983c03f",
                 "components/OrbitScene.qml": "ecf251238faceb7b9bb09706532ad2eeedf2476a609903f424d2763ac2bccd2d"}
        previous_scene = "83e1f1b7324d599d1603a1aab08fcd034605011b2ab4306e822686733578308c"
        check(before[file] in (None, body) or hashlib.sha256(before[file].encode()).hexdigest() in
              {"055d08f72abf70e40ad400e24b74988d66c8fc8297dca2f52c965284619d392c", "c2de3e74b5589330c4c05a0e40bb292a89545fa474099e50fee41345e6ad12f4", prior[name], previous_scene if name.endswith("OrbitScene.qml") else prior[name]},
              f"Local edits in {file}. Nothing replaced.")
        after[file] = None if undo else body
    with tempfile.TemporaryDirectory() as temp:
        for path, content in after.items():
            if content is None:
                continue
            test = Path(temp) / path.name
            test.write_text(content)
            cmd(qt_tool("qmlcachegen"), "-o", str(test) + "c", str(test))
    return before, after


def reload_live():
    import time
    cmd("caelestia", "shell", "-rd", timeout=25)
    for _ in range(35):
        time.sleep(.32)
        try:
            if "nexus" in cmd("qs", "ipc", "-c", "caelestia", "show", timeout=2).lower():
                return
        except (ValueError, subprocess.TimeoutExpired):
            continue
    raise ValueError("Caelestia did not respond after the restart.")


def install_live(undo=False, dry=False):
    before, after = live_plan(undo)
    if dry:
        print("Wallpaper hooks compiled. No desktop changes.")
        return
    config = CFG / LIVE_FILE
    check(not config.is_symlink(), "Wallpaper settings are linked. Kept your file.")
    if not undo and config.exists():
        before[config] = config.read_text()
        current = json.loads(before[config])
        after[config] = live_json(LIVE_DEFAULTS | current) if current.get("enabled") else before[config]
    if not undo and not config.exists():
        sample = STATE / "live/Jade.mp4"
        if not sample.exists():
            print("Creating the silent Jade wallpaper…", flush=True)
            make_aurora(sample)
        before[config] = None
        after[config] = live_json(LIVE_DEFAULTS | dict(enabled=True, video=str(sample)))
    paths = [p for p in after if before[p] != after[p]]
    if not paths:
        return
    check(cmd("qs", "ipc", "-c", "caelestia", "call", "lock", "isLocked").lower().strip() == "false",
          "Run this from your unlocked Caelestia session.")
    backup = STATE / "wallpaper-backups" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for p in paths:
        if before[p] is not None:
            atomic(backup / p.relative_to(CFG), before[p])
    changed = []
    try:
        for p in paths:
            check((p.read_text() if p.exists() else None) == before[p], f"{p.name} changed during install.")
            if after[p] is None:
                p.unlink()
            else:
                atomic(p, after[p])
            changed.append(p)
        reload_live()
    except Exception:
        for p in reversed(changed):
            if before[p] is None:
                p.unlink(missing_ok=True)
            else:
                atomic(p, before[p])
        if changed:
            reload_live()
        raise
    print("Wallpaper hooks removed. Saved preferences retained." if undo else "Dynamic wallpaper installed.")




PALETTE_CONFIG = "caelestia/orbit-colours.json"
PALETTE_DEFAULTS = dict(enabled=False, method="balanced", region="full", floor=10, hue=0,
    chroma=1, contrast=0, variant="tonalspot", mode="follow", oled=False,
    fallback="#7cc9b4", neutral="fallback", stable=8, shell=True, widgets="full",
    widgetAccent="primary", overview=True, borders=True, borderOpacity=.9, orbit=True,
    automatic=True, duration=350)


def colour_options(raw):
    return PALETTE_DEFAULTS | json.loads(raw)


def colour_frame(url=""):
    if url:
        p = Path(QUrl(url).toLocalFile() if url.startswith("file:") else url)
        if p.is_file():
            return p
    opts = num((CFG / LIVE_FILE).read_text(), {}) if (CFG / LIVE_FILE).is_file() else {}
    if opts.get("enabled"):
        if opts.get("automatic", True):
            runtime = Path(os.getenv("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
            snapshots = [f for f in runtime.glob("orbit-wall-[ab].png") if f.is_file()]
            if snapshots:
                return max(snapshots, key=lambda f:f.stat().st_mtime_ns)
        url = opts.get("main", {}).get("poster")
        if url and Path(QUrl(url).toLocalFile()).is_file():
            return Path(QUrl(url).toLocalFile())
    return WALL


def sample_colours(path, region):
    from PIL import Image
    with Image.open(path) as im:
        im.thumbnail((256, 256), Image.Resampling.BILINEAR)
        w,h = im.size
        area = {"center":(.23,.23,.77,.77), "top":(0,0,1,.5), "bottom":(0,.5,1,1),
                "left":(0,0,.5,1), "right":(.5,0,1,1)}.get(region, (0,0,1,1))
        small = im.crop(tuple(round(a*b) for a,b in zip(area,(w,h,w,h)))).convert("RGB")
        return sorted(small.quantize(32).convert("RGB").getcolors(), reverse=True)


def create_palette(opts, samples, base_mode, previous=None):
    import colorsys
    from materialyoucolor.hct import Hct
    from materialyoucolor.dynamiccolor.material_dynamic_colors import MaterialDynamicColors
    from caelestia.utils.material.generator import get_scheme
    def rgbhex(rgb):
        return "%02x%02x%02x" % rgb
    fallback = opts["fallback"].lstrip("#")
    check(re.fullmatch("[a-fA-F0-9]{6}", fallback), "Pick a valid fallback colour.")
    seed = fallback
    method = opts["method"]
    variant = opts["variant"]
    ranked = []
    for count, rgb in samples:
        h,s,v = colorsys.rgb_to_hsv(*(c/255 for c in rgb))
        if v*100 < opts["floor"] or max(rgb)-min(rgb)<12 or s<.12:
            continue
        score = (count**.22 * s**1.6 * v**.9 if method=="vivid"
                 else count**.8 * s**.7 * v**.65)
        ranked.append((score,h,rgbhex(rgb)))
    ranked.sort(reverse=True)
    if method=="dominant" and samples:
        seed = rgbhex(samples[0][1])
        if max(samples[0][1])-min(samples[0][1]) < 10:
            variant = "monochrome"
    elif method!="fixed" and ranked:
        seed = ranked[0][2]
        if method=="secondary":
            seed = next((x[2] for x in ranked if abs((x[1]-ranked[0][1]+.5)%1-.5)>.09), seed)
    elif method!="fixed" and opts["neutral"]=="grey":
        variant="monochrome"
    mode = base_mode if opts["mode"]=="follow" else opts["mode"]
    if previous and opts["stable"] and previous.get("choices")==opts and previous.get("mode")==mode:
        before = previous.get("seed","")
        if len(before)==6 and math.dist(bytes.fromhex(before),bytes.fromhex(seed)) < opts["stable"]*4.416:
            seed = before
    source=Hct.from_int(0xff000000 | int(seed,16))
    source=Hct.from_hct((source.hue+opts["hue"])%360, min(110,max(24,source.chroma)*opts["chroma"]),source.tone)
    if opts["chroma"]==0:
        variant="monochrome"
    scheme=get_scheme(variant)(source_color_hct=source,is_dark=mode=="dark",contrast_level=opts["contrast"])
    colours={item.name: f"{item.get_hct(scheme).to_int()&0xffffff:06x}"
             for item in MaterialDynamicColors().all_colors}
    # Apply chroma to the final tones as some Material variants use fixed chroma.
    if opts["chroma"] not in (0,1) and variant!="monochrome":
        for key,value in list(colours.items()):
            if "error" in key.lower():
                continue
            tone=Hct.from_int(0xff000000|int(value,16))
            c=Hct.from_hct(tone.hue, tone.chroma*opts["chroma"],tone.tone)
            colours[key]=f"{c.to_int()&0xffffff:06x}"
    if opts["oled"] and mode=="dark":
        for k in ("surface","background","surfaceDim","surfaceContainerLowest","surfaceContainerLow"):
            colours[k]="000000"
    roles={"acc":opts["widgetAccent"], "onAcc":"on"+opts["widgetAccent"].capitalize(),
           "acc2":"tertiary" if opts["widgetAccent"]!="tertiary" else "secondary"}
    if opts["widgets"]=="full":
        roles.update(card="surfaceContainerLow",alt="surfaceContainerHigh",fg="onSurface",
                     sub="onSurfaceVariant",muted="outline",track="surfaceContainerHighest")
    widget={k:"#"+colours[v] for k,v in roles.items()} if opts["widgets"]!="off" else {}
    if opts["widgets"]=="full":
        widget["dark"]=mode=="dark"
    return dict(seed=seed, mode=mode, choices=opts, colours=colours, widget=widget,
                border=colours["primary"]+f'{round(opts["borderOpacity"]*255):02x}' if opts["borders"] else "")


def base_mode():
    p=HOME/".local/state/caelestia/scheme.json"
    return num(p.read_text(),{}).get("mode","dark") if p.is_file() else "dark"


def update_palette(url="", force=False):
    import fcntl
    STATE.mkdir(parents=True,exist_ok=True)
    target=STATE/"palette.json"
    with (STATE/"palette.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        cfg=CFG/PALETTE_CONFIG
        raw=cfg.read_text()
        opts=colour_options(raw)
        old=num(target.read_text(),{}) if target.is_file() else {}
        data={}
        if opts["enabled"]:
            if not opts["automatic"] and old and not force and old.get("choices")==opts:
                return
            samples=sample_colours(colour_frame(url),opts["region"]) if opts["method"]!="fixed" else []
            data=create_palette(opts,samples,base_mode(),None if force else old)
        if (data!=old or not target.is_file()) and cfg.read_text()==raw:
            atomic(target,dump(data))


def orbit_style():
    global ACC
    p=STATE/"palette.json"
    data=num(p.read_text(),{}) if p.exists() else {}
    ACC="#c4b3ff"
    css=STYLE
    if data.get("choices",{}).get("orbit"):
        c=data["colours"]
        ACC="#"+c["primary" if data["mode"]=="dark" else "primaryContainer"]
        if QColor(ACC).lightness()<140:
            ACC=QColor(ACC).lighter(180).name()
        for key in ("#c4b3ff","#bdaaff","#dccfff","#ab96ef","#d7cbff"):
            css=css.replace(key,ACC)
        css=css.replace("#3b3356",QColor(ACC).darker(350).name()).replace("#271b43","#101015")
    if QApplication.instance().styleSheet()!=css:
        QApplication.instance().setStyleSheet(css)



PALETTE_VIEW = """
    // Orbit wallpaper palette
    property var orbitPalette: ({})
    FileView {
        path: Quickshell.env("HOME")+"/.local/state/orbit-settings/palette.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            try { root.orbitPalette=JSON.parse(text()) }
            catch (e) { root.orbitPalette=({}) }
        }
        onLoadFailed: root.orbitPalette=({})
    }
"""
SHELL_PALETTE = PALETTE_VIEW + """
    property string orbitBase: ""
    property bool orbitBorders: false
    property var orbitPrefs: ({})
    readonly property var orbitLiveSource: typeof OrbitLive==="undefined" ? null : OrbitLive
    readonly property string orbitStill: orbitLiveSource?.poster || Wallpapers.actualCurrent
    readonly property string orbitHome: Quickshell.env("HOME")
    function orbitBorder() {
        if (!Hypr.usingLua) return
        const c=root.orbitPalette.border || ""
        if (/^[a-f0-9]{8}$/i.test(c)) {
            Hypr.extras.batchMessage(['eval hl.config({general={col={active_border="rgba('+c+')"}}})'])
            root.orbitBorders=true
        } else if (root.orbitBorders) {
            Hypr.extras.batchMessage(['eval hl.config({general={col={active_border=require("variables").activeWindowBorderColour}}})'])
            root.orbitBorders=false
        }
    }
    onOrbitPaletteChanged: {
        if (orbitBase) load(orbitBase,false)
        orbitBorder()
    }
    onOrbitStillChanged: if (orbitPrefs.enabled && orbitPrefs.automatic) orbitWait.restart()
    FileView {
        path: root.orbitHome+"/.config/caelestia/orbit-colours.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            try {
                const prior=root.orbitPrefs.enabled
                root.orbitPrefs=JSON.parse(text())
                if (prior || root.orbitPrefs.enabled || root.orbitPalette.choices) orbitWait.restart()
            } catch(e) {}
        }
    }
    Timer {
        id: orbitWait
        interval: 320
        onTriggered: {
            if (orbitSample.running || ShellState.orbitSecure || root.orbitLiveSource?.tail || root.orbitLiveSource?.preparing) {
                if (!ShellState.orbitSecure) restart()
                return
            }
            orbitSample.command=["/usr/bin/python3",root.orbitHome+"/.local/share/orbit-settings/orbit.py",
                                 "--sample-palette",root.orbitStill || ""]
            orbitSample.running=true
        }
    }
    Process { id: orbitSample }
    // End Orbit wallpaper palette
"""
WIDGET_PALETTE_V1 = PALETTE_VIEW + """
    property real orbitProgress: 1
    property var orbitOld: ({})
    property var orbitTarget: ({})
    onOrbitPaletteChanged: {
        orbitTransition.stop()
        orbitOld=current
        orbitTarget=orbitPalette.widget || {}
        const ms=orbitPalette.choices?.duration ?? 0
        if (ms>0 && orbitOld) {
            orbitTransition.duration=ms
            orbitTransition.start()
        } else orbitProgress=1
    }
    NumberAnimation {
        id: orbitTransition
        target: root
        property: "orbitProgress"
        from: 0
        to: 1
        easing.type: Easing.InOutSine
    }
    readonly property var current: {
        const dest=Object.assign({},Themes.byId(DwcStore.themeId),orbitTarget)
        if (orbitProgress<1 && orbitOld) {
            for (const key of ["card","alt","fg","sub","muted","acc","onAcc","acc2","track"]) {
                if (orbitOld[key]) dest[key]=mix(Qt.tint(orbitOld[key],"transparent"),
                                               Qt.tint(dest[key],"transparent"),orbitProgress)
            }
        }
        return dest
    }
"""
# DwcTheme.mix weights the first colour by t, so fade its weight from 1 to 0.
WIDGET_PALETTE = WIDGET_PALETTE_V1.replace(",orbitProgress)",",1-orbitProgress)").replace("    FileView {", """    function orbitReadColours() { orbitFile.reload() }
    FileView {
        id: orbitFile""", 1)
WIDGET_IPC = """    IpcHandler {
        target: "orbitWidgetColours"
        function reload(): void { DwcTheme.orbitReadColours() }
        function status(): string {
            const result={ready:DwcTheme.orbitProgress>=1}
            for (const key of ["acc","acc2","onAcc","card","alt","fg","sub","muted","track"])
                result[key]=String(DwcTheme[key])
            return JSON.stringify(result)
        }
    }

"""
OVERVIEW_PALETTE = PALETTE_VIEW + """
    property var orbitBase: ({})
    readonly property var colours: orbitPalette.choices?.overview ? orbitPalette.colours : orbitBase
"""


def palette_plan(undo=False):
    root=CFG/"quickshell"
    patches={
        root/"caelestia/services/Colours.qml":[
            ("    property bool showPreview", SHELL_PALETTE+"\n    property bool showPreview"),
            ("        const scheme = JSON.parse(data);", """        const scheme = JSON.parse(data);
        if (!isPreview) {
            root.orbitBase=data
            if (root.orbitPalette.choices?.shell) {
                scheme.colours=Object.assign({},scheme.colours,root.orbitPalette.colours)
                scheme.mode=root.orbitPalette.mode
            }
        }"""),
            ("        function onConfigReloaded(): void {\n            root.reloadHyprRules();",
             "        function onConfigReloaded(): void {\n            root.orbitBorder();\n            root.reloadHyprRules();"),
            ("        onLoaded: root.load(text(), false)", """        onLoaded: {
            root.load(text(), false)
            if (root.orbitPrefs.enabled && root.orbitPrefs.mode==="follow") orbitWait.restart()
        }""")],
        root/"desktop-widget-control/ui/DwcTheme.qml":[
            ("import QtQuick\n","import QtQuick\nimport Quickshell\nimport Quickshell.Io\n"),
            ("    readonly property var current: Themes.byId(DwcStore.themeId)",WIDGET_PALETTE),
            # Qt can interpret onAcc as a handler. Keep its public name as an alias.
            ("    readonly property color onAcc: current.onAcc",
             "    readonly property color orbitInk: current.onAcc\n    readonly property alias onAcc: root.orbitInk")],
        root/"desktop-widget-control/ui/DwcHost.qml":[
            ('    IpcHandler {\n        target: "orbitPower"',WIDGET_IPC+'    IpcHandler {\n        target: "orbitPower"')],
        root/"orbit-overview/shell.qml":[
            ("    property var colours: ({})",OVERVIEW_PALETTE),
            ("if (c?.primary && c?.onSurface) root.colours=c","if (c?.primary && c?.onSurface) root.orbitBase=c")],
    }
    before,after={},{}
    check((root/"caelestia/services/OrbitLive.qml").is_file(),"Install the live wallpaper module first.")
    with tempfile.TemporaryDirectory() as tmp:
        for file, changes in patches.items():
            check(file.is_file() and not file.is_symlink(),f"Missing {file.name}")
            text=before[file]=file.read_text()
            if file.name=="DwcTheme.qml" and text.count(WIDGET_PALETTE_V1)==1:
                text=text.replace(WIDGET_PALETTE_V1,WIDGET_PALETTE,1)
            for a,b in changes:
                if undo:
                    if b not in text and text.count(a)==1: continue
                    a,b=b,a
                elif text.count(b)==1:
                    continue
                check(text.count(a)==1,f"Unrecognized {file.name}. Kept your local edits.")
                text=text.replace(a,b,1)
            after[file]=text
            dest=Path(tmp)/file.name
            dest.write_text(text)
            cmd(qt_tool("qmlcachegen"),"-o",str(dest)+"c",str(dest))
    return before,after


def widget_call(target,method):
    return cmd("qs","ipc","-c","desktop-widget-control","call",target,method,timeout=3)


def widget_state():
    state=json.loads(widget_call("orbitPower","status"))
    check(not state.get("locked") and not state.get("editing"),
          "Unlock the desktop and finish editing widgets before refreshing the widget host.")
    return state


def verify_widget_colours():
    import time
    target=STATE/"palette.json"
    opts=colour_options((CFG/PALETTE_CONFIG).read_text())
    if opts["enabled"] and opts["widgets"]!="off":
        if not target.is_file() or not num(target.read_text(),{}).get("widget"):
            update_palette(force=True)
        check(bool(num(target.read_text(),{}).get("widget")), "Resample the wallpaper in Orbit first.")
    widget_call("orbitWidgetColours","reload")
    last={}
    for _ in range(32):
        time.sleep(.12)
        last=json.loads(widget_call("orbitWidgetColours","status"))
        expected=json.loads(target.read_text()).get("widget",{})
        if last.get("ready") and all(last.get(k,"").lower()==v.lower()
                                     for k,v in expected.items() if isinstance(v,str)):
            return "Widget accent verified • "+last["acc"].upper()
    mismatch=[k for k,v in expected.items() if isinstance(v,str) and last.get(k,"").lower()!=v.lower()]
    raise ValueError("Widget colours did not synchronise. Check " + (", ".join(mismatch) or "the colour transition") + ".")


def restart_widget_host(state,verify=True):
    import time
    cmd("qs","kill","-c","desktop-widget-control")
    time.sleep(.5)
    cmd("qs","-n","-d","-c","desktop-widget-control",timeout=20)
    for _ in range(40):
        try:
            current=json.loads(widget_call("orbitPower","status"))
            if current["total"]==state["total"]:
                break
        except (ValueError,subprocess.TimeoutExpired):
            pass
        time.sleep(.2)
    else:
        raise ValueError("Desktop Widget Control did not restore the expected widgets.")
    if state.get("hidden"): widget_call("desktopWidgets","hide")
    if state.get("manualPause"): widget_call("desktopWidgets","pause")
    if verify:
        print(verify_widget_colours(),flush=True)


def install_palette(undo=False, dry=False):
    before,after=palette_plan(undo)
    path=CFG/PALETTE_CONFIG
    check(not path.is_symlink(), "Refusing to overwrite linked settings.")
    if not path.exists() and not undo:
        before[path]=None
        after[path]=dump(PALETTE_DEFAULTS)
    if undo and path.is_file():
        before[path]=path.read_text()
        after[path]=dump(colour_options(before[path]) | {"enabled":False})
    if dry:
        print("Palette integration compiled. No changes made.")
        return
    changed=[f for f in after if before[f]!=after[f]]
    if not changed and undo: return
    check(cmd("qs","ipc","-c","caelestia","call","lock","isLocked").lower().strip()=="false",
          "Run from your unlocked Caelestia session.")
    widgets=any(f.name in ("DwcHost.qml","DwcTheme.qml") for f in changed)
    shell=any(f.name=="Colours.qml" for f in changed)
    if not changed:
        try:
            print(verify_widget_colours(),flush=True)
        except (ValueError,subprocess.TimeoutExpired):
            restart_widget_host(widget_state())
        return
    state=widget_state() if widgets else None
    backup=STATE/"palette-backups"/datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    for file in changed:
        if before[file] is not None:
            atomic(backup/file.relative_to(CFG),before[file])
    target=STATE/"palette.json"
    last=target.read_text() if target.exists() else "{}"
    saved=[]
    try:
        if undo or not target.exists(): atomic(target,"{}")
        for file in changed:
            check((file.read_text() if file.exists() else None)==before[file], f"{file.name} changed.")
            atomic(file,after[file])
            saved.append(file)
        if shell: reload_live()
        if widgets: restart_widget_host(state,not undo)
        if undo and num(last,{}).get("border"):
            cmd("hyprctl","reload","config-only")
    except Exception:
        for file in reversed(saved):
            if before[file] is None: file.unlink(missing_ok=True)
            else: atomic(file,before[file])
        atomic(target,last)
        if shell and saved: reload_live()
        if widgets and saved:
            try:
                restart_widget_host(state,False)
            except (ValueError,subprocess.TimeoutExpired):
                cmd("qs","-n","-d","-c","desktop-widget-control",timeout=20)
        raise
    print("Wallpaper colour integration removed." if undo else "Wallpaper colour controls installed.")


MODULES = {
    "palette": PALETTE_CONFIG,
    "live": LIVE_FILE,
    "bar": DRAWERS + "Interactions.qml",
    "zoom": DRAWERS + "OrbitZoom.qml",
    "overview": "quickshell/orbit-overview/shell.qml",
    "cards": "caelestia/orbit-dashboard.ini",
    "tabs": "quickshell/caelestia/modules/dashboard/Content.qml",
    "cascade": DWC + "DwcLayer.qml",
    "sleep": DWC + "DwcStore.qml",
    "data": DWC + "DwcData.qml",
    "battery": DWC + "widgets/BatteryPower.qml",
    "usage": DWC + "widgets/UsageLimits.qml",
    "memory": "hypr/orbit-memory.lua",
}
MIRROR = {"quality": 0, "audio": True, "dark": False}
MIRROR_FILE = Path(os.getenv("XDG_STATE_HOME") or HOME / ".local/state") / "orbit-phone/hotspot.json"
SHELL_FILES = {"zoom", "bar", "cards", "tabs"}
PATCHES = {}
SWITCHES = {}
BINDINGS = {}


def read_settings():
    raw = read()
    if "u" not in raw: return raw
    for name, path in MODULES.items():
        f = CFG / path
        if f.is_file() and not f.is_symlink():
            raw[name] = f.read_text()
    # Pairing credentials and device identifiers never go in restore points.
    if (CFG / "quickshell/caelestia/modules/dashboard/orbit_phone.py").is_file():
        prefs = num(MIRROR_FILE.read_text(), None) if MIRROR_FILE.exists() else {}
        if isinstance(prefs, dict) and not MIRROR_FILE.is_symlink():
            raw["mirror"] = dump({k: prefs.get(k, v) for k, v in MIRROR.items()})
    return raw


def tune(key, title, ctrl, source, pattern, hint="", factor=1, *linked):
    add(key, title, 0, ctrl, hint)
    PATCHES[key] = (factor, [(source, pattern), *linked])


def switch(key, title, line, hint=""):
    add(key, title, True, None, hint)
    SWITCHES[key] = line


pg = "Windows"
group = "Window memory"
switch("remember", "Restore each app’s last window layout",
       'require("orbit-memory") -- Orbit window memory', "Remembers split widths, maximized windows and floating size and position")
tune("rememberWait", "Wait before restoring a window", (10, 500, 5, " ms"),
     "memory", r"e\.starting=true\n    later\((\d+),function")
group = "Super + drag"
switch("moveGrab", "Left drag to move", 'hl.bind("SUPER + mouse:272", hl.dsp.window.drag(),   { mouse = true })')
switch("sizeGrab", "Right drag to resize", 'hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true })')
add("resize_on_border", "Resize from the window border", False)

page("Scrolling", "object-flip-horizontal", "Three-finger window scrolling and Super + mouse wheel")
group = "Follow your fingers"
tune("snapStrength", "Snap strength on release", (0, 1, 0.01, "%"), "u",
     r"math\.abs\(x-nearest\)<=d\.step\*([\d.]+) then x=nearest",
     "At 50%, snap within half the usual distance. Set 0% for free movement.", 2)
tune("scrollGain", "Swipe sensitivity", (0.2, 4, 0.01, "×"), "u",
     r"local orbitMoveSpeed = [\d.]+\ndo\n    local gain = ([\d.]+)")
tune("dragEase", "Drag smoothing", (0.05, 1.5, 0.01, "ds"), "u",
     r"speed=on and ([\d.]+) or orbitMoveSpeed", "Lower values follow your fingers more closely")
add("specialScroll", "Use the same controls on the special workspace", False, None,
    "Applies to the overlay opened with Super + S")
group = "Desktop reveal at either end"
for n in (25, 50, 100):
    add(f"stop{n}", f"Stop at {n}% desktop", True, None,
        "Snap targets for swipes and wheel steps" if n == 25 else "")
group = "Mouse wheel"
for key, title, line in [
    ("wheelDown", "Super + wheel down", 'hl.bind("SUPER + mouse_down",wheelAction(-1))'),
    ("wheelUp", "Super + wheel up", 'hl.bind("SUPER + mouse_up",wheelAction(1))'),
]:
    switch(key, title, "    " + line)

pg = "Panels"
group = "Edges"
tune("barDelay", "Left taskbar hover delay", (0, 1500, 10, " ms"), "bar",
     r"interval: (\d+)\n        repeat: false\n        running: root\.orbitBarPending",
     "Wait before revealing the side bar")
add("j.bar.scrollActions.workspaces", "Scroll on the bar to switch workspaces", True)
for name, title, default in [("bar", "Taskbar", 0), ("sidebar", "Sidebar", 20), ("dashboard", "Dashboard", 20)]:
    add("j." + name + ".dragThreshold", title + " drag threshold", default, (0, 250, 1, " px"))
pg = "Display & power"
group = "Lock screen"
add("j.lock.maxHowdyTries", "Gaze attempts", 2, (1, 2, 1, ""), "Your lock screen supports up to two attempts")

page("Workspaces", "view-grid", "Four-finger switching and the Material You overview")
group = "Workspace zoom"
tune("zoomDepth", "Zoom out", (0.50, 0.72, 0.01, "%"), "zoom",
     r"scale: 1-([\d.]+)\*Math.max\(root.coast", "How much the previews shrink halfway through a swipe")
tune("zoomFollow", "Swipe smoothing", (5, 90, 1, " ms"), "zoom",
     r"const follow=remaining\*\(1-Math.exp\(-dt/([\d.]+)\)\)", "", 1000)
tune("zoomBase", "Release duration", (50, 300, 5, " ms"), "zoom",
     r"duration=\(([\d.]+)\+", "Minimum before the speed adjustment", 1000)
tune("zoomExtra", "Extra time for long transitions", (0, 400, 5, " ms"), "zoom",
     r"duration=\([\d.]+\+([\d.]+)\*Math.sqrt", "", 1000)
tune("zoomChain", "Keep zoom between fast swipes", (0, 1, 0.01, "%"), "zoom",
     r"const floor=chaining \? ([\d.]+)\*ease")
group = "Workspace overview"
tune("overviewRows", "Visible rows", (1, 5, 1, ""), "overview",
     r"\(view.height\+18\)/Math.min\((\d+),Math.max\(1,count\)\)", "Limited by the available height")
tune("overviewWall", "Wallpaper opacity", (0, 1, 0.01, "%"), "overview",
     r"opacity: root.surfaceAlpha<1 \? ([\d.]+) : 0", "When translucent panels are enabled")
tune("overviewDelay", "Extra entry time", (0, 400, 5, " ms"), "overview",
     r'property: "reveal"; to: 1; (?:easing.type: Easing.Linear; )?duration: CS.Tokens.anim.durations.expressiveFastSpatial\+(\d+)')
tune("overviewScroll", "Wheel threshold", (15, 240, 5, ""), "overview",
     r"Math.abs\(dx\)>=(\d+)", "For both rows and window cards", 1, ("overview", r"Math.abs\(dy\)>=(\d+)"))
tune("overviewEdge", "Drag to next row after", (120, 1200, 10, " ms"), "overview",
     r"interval: (\d+); repeat: true\n +onTriggered: body.step")

page("Widgets", "view-list-details", "Desktop Widget Control • layout, motion and power use")
group = "Cascade after workspace zoom"
tune("cascadeWait", "Delay after landing", (0, 500, 5, " ms"), "cascade",
     r"id: orbitWave\n +PauseAnimation \{ duration: (\d+) \}")
tune("cascadeLength", "Animation duration", (0, 1600, 10, " ms"), "cascade",
     r'property: "orbitTime"; from: 0; to: 600; duration: (\d+)', "Set both times to zero for instant entry")
tune("cascadeSpacing", "Row stagger", (0, 110, 1, ""), "cascade",
     r"return rank\*Math.min\((\d+),220/", "In a 600 ms animation. Scales with duration.")
tune("cascadeRise", "Rise distance", (0, 100, 1, " px"), "cascade",
     r"tile.spring\*Math.min\((\d+),tile.height")
tune("cascadeScale", "Scale change", (0, 0.35, 0.01, "%"), "cascade", r"scale: 1-([\d.]+)\*spring")
tune("cascadeBounce", "Spring bounce", (0, 4, 0.01, "×"), "cascade",
     r"Math.cos\(([\d.]+)\*Math.PI\*phase\)")
group = "Battery saver and refresh"
tune("widgetSleep", "Sleep when covered after", (50, 3000, 10, " ms"), "sleep",
     r"id: settle\n +interval: (\d+)", "Widgets wake immediately when uncovered")
tune("widgetBounds", "Wait for windows to settle", (50, 1200, 10, " ms"), "sleep",
     r"id: refreshBounds\n +interval: (\d+)")
tune("watts", "Battery and wattage refresh", (1000, 60000, 1000, "ms"), "battery",
     r'source: "battery"; interval: (\d+)', "Only while visible and unlocked", 1,
     ("data", r'running: root.active\("battery"\) && !DwcStore.orbitLocked\n +interval: (\d+)'))
tune("batteryLow", "Low battery warning colour", (0, 0.5, 0.01, "%"), "battery",
     r"sample.pct <= (\d+) \? DwcTheme.danger", "", 0.01)
tune("usageTime", "Codex usage refresh", (30000, 900000, 1000, "ms"), "usage",
     r'source: "usage"; interval: (\d+)', "The widget’s refresh button still works immediately", 1,
     ("data", r"usageProc.orbitLast >= (\d+)-100"))
for k, name in [("cpu", "CPU"), ("mem", "Memory"), ("net", "Network")]:
    tune("limit." + k, name + " minimum refresh interval", (500, 15000, 100, " ms"),
         "data", r'interval: Math.max\((\d+), root.interval\("' + k + r'"\)\)')

page("Dashboard", "view-grid", "Cards, details and layout for each dashboard tab")


CARD_GROUPS = {
"Dashboard cards":[("profile","Profile"),("weatherTile","Weather summary"),("clock","Clock"),("calendar","Calendar"),("resources","Resource rings"),("mini","Mini player"),("flipDash","Mirror the card layout")],
"Media":[("art","Cover art"),("spectrum","Audio visualiser"),("shapes","Animated background"),("artist","Artist name"),("album","Album title"),("lyrics","Lyrics and player selector"),("flipMedia","Cover on the right")],
"Performance details":[("modelName","Processor and GPU names"),("thermal","Temperature and gauge"),("graph","Network graph"),("totals","Network session totals"),("estimate","Battery time and status"),("leftBattery","Battery on the left"),("reverseCards","Reverse storage, network and memory")],
"Weather":[("sun","Sunrise and sunset"),("current","Current conditions"),("humidity","Humidity"),("feels","Feels like"),("wind","Wind speed"),("forecast","Daily forecast")]
}

for group, items in CARD_GROUPS.items():
    for key, title in items:
        add("card." + key, title, key not in {"flipDash", "flipMedia", "leftBattery", "reverseCards"})

page("Phone", "phone", "GSConnect and scrcpy")
group = "Dashboard"
add("card.phoneTab", "Show Phone tab", True)
add("card.phoneStrip", "Show quick controls on dashboard", True)
add("phonePosition", "Phone tab position", 3, (1, 5, 1, ""), "Counts all tabs, including hidden ones")
group = "Next screen mirror"
add("mirror.quality", "Quality", 0, {0: "Native", 1: "1280 px · 45 fps", 2: "960 px · 30 fps"})
add("mirror.audio", "Forward phone audio", True)
add("mirror.dark", "Turn off phone screen", False)
pg = "Shortcuts"
group = "Orbit actions"
for name, title, tail in [
    ("first", "First window", "function() jump(true) end"),
    ("last", "Last window", "function() jump(false) end"),
    ("split", "Restore a 50% split", 'function()\n        local w ='),
    ("phone", "GSConnect", 'hl.dsp.exec_cmd("gapplication action org.gnome.Shell.Extensions.GSConnect preferences")'),
    ("studio", "Android Studio", 'hl.dsp.exec_cmd("gtk-launch android-studio")'),
    ("foot", "Foot", 'hl.dsp.exec_cmd("foot")'),
    ("nexus", "Caelestia settings", 'hl.dsp.global("caelestia:nexus")'),
]:
    key = "bind." + name
    BINDINGS[key] = r'hl\.bind\("([^"\n]+)",\s*' + re.escape(tail)
    add(key, title, "", "key")
BINDINGS["bind.split"] += r'[^\n]*\n +if not w or w.floating'
BINDINGS["kbWindowBorderedFullscreen"] = r'hl\.bind\("([^"\n]+)",function\(\)\n +local w=[^\n]+\n +if not w or not w.workspace then return end'

# Reuse the current gesture handlers when switching back from a native action.
HANDLERS = {
    "gesture3horizontal": ("Follow fingers", 'hl.gesture({fingers=3,direction="horizontal",action={start=begin,update=guarded(update,false),finish=guarded(finish,true)}})'),
    "gesture4horizontal": ("Workspace zoom", 'hl.gesture({fingers=4,direction="horizontal",action={start=begin,update=move,finish=finish}})'),
}
for k, (title, _) in HANDLERS.items():
    fields[k][4].insert(0, title)

# Group related settings together, including in search results.
page("Live wallpaper", "preferences-desktop-wallpaper", "Loop on lock and settle into a still after unlocking")
group = "Wallpaper"
add("live.enabled", "Dynamic wallpaper", False)
add("live.video", "Video", "", "clip")
group = "Playback"
add("live.seconds", "Play after unlock", 4, (0, 15, 1, " s"))
add("live.automatic", "Freeze on the last frame", True, None, "Resume from here the next time you lock")
add("live.freezeFade", "Fade into frozen frame", 1000, (0, 5000, 50, " ms"),
    "After playback, ease into the still. Set 0 for an instant stop.")
add("live.frame", "Fixed still frame", 40, (0, 100, 1, " %"), "Position along the video")
add("live.fade", "Fade to still", 650, (0, 2500, 10, " ms"))
add("live.speed", "Playback speed", 1, (0.25, 2, 0.05, "×"))
add("live.blur", "Lock screen blur", 0.22, (0, 1, 0.01, "%"))
group = "On battery"
add("live.saver", "Use still images only", False, None, "Disable playback when unplugged")
add("live.battery", "Separate battery video", "", "clip", "Leave empty to use the main video")
add("live.batteryFrame", "Battery still frame", 40, (0, 100, 1, " %"), "Applies to the separate video")

page("Wallpaper colours", "color-select", "Material You colours from the finished wallpaper")
group="Sampling"
def colour_field(k,title,control=None,hint=""):
    add("tint."+k,title,PALETTE_DEFAULTS[k],control,hint)
colour_field("enabled","Match desktop to wallpaper",None,"Switch off to bring back your saved themes")
colour_field("automatic","Update on each new still",None,"Turn off to keep the palette until you apply edits or resample")
colour_field("method","Choose colour by",{"balanced":"Balanced","dominant":"Most common","vivid":"Most vivid",
             "secondary":"Second hue","fixed":"Custom colour"})
colour_field("region","Sample area",{"full":"Whole wallpaper","center":"Centre","top":"Top half",
             "bottom":"Bottom half","left":"Left half","right":"Right half"})
colour_field("floor","Ignore dark pixels below",(0,70,1," %"),"For balanced, vivid and second hue")
colour_field("stable","Ignore small colour changes",(0,40,1," %"),"Avoid flicker between similar stills")
colour_field("neutral","For neutral images",{"fallback":"Use custom colour","grey":"Greyscale"})
colour_field("fallback","Custom colour","seed")
group="Material You"
colour_field("variant","Palette style",{"tonalspot":"Tonal spot","vibrant":"Vibrant","expressive":"Expressive",
             "fidelity":"Fidelity","content":"Content","neutral":"Neutral","rainbow":"Rainbow",
             "fruitsalad":"Fruit salad","monochrome":"Monochrome"})
colour_field("mode","Appearance",{"follow":"Follow Caelestia","dark":"Dark","light":"Light"})
colour_field("oled","Black surfaces in dark mode")
colour_field("chroma","Colour intensity",(0,2,.01,"%"))
colour_field("hue","Hue shift",(-180,180,1,"°"))
colour_field("contrast","Extra contrast",(0,1,.01,"%"))
group="Desktop elements"
colour_field("shell","Caelestia shell",None,"Bar, launcher, dashboard, notifications, quick controls and lock screen")
colour_field("overview","Workspace overview")
colour_field("borders","Focused window border")
colour_field("borderOpacity","Border opacity",(0,1,.01,"%"))
colour_field("orbit","Orbit Settings accents")
group="Desktop widgets"
colour_field("widgets","Widget colours",{"full":"Cards and accents","accent":"Accents only","off":"Keep widget theme"})
colour_field("widgetAccent","Accent tone",{"primary":"Primary","secondary":"Secondary","tertiary":"Tertiary"})
colour_field("duration","Widget colour transition",(0,2000,10," ms"))



# Asset controls use the native Caelestia paths, not custom QML patches.
ASSET_FIELDS = {
    "j.paths.sessionGif": ("Power / session menu", "root:/assets/kurukuru.gif", True,
                          "Animated GIF • beside the power buttons"),
    "j.paths.mediaGif": ("Dashboard music player", "root:/assets/bongocat.gif", True,
                        "Animated GIF • playback in the shell reacts to music"),
    "j.paths.noNotifsPic": ("Empty notification panel", "root:/assets/dino.png", False,
                           "Still image • GIFs display the first frame only"),
    "j.paths.lockNoNotifsPic": ("Empty lock-screen notifications", "root:/assets/dino.png", False,
                               "Still image • GIFs display the first frame only"),
}
page("Images & GIFs", "image-x-generic", "Choose shell assets and preview them as animated or still images")
for asset_key, (asset_title, asset_default, animated, asset_hint) in ASSET_FIELDS.items():
    group = "Animated GIFs" if animated else "Still images"
    add(asset_key, asset_title, asset_default, "asset", asset_hint)


page("Studio", "preferences-system", "Advanced settings, profiles, widgets and device tools")
page("Presets", "preferences-desktop-theme", "Choose which parts of a desktop setup to try")
ORDER = {
    "DESKTOP": ["Studio","Presets", "Appearance", "Animations", "Images & GIFs", "Live wallpaper", "Wallpaper colours", "Windows", "Scrolling", "Workspaces"],
    "INPUT": ["Touchpad", "Gestures", "Mouse & keys", "Shortcuts"],
    "EXPERIENCE": ["Panels", "Dashboard", "Widgets", "Phone", "Launcher"],
    "SYSTEM": ["Display & power", "Apps & startup", "Backups"],
}
pages = {name: pages[name] for names in ORDER.values() for name in names}
for k, (section, category, title, d, ctrl, hint) in list(fields.items()):
    if k.startswith("j.dashboard.") or k == "j.services.weatherLocation":
        section, category = "Dashboard", "Tabs and weather"
    if k == "phone":
        section, category = "Phone", "Start at login"
    if k in ("workspace_swipe_distance", "workspace_swipe_cancel_ratio", "workspace_swipe_create_new",
             "gestures.workspace_swipe_invert"):
        section, category = "Workspaces", "Workspace swipe"
    if k in ("move_snap_to_grid", "move_snap_cursor", "workspace_swipe_direction_lock", "workspace_swipe_min_speed_to_force"):
        hint = "Native swipe mode only"
    if k == "duration":
        title, hint = "Window transitions", "While plugged in"
    if k == "curve":
        title = "Window easing"
        ctrl.append("orbitFinger")
    fields[k] = (section, category, title, d, ctrl, hint)


# Orbit charge and animation controls
FX_CURVES={"custom":"Custom Bézier","standard":"Standard","specialWorkSwitch":"Smooth","emphasizedDecel":"Ease out","emphasizedAccel":"Ease in","orbitFinger":"Swipe","default":"Hyprland default"}
FX_WINDOWS={"auto":"Default","slide":"Slide","popin 85%":"Pop in · 85%","popin 60%":"Pop in · 60%"}
FX_WS={"slide":"Horizontal","slidevert":"Vertical","slidevert 15%":"Short vertical","slide 15%":"Short horizontal","fade":"Fade","slidefade":"Slide and fade","slidefadevert":"Vertical and fade"}
FX_LAYERS={"slide":"Slide","popin 80%":"Pop in","fade":"Fade"}
FX_SPEC=[
    ("windowsIn","Open windows",405,200,"specialWorkSwitch",FX_WINDOWS,"auto"),
    ("windowsOut","Close windows",405,200,"specialWorkSwitch",FX_WINDOWS,"auto"),
    ("windowsMove","Move and snap",405,200,"specialWorkSwitch",None,None),
    ("workspaces","Switch workspaces",320,250,"orbitFinger",FX_WS,"slide"),
    ("specialWorkspace","Special workspaces",400,400,"specialWorkSwitch",FX_WS,"slidevert 15%"),
    ("layersIn","Open panels",500,500,"emphasizedDecel",FX_LAYERS,"slide"),
    ("layersOut","Close panels",400,400,"emphasizedAccel",FX_LAYERS,"slide"),
    ("fadeLayers","Panel fade",500,500,"standard",None,None),
    ("border","Window borders",600,600,"standard",None,None),
    ("fadeDim","Inactive window dimming",600,600,"standard",None,None),
    ("fadeIn","Window fade in",600,600,"standard",None,None),
    ("fadeOut","Window fade out",600,600,"standard",None,None),
    ("fadeSwitch","Focus fade",600,600,"standard",None,None),
]
pg="Animations"
group="General"
add("j.appearance.anim.durations.scale","Caelestia duration scale",1.0,(0.1,3,0.05,"×"),"Lower values make shell animations faster.")
for leaf,group,ac,bat,ease,styles,style in FX_SPEC:
    prefix="fx."+leaf+"."
    add(prefix+"on",group,leaf not in {"fadeIn","fadeOut","fadeSwitch"})
    if styles: add(prefix+"style","Transition style",style,styles)
    add(prefix+"ac","Plugged in",ac,(10,2000,5," ms"))
    add(prefix+"bat","On battery",bat,(10,2000,5," ms"))
    add(prefix+"curve","Easing",ease,FX_CURVES)
    for point,initial in zip(("x1","y1","x2","y2"),(.2,0.,.1,1.)):
        add(prefix+point,"Bézier "+point.upper(),initial,(0,1,.01,"") if point[0]=="x" else (-1,2,.01,""))
FX_DEFAULT={k:f[3] for k,f in fields.items() if k.startswith("fx.")}
FX_HEADER="-- Orbit transition controls "
FX_END="-- End transition controls"
def fx_read(text):
    if FX_HEADER not in text:return {}
    line=text.split(FX_HEADER,1)[1].splitlines()[0]
    parsed=json.loads(line)
    check(isinstance(parsed,dict) and parsed.keys()<=FX_DEFAULT.keys(),"Unsupported transition data.")
    return parsed

def fx_block(data):
    rows=[]
    curves=[]
    for k,default in FX_DEFAULT.items():
        v=data[k]
        ctrl=fields[k][4]
        if ctrl is None:check(type(v)==bool,"Invalid transition toggle")
        elif isinstance(ctrl,tuple):check(type(v) in (float,int) and ctrl[0]<=v<=ctrl[1],"Invalid duration")
        else:check(v in ctrl,"Unknown animation choice")
    for leaf,_,_,_,_,styles,_ in FX_SPEC:
        k="fx."+leaf+"."
        easing=data[k+"curve"]
        if easing=="custom":
            easing="orbitEase"+leaf
            x,y,z,w=(data[k+n] for n in ("x1","y1","x2","y2"))
            curves.append('hl.curve("'+easing+'",{type="bezier",points={{%s,%s},{%s,%s}}})'%(x,y,z,w))
        row='    {leaf='+dump(leaf)+',enabled='+dump(data[k+'on'])+',ac='+str(data[k+'ac'])+',bat='+str(data[k+'bat'])+',bezier='+dump(easing)
        if styles and data[k+'style']!='auto':row+=',style='+dump(data[k+'style'])
        rows.append(row+'},')
    return FX_HEADER+json.dumps(data,sort_keys=True,separators=(',',':'))+'\n'+'\n'.join(curves)+'\nlocal orbitTransitions={\n'+'\n'.join(rows)+"""
}
local orbitOnBattery=false
local function orbitTransition(which)
    for _,v in ipairs(orbitTransitions) do
        if not which or v.leaf==which then
            hl.animation({leaf=v.leaf,enabled=v.enabled,speed=(orbitOnBattery and v.bat or v.ac)/100,
                          bezier=v.bezier,style=v.style})
        end
    end
end
"""+FX_END

def fx_write(text,data):
    block=fx_block(data)
    if FX_HEADER in text:
        return once(text,fx_block(fx_read(text)),block)
    text=once(text,"local orbitWorkspaceSpeed =",block+"\nlocal orbitWorkspaceSpeed =")
    text=once(text,"        tracking=on\n",'        if not on then orbitTransition("windowsMove") end\n        tracking=on\n')
    text=once(text,'bezier="standard",style="slide"})\n    end\n    local function begin()', 'bezier="standard",style="slide"})\n        orbitTransition("workspaces")\n    end\n    local function begin()')
    return once(text,' end\nend\npower()\nhl.on("window.active",power)',' end\n orbitOnBattery=bat\n orbitTransition()\nend\npower()\nhl.on("window.active",power)')

CHARGE_LIMIT=Path("/sys/class/power_supply/BAT0/charge_control_end_threshold")
ASUS_TOOL="/usr/bin/asusctl"
def charge_now():
    try:return int(CHARGE_LIMIT.read_text().strip())
    except (OSError,ValueError):return None

HELPERS = '''-- Orbit: follow the same workspace as Hyprland's layout dispatcher.
local function orbitScrollWorkspace()
    return hl.get_active_special_workspace() or hl.get_active_workspace()
end
local function orbitScrollWindow()
    local w=hl.get_active_window()
    if not w then return nil end
    local ws=orbitScrollWorkspace()
    if not ws or not w.workspace or w.workspace.id~=ws.id then return nil end
    return w
end
'''
SCROLL_START='-- Orbit touch scrolling'
SCROLL_END='-- End Orbit manual scrolling'
# Limit replacements to the two scrolling blocks, leaving other shortcuts alone.
def special_block(block,undo,manual):
    changes=[
        ('hl.get_active_workspace()', 'orbitScrollWorkspace()', 1 if manual else 3),
        ('hl.get_active_window()', 'orbitScrollWindow()', 2 if manual else 3),
        ('if not ws or ws.special or ws.has_fullscreen or ws.tiled_layout ~= "scrolling" then return end',
         'if not ws or ws.has_fullscreen or ws.tiled_layout ~= "scrolling" then return end', 1),
    ]
    if manual:
        changes.append(('if ws.special or ws.has_fullscreen or ws.tiled_layout ~= "scrolling" or ws.windows < 2',
                        'if ws.has_fullscreen or ws.tiled_layout ~= "scrolling" or ws.windows < 2',1))
    else:
        changes.extend([
            ('    hl.on("workspace.active",abandon)\n    hl.on("monitor.focused",abandon)',
             '    hl.on("workspace.active",abandon)\n    hl.on("workspace.special_active",abandon)\n    hl.on("monitor.focused",abandon)',1),
            ('        for _=1,2 do\n            local dx = goal - d.anchor.at.x',
             '''        for _=1,2 do
            local current=orbitScrollWorkspace()
            if not current or current.id~=d.id then abandon(); return end
            local dx = goal - d.anchor.at.x''',1),
            ('        if not d then return native() end\n        local step=d.step',
             '''        if not d then
            if hl.get_active_special_workspace() then return end
            return native()
        end
        local step=d.step''',1),
        ])
    for old,new,count in (reversed(changes) if undo else changes):
        if undo:
            old,new=new,old
        if block.count(old)!=count:
            raise ValueError("Unexpected scrolling settings. Keeping your file. Check "+old.splitlines()[0])
        block=block.replace(old,new)
    return block

def change_special(before,undo=False):
    s=before['u']
    markers=[SCROLL_START,'-- End Orbit touch scrolling','-- Orbit manual scrolling',SCROLL_END]
    if any(s.count(m)!=1 for m in markers) or s.count(HELPERS)!=int(undo):
        raise ValueError("Already applied or different Orbit configuration. No changes made.")
    if undo:
        s=s.replace(HELPERS+SCROLL_START,SCROLL_START,1)
    a,b,c,d=[s.index(m) for m in markers]
    if not a<b<c<d: raise ValueError("Unexpected block order.")
    s=s[:a]+('' if undo else HELPERS)+special_block(s[a:b],undo,False)+s[b:c]+special_block(s[c:d],undo,True)+s[d:]
    return dict(before,u=s)


OFF = "-- Orbit disabled: "
STOPS = {"stop25": 1, "stop50": 2, "stop100": 4}
ORIGINAL_STOP = "local stop=exposed<0.5 and 0 or (exposed<1.5 and 1 or (exposed<3 and 2 or 4))"
ORIGINAL_BACK = """if back>1.01 then
            -- Coming back from a full or half desktop.
            target=opposite-sign*(back>2.01 and 2 or 1)*step
        elseif back>0.01 and (not w or w.size.x>3*step) then"""
ORIGINAL_NEXT = """if out>=3.999 then return end
            local nextStop=out<0.99 and 1 or (out<1.99 and 2 or 4)"""
CUSTOM_STOP = """local stop=0
            for _,candidate in ipairs(orbitStops) do
                if math.abs(exposed-candidate)<=math.abs(exposed-stop) then stop=candidate end
            end"""
CUSTOM_BACK = """local prevStop=0
        for _,candidate in ipairs(orbitStops) do
            if candidate<back-0.01 then prevStop=candidate end
        end
        if back>1.01 then
            target=opposite-sign*prevStop*step
        elseif back>0.01 and (not w or w.size.x>3*step) then"""
CUSTOM_NEXT = """local nextStop
            for _,candidate in ipairs(orbitStops) do
                if candidate>out+0.01 then nextStop=candidate; break end
            end
            if not nextStop then return end"""
STOP_PATTERN = r"    local orbitStops=\{([124,]*)\}\n"


def once(text, old, new):
    check(text.count(old) == 1, "Window controls changed outside Orbit. Reload and try again.")
    return text.replace(old, new, 1)


def adjust_stops(u, desired):
    if re.search(STOP_PATTERN, u):
        u = re.sub(STOP_PATTERN, "", u, count=1)
        for a, b in [(CUSTOM_STOP, ORIGINAL_STOP), (CUSTOM_BACK, ORIGINAL_BACK), (CUSTOM_NEXT, ORIGINAL_NEXT)]:
            u = once(u, a, b)
    if desired == "1,2,4":
        return u
    for a, b in [(ORIGINAL_STOP, CUSTOM_STOP), (ORIGINAL_BACK, CUSTOM_BACK), (ORIGINAL_NEXT, CUSTOM_NEXT)]:
        u = once(u, a, b)
    return once(u, "    local drag\n    -- Smooth the input",
                "    local orbitStops={" + desired + "}\n    local drag\n    -- Smooth the input")


def numeric(n):
    n = round(n, 7)
    return int(n) if n == int(n) else n


def patch_value(raw, k):
    factor, patches = PATCHES[k]
    found = []
    for name, pattern in patches:
        matches = re.findall(pattern, raw.get(name, ""))
        if len(matches) != 1:
            return None
        found.append(numeric(float(matches[0]) * factor))
    return found[0] if len(set(found)) == 1 else None


def phone_tabs(raw):
    return list(re.finditer(r'(?m)^            \{\n                component: (\w+Component),\n(?:                [^\n]+\n){3}            \}(?=,?\n)', raw))


def get_custom(raw, k):
    u = raw["u"]
    if k.startswith("tint."):
        return colour_options(raw["palette"])[k[5:]] if "palette" in raw else None
    if k.startswith("live."):
        if "live" in raw:
            return num(raw["live"], {}).get(k[5:], LIVE_DEFAULTS[k[5:]])
        return None
    if k in PATCHES:
        return patch_value(raw, k)
    if k in SWITCHES:
        if k == "remember" and "memory" not in raw:
            return None
        line = SWITCHES[k]
        if u.splitlines().count(line) + u.splitlines().count(OFF + line) == 1:
            return line in u.splitlines()
    elif k in STOPS:
        m = re.search(STOP_PATTERN, u)
        if m:
            return str(STOPS[k]) in m[1].split(",")
        if ORIGINAL_STOP in u and ORIGINAL_NEXT in u:
            return True
    elif k == "specialScroll":
        if SCROLL_START in u and SCROLL_END in u:
            return HELPERS in u
    elif k in BINDINGS:
        matches = re.findall(BINDINGS[k], u)
        if len(matches) == 1:
            return matches[0]
    elif k == "phonePosition":
        names = [m[1] for m in phone_tabs(raw.get("tabs", ""))]
        if len(names) == 5 and names.count("phoneComponent") == 1:
            return names.index("phoneComponent") + 1
    elif k.startswith("card."):
        m = re.search(card_pattern(k), raw.get("cards", ""))
        if m:
            return m[1] == "true"
    elif k.startswith("mirror.") and "mirror" in raw:
        return json.loads(raw["mirror"])[k[7:]]


def card_pattern(k):
    return r"(?m)^" + re.escape(k[5:]) + r"=(true|false)$"


def is_custom(k, raw):
    return (k in PATCHES or k in SWITCHES or k in STOPS or k in ("specialScroll", "phonePosition")
            or k.startswith(("card.", "mirror.", "bind.", "live.", "tint."))
            or (k == "kbWindowBorderedFullscreen" and "-- Orbit touch scrolling" in raw["u"]))


def apply_custom(raw, out, changes, settings):
    if any(k.startswith("tint.") for k in changes):
        opts={k:settings["tint."+k] for k in PALETTE_DEFAULTS}
        if opts["enabled"]:
            create_palette(opts,[],base_mode())
        out["palette"]=dump(opts)
    if any(k.startswith("live.") for k in changes):
        out["live"] = live_json({k: settings["live."+k] for k in LIVE_DEFAULTS})
    if "specialScroll" in changes:
        out = change_special(out, not changes["specialScroll"])
    if STOPS.keys() & changes.keys():
        desired = ",".join(str(n) for k, n in STOPS.items() if settings[k])
        out["u"] = adjust_stops(out["u"], desired)
    for k, value in changes.items():
        if k in PATCHES:
            factor, patches = PATCHES[k]
            for name, pattern in patches:
                out[name] = replace(out[name], pattern, str(numeric(value / factor)))
        elif k in SWITCHES:
            line = SWITCHES[k]
            out["u"] = once(out["u"], "\n" + (OFF if value else "") + line + "\n",
                            "\n" + ("" if value else OFF) + line + "\n")
        elif is_custom(k, raw) and k in BINDINGS:
            out["u"] = replace(out["u"], BINDINGS[k], value)
        elif k == "phonePosition":
            tabs = phone_tabs(out["tabs"])
            order = [tab[0] for tab in tabs]
            order.insert(value - 1, order.pop(get_custom(raw, k) - 1))
            for tab, body in reversed(list(zip(tabs, order))):
                out["tabs"] = out["tabs"][:tab.start()] + body + out["tabs"][tab.end():]
        elif k.startswith("card."):
            out["cards"] = replace(out["cards"], card_pattern(k), dump(value))
        elif k.startswith("mirror."):
            out["mirror"] = dump(json.loads(out["mirror"]) | {k[7:]: value})

    # Swiping temporarily overrides the motion curve. Restore the chosen values
    # at the end of a swipe, even after switching from battery to AC.
    u = out["u"]
    if {"duration", "batduration"} & changes.keys() and "local orbitMoveSpeed" in u:
        u = replace(u, r"local orbitMoveSpeed = ([\d.]+)", str(settings["duration"]))
        u = replace(u, r"orbitMoveSpeed=(bat and [\d.]+ or [\d.]+)",
                    f'bat and {settings["batduration"]} or {settings["duration"]}')
        if "orbitMoveSpeed==" in u:
            u = replace(u, r"(orbitMoveSpeed==[\d.]+ and 2.5 or 3.2)", "orbitWorkspaceSpeed")
            u = once(u, "local orbitMoveSpeed =", "local orbitWorkspaceSpeed = 3.2\nlocal orbitMoveSpeed =")
            u = once(u, " orbitMoveSpeed=bat", " orbitWorkspaceSpeed=bat and 2.5 or 3.2\n orbitMoveSpeed=bat")
    if "curve" in changes and "orbitMoveSpeed" in u:
        u = replace(u, r'bezier=on and "orbitFinger" or ("[^"]+")', dump(settings["curve"]))
    out["u"] = u
    return out


# Keep personal shortcuts separate from the stock key variables and Orbit's
# other Lua patches. A shortcut never runs during editing or validation.
CUSTOM = "customShortcuts"
fields[CUSTOM] = ("Shortcuts", "Your shortcuts", "Custom shortcuts", [], "customKeys", "")
KEY_START = "-- Orbit custom shortcuts v1 "
KEY_END = "-- End Orbit custom shortcuts"
KEY_MARK = "-- Orbit shortcut position (temporary)"
MODS = {"CTRL":4, "SUPER":64, "SHIFT":1, "ALT":8}
KEY_TYPES = {"app":"Launch an app", "command":"Run a command", "file":"Open a file",
             "folder":"Open a folder", "url":"Open a website", "action":"Desktop action",
             "workspace":"Switch to workspace", "move":"Move window to workspace",
             "silent":"Move window and stay here"}
TRIGGERS = {"press":"On press", "release":"On release", "repeating":"Repeat while held",
            "long_press":"Long press"}
DESKTOP_ACTIONS = {
    "Overview":'hl.dsp.exec_cmd("/usr/bin/qs -n -c orbit-overview")',
    "Orbit Settings":'hl.dsp.exec_cmd("gtk-launch orbit-settings")',
    "Toggle desktop widgets":'hl.dsp.exec_cmd("qs ipc -c desktop-widget-control call desktopWidgets toggleVisible")',
    "Clipboard history":'hl.dsp.exec_cmd("caelestia clipboard")',
    "Emoji picker":'hl.dsp.exec_cmd("caelestia emoji -p")',
    "Pick a colour":'hl.dsp.exec_cmd("hyprpicker -a")',
    "Toggle screen recording":'hl.dsp.exec_cmd("caelestia record")',
    "Toggle floating":'hl.dsp.window.float()', "Pin window":'hl.dsp.window.pin()',
    "Centre window":'hl.dsp.window.center()', "Next window":'hl.dsp.window.cycle_next()',
    "Previous window":'hl.dsp.window.cycle_next({next=false})',
    "Focus left":'hl.dsp.layout("focus l")', "Focus right":'hl.dsp.layout("focus r")',
    "Move left":'hl.dsp.layout("swapcol l")', "Move right":'hl.dsp.layout("swapcol r")',
}
for title, action in {"App launcher":"launcher","All panels":"showall","Sidebar":"sidebar",
        "Caelestia settings":"nexus","Session menu":"session","Lock screen":"lock",
        "Region screenshot":"screenshot","Freeze screenshot":"screenshotFreeze",
        "Play or pause":"mediaToggle","Next track":"mediaNext","Previous track":"mediaPrev",
        "Increase brightness":"brightnessUp","Decrease brightness":"brightnessDown"}.items():
    DESKTOP_ACTIONS[title] = 'hl.dsp.global("caelestia:' + action + '")'


def key_symbol(text):
    import ctypes as ct
    if not hasattr(key_symbol, "lib"):
        lib=ct.CDLL("libxkbcommon.so.0")
        lib.xkb_keysym_from_name.argtypes=[ct.c_char_p,ct.c_int]
        lib.xkb_keysym_from_name.restype=ct.c_uint32
        lib.xkb_keysym_get_name.argtypes=[ct.c_uint32,ct.c_char_p,ct.c_size_t]
        key_symbol.lib=lib
    lib=key_symbol.lib
    sym=lib.xkb_keysym_from_name(text.encode(),1)
    buf=ct.create_string_buffer(128)
    check(sym and lib.xkb_keysym_get_name(sym,buf,len(buf))>0, "Unknown key. Try O, F8, Page_Down or XF86Launch1.")
    return buf.value.decode()


def chord(text):
    parts=[s.strip() for s in text.split("+")]
    aliases={"CONTROL":"CTRL","META":"SUPER","WIN":"SUPER","MOD4":"SUPER","MOD1":"ALT"}
    mods=[aliases.get(p.upper(),p.upper()) for p in parts[:-1]]
    check(len(set(mods))==len(mods) and set(mods)<=MODS.keys(),"Use Super, Ctrl, Alt or Shift before the key.")
    token=parts[-1]
    check(bool(token),"Enter a key after the modifiers.")
    key={"enter":"Return","esc":"Escape","del":"Delete","ins":"Insert","pgup":"Page_Up","pgdown":"Page_Down",
        "pgdn":"Page_Down","pageup":"Page_Up","pagedown":"Page_Down","backtab":"Tab","spacebar":"space",
        "-":"minus","=":"equal",",":"comma",".":"period","/":"slash",";":"semicolon","'":"apostrophe",
        "\\":"backslash","[":"bracketleft","]":"bracketright","`":"grave"}.get(token.lower(),token)
    if re.fullmatch(r"[A-Za-z0-9]",key):
        key=key.upper()
    elif re.fullmatch(r"mouse_(up|down|left|right)|mouse:2(7[2-9]|8[0-7])|code:[1-9]\d{0,2}",key.lower()):
        key=key.lower()
    else:
        check(re.fullmatch(r"[A-Za-z0-9_]+",key),"Use a key name like Plus, Minus or Return.")
        key=key_symbol(key)
        check(not re.fullmatch(r"(Shift|Control|Alt|Super|Meta|Hyper)(_[LR])?|ISO_Level3_Shift",key,re.I),
              "Choose a key to go with the modifier.")
    return " + ".join([m for m in MODS if m in mods]+[key])


def shortcut_id(key):
    try: return chord(key).casefold()
    except ValueError: return key.casefold().replace(" ","")


def shortcut_dispatch(row):
    import shlex
    from urllib.parse import urlsplit
    kind,target=row["kind"],row["target"]
    check(kind in KEY_TYPES and target.strip(),"Select a shortcut action and destination.")
    if kind=="action":
        check(target in DESKTOP_ACTIONS,"Select a desktop action.")
        return DESKTOP_ACTIONS[target]
    if kind in ("workspace","move","silent"):
        check(re.fullmatch(r"[1-9][0-9]{0,3}",target),"Choose a workspace number from 1 to 9999.")
        if kind=="workspace": return "hl.dsp.focus({workspace="+target+"})"
        return "hl.dsp.window.move({workspace="+target+(", follow=false" if kind=="silent" else "")+"})"
    if kind=="app":
        check(target.endswith(".desktop") and "/" not in target and not target.startswith("-"),"Choose an installed app.")
        command=shlex.join(["/usr/bin/gtk-launch",target])
    elif kind=="command":
        command=shlex.join(["/bin/sh","-c",target])
    else:
        if kind=="url":
            u=urlsplit(target)
            check(u.scheme in ("http","https") and u.hostname and not re.search(r"\s",target),"Enter an http or https URL.")
        else:
            check(Path(target).is_absolute(),"Choose a full path or a path starting with ~/ .")
        command=shlex.join(["/usr/bin/xdg-open",target])
    return "hl.dsp.exec_cmd("+dump(command)+")"


def shortcut_lua(rows):
    if not rows: return ""
    lines=[KEY_START+dump(rows)]
    for row in rows:
        check(set(row)=={"name","kind","target","key","trigger","enabled"} and type(row["enabled"]) is bool,
              "Invalid shortcut data.")
        check(all(isinstance(x,str) and not re.search(r"[\x00-\x1f\x7f]",x)
                  for k,x in row.items() if k!="enabled"),"Use a single line of plain text.")
        check(row["name"].strip() and row["trigger"] in TRIGGERS,"Choose a name and a trigger.")
        check(chord(row["key"])==row["key"],"Invalid shortcut key.")
        action=shortcut_dispatch(row)
        if row["enabled"]:
            opts="description="+dump("Orbit · "+row["name"])
            if row["trigger"]!="press": opts+=", "+row["trigger"]+"=true"
            lines.append("hl.bind( "+dump(row["key"])+", "+action+", {"+opts+"} )")
    return "\n".join(lines+[KEY_END])+"\n"


def extract_shortcuts(u):
    starts=list(re.finditer(r"(?m)^-- Orbit custom shortcuts.*$",u))
    ends=list(re.finditer(r"(?m)^-- End Orbit custom shortcuts[ \t]*(?:\n|$)",u))
    if not starts and not ends: return u,[]
    check(len(starts)==len(ends)==1 and KEY_MARK not in u,"Custom shortcut markers were edited. Original Lua preserved.")
    a,b=starts[0],ends[0]
    rows=num(a[0][len(KEY_START):],None)
    check(isinstance(rows,list) and rows and u[a.start():b.end()].rstrip("\n")==shortcut_lua(rows).rstrip("\n"),
          "The custom shortcut block was edited by hand. Original Lua preserved.")
    return u[:a.start()]+KEY_MARK+"\n"+u[b.end():],rows


def shortcut_apps():
    from gi.repository import Gio
    result={}
    for app in Gio.AppInfo.get_all():
        ident=app.get_id()
        if ident and ident.endswith(".desktop") and app.should_show():
            ico=app.get_icon()
            result[ident]=(app.get_display_name(),ico.to_string() if ico else "")
    return dict(sorted(result.items(),key=lambda pair:pair[1][0].casefold()))


# Bindings are read from the same Lua variables that Caelestia consumes.
# A workspace prefix represents all ten keys; other variables may be lists.
WS_KEYS = {
    "kbGoToWs":"Switch to workspace", "kbMoveWinToWs":"Move window to workspace",
    "kbMoveWinToWsSilent":"Move window without switching", "kbGoToWsGroup":"Switch to workspace group",
    "kbMoveWinToWsGroup":"Move window to workspace group",
}
GROUPS = {
    "Apps & shell":{
        "kbLauncher":"App launcher", "kbTerminal":"Terminal", "kbBrowser":"Browser", "kbEditor":"Editor",
        "kbFileExplorer":"File manager", "kbAudioSettings":"Audio controls", "bind.studio":"Android Studio",
        "bind.foot":"Foot terminal", "bind.phone":"GSConnect", "bind.nexus":"Caelestia settings",
        "kbShowPanels":"All panels", "kbShowSidebar":"Sidebar", "kbClearNotifs":"Clear notifications",
        "kbClipboard":"Clipboard history", "kbClipboardDel":"Delete clipboard entries",
        "kbClipboardPasteLatest":"Type the latest clipboard entry", "kbEmoji":"Emoji picker",
    },
    "Windows & scrolling":{
        "kbCloseWindow":"Close window", "kbWindowBorderedFullscreen":"Maximize", "kbWindowFullscreen":"Fullscreen",
        "kbToggleWindowFloating":"Toggle floating", "kbPinWindow":"Pin window", "kbWindowPip":"Picture in picture",
        "kbCenterWindow":"Centre window", "kbNormalizeWindow":"Resize and centre window",
        "kbWindowCycleNext":"Next window", "kbWindowCyclePrev":"Previous window",
        "bind.first":"First window", "bind.last":"Last window", "bind.split":"Restore a 50% split",
        "kbToggleGroup":"Toggle window group","kbUngroup":"Remove window from group",
        "kbGroupLockActive":"Lock active group", "kbWindowGroupCycleNext":"Next window in group",
        "kbWindowGroupCyclePrev":"Previous window in group",
    },
    "Workspaces":{
        **WS_KEYS,"kbPrevWs":"Previous workspace","kbNextWs":"Next workspace",
        "kbPrevWsGroup":"Previous workspace group","kbNextWsGroup":"Next workspace group",
        "kbMoveWinToWsNext":"Move to next workspace","kbMoveWinToWsPrev":"Move to previous workspace",
        "kbMoveWinToWsSpecial":"Move into special workspace","kbMoveWinFromWsSpecial":"Move out of special workspace",
        "kbSpecialWs":"Special workspace","kbSystemMonitorWs":"System monitor workspace",
        "kbMusicWs":"Music workspace","kbCommunicationWs":"Communication workspace","kbTodoWs":"Tasks workspace",
    },
    "Capture & media":{
        "kbScreenshot":"Screenshot","kbScreenshotFreeze":"Freeze screenshot","kbScreenshotRegion":"Region screenshot",
        "kbRecord":"Screen recording","kbRecordSound":"Record with audio","kbRecordRegion":"Record a region",
        "kbColorPicker":"Colour picker","kbMediaToggle":"Play or pause","kbMediaNext":"Next track",
        "kbMediaPrev":"Previous track","kbMediaStop":"Stop playback","kbVolumeMute":"Mute speakers",
    },
    "Session":{"kbSession":"Session menu","kbLock":"Lock screen","kbRestoreLock":"Restart shell and lock","kbSleep":"Sleep"},
}
for section,entries in GROUPS.items():
    for key,title in entries.items():
        fields[key]=("Shortcuts",section,title,"","key","")
        if key.startswith("kb"): VARS.add(key)

HARDWARE = {"XF86MonBrightnessUp":"Brightness up","XF86MonBrightnessDown":"Brightness down",
            "XF86AudioPlay":"Play or pause","XF86AudioPause":"Play or pause","XF86AudioNext":"Next track",
            "XF86AudioPrev":"Previous track","XF86AudioStop":"Stop playback","XF86AudioMute":"Mute speakers",
            "XF86AudioMicMute":"Mute microphone","XF86AudioRaiseVolume":"Volume up","XF86AudioLowerVolume":"Volume down"}
FIXED = {"CTRL + SUPER + SHIFT + R":"Stop Caelestia on release","CTRL + SUPER + ALT + R":"Restart Caelestia on release",
         "SUPER + ALT + F12":"Show test notification","SUPER + mouse_down":"Scroll windows forward",
         "SUPER + mouse_up":"Scroll windows back","SUPER + mouse:272":"Drag to move a window",
         "SUPER + mouse:273":"Drag to resize a window"}
EXTRA_ACTIONS = {"Dashboard":"dashboard","Utilities":"utilities","Clear notifications":"clearNotifs",
                 "Refresh devices":"refreshDevices","Stop playback":"mediaStop",
                 "Screenshot to clipboard":"screenshotClip","Freeze and copy screenshot":"screenshotFreezeClip"}
for title,action in EXTRA_ACTIONS.items():
    DESKTOP_ACTIONS[title]='hl.dsp.global("caelestia:'+action+'")'

def keyboard_source():
    return (CFG/"hypr/hyprland/keybinds.lua").read_text()

def mask_lua_comments(text):
    return re.sub(r'"(?:\\.|[^"\\\n])*"|--[^\n]*',
                  lambda m:" "*len(m[0]) if m[0].startswith("--") else m[0],text)

def keyboard_values(defaults,overrides):
    values={}
    for text in (defaults,overrides):
        text=mask_lua_comments(text)
        for m in re.finditer(r'\b(kb\w+)\s*=\s*(\{[^}]*\}|"[^"\n]*")',text):
            vals=tuple(x for x in re.findall(r'"([^"\n]+)"',m[2]) if x.strip())
            values[m[1]]=vals[0] if len(vals)==1 else vals
    return values

def set_keys(text,k,x):
    # Only touch literal values, never replace arbitrary Lua expressions.
    v=dump(x) if isinstance(x,str) else "{"+", ".join(dump(t) for t in x)+"}"
    literal=r'"[^"\n]*"'
    pattern=r'(?m)(?<![\w.])'+re.escape(k)+r'\s*=\s*('+literal+r'|\{\s*(?:'+literal+r'\s*,?\s*)*\})(?=\s*(?:[,}]|--))'
    # Keep indices aligned so comments and unrelated entries are preserved verbatim.
    source=mask_lua_comments(text)
    matches=list(re.finditer(pattern,source))
    assignments=re.findall(r"\b"+k+r"\s*=",source)
    if matches:
        check(len(matches)==len(assignments)==1,"Multiple overrides found for "+k)
        start,end=matches[0].span(1)
        return text[:start]+v+text[end:]
    check(not assignments and text.rstrip().endswith("}"),"Unexpected override for "+k)
    head=text.rstrip()[:-1].rstrip()
    stripped=source.rstrip()[:-1].rstrip()
    if not stripped.endswith(("{",",")):
        head=head[:len(stripped)]+","+head[len(stripped):]
    return head+"\n  "+k+"="+v+",\n}\n"

def combos(k,val):
    if k in WS_KEYS:
        return tuple(f"{val} + {n%10}" for n in range(1,11)) if val else ()
    return (val,) if isinstance(val,str) and val else tuple(val)

def fixed_keys(raw):
    user=extract_shortcuts(raw["u"])[0]
    for pattern in BINDINGS.values():
        user=re.sub(pattern,lambda m:m[0].replace(m[1],"",1),user)
    data=user+"\n"+keyboard_source()
    for filename in ("hyprland-gui.lua","hyprland.lua","orbit-memory.lua"):
        path=CFG/"hypr"/filename
        if path.is_file(): data+="\n"+path.read_text()
    data=re.sub(r"(?m)^\s*--[^\n]*","",data)
    for op,title in [("focus","Focus"),("swapcol","Move")]:
        for mods in re.findall(r'hl\.bind\("([^"]+)"\s*\.\.key,\s*hl\.dsp\.layout\("'+op+r' ',data):
            for direction in ("Left","Right"):
                yield "Windows & scrolling",title+" column "+direction.lower(),mods+direction
    for key,media in re.findall(r'(?:hl\.bind|create_bind)\(\s*"([^"]+)"|"(XF86\w+)"',data):
        key=key or media
        if key.rstrip().endswith("+"): continue
        group=("Hardware keys" if key.startswith("XF86") else "Windows & scrolling" if "mouse" in key else "Session")
        yield group,HARDWARE.get(key,FIXED.get(key,"Hyprland binding")),key

GRAB_KEYS={"moveGrab":"SUPER + mouse:272","sizeGrab":"SUPER + mouse:273"}

def current_fixed(raw,settings):
    for group,name,key in fixed_keys(raw):
        if key not in GRAB_KEYS.values():
            yield group,name,key
    for option,key in GRAB_KEYS.items():
        if settings.get(option,SWITCHES[option] in raw["u"].splitlines()):
            yield "Windows & scrolling",FIXED[key],key

def live_bindings():
    try: bindings=json.loads(cmd("hyprctl","-j","binds",timeout=2))
    except (OSError,ValueError,subprocess.TimeoutExpired): return None
    if not isinstance(bindings,list): return None
    result=[]
    for item in bindings:
        if not isinstance(item,dict) or item.get("enabled") is False: continue
        mask=item.get("modmask") or 0
        key=item.get("key") or ("code:"+str(item.get("keycode",0)))
        parts=[name for name,flag in MODS.items() if mask & flag]
        parts.extend(name for name,flag in (("MOD2",16),("MOD3",32),("MOD5",128)) if mask & flag)
        title=item.get("description") or item.get("dispatcher") or item.get("handler") or "Hyprland"
        result.append((" + ".join(parts+[key]),str(title),item.get("submap") or ""))
    return result

def live_keys():
    bindings=live_bindings()
    if bindings is None: return None
    found={}
    for key,title,submap in bindings:
        if not submap: found.setdefault(shortcut_id(key),[]).append(title)
    return found

def assigned(settings):
    for k,v in settings.items():
        if fields[k][4]=="key":
            for key in combos(k,v): yield k,key,fields[k][2]
    for i,row in enumerate(settings.get(CUSTOM,[])):
        if row["enabled"]: yield i,row["key"],row["name"]

def extra_bindings(raw,original,live):
    from collections import Counter
    saved=Counter(shortcut_id(key) for _,key,_ in assigned(original))
    saved.update(shortcut_id(key) for _,_,key in fixed_keys(raw))
    for key,title,submap in live or ():
        ident=shortcut_id(key)
        if not submap and saved[ident]:
            saved[ident]-=1
            continue
        yield "Other live bindings", (submap+" · " if submap else "")+title,key

def local_shortcuts():
    for area in ("Launcher","Session menu"):
        yield area,"Up / Down","Navigate"
        yield area,"Enter","Activate selection"
        yield area,"Esc","Close"
        yield area+" · With Vim keys enabled","Ctrl + J / Ctrl + N / Tab","Next item"
        yield area+" · With Vim keys enabled","Ctrl + K / Ctrl + P / Shift + Tab","Previous item"
    for key,action in [("Up / Down","Select workspace"),("Left / Right","Select window"),("Enter","Focus selection"),
                       ("1–9","Switch to workspace"),("Esc","Cancel drag or close")]:
        yield "Overview",key,action
    for key,action in [("Arrow keys","Move widget"),("Ctrl + D","Duplicate widget"),("Delete","Remove widget"),
                       ("Tab","Show or hide panels"),("Esc","Cancel drag or exit")]:
        yield "Widget editor",key,action
    yield "Screenshot picker","Esc","Cancel selection"
    yield "Bar popout","Esc","Close popout"
    yield "Orbit Settings","Ctrl + F","Search settings"
    yield "Orbit Settings","Ctrl + S","Apply changes"

def key_label(key):
    if key.upper()=="SUPER + SUPER_L": return "Super (tap)"
    return " + ".join({"SUPER":"Super","CTRL":"Ctrl","ALT":"Alt","SHIFT":"Shift","mouse:272":"Left button",
                       "mouse:273":"Right button","mouse_down":"Wheel down","mouse_up":"Wheel up",
                       "Page_Up":"Page Up","Page_Down":"Page Down","Prior":"Page Up","Next":"Page Down",
                       "Escape":"Esc","Return":"Enter","TAB":"Tab"}.get(p,p) for p in key.split(" + "))

def search_combo(text):
    text=text.lower().strip()
    aliases={"wheel up":"mouse_up","wheel down":"mouse_down","left button":"mouse:272",
             "right button":"mouse:273","page up":"page_up","page down":"page_down"}
    mods,_,key=text.rpartition("+")
    return shortcut_id(mods+"+"+aliases.get(key.strip(),key.strip()))

def key_search(q,*terms):
    if "+" in q and q.split("+")[-1].strip():
        wanted=search_combo(q)
        return any(search_combo(key)==wanted for term in terms
                   for key in re.split(r"\n| / ",term) if "+" in key)
    def clean(v): return re.sub(r"[\s_+·-]+","",v.lower()).replace("control","ctrl").replace("meta","super")
    haystack=" ".join(map(clean,terms))
    return clean(q) in haystack if "+" in q else all(clean(word) in haystack for word in q.split())



def check_shortcuts(raw, changes, settings, live=None):
    if not any(k==CUSTOM or k in GRAB_KEYS or fields[k][4]=="key" for k in changes): return
    old=values(raw)
    previous={shortcut_id(v) for k,v,title in assigned(old)}
    owners={shortcut_id(key):name for group,name,key in current_fixed(raw,settings)}
    if live is None: live=live_keys()
    for key,titles in (live or {}).items():
        if key not in previous or len(titles)>1: owners.setdefault(key,titles[0])
    pending=list(assigned(settings))
    for option,grab in GRAB_KEYS.items():
        if changes.get(option) is False: owners.pop(shortcut_id(grab),None)
        if changes.get(option) is True:
            for _,key,name in pending:
                check(shortcut_id(key)!=shortcut_id(grab),f"{grab} is already assigned to {name}. Edit that shortcut first.")
    for k,key,title in pending:
        if isinstance(k,int):
            if CUSTOM not in changes: continue
        elif k not in changes: continue
        check(isinstance(key,str) and key.strip(),"A shortcut needs a key.")
        if not (k=="kbLauncher" and key.upper()=="SUPER + SUPER_L"): chord(key)
        identifier=shortcut_id(key)
        unchanged=isinstance(k,int) and settings[CUSTOM][k] in old.get(CUSTOM,[])
        if not unchanged and identifier in owners:
            raise ValueError(f"{key} is already used by {owners[identifier]}. Choose another combination.")
        for other,otherkey,name in pending:
            if other!=k and shortcut_id(otherkey)==identifier:
                raise ValueError(f"{key} is already assigned to {name}. Edit that shortcut first.")



def shortcut_terms(item):
    return ("shortcuts custom "+item["name"]+" "+KEY_TYPES[item["kind"]]+" "+item["key"]+" "+item["target"]).lower()


def scalar(k):
    return r"(?<![\w.])" + re.escape(k) + r'\s*=\s*("[^"\n]*"|true|false|-?[\d.]+)'


def getval(s, k, d):
    m = re.search(scalar(k), s)
    return num(m[1], d) if m else d


def replace(s, pattern, value):
    m = re.search(pattern, s)
    check(
        m,
        "This setting changed outside Orbit. Restore a compatible configuration first. " + pattern[:40],
    )
    return s[: m.start(1)] + value + s[m.end(1) :]


def gesture(k, v, material=None):
    if v == "Disabled":
        return ""
    if k in HANDLERS and v == HANDLERS[k][0]:
        return HANDLERS[k][1]
    action = GEST[v]
    a = (
        dump(action)
        if action in ["workspace", "scroll_move", "fullscreen", "special"]
        else 'function() hl.dispatch(hl.dsp.global("caelestia:' + action + '")) end'
    )
    if action in ("overview_open", "overview_close"):
        command = "/usr/bin/qs -n -c orbit-overview" if action == "overview_open" else "/usr/bin/qs kill -c orbit-overview"
        if action=="overview_close":
            if material is None:
                overview = CFG / "quickshell/orbit-overview/shell.qml"
                material = overview.is_file() and "// Orbit Material overview" in overview.read_text()
            if material:
                command = "/usr/bin/qs ipc -c orbit-overview call overview close || " + command
        a = 'function() hl.dispatch(hl.dsp.exec_cmd(' + dump(command) + ')) end'
    if action == "special":
        a += ',workspace_name="special"'
    return "hl.gesture({fingers=" + k[7] + ',direction="' + k[8:] + '",action=' + a + "})"


def gestpat(k):
    return r"(?m)^[ \t]*(hl\.gesture\(\{fingers=" + k[7] + ',direction="' + k[8:] + r'",action=.*\}\))$'


def readgest(s, k):
    m = re.search(gestpat(k), s)
    if not m:
        return "Disabled"
    if k in HANDLERS and m[1] == HANDLERS[k][1]:
        return HANDLERS[k][0]
    if m[1] in (gesture(k, "Close overview", material=False), gesture(k, "Close overview", material=True)):
        return "Close overview"
    return next((v for v in GEST if gesture(k, v) == m[1]), "Custom")


def extra(k):
    return k.startswith(
        (
            "input.",
            "misc.",
            "cursor.",
            "decoration.",
            "general.",
            "gestures.",
            "debug.",
            "animations.",
            "start.",
        )
    )


def separate(u):
    """Keep Lua after the settings block opaque, including widget autostart hooks."""
    starts = list(re.finditer(r"(?m)^-- Orbit managed settings(?:[ \t].*)?$", u))
    ends = list(re.finditer(r"(?m)^-- End Orbit[ \t]*$", u))
    if not starts and not ends:
        return u, {}, ""
    path = CFG / FILES["u"]
    check(len(starts) == len(ends) == 1 and starts[0].end() < ends[0].start(),
          f"Missing, reversed or duplicate Orbit settings markers in {path}.")
    start, end = starts[0], ends[0]
    opts = num(start[0][len(MARK):], None)
    check(isinstance(opts, dict) and opts, f"Invalid Orbit settings header in {path}.")
    # Only replace code Orbit can reproduce. Other Orbit sections have longer end markers.
    check(u[start.start():end.end()] == format_extra(opts),
          f"The Orbit settings block in {path} was edited. Keep manual Lua outside its markers.")
    return u[:start.start()], opts, u[end.end():]


def format_extra(opts):
    if not opts:
        return ""
    out = [MARK + dump(opts)]
    for k, v in opts.items():
        check(k in fields and (extra(k) or k in NATIVE_KEYS), "Unknown override " + k)
        if k.startswith("start."):
            if v:
                out.append(
                    'hl.on("hyprland.start",function() hl.exec_cmd(' + dump(START[k[6:]]) + ") end)"
                )
        else:
            val = dump(v)
            for part in reversed(NATIVE_KEYS.get(k,k).split(".")):
                val = "{" + part + "=" + val + "}"
            out.append("hl.config(" + val + ")")
    return "\n".join(out) + "\n-- End Orbit"


def power_match(k):
    return {
        "blurEnabled": r"blur=\{enabled=(true|false)",
        "blurSize": r"size=bat and \d+ or (\d+)",
        "blurPasses": r"passes=bat and \d+ or (\d+)",
        "shadowRange": r"shadow=\{enabled=.*?, range=(\d+)",
        "shadowEnabled": r"shadow=\{enabled=(.*?), range=",
        "batblur": r"size=bat and (\d+)",
        "batpasses": r"passes=bat and (\d+)",
        "duration": r"speed=bat and [\d.]+ or ([\d.]+)",
        "batduration": r"speed=bat and ([\d.]+)",
        "curve": r'hl\.animation\(\{leaf=leaf,enabled=true,speed=[^,]+,bezier=("[^"]+")',
    }


def values(raw):
    if RULE_START in raw.get("u",""):
        return values(raw|{"u":read_rules(raw["u"])[0]})
    if "u" not in raw:
        j = json.loads(raw["j"])
        check(isinstance(j,dict),"Expected an object in shell.json")
        return {k:at(j,k[2:],SHELL_DEFAULTS.get(k,f[3])) for k,f in fields.items() if k.startswith("j.")}
    try:
        user,custom=extract_shortcuts(raw["u"])
        raw=raw|{"u":user}
    except (ValueError,TypeError,KeyError):
        custom=None
    u, opts, _ = separate(raw["u"])
    j = json.loads(raw["j"])
    defaults = (CFG / "hypr/variables.lua").read_text()
    kb=keyboard_values(defaults,raw["v"])
    enabled=set(re.findall(r"vars\.(kb\w+)",keyboard_source()))
    motion=fx_read(u)
    res = {}
    for k, (_, _, _, d, _, _) in fields.items():
        if k in FX_DEFAULT:
            res[k]=motion.get(k,d)
            continue
        if k==CUSTOM:
            if custom is None: continue
            v=custom
        elif is_custom(k, raw):
            v = get_custom(raw, k)
            if v is None:
                continue
        elif k == "shadowEnabled" and "or (not bat and " in u:
            v = "or (not bat and true)" in u
        elif k.startswith("j."):
            v = at(j, k[2:], SHELL_DEFAULTS.get(k, d))
        elif k.startswith("icon."):
            v = next((e["enabled"] for e in at(j, "bar.statusIcons", []) if e["id"] == k[5:]), None)
            if v is None: continue
        elif k.startswith("idle."):
            v = next(
                (e["timeout"] for e in at(j, "general.idle.timeouts", []) if e["idleAction"] == k[5:]), None
            )
            if v is None: continue
        elif k=="general.layout":
            v=opts.get(k,getval(u,"layout",getval((CFG/"hypr/hyprland/general.lua").read_text(),"layout",d) if (CFG/"hypr/hyprland/general.lua").is_file() else d))
        elif extra(k) or (k in NATIVE_KEYS and k in opts):
            v = opts.get(k, d)
        elif k.startswith(("gesture3", "gesture4")):
            v = readgest(u, k)
        elif k.endswith("BorderColour"):
            v = getval(raw["v"], k, "Palette")
        elif k.startswith("kb") and k in VARS:
            if k not in enabled or k not in kb: continue
            v=kb[k]
        elif k in VARS:
            v = getval(raw["v"], k, getval(defaults, k, d))
        elif k.startswith("workspace_swipe"):
            v = getval(raw["g"], k, d)
        elif k in ("sensitivity","accel_profile"):
            # Only expose a unique, existing device override. Never infer the device name.
            blocks=re.findall(r"hl\.device\(\s*\{([^{}]+)\}\s*\)",u)
            if len(blocks)!=1 or not re.search(scalar(k),blocks[0]) or len(re.findall(scalar(k),u))!=1: continue
            v=getval(blocks[0],k,d)
        elif k == "phone":
            if 'hl.exec_cmd("gapplication launch org.gnome.Shell.Extensions.GSConnect")' not in u: continue
            v = '-- Orbit off: hl.exec_cmd("gapplication launch' not in u
        elif k == "batshadow":
            if "enabled=bat and " not in u: continue
            v = "enabled=bat and true or" in u
        elif k in power_match(k):
            m = re.search(power_match(k)[k], u)
            if not m: continue
            v = num(m[1], d)
        else:
            v = getval(u, k, d)
        res[k] = v
    return res


def render(raw, changes):
    if RULE_START in raw.get("u",""):
        base,rules=read_rules(raw["u"])
        out=render(raw|{"u":base},changes)
        return out|{"u":write_rules(out["u"],rules)}
    old = values(raw)
    check(changes.keys() <= old.keys(), "A selected setting is unavailable. Reload Orbit.")
    allv = old | changes
    for k, value in changes.items():
        control = fields[k][4]
        if k in ASSET_FIELDS and value != ASSET_FIELDS[k][1]:
            path = asset_path(value)
            check(path is not None and path.is_file(), "Asset file is missing: " + str(value))
            reader = QImageReader(str(path))
            check(reader.canRead(), "Asset is not a readable image: " + str(value))
            if ASSET_FIELDS[k][2]:
                check(bytes(reader.format()).lower() == b"gif", "Choose a GIF for " + fields[k][2])
        if isinstance(control, tuple):
            check(control[0] <= value <= control[1], "Outside the allowed range for " + fields[k][2])
    if "u" not in raw:
        j=json.loads(raw["j"])
        for k,x in changes.items():
            check(k.startswith("j."),"Only shell.json is available.")
            setat(j,k[2:],x)
        if any(k.startswith("j.dashboard.show") for k in changes):
            check(any(allv["j.dashboard.show"+name] for name in ("Media","Performance","Weather")),
                  "Keep a dashboard tab visible.")
        return raw if not changes else dict(j=json.dumps(j,ensure_ascii=False,indent=4)+"\n")
    check_shortcuts(raw, changes, allv)
    # Mask commands before any of the legacy regex-based patches see them.
    existing=[]
    if KEY_START in raw["u"] or CUSTOM in changes:
        user,existing=extract_shortcuts(raw["u"])
        raw=raw|{"u":user}
        custom=shortcut_lua(allv[CUSTOM])
    else:
        custom=""
    if any(k.startswith("j.dashboard.show") or k == "card.phoneTab" for k in changes):
        check(any(allv.get("j.dashboard.show" + tab, True) for tab in ["Dashboard","Media","Performance","Weather"])
              or allv.get("card.phoneTab"), "Keep at least one dashboard tab visible.")
    u, opts, suffix = separate(raw["u"])
    had_block = bool(opts)
    v = raw["v"]
    g = raw["g"]
    j = json.loads(raw["j"])
    if any(k.startswith("idle.") for k in changes):
        check(allv.get("idle.lock",0) <= allv.get("idle.dpms off",float("inf")), "Choose a lock time no later than screen off.")
    for k, x in changes.items():
        val = dump(x)
        if k in FX_DEFAULT or k==CUSTOM or is_custom(k, raw):
            continue
        if k.startswith("j."):
            setat(j, k[2:], x)
        elif k.startswith(("idle.", "icon.")):
            icon = k.startswith("icon.")
            path, tag, prop = (
                ("bar.statusIcons", "id", "enabled")
                if icon
                else ("general.idle.timeouts", "idleAction", "timeout")
            )
            target = next((i for i in at(j, path, []) if i[tag] == k[5:]), None)
            check(target is not None, "Missing " + k + " in your current shell settings.")
            target[prop] = x
        elif k.startswith(("gesture3", "gesture4")):
            check(old[k] != "Custom", "Custom gesture found. Orbit will leave it untouched.")
            line = gesture(k, x)
            marker = "-- Orbit gesture " + k
            if k in HANDLERS and x==HANDLERS[k][0] and marker not in u and old[k]!=x:
                raise ValueError("This gesture needs the corresponding Orbit handler.")
            if k in HANDLERS and (old[k] == HANDLERS[k][0] or marker in u):
                if marker not in u:
                    u = once(u, HANDLERS[k][1], marker)
                else:
                    u = re.sub(r"(?m)^    " + re.escape(marker) + r"(?:\n    hl\.gesture\(\{fingers=" +
                               k[7] + r',direction="horizontal",action=.*\}\))?$', "    " + marker, u)
                check(u.count(marker) == 1, "Ambiguous gesture binding.")
                if x == HANDLERS[k][0]:
                    u = once(u, marker, line)
                elif line:
                    u = once(u, marker, marker + "\n    " + line)
            elif line and k in HANDLERS and x == HANDLERS[k][0]:
                raise ValueError("The original Orbit swipe handler is unavailable.")
            elif re.search(gestpat(k), u):
                u = replace(u, gestpat(k), line)
            elif line:
                u += "\n" + line + "\n"
        elif extra(k) or (k in NATIVE_KEYS and (k in opts or not re.search(scalar(k),u))):
            opts[k] = x
        elif k in VARS and k.startswith("kb"):
            v=set_keys(v,k,x)
        elif k in VARS:
            if k.endswith("BorderColour") and x == "Palette":
                v = re.sub(r"(?m)^\s*" + scalar(k) + r",?[ \t]*$", "", v)
            elif re.search(scalar(k), v):
                v = replace(v, scalar(k), val)
            else:
                check(
                    not re.search(r"\b" + k + r"\s*=", v) and v.rstrip().endswith("}"),
                    "Unexpected override for " + k,
                )
                head=v.rstrip()[:-1].rstrip()
                body=mask_lua_comments(head).rstrip()
                if not body.endswith(("{",",")):
                    head=head[:len(body)]+","+head[len(body):]
                v=head+"\n  "+k+"="+val+",\n}\n"
        elif k.startswith("workspace_swipe"):
            g = replace(g, scalar(k), val)
        elif k == "phone":
            token = 'hl.exec_cmd("gapplication launch org.gnome.Shell.Extensions.GSConnect")'
            check(token in u, "GSConnect startup line unavailable.")
            u = u.replace("-- Orbit off: " + token, token)
            if not x:
                u = u.replace(token, "-- Orbit off: " + token)
        elif k not in power_match(k) and k != "batshadow":
            u = replace(u, scalar(k), val)
        if k in power_match(k) and k != "shadowEnabled" and re.search(power_match(k)[k], u):
            u = replace(u, power_match(k)[k], val)
    if ("shadowEnabled" in changes or "batshadow" in changes) and re.search(power_match("shadowEnabled")["shadowEnabled"],u):
        u = replace(
            u,
            power_match("shadowEnabled")["shadowEnabled"],
            "bat and "
            + dump(allv["batshadow"])
            + " or (not bat and "
            + dump(allv["shadowEnabled"])
            + ")",
        )
    if opts:
        if not had_block:
            if u and not u.endswith("\n"):
                u += "\n"
            suffix = "\n"
        u += format_extra(opts) + suffix
    out = dict(raw,
        u=u,
        v=v,
        g=g,
        j=json.dumps(j, ensure_ascii=False, indent=4) + "\n" if j != json.loads(raw["j"]) else raw["j"],
    )


    out = apply_custom(raw, out, changes, allv)
    if existing:
        check(out["u"].count(KEY_MARK+"\n")==1,"Shortcut position changed. No settings saved.")
        out["u"]=out["u"].replace(KEY_MARK+"\n",custom,1)
    elif custom:
        if not out["u"].endswith("\n"): out["u"]+="\n"
        out["u"]+=custom
    if changes.keys() & FX_DEFAULT.keys():
        out["u"]=fx_write(out["u"],{k:allv[k] for k in FX_DEFAULT})
    got = values(out)
    for key, wanted in changes.items():
        check(got.get(key) == wanted, "Could not verify " + fields[key][2] + ". No changes saved.")
    return out


def validate(data):
    json.loads(data["j"])
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        dest = root / ".config"
        shutil.copytree(CFG / "hypr", dest / "hypr")
        for k, path in FILES.items():
            atomic(dest / path, data[k])
        if "memory" in data:
            atomic(dest / MODULES["memory"], data["memory"])
        (root / "run").mkdir()
        env = dict(os.environ, HOME=t, XDG_CONFIG_HOME=str(dest), XDG_RUNTIME_DIR=str(root / "run"))
        r = subprocess.run(
            ["Hyprland", "--verify-config", "-c", str(dest / "hypr/hyprland.lua")],
            capture_output=True,
            text=True,
            timeout=10,
            env=env,
        )
        log = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr)
        check(
            not r.returncode and "config ok" in log, log[-800:] or "Hyprland rejected the new settings."
        )



def load_before(raw):
    return read_settings() if raw.keys() - FILES.keys() else read()


def write_setting(name, content):
    if name == "mirror":
        # Merge just the user choices, never restore stale connection details.
        prefs = json.loads(MIRROR_FILE.read_text()) if MIRROR_FILE.is_file() else {}
        data = json.loads(content)
        check(data.keys() == MIRROR.keys(), "Unrecognized mirror settings.")
        atomic(MIRROR_FILE, dump(prefs | data))
    else:
        target = CFG / (FILES | MODULES)[name]
        check(not target.is_symlink(), f"Refusing to replace a symbolic link at {target}.")
        atomic(target, content)


def verify_modules(after, paths):
    with tempfile.TemporaryDirectory() as temp:
        for name in paths:
            if name not in MODULES or not MODULES[name].endswith(".qml"):
                continue
            file = Path(temp) / Path(MODULES[name]).name
            file.write_text(after[name])
            cmd(qt_tool("qmlcachegen"), "-o", str(file) + "c", str(file))


def restore_data(path, current):
    # Restore changed modules only. Backups from Orbit 1.0 contain four files.
    if "u" not in current:
        check(not (path/"u").exists(),"Reopen in full mode to restore this snapshot.")
        restored={"j":(path/"j").read_text()}
        values(restored)
        return restored
    check((path/"u").is_file(),"Reopen with --shell-only to restore this snapshot.")
    keys = set(FILES) | {name for name in (*MODULES, "mirror") if (path / name).is_file()}
    check(keys <= current.keys(), "A module in this restore point is no longer installed.")
    data = dict(current)
    for key in keys:
        data[key] = (path / key).read_text()
    values(data)
    return data



def snapshot(raw, changed=None):
    p = STATE / "history" / datetime.datetime.now().strftime("%Y-%m-%d  %H.%M.%S.%f")
    for k in raw:
        if changed is None or k in FILES or k in changed:
            atomic(p / k, raw[k])
    return p


def config_errors():
    # Use the human-readable IPC response. Some releases wrap JSON results.
    reply = cmd("hyprctl", "configerrors")
    parsed = num(reply, reply)
    if isinstance(parsed, dict):
        parsed = parsed.get("errors", parsed.get("configerrors", parsed))
    if parsed in (None, [], {}, ""):
        return []
    if isinstance(parsed, list):
        return [str(x) for x in parsed if x]
    if str(parsed).strip().lower().rstrip(".") in ("ok", "no config errors", "no errors"):
        return []
    return [x.strip() for x in str(parsed).splitlines() if x.strip()]


def commit(before, after, live=True):
    check(before.keys() == after.keys(), "A module changed. Reload before applying.")
    paths = [k for k in before if after[k] != before[k]]
    if "j" in paths: check(isinstance(json.loads(after["j"]),dict),"Invalid shell configuration.")
    if any(k in ("u","v","g","memory") for k in paths):
        validate(after)
    verify_modules(after, paths)
    check(load_before(before) == before, "Your configuration changed elsewhere. Reload from disk before editing.")
    if not paths:
        return
    reload = live and bool(os.getenv("HYPRLAND_INSTANCE_SIGNATURE")) and any(k in ("u", "v", "g", "memory") for k in paths)
    try:
        existing = config_errors() if reload else []
    except Exception as e:
        raise ValueError(f"Cannot query Hyprland. No files changed.\n{e}") from e
    check(load_before(before) == before, "Configuration changed. Reload before applying.")
    snapshot(before, paths)
    done = []
    stage = "Writing settings"
    try:
        for k in paths:
            write_setting(k, after[k])
            done.append(k)
        if reload:
            stage = "Reloading Hyprland"
            result = cmd("hyprctl", "reload", "config-only")
            check(result.lower() in ("", "ok"), result[:800])
            stage = "Checking Hyprland after reload"
            errors = config_errors()
            new = errors.copy()
            for item in existing:
                if item in new:
                    new.remove(item)
            check(not new, "\n".join(new)[:1600])
            if errors:
                return "Saved • existing Hyprland warnings remain"
        return "Saved • backup created"
    except Exception as e:
        for k in done:
            write_setting(k, before[k])
        detail = ""
        if reload and done:
            try:
                cmd("hyprctl", "reload", "config-only")
            except Exception as recovery:
                detail = f"\nCould not reload restored files.\n{recovery}"
        raise ValueError(f"{stage} failed. Previous files restored.\n{e}{detail}") from e



ACC = "#c4b3ff"


def label(t, style="", wrap=False):
    w = QLabel(t)
    w.setTextFormat(Qt.TextFormat.PlainText)
    if style:
        w.setStyleSheet(style)
    if wrap:
        w.setWordWrap(True)
    return w


muted = "color:#a7a6ba;font-size:12px;"


def box(layout=QHBoxLayout, margin=0, gap=8):
    w = QWidget()
    l = layout(w)
    l.setContentsMargins(*((margin,) * 4 if isinstance(margin, int) else margin))
    l.setSpacing(gap)
    return w, l


def button(text, slot, name=""):
    w = QPushButton(text)
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    w.setObjectName(name)
    w.clicked.connect(lambda: slot())
    return w


def icon(name, size=20, color="#c9c8db"):
    im = QIcon.fromTheme(name + "-symbolic", QIcon.fromTheme(name)).pixmap(size, size)
    if im.isNull():
        im = QIcon.fromTheme("preferences-system").pixmap(size, size)
    if not im.isNull():
        p = QPainter(im)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        p.fillRect(im.rect(), QColor(color))
        p.end()
    return QIcon(im)


def logo(size=80):
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 80, size / 80)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#bba8ff"))
    p.drawRoundedRect(2, 2, 76, 76, 23, 23)
    p.translate(40, 40)
    p.rotate(-36)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#24174e"), 4))
    p.drawEllipse(QRectF(-30, -13, 60, 26))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#24174e"))
    p.drawEllipse(QPointF(0, 0), 12, 12)
    p.setBrush(QColor("#fff"))
    p.drawEllipse(QPointF(24, -8), 6, 6)
    p.end()
    return pix


class Toggle(QAbstractButton):
    def __init__(self, on):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(on)
        self.setFixedSize(44, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on = self.isChecked()
        p.setPen(QColor("#fff") if self.hasFocus() else Qt.PenStyle.NoPen)
        p.setBrush(QColor(ACC if on else "#514f61"))
        p.drawRoundedRect(1, 1, 42, 24, 12, 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#2a2147" if on else "#dbd8eb"))
        p.drawEllipse(22 if on else 5, 5, 16, 16)
        p.end()


def background():
    # Caelestia caches a JPEG even when Qt cannot open the wallpaper format.
    reader = QImageReader(str(WALL))
    reader.setDecideFormatFromContent(True)
    if reader.canRead():
        reader.setScaledSize(reader.size().scaled(1040, 560, Qt.AspectRatioMode.KeepAspectRatio))
        return QPixmap.fromImage(reader.read())
    return QPixmap(str(WALL.with_name("thumbnail.jpg")))


class Preview(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setFixedHeight(164)
        self.image = background()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        w = self.width()
        h = self.height()
        v = self.app.current
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 17, 17)
        p.setClipPath(path)
        p.fillRect(self.rect(), QColor("#433b62"))
        if not self.image.isNull():
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            ih = self.image.height() * w / self.image.width()
            p.drawPixmap(QRectF(0, (h - ih) / 2, w, ih), self.image, QRectF(self.image.rect()))
        tint = QLinearGradient(0, 0, w, h)
        tint.setColorAt(0, QColor(146, 101, 244, 95))
        tint.setColorAt(0.6, QColor(33, 33, 53, 25))
        tint.setColorAt(1, QColor(255, 159, 134, 92))
        p.fillRect(self.rect(), tint)

        def rect(x, y, a, b, r, c):
            p.setBrush(QColor(c))
            p.drawRoundedRect(QRectF(x, y, a, b), r, r)

        def dot(x, y, r, c):
            p.setBrush(QColor(c))
            p.drawEllipse(QPointF(x, y), r, r)

        gap = 9 + v["windowGapsIn"] * 0.65
        out = 15 + v["windowGapsOut"] * 0.6
        a = (w - 2 * out - 32 - gap) * v["column_width"]
        b = h - 2 * out
        r = v["windowRounding"] * 0.66
        rect(0, 0, 29, h, 0, "#ed1b1925")
        for i in range(5):
            dot(14, 20 + i * 14, 4 if i == 0 else 2, ACC if not i else "#666076")
        dot(14, h - 17, 4, "#d7d2fc")
        for i in (0, 1):
            x = 32 + out + (a + gap) * i
            y = out
            if v["shadowEnabled"]:
                rect(x + 1, y + 5, a, b, r, "#40131019")
            border = min(v["windowBorderSize"], 4)
            if border:
                col = v["inactiveWindowBorderColour" if i else "activeWindowBorderColour"]
                bc = QColor(ACC if not i else "#84799c")
                if re.fullmatch(r"rgba[(][0-9a-fA-F]{8}[)]", col):
                    bc = QColor("#" + col[-3:-1] + col[5:11])
                rect(x, y, a, b, r, bc)
            c = QColor("#191720" if not i else "#27242f")
            c.setAlphaF(v["windowOpacity"] * 0.88)
            rect(x + border, y + border, a - border * 2, b - border * 2, r, c)
            for j, col in enumerate([ACC, "#847f9b", "#514e65"]):
                dot(x + 16 + 10 * j, y + 14, 2.6, col)
            if not i:
                for j, ratio in enumerate([0.36, 0.68, 0.44, 0.57, 0.26, 0.46, 0.31]):
                    rect(
                        x + 16 + (j % 3) * 8,
                        y + 31 + j * 11,
                        ratio * a,
                        4,
                        2,
                        ["#bfaaff", "#736982", "#86cfc9"][j % 3],
                    )
            else:
                rect(x + 14, y + 28, a - 28, b * 0.33, 6, "#49415f")
                for j in range(3):
                    rect(x + 14, y + b * 0.33 + 40 + j * 10, a * (0.68 - 0.11 * j), 4, 2, "#847999")
        if self.app.selected == "Appearance":
            alpha = v["j.appearance.transparency.base"] if v["j.appearance.transparency.enabled"] else 1
            c = QColor("#302b40")
            c.setAlphaF(alpha)
            rect(w / 2 - 81, h / 2 - 27, 162, 54, 15, c)
            for i in range(4):
                rect(w / 2 - 68 + i * 35, h / 2 - 14, 28, 28, 12, ACC if i < 2 else "#5a546a")
                dot(w / 2 - 54 + i * 35, h / 2, 4, "#322651" if i < 2 else "#eeeaff")
        p.end()


class Capture(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Record shortcut")
        self.key = None
        l = QVBoxLayout(self)
        l.setContentsMargins(26, 24, 26, 24)
        l.addWidget(label("Press a shortcut", "font-size:20px;font-weight:600;"))
        l.addWidget(
            label(
                "Press your keys together. Esc cancels.\nIf Hyprland intercepts a combination, type it in the editor.",
                muted,
            )
        )
        cancel=button("Cancel",self.reject)
        cancel.setAutoDefault(False)
        cancel.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        l.addWidget(cancel)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()

    def event(self,e):
        # Tab, Return, Space and arrows otherwise navigate the dialog.
        if e.type()==QEvent.Type.ShortcutOverride:
            e.accept()
            return True
        if e.type()==QEvent.Type.KeyPress:
            self.keyPressEvent(e)
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        k = e.key()
        m = e.modifiers()
        M = Qt.KeyboardModifier
        if k in (Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta):
            return
        if k == Qt.Key.Key_Escape and not m:
            self.reject()
            return
        names = [
            t
            for flag, t in [
                (M.ControlModifier, "CTRL"),
                (M.MetaModifier, "SUPER"),
                (M.ShiftModifier, "SHIFT"),
                (M.AltModifier, "ALT"),
            ]
            if m & flag
        ]
        if e.isAutoRepeat(): return
        key=QKeySequence(k).toString(QKeySequence.SequenceFormat.PortableText)
        if e.nativeVirtualKey():
            import ctypes as ct
            key_symbol("space")
            buf=ct.create_string_buffer(128)
            if key_symbol.lib.xkb_keysym_get_name(e.nativeVirtualKey(),buf,len(buf))>0:
                key=buf.value.decode()
        if key=="ISO_Left_Tab": key="Tab"
        try:
            combo=chord(" + ".join(names+[key]))
        except ValueError: return
        if not names and not re.fullmatch(r"F\d+|XF86\w+",combo): return
        self.key=combo
        self.accept()


STYLE = """
QWidget{font-family:"Adwaita Sans";font-size:14px;color:#efedf8}
QMainWindow,QDialog,QMessageBox,QWidget#root,QWidget#canvas,QMenu{background:#15151e}
QWidget#rail{background:#1c1c28;border-right:1px solid #30303e}
QLabel{background:transparent}
QPushButton,QComboBox,QLineEdit{background:#343342;border:1px solid #424051;border-radius:10px;padding:7px 12px;font-weight:500}
QPushButton:hover,QComboBox:hover{background:#454257}
QPushButton:pressed{background:#544d6c}
QPushButton:disabled{color:#777484;background:#292836;border-color:#33303d}
QPushButton#primary:enabled{background:#c4b3ff;color:#271b43;border:0;font-weight:700;padding:9px 19px}
QPushButton#primary:hover{background:#d7cbff}
QPushButton#nav{background:transparent;text-align:left;border:0;padding:10px 10px;color:#cbc9d9;font-weight:500}
QPushButton#nav:hover{background:#2a2939}
QPushButton#nav:checked{background:#3b3356;color:#e2d9ff;font-weight:650}
QPushButton#nav:focus,QComboBox:focus,QLineEdit:focus,QPushButton:focus{border:1px solid #ab96ef}
QLineEdit#search{background:#15151e;border:1px solid #383647;padding:9px;border-radius:12px}
QComboBox{padding-right:20px} QComboBox::drop-down{border:none;width:20px}
QComboBox QAbstractItemView,QListWidget{background:#292736;selection-background-color:#544b72;padding:4px}
QScrollArea{background:transparent;border:none}
QScrollBar:vertical{background:transparent;width:7px;margin:4px 0}
QScrollBar::handle:vertical{background:#504c61;border-radius:3px;min-height:48px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent}
QFrame#card{background:#22222f;border-radius:16px;border:1px solid #31313f}
QFrame#line{background:#353442;border:0}
QDoubleSpinBox{background:#191922;color:#ded5ff;border:1px solid #484457;border-radius:9px;padding:7px 3px;font-weight:600}
QDoubleSpinBox:focus{background:#292638;border-color:#c4b3ff}
QSlider{border:0;background:transparent}QSlider::groove:horizontal{height:6px;border-radius:3px;background:#474356}
QSlider::sub-page:horizontal{background:#bdaaff;border-radius:3px}
QSlider::handle:horizontal{background:#dccfff;border:2px solid #282338;width:14px;height:14px;margin:-6px 0;border-radius:9px}
QSlider::handle:horizontal:focus{background:#ffffff}
QToolTip{background-color:#352f49;color:white;padding:5px}
"""


def card():
    w = QFrame()
    w.setObjectName("card")
    l = QVBoxLayout(w)
    l.setSpacing(0)
    l.setContentsMargins(16, 3, 16, 3)
    return w, l


def showval(v, unit):
    if unit == "%":
        return f"{v * 100:.0f}%"
    if unit == "ms":
        return f"{v / 1000:g} s"
    if unit == "min":
        return f"{v / 60:g} min"
    if unit == "ds":
        return f"{v * 100:g} ms"
    return f"{v:g}" + unit



class NumberBox(QDoubleSpinBox):
    def wheelEvent(self, event):
        event.ignore()

    def textFromValue(self, value):
        return f"{value:.{self.decimals()}f}".rstrip("0").rstrip(".") if self.decimals() else str(round(value))


def number_control(parent, key, value, spec):
    lo, hi, step, unit = spec
    scale, suffix = {"%": (100, "%"), "ms": (0.001, " s"), "ds": (100, " ms"),
                     "min": (1 / 60, " min")}.get(unit, (1, unit))
    # Typed values can be more precise than a normal slider tick.
    decimals = 2 if unit == "×" or (unit == "" and step < 1) else 0
    if unit=="ms" and fields[key][0] in ("Widgets","Workspaces","Wallpaper colours","Live wallpaper"):
        scale,suffix=1," ms"
    elif unit == "ms" and step < 1000:
        decimals = 1
    resolution = 10 ** decimals
    w, layout = box(gap=9)
    s = Slider(Qt.Orientation.Horizontal)
    name = fields[key][2]
    s.setObjectName("slider." + key)
    s.setAccessibleName(name)
    s.setMinimumWidth(65)
    s.setFixedHeight(28)
    w.setMinimumWidth(172)
    w.setMaximumWidth(310)
    w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    number = NumberBox()
    number.setObjectName("value." + key)
    number.setAccessibleName(name + " value")
    number.setLocale(QLocale.c())
    number.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    number.setAlignment(Qt.AlignmentFlag.AlignCenter)
    number.setFixedWidth(94)
    number.setDecimals(decimals)
    number.setRange(lo * scale, hi * scale)
    number.setSingleStep(step * scale)
    number.setSuffix(suffix)
    number.setValue(value * scale)
    number.setToolTip(f"Enter {lo * scale:g} to {hi * scale:g}{suffix}")
    s.setRange(round(lo * scale * resolution), round(hi * scale * resolution))
    s.setSingleStep(max(1, round(step * scale * resolution)))
    s.setPageStep(max(s.singleStep(), round((s.maximum() - s.minimum()) / 10)))
    s.setValue(round(value * scale * resolution))

    def typed(n):
        with QSignalBlocker(s):
            s.setValue(round(n * resolution))
        parent.edit(key, numeric(n / scale))

    def slid(i):
        with QSignalBlocker(number):
            number.setValue(i / resolution)
        parent.edit(key, numeric(i / resolution / scale))

    number.valueChanged.connect(typed)
    s.valueChanged.connect(slid)
    layout.addWidget(s, 1)
    layout.addWidget(number)
    return w



class Slider(QSlider):
    def wheelEvent(self, e):
        e.ignore()


class Choice(QComboBox):
    def wheelEvent(self, e):
        e.ignore()


class ShortcutDialog(QDialog):
    def __init__(self,owner,index=None,seed=None):
        super().__init__(owner)
        self.owner=owner
        self.index=index
        self.apps=shortcut_apps()
        self.live=live_keys()
        self.existing=owner.current[CUSTOM][index] if index is not None else seed or {}
        data=self.existing
        self.setWindowTitle("Edit shortcut" if index is not None else "Add shortcut")
        self.setMinimumWidth(446)
        self.resize(530,595)
        layout=QVBoxLayout(self)
        layout.setContentsMargins(22,20,22,20)
        layout.setSpacing(9)
        layout.addWidget(label(self.windowTitle(),"font-size:21px;font-weight:700"))
        layout.addWidget(label("Shortcut",muted))
        row,l=box()
        self.keys=QLineEdit(data.get("key",""))
        self.keys.setPlaceholderText("Super + O")
        self.keys.setAccessibleName("Shortcut combination")
        l.addWidget(self.keys,1)
        l.addWidget(button("Record keys",self.capture))
        layout.addWidget(row)
        layout.addWidget(label("Type or record a combination. For a mouse, try Super + mouse:275 or Alt + mouse_up.",muted,True))
        row,l=box()
        self.kind=Choice()
        self.trigger=Choice()
        for k,title in KEY_TYPES.items(): self.kind.addItem(title,k)
        for k,title in TRIGGERS.items(): self.trigger.addItem(title,k)
        self.kind.setAccessibleName("Action type")
        self.trigger.setAccessibleName("Trigger")
        self.kind.setCurrentIndex(self.kind.findData(data.get("kind","app")))
        self.trigger.setCurrentIndex(self.trigger.findData(data.get("trigger","press")))
        l.addWidget(self.kind,1)
        l.addWidget(self.trigger)
        layout.addWidget(row)
        apps,al=box(QVBoxLayout)
        self.query=QLineEdit()
        self.query.setPlaceholderText("Search installed apps and Flatpaks")
        self.appList=QListWidget()
        self.appList.setMinimumHeight(105)
        self.appList.setIconSize(QSize(22,22))
        self.appList.setStyleSheet("QListWidget{border:0;border-radius:12px} QListWidget::item{padding:5px;border-radius:7px}"
                                   "QListWidget::item:selected{background:#544b72;color:white}")
        al.addWidget(self.query)
        al.addWidget(self.appList)
        self.appPane=apps
        layout.addWidget(apps,1)
        role=Qt.ItemDataRole.UserRole
        self.appList.setCurrentRow(-1)
        chosen=-1
        for ident,(name,ico) in self.apps.items():
            icon=QIcon(ico) if ico.startswith("/") else QIcon.fromTheme(ico.split(" ")[0])
            item=QListWidgetItem(icon,name,self.appList)
            item.setData(role,ident)
            item.setToolTip(ident)
            if ident==data.get("target"): chosen=self.appList.count()-1
        self.appList.setCurrentRow(chosen)
        self.query.textChanged.connect(self.filter_apps)
        self.appList.currentItemChanged.connect(self.suggest)
        self.action=Choice()
        self.action.addItems(DESKTOP_ACTIONS)
        self.action.setCurrentText(data.get("target",""))
        self.action.currentTextChanged.connect(self.suggest)
        layout.addWidget(self.action)
        self.targetPane,tl=box()
        self.target=QLineEdit()
        self.target.setAccessibleName("Destination")
        self.browse=button("Browse…",self.pick)
        tl.addWidget(self.target,1)
        tl.addWidget(self.browse)
        self.target.textChanged.connect(self.suggest)
        layout.addWidget(self.targetPane)
        self.help=label("",muted,True)
        layout.addWidget(self.help)
        self.space=QSpinBox()
        self.space.setRange(1,9999)
        self.space.setPrefix("Workspace  ")
        self.space.valueChanged.connect(self.suggest)
        layout.addWidget(self.space)
        self.gap=QWidget()
        layout.addWidget(self.gap,1)
        layout.addWidget(label("Name",muted))
        self.name=QLineEdit(data.get("name",""))
        self.name.setMaxLength(90)
        layout.addWidget(self.name)
        self.enabledBox=QCheckBox("Enabled")
        self.enabledBox.setChecked(data.get("enabled",True))
        layout.addWidget(self.enabledBox)
        self.error=label("", "color:#ffb6ad;font-size:13px",True)
        self.error.hide()
        layout.addWidget(self.error)
        row,l=box()
        l.addStretch()
        cancel=button("Cancel",self.reject)
        l.addWidget(cancel)
        self.confirm=button("Save changes" if index is not None else "Add shortcut",self.submit,"primary")
        l.addWidget(self.confirm)
        layout.addWidget(row)
        for b in self.findChildren(QPushButton): b.setAutoDefault(False)
        self.kind.currentIndexChanged.connect(self.switch)
        self.switch()
        if data.get("kind") in ("file","folder","url","command"): self.target.setText(data["target"])
        if data.get("kind") in ("workspace","move","silent"): self.space.setValue(int(data["target"]))
        self.keys.setFocus()
        if chosen>=0: self.appList.scrollToItem(self.appList.item(chosen))

    def filter_apps(self,query):
        first=None
        for i in range(self.appList.count()):
            item=self.appList.item(i)
            visible=query.casefold() in (item.text()+" "+item.toolTip()).casefold()
            item.setHidden(not visible)
            if visible and first is None: first=item
        self.appList.setCurrentRow(self.appList.row(first) if first is not None and query else -1)
        self.suggest()

    def switch(self,*_):
        k=self.kind.currentData()
        self.appPane.setVisible(k=="app")
        self.gap.setVisible(k!="app")
        self.action.setVisible(k=="action")
        self.space.setVisible(k in ("workspace","move","silent"))
        self.targetPane.setVisible(k in ("file","folder","command","url"))
        self.browse.setVisible(k in ("file","folder","command"))
        self.target.clear()
        self.target.setPlaceholderText({"url":"https://example.com","file":"~/Documents/notes.md",
            "folder":"~/Downloads","command":"Example: ptyxis --new-window"}.get(k,""))
        self.help.setText({"command":"Runs through /bin/sh when triggered. Only use commands you trust. Avoid passwords or tokens.",
            "app":"Choose an app to launch with its installed desktop entry.",
            "silent":"Send the focused window to another workspace without following it."}.get(k,""))
        self.help.setVisible(bool(self.help.text()))
        self.error.hide()
        self.suggest()

    def suggest(self,*_):
        if not hasattr(self,"name"): return
        k=self.kind.currentData()
        item=self.appList.currentItem()
        title=KEY_TYPES[k]
        if k=="app" and item: title=item.text()
        if k=="action": title=self.action.currentText()
        if k in ("file","folder") and self.target.text(): title=Path(self.target.text()).name
        if k in ("workspace","move","silent"): title+=f" {self.space.value()}"
        if k=="url": title=QUrl(self.target.text()).host() or title
        if k=="command" and self.target.text().strip(): title=self.target.text().split()[0][:50]
        self.name.setPlaceholderText(title)

    def pick(self):
        import shlex
        k=self.kind.currentData()
        if k=="folder": path=QFileDialog.getExistingDirectory(self,"Choose folder",str(HOME))
        else: path=QFileDialog.getOpenFileName(self,"Choose file",str(HOME))[0]
        if path: self.target.setText(shlex.quote(path) if k=="command" else path)

    def capture(self):
        c=Capture(self)
        if c.exec(): self.keys.setText(c.key)
        c.deleteLater()

    def submit(self):
        try:
            k=self.kind.currentData()
            target=self.target.text().strip()
            if k=="app":
                item=self.appList.currentItem()
                check(item is not None and not item.isHidden(),"Choose an installed application.")
                target=item.data(Qt.ItemDataRole.UserRole)
            if k=="action": target=self.action.currentText()
            if k in ("file","folder"):
                dest=Path(target).expanduser()
                check(target and (dest.is_file() if k=="file" else dest.is_dir()),"Choose an existing "+k+".")
                target=str(dest.absolute())
            if k in ("workspace","move","silent"): target=str(self.space.value())
            key=chord(self.keys.text())
            row=dict(kind=k,target=target,key=key,name=self.name.text().strip() or self.name.placeholderText(),
                     trigger=self.trigger.currentData(),enabled=self.enabledBox.isChecked())
            rows=self.owner.current[CUSTOM].copy()
            if self.index is None: rows.append(row)
            else: rows[self.index]=row
            shortcut_lua(rows)
            changes=self.owner.diff()|{CUSTOM:rows}
            check_shortcuts(self.owner.raw,changes,self.owner.current|changes,self.live or {})
            if row["enabled"] and not re.search(r"\b(SUPER|CTRL|ALT) \+",key) and not re.fullmatch(r"F\d+|XF86\w+",key):
                if not self.owner.ask(f"{key} may stop working for normal typing or clicking across all apps. Use it anyway?"): return
            self.rows=rows
            self.accept()
        except (ValueError,OSError,RuntimeError) as e:
            self.error.setText(str(e))
            self.error.show()


def asset_path(value):
    if not isinstance(value, str) or not value:
        return None
    if value.startswith("root:/"):
        rel = value[len("root:/"):]
        for base in (CFG / "quickshell/caelestia", HOME / ".local/share/quickshell/caelestia",
                     Path("/etc/xdg/quickshell/caelestia"), Path("/usr/share/quickshell/caelestia"), Path("/usr/lib/qt6/qml/caelestia")):
            candidate = base / rel
            if candidate.is_file():
                return candidate
        return None
    if value.startswith("file:"):
        url = QUrl(value)
        return Path(url.toLocalFile()) if url.isLocalFile() else None
    return Path(value).expanduser()


class AssetPreview(QWidget):
    """Preview exactly the mode used by the destination, with no frame cache."""
    def __init__(self, animated):
        super().__init__()
        self.animated = animated
        self.movie = None
        self.setFixedWidth(190)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.picture = QLabel()
        self.picture.setFixedSize(190, 100)
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setStyleSheet("background:rgba(120,120,150,25);border-radius:12px;")
        layout.addWidget(self.picture)
        self.status = label("", muted, True)
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)
        self.timer = QTimer(self)
        self.timer.setInterval(350)
        self.timer.timeout.connect(self.sync_playback)

    def load(self, value):
        self.timer.stop()
        if self.movie is not None:
            self.movie.stop()
            self.picture.clear()
            self.movie.deleteLater()
            self.movie = None
        self.picture.clear()
        path = asset_path(value)
        if not value:
            self.picture.setText("No custom image")
            self.status.setText("No file selected")
            return
        if path is None or not path.is_file():
            self.picture.setText("Built-in asset" if str(value).startswith("root:/") else "File unavailable")
            self.status.setText("Packaged default • preview unavailable" if str(value).startswith("root:/") else "Check file path")
            return
        reader = QImageReader(str(path))
        reader.setAutoTransform(True)
        size = reader.size()
        if size.isValid():
            reader.setScaledSize(size.scaled(QSize(180, 94), Qt.AspectRatioMode.KeepAspectRatio))
        is_gif = bytes(reader.format()).lower() == b"gif"
        first = reader.read()
        if first.isNull():
            self.picture.setText("Cannot preview")
            self.status.setText(reader.errorString())
            return
        self.picture.setPixmap(QPixmap.fromImage(first).scaled(QSize(180, 94), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        if self.animated and is_gif:
            movie = QMovie(str(path), parent=self)
            movie.setCacheMode(QMovie.CacheMode.CacheNone)
            if size.isValid():
                movie.setScaledSize(size.scaled(QSize(180, 94), Qt.AspectRatioMode.KeepAspectRatio))
            if movie.isValid() and movie.frameCount() != 1:
                self.movie = movie
                self.picture.setMovie(movie)
                movie.jumpToFrame(0)
                self.status.setText("Animated • preview at original speed")
                if self.isVisible():
                    self.timer.start()
                    self.sync_playback()
                return
            movie.deleteLater()
        self.status.setText("Still • first GIF frame" if is_gif else "Still image")

    def sync_playback(self):
        if self.movie is None:
            return
        visible = self.isVisible() and not self.window().isMinimized() and not self.picture.visibleRegion().isEmpty()
        state = self.movie.state()
        if visible and state == QMovie.MovieState.NotRunning:
            self.movie.start()
        elif state != QMovie.MovieState.NotRunning:
            self.movie.setPaused(not visible)

    def showEvent(self, event):
        super().showEvent(event)
        if self.movie is not None:
            self.timer.start()
            self.sync_playback()

    def hideEvent(self, event):
        self.timer.stop()
        if self.movie is not None and self.movie.state() == QMovie.MovieState.Running:
            self.movie.setPaused(True)
        super().hideEvent(event)


# This is a single reviewed, bundled preset. No imports of arbitrary files.
PRESET_SHA = "626075b69c3c2c60a447802d92a846bf7e20fb8e254a9fdba7c0195c7002cebb"
PREFERRED = {"ptyxis":"ptyxis --new-window", "nautilus":"nautilus --new-window",
             "zen":"flatpak run app.zen_browser.zen", "code":"code", "pavucontrol":"pavucontrol"}
APP_IDS = {"obsidian":("Obsidian","md.obsidian.Obsidian.desktop"), "chatgpt":("ChatGPT","chatgpt.desktop")}
SAFE_PAGES = {"Appearance", "Panels", "Launcher", "Dashboard", "Widgets", "Wallpaper colours", "Animations"}

def preset_file():
    return Path(__file__).resolve().parent / "presets/chandru.json"

def load_preset():
    import hashlib
    data = preset_file().read_bytes()
    check(hashlib.sha256(data).hexdigest()==PRESET_SHA, "Preset and app versions differ. Restore the matching presets/chandru.json.")
    return json.loads(data)

def preset_plan(raw,current,profile):
    # Never run commands or render videos to build a preview.
    changes,skips={},{}
    def skip(k,why):
        skips[k]=why
    shell="u" not in raw
    source=raw.get("u","")
    for k,x in profile["settings"].items():
        if k not in current:
            skip(k,"Unavailable on this setup")
            continue
        if isinstance(x,list): x=tuple(x)
        if k in ("terminal","fileExplorer","browser","editor","audioSettings"):
            x=PREFERRED[x]
            if x not in fields[k][4] or (k=="browser" and not any((base/"applications/app.zen_browser.zen.desktop").exists()
                  for base in (HOME/".local/share/flatpak/exports/share",Path("/var/lib/flatpak/exports/share")))):
                skip(k,"App unavailable")
                continue
        if x==current[k]: continue
        if k.startswith("live.") and not Path(current.get("live.video","")).is_file():
            skip(k,"Choose your own video first")
            continue
        if k.startswith("gesture3") or k.startswith("gesture4"):
            if current[k]=="Custom" or (k in HANDLERS and "-- Orbit gesture "+k not in source):
                skip(k,"Custom gesture or missing handler")
                continue
            if "overview" in x and "overview" not in raw:
                skip(k,"Overview missing")
                continue
            if "hl.gesture(" in raw.get("g",""):
                skip(k,"Existing native gestures")
                continue
        if k.startswith("workspace_swipe") and not re.search(scalar(k),raw["g"]):
            skip(k,"No matching gesture value")
            continue
        changes[k]=x
    if shell or CUSTOM not in current:
        for app in profile["appShortcuts"]:skip(app,"Requires the shortcut editor")
    if not shell and CUSTOM in current:
        rows=list(current[CUSTOM])
        try: apps=shortcut_apps()
        except (ImportError,ValueError): apps={}
        for app,key in profile["appShortcuts"].items():
            name,ident=APP_IDS[app]
            if any(i["kind"]=="app" and i["target"]==ident for i in rows): continue
            if ident not in apps or not shutil.which("gtk-launch"):
                skip(app,"Launcher unavailable")
                continue
            rows.append(dict(name=name,key=key,target=ident,enabled=True,trigger="press",kind="app"))
        if rows!=current[CUSTOM]: changes[CUSTOM]=rows
    return changes,skips

def describe_value(k,x):
    ctrl=fields[k][4]
    if k==CUSTOM: return f"{len(x)} custom shortcuts"
    if isinstance(x,bool): return "On" if x else "Off"
    if isinstance(ctrl,dict): return str(ctrl.get(x,x))
    if isinstance(ctrl,tuple):
        if ctrl[3]=="%": return f"{x*100:g}%"
        return f"{x:g}"+ctrl[3]
    if isinstance(x,tuple): return ", ".join(x) or "Unassigned"
    return str(x)

def show_preset(self):
    try:
        profile=load_preset()
        changes,skips=preset_plan(self.raw,self.current,profile)
    except Exception as exc:
        self.list.addWidget(label(str(exc),muted,True))
        return
    art,layout=card()
    self.list.addWidget(art)
    layout.setContentsMargins(18,16,18,16)
    layout.setSpacing(6)
    layout.addWidget(label("SUGGESTED   /   14-INCH LAPTOP",f"font-size:11px;font-weight:700;color:{ACC}"))
    layout.addWidget(label(profile["name"],"font-size:22px;font-weight:700"))
    layout.addWidget(label(profile["description"],"font-size:14px",True))
    layout.addWidget(label("Shell-only mode · Only shell.json settings are available." if self.shell_only else
        "Optional effects require their matching Orbit modules. Your own media and accounts stay in place.",muted,True))
    if self.dirty():
        if self.studio.count():
            self.list.addWidget(label("Studio edits are pending. Use Review below for the full file comparison.",muted,True))
        self.heading("Pending changes")
        self.list.addWidget(label("Review below, then Apply to save or Discard to start over.",muted,True))
        for key,x in self.diff().items():
            p,g,t=fields[key][:3]
            self.list.addWidget(label(p+" / "+t+"   ·   "+describe_value(key,self.orig[key])+"  →  "+describe_value(key,x),muted,True))
        return
    group_keys={p:[k for k in changes if fields[k][0]==p] for p in pages}
    checks={}
    status=label("",muted,True)
    self.list.addWidget(status)
    def selected():
        return {k:changes[k] for p,cb in checks.items() if cb.isChecked() for k in group_keys[p]}
    def refresh():
        count=len(selected())
        stage.setEnabled(bool(count))
        status.setText(f"{count} of {len(changes)} changes selected  ·  {len(skips)} unavailable  ·  Matching settings are hidden")
    def stage_now():
        patch=selected()
        try:
            check_shortcuts(self.raw,patch,self.current|patch)
            if "idle.lock" in patch or "idle.dpms off" in patch:
                v=self.current|patch
                check(v.get("idle.lock",0)<=v.get("idle.dpms off",float("inf")),"Lock must come before display off.")
        except Exception as e:
            self.warn(str(e)+" Deselect the affected section to continue.")
            return
        self.current.update(patch)
        self.rebuild()
    actions,bar=box()
    stage=button("Stage selected",stage_now,"primary")
    bar.addWidget(stage)
    bar.addWidget(button("Clear selection",lambda:[b.setChecked(False) for b in checks.values()]))
    bar.addStretch()
    self.list.addWidget(actions)
    self.list.addWidget(label("Expand a section to compare values. Stage only previews your choices. Apply saves a restore point and writes the changes.",muted,True))
    for page,keys in group_keys.items():
        if not keys: continue
        pane,stack=card()
        head,line=box(margin=(0,6,0,6))
        cb=QCheckBox(page.replace("&","&&"))
        cb.setChecked(page in SAFE_PAGES)
        cb.toggled.connect(refresh)
        checks[page]=cb
        line.addWidget(cb)
        line.addStretch()
        details,items=box(QVBoxLayout,(4,3,4,10))
        details.hide()
        for k in keys:
            f=fields[k]
            row=label(f[1]+" / "+f[2]+"   ·   "+describe_value(k,self.current[k])+"  →  "+describe_value(k,changes[k]),muted,True)
            items.addWidget(row)
            if k==CUSTOM:
                for a in changes[k][len(self.current[k]):]:
                    items.addWidget(label(a["name"]+"  ·  "+a["key"],muted,True))
        line.addWidget(button(f"Review ({len(keys)})",lambda item=details:item.setVisible(item.isHidden())))
        stack.addWidget(head)
        stack.addWidget(details)
        self.list.addWidget(pane)
    if skips:
        text="\n".join(((fields[k][0]+" / "+fields[k][2]) if k in fields else k)+"  ·  "+why for k,why in skips.items())
        skipped=label(text,muted,True)
        skipped.hide()
        self.list.addWidget(button("Show or hide unavailable settings",lambda:skipped.setVisible(skipped.isHidden())))
        self.list.addWidget(skipped)
    refresh()



class Orbit(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Orbit Settings")
        self.setWindowIcon(QIcon(logo()))
        self.raw = read_settings()
        self.orig = values(self.raw)
        self.current = self.orig.copy()
        self.studio=Studio(self,sys.modules[__name__])
        self.chargeJob=None
        self.chargeRefresh=None
        self.fxGroup="General"
        self.selected = "Presets"
        self.nav = {}
        self.preview = None
        self.process = None
        self.resize(930, 805)
        self.setMinimumSize(690, 510)
        root, l = box(gap=0)
        root.setObjectName("root")
        self.setCentralWidget(root)
        rail, rl = box(QVBoxLayout, (13, 20, 13, 12), 6)
        rail.setObjectName("rail")
        rail.setFixedWidth(210)
        l.addWidget(rail)
        brand, bl = box(margin=(7, 0, 0, 12), gap=10)
        ico = QLabel()
        ico.setPixmap(logo(36))
        bl.addWidget(ico)
        bl.addWidget(label("Orbit", "font-size:23px;font-weight:750;"))
        bl.addStretch()
        rl.addWidget(brand)
        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText("Search settings")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon("system-search", 16), QLineEdit.ActionPosition.LeadingPosition)
        rl.addWidget(self.search)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        rl.addWidget(area, 1)
        nav, nl = box(QVBoxLayout, (0, 4, 0, 0), 2)
        area.setWidget(nav)
        nav.setStyleSheet("background:transparent;")
        headings = {items[0]: title for title, items in ORDER.items()}
        self.shell_only = "u" not in self.raw
        for name, (ic, _) in pages.items():
            if self.shell_only and name not in {"Studio","Presets","Backups",*(fields[k][0] for k in self.current)}:
                continue
            if name in headings:
                cap = label(
                    headings[name],
                    "font-size:10px;font-weight:750;letter-spacing:1.2px;color:#918da7;padding:10px 9px 4px;",
                )
                nl.addWidget(cap)
            b = button("  " + name.replace("&", "&&"), lambda n=name: self.select(n), "nav")
            b.setCheckable(True)
            b.setIcon(icon(ic, 18))
            b.setIconSize(QSize(18, 18))
            self.nav[name] = b
            nl.addWidget(b)
        nl.addStretch()
        rl.addWidget(label("  Caelestia   /   Hyprland", muted))
        body, main = box(QVBoxLayout, (23, 19, 20, 15), 6)
        l.addWidget(body, 1)
        top, tl = box()
        self.title = label("", "font-size:26px;font-weight:750;")
        tl.addWidget(self.title)
        tl.addStretch()
        b = button("Reload", self.reload)
        b.setToolTip("Read settings from disk")
        tl.addWidget(b)
        main.addWidget(top)
        self.sub = label("", muted, True)
        main.addWidget(self.sub)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main.addWidget(self.scroll, 1)
        bottom, fl = box(margin=(0, 6, 0, 0))
        self.note = label("", muted, True)
        fl.addWidget(self.note, 1)
        self.restart = button("Reload shell", self.reload_shell)
        self.restart.hide()
        fl.addWidget(self.restart)
        self.reset = button("Discard", self.discard)
        self.save = button("Apply", self.apply, "primary")
        fl.addWidget(button("Review",self.studio.guard(self.studio.preview)))
        fl.addWidget(self.reset)
        fl.addWidget(self.save)
        main.addWidget(bottom)
        self.studio.start_routine()
        self.search.textChanged.connect(self.rebuild)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.search.setFocus)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.apply)
        self.rebuild()

    def select(self, name):
        if name not in self.nav: return
        if name=="Shortcuts": self.liveShortcuts=live_bindings()
        self.selected = name
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.rebuild()

    def heading(self, t):
        self.list.addWidget(
            label(t, "font-size:13px;font-weight:650;color:#c8baff;padding:8px 0 1px 2px;")
        )

    def rebuild(self, *a):
        q = self.search.text().lower().strip()
        self.preview = None
        self.live_timer = None
        self.colourTimer = None
        for name, b in self.nav.items():
            b.setChecked(not q and name == self.selected)
        self.title.setText("Search results" if q else self.selected)
        self.sub.setText("Across all pages" if q else pages[self.selected][1])
        prev = self.scroll.takeWidget()
        if prev:
            prev.deleteLater()
        self.canvas, self.list = box(QVBoxLayout, (0, 10, 8, 8), 8)
        self.canvas.setObjectName("canvas")
        self.chargeRefresh=None
        capMatch=bool(q) and all(token in "battery charging charge cap limit threshold 80% 100% asus power" for token in q.split())
        if capMatch or (not q and self.selected=="Display & power"):self.charge_panel()
        if not q and self.selected=="Animations":self.animation_panel()
        if not q:
            self.tools()
        show_custom=q and not self.shell_only and (all(w in "shortcuts custom add shortcut launch app command keyboard" for w in q.split())
                           or any(key_search(q,shortcut_terms(r),r["key"]) for r in self.current.get(CUSTOM,[])))
        if show_custom: self.shortcut_tools(q)
        show_directory=q and not self.shell_only and self.shortcut_directory(q)
        last = None
        for k, (pg, g, t, d, ctrl, hint) in fields.items():
            if k.startswith("fx.") and k.rsplit(".",1)[1] in ("x1","y1","x2","y2") and self.current.get(k.rsplit(".",1)[0]+".curve")!="custom":continue
            if k in ("duration","batduration","curve"):continue
            if not q and self.selected=="Animations":
                if k.startswith(("zoom","cascade")) or k in ("overviewDelay","tint.duration","live.fade","live.freezeFade","live.speed"):
                    pg="Animations"
                if self.fx_section(k)!=self.fxGroup:continue
                if self.fxGroup=="Wallpaper & colours":g="Wallpaper & colours"
            if k==CUSTOM or pg=="Shortcuts" or ("+" in q and (show_directory or show_custom)): continue
            if k not in self.current:
                continue
            if k in ("live.frame", "live.batteryFrame", "live.fade") and self.current.get("live.automatic"):
                continue
            if k == "live.freezeFade" and not self.current.get("live.automatic"):
                continue
            if q:
                if not all(
                    w in (" ".join([pg, g, t, hint, k])).lower().replace("touchpad", "touchpad trackpad")
                    for w in q.split()
                ):
                    continue
            elif pg != self.selected:
                continue
            if last != (pg, g):
                self.heading((pg + "   /   " if q else "") + g)
                c, cl = card()
                self.list.addWidget(c)
                last = (pg, g)
            else:
                line = QFrame()
                line.setObjectName("line")
                line.setFixedHeight(1)
                cl.addWidget(line)
            row, rl = box(margin=(0, 10, 0, 10), gap=10)
            row.setMinimumHeight(53)
            names, gl = box(QVBoxLayout, gap=2)
            gl.addWidget(label(t, "font-weight:550;", True))
            if hint:
                gl.addWidget(label(hint, muted, True))
            rl.addWidget(names, 1)
            control = self.control(k, ctrl)
            control.setAccessibleName(t)
            rl.addWidget(control, 1 if isinstance(ctrl, tuple) else 0)
            cl.addWidget(row)
        show_profile = (not q and self.selected == "Images & GIFs") or (bool(q) and all(
            term in "dashboard profile picture avatar face still image gif" for term in q.split()))
        if show_profile:
            self.profile_asset()
        if q and not capMatch and not last and not show_custom and not show_directory and not show_profile:
            self.list.addWidget(
                label("No matching controls. Try “swipe”, “blur” or “lock”.", muted, True)
            )
        self.list.addStretch()
        self.scroll.setWidget(self.canvas)
        self.scroll.verticalScrollBar().setValue(0)
        self.changed()



    def palette_tools(self):
        if "tint.enabled" not in self.current:
            self.list.addWidget(label("Run orbit.py --colours to install the wallpaper colour controls.",muted,True))
            return
        holder,layout=card()
        self.list.addWidget(holder)
        line,slots=box(gap=4)
        layout.addWidget(line)
        swatches=[]
        for name in ("Sample","Primary","Secondary","Tertiary","Surface"):
            tile=QLabel()
            tile.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tile.setFixedHeight(78)
            slots.addWidget(tile,1)
            swatches.append((name,tile))
        status=label("",muted,True)
        layout.addWidget(status)
        timer=QTimer(holder)
        timer.setSingleShot(True)
        timer.setInterval(160)
        self.colourTimer=timer
        def refresh():
            opts={k:self.current["tint."+k] for k in PALETTE_DEFAULTS}
            try:
                path=colour_frame()
                key=(path,path.stat().st_mtime_ns,opts["region"])
                if getattr(self,"sampleKey",None)!=key:
                    self.samples=sample_colours(path,opts["region"])
                    self.sampleKey=key
                p=create_palette(opts,self.samples,base_mode())
                for name,tile in swatches:
                    col="#"+(p["seed"] if name=="Sample" else p["colours"][name.lower()])
                    fg="#101014" if QColor(col).lightness()>140 else "#ffffff"
                    tile.setText(name+"\n"+col.upper())
                    tile.setStyleSheet(f"background:{col};color:{fg};border-radius:11px;font-size:12px;font-weight:600")
                status.setText("Preview from the current still • Apply to save" if opts["enabled"] else
                               "Preview only • Turn on matching below, then Apply")
            except Exception as e:
                status.setText("Preview unavailable • "+str(e)[:110])
        timer.timeout.connect(refresh)
        timer.start(0)
        def resample():
            if self.dirty() or not self.current["tint.enabled"]:
                self.warn("Enable colour matching and apply pending changes first.")
                return
            try:
                update_palette(force=True)
                refresh()
                self.note.setText(verify_widget_colours() if self.current["tint.widgets"]!="off"
                                  else "Palette refreshed")
            except Exception as e:
                self.warn(e)
        def preset(**values):
            self.current.update({"tint."+k:v for k,v in values.items()})
            self.rebuild()
        self.row(("Resample now",resample),
                 ("Balanced",lambda:preset(method="balanced",variant="tonalspot",chroma=1,hue=0,contrast=0,oled=False)),
                 ("OLED",lambda:preset(method="vivid",variant="vibrant",mode="dark",oled=True,contrast=.15)),
                 ("Soft",lambda:preset(method="balanced",variant="neutral",chroma=.75,contrast=0,oled=False)))


    def live_picker(self, k):
        container, row = box()
        def pick():
            path, _ = QFileDialog.getOpenFileName(self, "Choose a local video",
                str(Path.home() / "Videos"), "Videos (*.mp4 *.mov *.webm *.mkv *.m4v)")
            if path:
                try:
                    live_video(path)
                    self.edit(k, path)
                    self.rebuild()
                except Exception as e:
                    self.warn(e)
        def clear():
            self.edit(k, "")
            self.rebuild()
        path = self.current[k]
        b = button("Choose…" if not path else QFontMetrics(self.font()).elidedText(
            Path(path).name, Qt.TextElideMode.ElideMiddle, 136), pick)
        b.setToolTip(path)
        row.addWidget(b)
        if path and k == "live.battery":
            row.addWidget(button("Clear", clear))
        return container

    def live_tools(self):
        if "live.enabled" not in self.current:
            self.list.addWidget(label("Install the wallpaper module with orbit.py --dynamic to enable these controls.", muted, True))
            return
        self.list.addWidget(label("Smooth playback • Orbit caches silent copies up to 1920 × 1200 with keyframes every half second. Lock and desktop share playback. Originals stay untouched.", muted, True))
        picture = QLabel("Choose a video to preview your still frame")
        picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        picture.setFixedHeight(202)
        picture.setMinimumWidth(1)
        picture.setStyleSheet("background:#111119;border-radius:12px;color:#cdc7df")
        self.list.addWidget(picture)
        timer = QTimer(picture)
        timer.setSingleShot(True)
        timer.setInterval(230)
        process = QProcess(picture)
        def source():
            alt = self.live_alt and self.current["live.battery"]
            return (self.current["live.battery" if alt else "live.video"],
                    self.current["live.batteryFrame" if alt else "live.frame"])
        def request():
            if process.state() != QProcess.ProcessState.NotRunning:
                process.kill()
                timer.start()
                return
            try:
                args = live_frame(*source(), preview=True)
                process.start(args[0], args[1:])
            except Exception as exc:
                picture.setText(str(exc)[:90])
        def show_image(code, *_):
            data = bytes(process.readAllStandardOutput())
            pix = QPixmap()
            if not code and pix.loadFromData(data):
                picture.setPixmap(pix.scaled(picture.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))
            elif not timer.isActive():
                picture.setText("No preview. Pick another frame or clip.")
        def play():
            try:
                path, _ = live_video(source()[0])
                check(QProcess.startDetached("mpv", ["--no-config", "--no-audio", "--no-sub",
                    "--speed=" + str(self.current["live.speed"]), "--loop-file=inf", "--", str(path)]),
                    "Could not launch mpv.")
            except Exception as exc:
                self.warn(exc)
        self.live_alt = False
        self.live_timer = timer
        process.finished.connect(show_image)
        timer.timeout.connect(request)
        timer.start()
        self.row(("Preview loop", play), ("Use Jade", self.use_jade))
        self.list.addWidget(label("The video slows and fades into the automatic still. Set playback to 0 seconds to freeze at unlock."
            if self.current["live.automatic"] else "The desktop fades to your selected frame after playback.", muted, True))

    def use_jade(self):
        self.edit("live.video", str(STATE / "live/Jade.mp4"))
        self.rebuild()


    def asset_control(self, k):
        _, default, animated, _ = ASSET_FIELDS[k]
        w, layout = box(QVBoxLayout, gap=5)
        preview = AssetPreview(animated)
        layout.addWidget(preview, alignment=Qt.AlignmentFlag.AlignHCenter)
        filename = label("", muted, True)
        filename.setMaximumWidth(230)
        layout.addWidget(filename)
        def refresh():
            value = self.current[k]
            filename.setText(str(value).rsplit("/", 1)[-1] if value else "No custom asset")
            filename.setToolTip(str(value))
            preview.load(value)
        def choose():
            current = asset_path(self.current[k])
            start = current.parent if current and current.is_file() else CFG / "caelestia/gifs"
            path, _ = QFileDialog.getOpenFileName(self, "Choose shell asset", str(start if start.exists() else HOME),
                "GIF images (*.gif)" if animated else "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.svg)")
            if not path:
                return
            reader = QImageReader(path)
            if not reader.canRead() or (animated and bytes(reader.format()).lower() != b"gif"):
                self.warn("Choose a readable GIF." if animated else "Choose a readable image.")
                return
            self.edit(k, path)
            refresh()
        def reset():
            self.edit(k, default)
            refresh()
        controls, cl = box(gap=4)
        cl.addWidget(button("Choose…", choose))
        cl.addWidget(button("Default", reset))
        layout.addWidget(controls)
        refresh()
        return w

    def profile_asset(self):
        self.heading("Dashboard profile picture • still image")
        holder, hl = card()
        row, rl = box(margin=(0, 10, 0, 10), gap=10)
        info, il = box(QVBoxLayout, gap=4)
        il.addWidget(label("Profile picture", "font-weight:550;", True))
        il.addWidget(label("Still image • GIFs use the first frame. Saved separately to ~/.face after confirmation.", muted, True))
        rl.addWidget(info, 1)
        area, al = box(QVBoxLayout, gap=5)
        preview = AssetPreview(False)
        dest = HOME / ".face"
        preview.load(str(dest) if dest.is_file() else "")
        al.addWidget(preview)
        def choose():
            path, _ = QFileDialog.getOpenFileName(self, "Choose dashboard profile picture", str(HOME / "Pictures"),
                                                "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.svg)")
            if not path:
                return
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            img = reader.read()
            if img.isNull():
                self.warn(reader.errorString())
                return
            preview.load(path)
            if not self.ask("Use this still image as your dashboard profile picture now? This is independent of Apply."):
                preview.load(str(dest) if dest.is_file() else "")
                return
            tmp = None
            try:
                if dest.is_file() or dest.is_symlink():
                    backup = STATE / "asset-backups" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                    backup.mkdir(parents=True, exist_ok=False)
                    shutil.copy2(dest, backup / "face", follow_symlinks=False)
                fd, tmp = tempfile.mkstemp(prefix=".orbit-face-", dir=HOME)
                os.close(fd)
                check(img.save(tmp, "PNG"), "Could not save profile image")
                os.replace(tmp, dest)
                self.note.setText("Profile picture saved • reopen dashboard")
            except Exception as e:
                self.warn(e)
            finally:
                if tmp and os.path.exists(tmp):
                    os.unlink(tmp)
                preview.load(str(dest) if dest.is_file() else "")
        al.addWidget(button("Choose…", choose))
        rl.addWidget(area)
        hl.addWidget(row)
        self.list.addWidget(holder)

    def control(self, k, c):
        v = self.current[k]
        if c is None:
            w = Toggle(bool(v))
            w.toggled.connect(lambda x: self.edit(k, x))
        elif isinstance(c, tuple):
            w = number_control(self, k, v, c)
        elif c == "seed":
            def choose_seed():
                colour=QColorDialog.getColor(QColor(self.current[k]),self,"Wallpaper accent")
                if colour.isValid():
                    self.edit(k,colour.name())
                    w.setText(colour.name().upper())
            w=button(v.upper(),choose_seed)
        elif c == "asset":
            w = self.asset_control(k)
        elif c == "clip":
            w = self.live_picker(k)
        elif c == "text":
            w = QLineEdit(v)
            w.setMaximumWidth(186)
            w.setMaxLength(100)
            w.textEdited.connect(lambda x: self.edit(k, x))
        elif c == "colour":
            w, l = box()

            def pick():
                curr = self.current[k]
                colour = QColor(ACC) if curr == "Palette" else QColor("#" + curr[-3:-1] + curr[5:11])
                c2 = QColorDialog.getColor(
                    colour, self, "Border colour", QColorDialog.ColorDialogOption.ShowAlphaChannel
                )
                if c2.isValid():
                    self.edit(k, "rgba(" + c2.name()[1:] + format(c2.alpha(), "02x") + ")")
                    choose.setText(c2.name().upper())

            def palette():
                self.edit(k, "Palette")
                choose.setText("Palette")

            choose = button(v if v == "Palette" else "#" + v[5:11].upper(), pick)
            l.addWidget(choose)
            l.addWidget(button("Auto", palette))
        elif c == "key":

            def record():
                dialog = Capture(self)
                if dialog.exec():
                    self.edit(k, dialog.key)
                    w.setText(dialog.key)

            w = button(v, record)
        else:
            w = Choice()
            opts = c if isinstance(c, dict) else {t: t for t in c}
            if v not in opts:
                opts = {v: str(v), **opts}
            for x, t in opts.items():
                w.addItem(t if t != "flat" else "Flat", x)
            w.setCurrentIndex(list(opts).index(v))
            w.setMaximumWidth(198)
            if k.startswith(("gesture3", "gesture4")) and v == "Custom":
                w.setEnabled(False)
                w.setToolTip("This swipe uses a custom action in hypr-user.lua.")
            w.currentIndexChanged.connect(lambda i: self.edit(k, w.itemData(i)))
        return w

    def edit(self, k, x):
        self.current[k] = x
        if k.startswith("j."):self.studio.pending.pop(k[2:],None)
        if k.startswith("tint.") and self.colourTimer:
            self.colourTimer.start()
        if k == "live.automatic" or (k.startswith("fx.") and k.endswith(".curve")):
            offset = self.scroll.verticalScrollBar().value()
            self.rebuild()
            self.scroll.verticalScrollBar().setValue(offset)
            return
        if k in ("live.frame", "live.batteryFrame") and self.live_timer:
            self.live_alt = k == "live.batteryFrame"
            self.live_timer.start()
        self.changed()

    def dirty(self):
        return len(self.diff())+self.studio.count()

    def diff(self):
        return {k: v for k, v in self.current.items() if v != self.orig[k]}

    def changed(self):
        n = self.dirty()
        self.note.setText(
            ("1 unsaved change" if n == 1 else f"{n} unsaved changes") if n else "No pending changes"
        )
        self.save.setEnabled(bool(n))
        self.reset.setEnabled(bool(n))
        if self.preview:
            self.preview.update()

    def discard(self):
        self.studio.reset()
        self.current = self.orig.copy()
        self.rebuild()

    def warn(self, e):
        message = str(e) or type(e).__name__
        print(message, file=sys.stderr, flush=True)
        box = QMessageBox(self)
        box.setWindowTitle("Orbit Settings")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(message)
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        copy = box.addButton("Copy warning", QMessageBox.ButtonRole.ActionRole)
        box.exec()
        if box.clickedButton() == copy:
            QApplication.clipboard().setText(message)

    def ask(self, msg):
        return QMessageBox.question(self, "Orbit Settings", msg) == QMessageBox.StandardButton.Yes

    def reload(self, force=False):
        if not force and self.dirty() and not self.ask("Discard pending edits and read from disk?"):
            return
        try:
            raw = read_settings()
            check(("u" not in raw)==self.shell_only,"Configuration changed mode. Reopen Orbit.")
            v = values(raw)
            self.raw = raw
            self.orig = v
            if hasattr(self,"liveShortcuts"): self.liveShortcuts=live_bindings()
            self.discard()
        except Exception as e:
            self.warn(e)

    def reload_shell(self):
        if self.dirty():
            self.warn("Apply or discard pending changes before reloading the shell.")
            return
        if self.ask("Restart Caelestia to load the updated shell settings? Open panels will close."):
            self.action("caelestia", "shell", "-rd")

    def saved(self, out, status):
        paths = {k for k in out if out[k] != self.raw[k]}
        assets_changed = any(k in ASSET_FIELDS for k in self.diff())
        self.reload(True)
        if paths & SHELL_FILES or assets_changed:
            self.restart.show()
            status = "Saved • reload shell to activate"
        elif "overview" in paths:
            status = "Saved • reopen the overview"
        self.note.setText(status or "No file changes")

    def apply(self):
        if not self.dirty():
            return
        try:
            out = self.studio.prepare()
            status = commit(self.raw, out)
            self.saved(out, status)
        except Exception as e:
            self.warn(e)

    def closeEvent(self, e):
        if self.chargeJob is not None:
            self.note.setText("Waiting for charge limit verification…")
            e.ignore()
            return
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            self.note.setText("Wait for the current action to finish")
            e.ignore()
            return
        if self.dirty() and not self.ask("Discard unapplied changes?"):
            e.ignore()

    def action(self, *args):
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self.note.setText("Working…")
        p = QProcess(self)
        self.process = p

        def end(code, *_):
            if code:
                self.warn(
                    bytes(p.readAllStandardError()).decode(errors="replace")[-480:] or "Command failed."
                )
            else:
                if args == ("caelestia", "shell", "-rd"):
                    self.restart.hide()
                self.note.setText("Action completed")
                if self.preview:
                    self.preview.image = background()
                    self.preview.update()

        p.finished.connect(end)
        p.errorOccurred.connect(lambda _: self.warn(p.errorString()))
        p.start(args[0], list(args[1:]))

    def wallpaper(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose wallpaper", str(HOME / "Pictures"), "Images (*.png *.jpeg *.jpg *.webp)"
        )
        if path:
            self.action("caelestia", "wallpaper", "-f", path)

    def scheme(self):
        names = [
            "dynamic",
            "caelestia",
            "catppuccin",
            "darkgreen",
            "dracula",
            "everblush",
            "everforest",
            "gruvbox",
            "nord",
            "oldworld",
            "onedark",
            "rosepine",
            "solarized",
            "tokyonight",
        ]
        n, ok = QInputDialog.getItem(self, "Colour scheme", "Apply immediately", names, 0, False)
        if ok:
            self.action("caelestia", "scheme", "set", "-n", n)

    def preset(self, name):
        for k, vs in {
            "windowRounding": [16, 8, 12],
            "windowOpacity": [0.96, 1, 1],
            "blurEnabled": [True, False, True],
            "blurSize": [7, 3, 3],
            "blurPasses": [2, 1, 1],
            "j.appearance.transparency.base": [0.76, 1, 0.93],
            "j.appearance.transparency.enabled": [True, False, True],
            "j.appearance.transparency.layers": [0.62, 1, 0.85],
            "shadowEnabled": [True, False, False],
            "windowGapsIn": [3, 1, 2],
        }.items():
            if k in self.current: self.current[k] = vs[name]
        self.rebuild()

    def backup(self):
        try:
            snapshot(read_settings())
            self.rebuild()
            self.note.setText("Restore point saved")
        except Exception as e:
            self.warn(e)

    def restore(self, path):
        if self.dirty():
            self.warn("Apply or discard your pending changes first.")
            return
        if self.ask(
            "Restore these saved settings and included modules? Orbit will back up the current versions first."
        ):
            try:
                data = restore_data(path, self.raw)
                commit(self.raw, data)
                self.saved(data, "Settings restored")
            except Exception as e:
                self.warn(e)

    def monitors(self):
        try:
            monitors = json.loads(cmd("hyprctl", "-j", "monitors"))
            m = next(m for m in monitors if m["name"] == "eDP-1")
            d = QDialog(self)
            d.setWindowTitle("Built-in display")
            l = QVBoxLayout(d)
            l.setContentsMargins(24, 24, 24, 24)
            l.setSpacing(13)
            l.addWidget(label("Resolution and refresh rate for this session"))
            modes = Choice()
            modes.addItems(m["availableModes"])
            l.addWidget(modes)
            original = f"{m['width']}x{m['height']}@{m['refreshRate']:.3f}Hz"
            modes.setCurrentIndex(
                next(
                    (
                        i
                        for i, t in enumerate(m["availableModes"])
                        if t.startswith(original.split("@")[0] + "@")
                        and abs(float(t.split("@")[1].rstrip("Hz")) - m["refreshRate"]) < 0.2
                    ),
                    0,
                )
            )
            original = modes.currentText()
            l.addWidget(label("Scale"))
            scale = Choice()
            scale.addItems(sorted(set(["1", "1.2", "1.25", "1.5", "2", str(m["scale"])])))
            scale.setCurrentText(str(m["scale"]))
            l.addWidget(scale)
            l.addWidget(button("Test for 15 seconds", d.accept, "primary"))
            if not d.exec():
                return

            def setmode(mode, sc):
                cmd("wlr-randr", "--output", "eDP-1", "--mode", mode, "--scale", str(sc))

            setmode(modes.currentText(), scale.currentText())
            q = QMessageBox(self)
            q.setText("Keep display changes for this session?")
            q.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            q.setDefaultButton(QMessageBox.StandardButton.No)
            timer = QTimer(q)
            timer.setSingleShot(True)
            timer.timeout.connect(q.reject)
            timer.start(15000)
            if q.exec() != QMessageBox.StandardButton.Yes:
                setmode(original, m["scale"])
            timer.stop()
        except Exception as e:
            self.warn(str(e) or "The built-in display is unavailable.")

    def row(self, *items):
        row, l = box(gap=5)
        for t, fn in items:
            l.addWidget(button(t, fn))
        self.list.addWidget(row)

    def shortcut_editor(self,index=None,seed=None):
        try:
            dialog=ShortcutDialog(self,index,seed)
            if dialog.exec():
                self.current[CUSTOM]=dialog.rows
                self.select("Shortcuts")
            dialog.deleteLater()
        except Exception as e: self.warn(e)

    def change_shortcut(self,index,remove=False):
        rows=self.current[CUSTOM].copy()
        row=rows[index]
        if remove:
            if not self.ask(f"Remove {row['name']} ({row['key']}) when you apply changes?"): return
            rows.pop(index)
        else:
            rows[index]=row|{"enabled":not row["enabled"]}
            if rows[index]["enabled"]:
                try:
                    changes=self.diff()|{CUSTOM:rows}
                    check_shortcuts(self.raw,changes,self.current|changes)
                except Exception as e:
                    self.warn(e)
                    return
        self.current[CUSTOM]=rows
        self.rebuild()

    def shortcut_tools(self,query=""):
        rows=self.current.get(CUSTOM)
        if rows is None:
            self.list.addWidget(label("Custom shortcuts could not be read. Check the shortcut block in hypr-user.lua.",muted,True))
            return
        top,l=box()
        l.addWidget(label("Your shortcuts","font-weight:650;font-size:16px"))
        l.addStretch()
        l.addWidget(button("+  Add shortcut",self.shortcut_editor,"primary"))
        self.list.addWidget(top)
        if not rows and not query:
            self.list.addWidget(label("Launch apps, run commands, open files or websites, and control the desktop. Select Apply to activate changes.",muted,True))
            ident="md.obsidian.Obsidian.desktop"
            if any((Path(base)/"applications"/ident).is_file() for base in
                   [HOME/".local/share/flatpak/exports/share","/var/lib/flatpak/exports/share",HOME/".local/share","/usr/share"]):
                seed=dict(kind="app",name="Obsidian",target=ident,key="SUPER + O",trigger="press",enabled=True)
                self.row(("Set up Super + O for Obsidian…",lambda:self.shortcut_editor(seed=seed)))
        for i,item in enumerate(rows):
            if query and not key_search(query,shortcut_terms(item),item["key"]): continue
            frame,fl=card()
            row,l=box(margin=(0,9,0,9),gap=6)
            names,nl=box(QVBoxLayout,gap=2)
            nl.addWidget(label(item["name"],"font-weight:600;",True))
            detail=KEY_TYPES[item["kind"]]
            if item["trigger"]!="press": detail+=" · "+TRIGGERS[item["trigger"]]
            if not item["enabled"]: detail="Disabled · "+detail
            nl.addWidget(label(detail,muted,True))
            names.setToolTip(item["target"] if item["kind"]!="command" else "Edit to view command")
            l.addWidget(names,1)
            edit=button(item["key"],lambda i=i:self.shortcut_editor(i))
            edit.setToolTip("Edit shortcut and action")
            edit.setAccessibleName("Edit "+item["name"]+" shortcut")
            l.addWidget(edit)
            opts=button("•••",lambda:None)
            opts.setAccessibleName("Options for "+item["name"])
            menu=QMenu(opts)
            menu.addAction("Edit…",lambda checked=False,i=i:self.shortcut_editor(i))
            menu.addAction("Duplicate…",lambda checked=False,r=item:self.shortcut_editor(seed=r|{"key":""}))
            menu.addAction("Disable" if item["enabled"] else "Enable",lambda checked=False,i=i:self.change_shortcut(i))
            menu.addAction("Remove",lambda checked=False,i=i:self.change_shortcut(i,True))
            opts.setMenu(menu)
            l.addWidget(opts)
            fl.addWidget(row)
            self.list.addWidget(frame)

    def edit_builtin(self,k):
        value=self.current[k]
        series=k in WS_KEYS
        multiple=k.startswith("kb") and k not in BINDINGS and not series
        dialog=QDialog(self)
        dialog.setWindowTitle("Edit shortcut")
        dialog.setMinimumWidth(435)
        l=QVBoxLayout(dialog)
        l.setContentsMargins(22,20,22,20)
        l.setSpacing(12)
        l.addWidget(label(fields[k][2],"font-size:18px;font-weight:650",True))
        if series:
            l.addWidget(label("Choose modifiers for all ten number keys. The 0 key selects slot 10.",muted,True))
            pane,pl=box()
            checks={}
            for mod in MODS:
                cb=QCheckBox(key_label(mod))
                cb.setChecked(mod in value)
                pl.addWidget(cb)
                checks[mod]=cb
            l.addWidget(pane)
        else:
            helptext="Type a shortcut or record a combination."
            if multiple: helptext+=" Separate alternatives with commas. Leave empty to unassign."
            if k=="kbLauncher": helptext+=" Type Super to restore tap-to-launch."
            l.addWidget(label(helptext,muted,True))
            inp=QLineEdit(", ".join(combos(k,value)))
            inp.setAccessibleName("Key combinations")
            l.addWidget(inp)
            inp.selectAll()
            def record(append=False):
                c=Capture(dialog)
                if c.exec():
                    inp.setText((inp.text().strip()+", " if append and inp.text().strip() else "")+c.key)
                c.deleteLater()
            panel,pl=box()
            pl.addWidget(button("Record keys",record))
            if multiple: pl.addWidget(button("Add alternative",lambda:record(True)))
            l.addWidget(panel)
        error=label("","color:#ffb6ad",True)
        error.hide()
        l.addWidget(error)
        def submit():
            try:
                if series:
                    new=" + ".join(mod for mod,cb in checks.items() if cb.isChecked())
                    check(bool(new),"Choose at least one modifier.")
                else:
                    keys=[]
                    for part in inp.text().split(","):
                        part=part.strip()
                        if not part: continue
                        if part in combos(k,value): keys.append(part); continue
                        if k=="kbLauncher" and part.upper() in ("SUPER","SUPER + SUPER_L"): part="SUPER + SUPER_L"
                        else: part=chord(part)
                        keys.append(part)
                    check(multiple or len(keys)==1,"This action needs one combination.")
                    check(len(set(map(shortcut_id,keys)))==len(keys),"Remove duplicate combinations.")
                    new=keys[0] if len(keys)==1 else tuple(keys)
                if new!=value:
                    proposed=self.current|{k:new}
                    check_shortcuts(self.raw,self.diff()|{k:new},proposed)
                    if any(not re.search(r"\b(SUPER|CTRL|ALT) \+",x) and not re.fullmatch(r"F\d+|XF86\w+|Print",x)
                           for x in combos(k,new) if x not in combos(k,value)):
                        if not self.ask("This shortcut may override normal typing or clicks. Use it anyway?"): return
                    self.current[k]=new
                dialog.accept()
            except (ValueError,OSError) as exc:
                error.setText(str(exc))
                error.show()
        row,rl=box()
        rl.addStretch()
        rl.addWidget(button("Cancel",dialog.reject))
        rl.addWidget(button("Save changes",submit,"primary"))
        l.addWidget(row)
        for b in dialog.findChildren(QPushButton): b.setAutoDefault(False)
        if dialog.exec():
            pos=self.scroll.verticalScrollBar().value()
            self.rebuild()
            self.scroll.verticalScrollBar().setValue(pos)
        dialog.deleteLater()

    def shortcut_directory(self,q=""):
        if not hasattr(self,"liveShortcuts"): self.liveShortcuts=live_bindings()
        groups={g:[] for g in GROUPS}
        def append(group,name,key,kind="",action=None,terms=""):
            if isinstance(terms,str): terms=(terms,)
            if q and not key_search(q,"shortcuts",group,name,key,kind,*terms): return
            groups.setdefault(group,[]).append((name,key,kind,action))
        fixed=list(current_fixed(self.raw,self.current))
        extras=list(extra_bindings(self.raw,self.orig,self.liveShortcuts))
        for k,v in self.current.items():
            page,group,name,_,ctrl,_=fields[k]
            if ctrl!="key": continue
            keys=combos(k,v)
            hint=""
            if k in WS_KEYS:
                text=key_label(v)+" + 1–9, 0"
                hint="0 selects slot 10 · Edit all ten keys together"
                if q:
                    exact=[key_label(x) for x in keys if key_search(q,key_label(x),x)]
                    if len(exact)==1: text=exact[0]
            else:
                text="\n".join(map(key_label,keys)) or "Unassigned"
            append(group,name,text,hint,lambda k=k:self.edit_builtin(k),(k,*keys))
        for group,title,key in fixed:
            append(group,title,key_label(key),"Fixed",terms=key)
        for group,title,key in extras:
            append(group,title,key_label(key),"Live",terms=key)
        for name in EXTRA_ACTIONS:
            if any(r["kind"]=="action" and r["target"]==name for r in self.current.get(CUSTOM,[])): continue
            if name in ("Clear notifications","Stop playback"): continue
            seed=dict(kind="action",target=name,name=name,key="",enabled=True,trigger="press")
            append("More shell actions",name,"Assign…","",lambda s=seed:self.shortcut_editor(seed=s))
        for k,value in self.current.items():
            if k.startswith(("gesture3","gesture4")):
                append("Touchpad gestures",str(value),k[7]+" fingers · "+k[8:].capitalize(),"Gestures",lambda:self.select("Gestures"),k)
        for scope,key,title in local_shortcuts():
            append("In the shell",title,key,scope)
        if not q:
            panel,pl=box()
            pl.addWidget(label("Desktop shortcuts","font-size:16px;font-weight:650"))
            pl.addStretch()
            select=Choice()
            select.setAccessibleName("Filter shortcuts by category")
            select.addItems(["All categories"]+[g for g,rows in groups.items() if rows])
            select.setCurrentText(getattr(self,"keyGroup","All categories"))
            def select_group(value):
                self.keyGroup=value
                for group,part in sections.items(): part.setVisible(value in ("All categories",group))
            pl.addWidget(select)
            self.list.addWidget(panel)
            total=sum(1 for _ in assigned(self.current))+len(fixed)
            info=f"{total} configured bindings"
            if self.liveShortcuts is not None: info+=f" · {len(extras)} additional live" if extras else " · Live list checked"
            self.list.addWidget(label(info+" · Click a key to edit it. Plain text is read-only.",muted,True))
        sections={}
        for group,items in groups.items():
            if not items: continue
            part,stack=box(QVBoxLayout,gap=6)
            sections[group]=part
            stack.addWidget(label(("Shortcuts   /   " if q else "")+group,"font-weight:650;font-size:13px;color:"+ACC+";padding:7px 0 1px 2px"))
            frame,fl=card()
            stack.addWidget(frame)
            for i,(name,text,kind,action) in enumerate(items):
                if i:
                    line=QFrame()
                    line.setObjectName("line")
                    line.setFixedHeight(1)
                    fl.addWidget(line)
                row,rl=box(margin=(0,8,0,8),gap=8)
                row.setMinimumHeight(45)
                info,il=box(QVBoxLayout,gap=2)
                il.addWidget(label(name,"font-weight:550",True))
                if kind: il.addWidget(label(kind,muted,True))
                rl.addWidget(info,1)
                if action:
                    control=button(text,action)
                    control.setAccessibleName(name+" · "+text)
                    rl.addWidget(control)
                else:
                    desc=label(text,"color:#c5c4d8;font-weight:500",True)
                    desc.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
                    rl.addWidget(desc,1)
                fl.addWidget(row)
            self.list.addWidget(part)
        if not q:
            select.currentTextChanged.connect(select_group)
            select_group(select.currentText())
        return bool(sections)

    def swap_window_keys(self):
        a, b = "kbWindowFullscreen", "kbWindowBorderedFullscreen"
        if not isinstance(self.current[a],str) or not self.current[a]:
            self.warn("Assign a single Fullscreen shortcut before swapping.")
            return
        self.current[a], self.current[b] = self.current[b], self.current[a]
        self.rebuild()

    def charge_panel(self):
        self.heading("Battery care")
        panel,layout=card()
        line,row=box(margin=(0,12,0,12),gap=12)
        names,n=box(QVBoxLayout,gap=4)
        n.addWidget(label("Limit charging to 80%","font-weight:650;",True))
        current=charge_now()
        n.addWidget(label("Turn off to allow charging to 100%. Changes apply immediately, even before you press Apply.",muted,True))
        status=label("",muted,True)
        n.addWidget(status)
        row.addWidget(names,1)
        switch=Toggle(current==80)
        switch.setObjectName("chargeLimit80")
        switch.setAccessibleName("Limit battery charging to 80 percent")
        row.addWidget(switch)
        layout.addWidget(line)
        self.list.addWidget(panel)
        def refresh():
            value=charge_now()
            with QSignalBlocker(switch):switch.setChecked(value==80)
            busy=getattr(self,"chargeJob",None) is not None
            switch.setEnabled(not busy and value is not None and os.access(ASUS_TOOL,os.X_OK))
            status.setText("Updating charge limit…" if busy else "Charge control unavailable" if not switch.isEnabled() else f"Current limit · {value}%")
        self.chargeRefresh=refresh
        refresh()
        def setlimit(on):
            target=80 if on else 100
            if self.chargeJob is not None:return
            job=QProcess(self)
            self.chargeJob=job
            refresh()
            def finish(*args):
                if self.chargeJob is not job:return
                self.chargeJob=None
                actual=charge_now()
                if self.chargeRefresh:self.chargeRefresh()
                err=bytes(job.readAllStandardError()).decode(errors="replace").strip()
                job.deleteLater()
                if actual!=target:
                    self.warn(f"Could not verify the {target}% charge limit. "+(err[:260] or "Check that asusd is running and try again."))
                else:self.note.setText(f"Charge limit verified at {target}%")
            job.finished.connect(lambda *_:QTimer.singleShot(450,finish))
            job.errorOccurred.connect(lambda e:finish() if e==QProcess.ProcessError.FailedToStart else None)
            timer=QTimer(job)
            timer.setSingleShot(True)
            timer.timeout.connect(job.kill)
            timer.start(10000)
            job.start(ASUS_TOOL,["battery","limit",str(target)])
        switch.clicked.connect(setlimit)

    def animation_panel(self):
        groups=["General"]+[row[1] for row in FX_SPEC]+["Workspace zoom","Workspace overview","Widget cascade","Wallpaper & colours"]
        bar,b=box(gap=8)
        choice=Choice()
        choice.setObjectName("motionSection")
        choice.setAccessibleName("Animation category")
        choice.addItems(groups)
        choice.setCurrentText(self.fxGroup)
        def choose(name):
            self.fxGroup=name
            self.rebuild()
        choice.currentTextChanged.connect(choose)
        b.addWidget(choice,1)
        def revert():
            for k in self.current:
                if self.fx_section(k)==self.fxGroup and (fields[k][0]=="Animations" or k.startswith(("zoom","cascade")) or k in ("overviewDelay","tint.duration","live.fade","live.freezeFade","live.speed")):self.current[k]=self.orig[k]
            self.rebuild()
        b.addWidget(button("Revert section",revert))
        self.list.addWidget(bar)
        for leaf,title,*_ in FX_SPEC:
            if title!=self.fxGroup:continue
            key="fx."+leaf+"."
            sample,layout=card()
            track=QFrame()
            track.setFixedHeight(30)
            track.setStyleSheet("background:#363342;border-radius:14px;")
            dot=QLabel(track)
            dot.setFixedSize(22,22)
            dot.setStyleSheet("background:#c8baff;border-radius:11px;")
            dot.move(4,4)
            animation=QPropertyAnimation(dot,b"pos",track)
            def play(supply):
                v=self.current
                curves={"standard":(.2,0,0,1),"orbitFinger":(.22,.75,.30,1),
                    "emphasizedDecel":(.05,.7,.1,1),"emphasizedAccel":(.3,0,.8,.15),
                    "specialWorkSwitch":(.05,.7,.1,1),"default":(.25,.1,.25,1),
                    "custom":tuple(v[key+p] for p in ("x1","y1","x2","y2"))}
                a,b,c,d=curves[v[key+"curve"]]
                curve=QEasingCurve(QEasingCurve.Type.BezierSpline)
                curve.addCubicBezierSegment(QPointF(a,b),QPointF(c,d),QPointF(1,1))
                animation.stop()
                animation.setEasingCurve(curve)
                animation.setStartValue(QPoint(4,4))
                animation.setEndValue(QPoint(track.width()-26,4))
                animation.setDuration(int(v[key+supply]) if v[key+"on"] and v["animations.enabled"] else 0)
                animation.start()
            layout.addWidget(track)
            line,r=box(margin=(0,4,0,7))
            r.addWidget(label("Timing preview",muted,True),1)
            r.addWidget(button("Plugged in",lambda:play("ac")))
            r.addWidget(button("Battery",lambda:play("bat")))
            layout.addWidget(line)
            self.list.addWidget(sample)
            break
        if self.fxGroup=="General":
            self.list.addWidget(label("Choose a transition above to adjust its style, easing and timing. The Hyprland switch controls compositor animations. Shell and widget effects have separate controls.",muted,True))
            def preset(factor):
                for k,v in FX_DEFAULT.items():
                    if k in self.current and k.endswith((".ac",".bat")):self.current[k]=round(v*factor)
                self.current["animations.enabled"]=True
                self.rebuild()
            self.row(("Original timing",lambda:preset(1)),("Faster",lambda:preset(.75)),("Slower",lambda:preset(1.25)))
        if self.fxGroup=="Workspace overview":
            self.row(("Choose overview icon motion",self.studio.guard(self.studio.workspace_motion)),)
        if self.fxGroup=="Widget cascade":
            self.list.addWidget(label("Set delay and duration to zero for instant entry. Hidden widgets keep their existing sleep rules.",muted,True))
        if self.fxGroup in ("Window fade in","Window fade out","Focus fade"):
            self.list.addWidget(label("Off by default to keep windows opaque throughout the transition.",muted,True))

    def fx_section(self,k):
        if k.startswith("fx."):return fields[k][1]
        if k.startswith("cascade"):return "Widget cascade"
        if k.startswith("zoom"):return "Workspace zoom"
        if k=="overviewDelay":return "Workspace overview"
        if k.startswith(("live.","tint.")):return "Wallpaper & colours"
        return "General"

    def tools(self):
        pg = self.selected
        if pg=="Studio":
            self.studio.home()
            return
        if pg=="Presets":
            show_preset(self)
            return
        if self.shell_only and pg!="Backups":
            self.list.addWidget(label("Shell-only mode · Editing Caelestia’s shell.json",muted,True))
            return
        if pg == "Shortcuts":
            self.shortcut_tools()
            if {"kbWindowFullscreen","kbWindowBorderedFullscreen"} <= self.current.keys():
                self.row(("Swap Maximize and Fullscreen shortcuts", self.swap_window_keys))
            self.shortcut_directory()
        if pg in ["Appearance", "Windows"]:
            self.preview = Preview(self)
            self.list.addWidget(self.preview)
        if pg == "Appearance":
            self.row(
                ("Glass", lambda: self.preset(0)),
                ("Solid", lambda: self.preset(1)),
                ("Low power", lambda: self.preset(2)),
            )
            self.heading("Apply immediately")
            self.row(
                ("Wallpaper…", self.wallpaper),
                ("Palette…", self.scheme),
                ("Dark", lambda: self.action("caelestia", "scheme", "set", "-m", "dark")),
                ("Light", lambda: self.action("caelestia", "scheme", "set", "-m", "light")),
            )
        if pg == "Wallpaper colours":
            self.palette_tools()
        if pg == "Live wallpaper":
            self.live_tools()
        if pg == "Widgets":
            def widget(action):
                self.action("qs", "ipc", "-c", "desktop-widget-control", "call", "desktopWidgets", action)
            self.heading("Desktop controls • apply immediately")
            self.row(("Edit widgets", lambda: widget("edit")), ("Show or hide", lambda: widget("toggleVisible")),
                     ("Pause", lambda: widget("pause")), ("Resume", lambda: widget("resume")))
        if pg == "Phone":
            self.row(("GSConnect settings", lambda: self.action("gapplication", "action",
                      "org.gnome.Shell.Extensions.GSConnect", "preferences")))
            self.list.addWidget(label("Use Phone on the dashboard for USB setup, hotspot mirroring and TCP off.", muted, True))
        if pg in ("Dashboard", "Workspaces", "Panels"):
            self.row(("Reload shell", self.reload_shell))
        if pg == "Windows" and "-- Orbit touch scrolling" in self.raw["u"]:
            self.list.addWidget(
                label(
                    "Super + arrows focuses a column. Add Shift to reorder it. Floating dialogs are independent.",
                    muted,
                    True,
                )
            )
        if pg == "Display & power":
            self.heading("Device controls • apply immediately")
            self.row(
                ("Display mode…", self.monitors),
                (
                    "Dim −5%",
                    lambda: self.action(
                        "brightnessctl", "-d", "intel_backlight", "-m", "-n", "10", "set", "5%-"
                    ),
                ),
                (
                    "Brighten +5%",
                    lambda: self.action("brightnessctl", "-d", "intel_backlight", "set", "+5%"),
                ),
            )
            self.heading("TLP profile")
            self.row(
                *[
                    (t, lambda name=n: self.action("tlpctl", "set", name))
                    for t, n in [
                        ("Power saver", "power-saver"),
                        ("Balanced", "balanced"),
                        ("Performance", "performance"),
                    ]
                ]
            )
            self.list.addWidget(
                label(
                    "Idle timers respect app inhibitors. Face unlock uses your existing Gaze integration. Password authentication stays available.",
                    muted,
                    True,
                )
            )
        if pg == "Shortcuts":
            self.list.addWidget(
                label(
                    "Orbit checks for conflicts with your existing shortcuts and Hyprland bindings.",
                    muted,
                    True,
                )
            )
        if pg == "Apps & startup":
            self.row(
                (
                    "Phone settings",
                    lambda: QProcess.startDetached(
                        "gapplication", ["action", "org.gnome.Shell.Extensions.GSConnect", "preferences"]
                    ),
                ),
                ("Audio mixer", lambda: QProcess.startDetached("pavucontrol", [])),
            )
        if pg == "Backups":
            self.list.addWidget(
                label(
                    "Orbit backs up your settings and each changed module before Apply. Manual restore points include all supported modules. Immediate actions are separate.",
                    muted,
                    True,
                )
            )
            self.row(
                ("Save restore point", self.backup),
                (
                    "Open settings folder",
                    lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(CFG / "caelestia"))),
                ),
            )
            self.heading("Restore points")
            history = sorted((STATE / "history").glob("*"), reverse=True)
            if not history:
                self.list.addWidget(label("Your first restore point will appear here.", muted))
            for path in history:
                self.list.addWidget(
                    button(
                        "Restore   ·   " + path.name[:20].replace(".", ":"),
                        lambda p=path: self.restore(p),
                    )
                )
            self.heading("Desktop tools")
            self.row(
                (
                    "Open Hyprland folder",
                    lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(CFG / "hypr"))),
                ),
                ("System updates", lambda: QProcess.startDetached("gnome-software", ["--mode=updates"])),
            )
            self.list.addWidget(
                label(
                    "Orbit Settings   •   2.0   /   Linux\nNo background service. Quit the app after applying changes.",
                    muted,
                    True,
                )
            )


def setup():
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Orbit Settings")
    app.setDesktopFileName("orbit-settings")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    pal = app.palette()
    for role, c in [
        ("Window", "#15151e"),
        ("Base", "#262533"),
        ("WindowText", "#f4f0ff"),
        ("ButtonText", "#eeeafa"),
        ("Text", "#eeeafa"),
        ("Button", "#363246"),
        ("Highlight", "#66548a"),
        ("HighlightedText", "#ffffff"),
        ("PlaceholderText", "#aaa6bf"),
    ]:
        pal.setColor(getattr(QPalette.ColorRole, role), QColor(c))
    app.setPalette(pal)
    orbit_style()
    if (STATE/"palette.json").exists():
        app.paletteWatcher=QFileSystemWatcher([str(STATE)],app)
        app.paletteWatcher.directoryChanged.connect(lambda _: orbit_style())
    return app


OVERVIEW_QML = r'''pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

ShellRoot {
    id: root
    readonly property var spaces: Hyprland.workspaces.values.filter(w => w && !w.name.startsWith("special:") && w.name !== "special").sort((a,b) => a.id-b.id)
    property bool leaving: false
    property var target: null
    property var destination: null
    property string address: ""
    function choose(ws, client) {
        if (!ws || leaving) return
        destination = ws
        target = client
        const raw = String(client?.address || client?.lastIpcObject?.address || "").replace(/^0x/i, "")
        address = /^[0-9a-f]+$/i.test(raw) ? "0x" + raw : ""
        leaving = true
        panel.visible = false
        focusDelay.start()
    }
    Timer {
        id: focusDelay
        interval: 35
        onTriggered: {
            if (root.address && root.target) {
                const selector = "address:" + root.address
                Hyprland.dispatch(Hyprland.usingLua
                    ? 'hl.dsp.focus({ window = "' + selector + '" })'
                    : "focuswindow " + selector)
                verify.start()
            } else if (root.target?.wayland) root.target.wayland.activate()
            else if (root.destination) root.destination.activate()
            finish.start()
        }
    }
    Timer {
        id: verify
        interval: 160
        onTriggered: {
            if (root.target?.wayland && !root.target.activated && Hyprland.activeToplevel !== root.target)
                root.target.wayland.activate()
        }
    }
    Timer { id: finish; interval: 300; onTriggered: Qt.quit() }
    PanelWindow {
        id: panel
        screen: Quickshell.screens.find(s => s.name === Hyprland.focusedMonitor?.name) ?? Quickshell.screens[0]
        anchors { top: true; bottom: true; left: true; right: true }
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.namespace: "orbit-overview"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: root.leaving ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive
        color: "#e811101b"
        MouseArea { anchors.fill: parent; onClicked: Qt.quit() }
        Item {
            id: body
            anchors.centerIn: parent
            width: parent.width * 0.9
            height: parent.height * 0.89
            focus: true
            property int count: root.spaces.length
            property int cols: count <= 1 ? 1 : count <= 4 ? 2 : width < 1100 ? 2 : 3
            property int rows: Math.max(1, Math.ceil(count / cols))
            property real cardW: Math.min(width / cols - 18, width * 0.78)
            property real cardH: Math.min(cardW * 0.68, Math.max(230, (height-105)/Math.min(rows,3)-18))
            property int selected: Math.max(0,root.spaces.findIndex(w => w.focused))
            scale: 0.94
            opacity: 0
            Component.onCompleted: { scale = 1; opacity = 1 }
            Behavior on scale { NumberAnimation { duration: 175; easing.type: Easing.OutCubic } }
            Behavior on opacity { NumberAnimation { duration: 135 } }
            Keys.onPressed: event => {
                const k = event.key
                if (k === Qt.Key_Escape) Qt.quit()
                else if (k === Qt.Key_Return || k === Qt.Key_Enter) root.choose(root.spaces[selected],null)
                else if (k >= Qt.Key_1 && k <= Qt.Key_9) root.choose(root.spaces.find(w => w.id === k-Qt.Key_0),null)
                else {
                    const delta = k === Qt.Key_Left ? -1 : k === Qt.Key_Right ? 1 : k === Qt.Key_Down ? cols : k === Qt.Key_Up ? -cols : 0
                    if (!delta) return
                    selected = Math.max(0,Math.min(count-1,selected+delta))
                    const y = Math.floor(selected/cols)*(cardH+18)
                    if (y < view.contentY) view.contentY = y
                    else if (y+cardH > view.contentY+view.height) view.contentY = y+cardH-view.height
                }
                event.accepted = true
            }
            Text { text: "Workspaces"; color: "#faf6ff"; font.pixelSize: 32; font.weight: Font.DemiBold }
            Text { anchors.right: parent.right; y: 11; text: body.count + " open"; color: "#d2befb"; font.pixelSize: 17 }
            Text { anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; text: "Select a window or workspace     •     Swipe down or press Esc to close"; color: "#d5cfea"; font.pixelSize: 15 }
            Flickable {
                id: view
                width: parent.width
                height: parent.height-105
                y: 65
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                contentHeight: grid.height
                contentWidth: width
                Grid {
                    id: grid
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: Math.max(0,(view.height-height)/2)
                    columns: body.cols
                    spacing: 18
                    Repeater {
                        model: root.spaces
                        delegate: Rectangle {
                            id: tile
                            required property var modelData
                            required property int index
                            readonly property var clients: modelData?.toplevels.values ?? []
                            readonly property int n: clients.length
                            width: body.cardW
                            height: body.cardH
                            radius: 22
                            color: modelData?.focused ? "#373047" : "#252432"
                            border.width: 2
                            border.color: hover.hovered || body.selected === index ? "#ceafff" : "#504961"
                            HoverHandler { id: hover }
                            MouseArea { anchors.fill: parent; onClicked: root.choose(tile.modelData,null) }
                            Text {
                                x: 18; y: 13; width: parent.width-120; elide: Text.ElideRight
                                text: "Workspace " + (tile.modelData?.name ?? "") + (tile.modelData?.focused ? "   •   Current" : "")
                                color: "#e2d3ff"; font.pixelSize: 16; font.weight: Font.DemiBold
                            }
                            Text { anchors.right: parent.right; anchors.rightMargin: 18; y: 14; color: "#c6bed8"; text: tile.n + (tile.n === 1 ? " window" : " windows"); font.pixelSize: 13 }
                            Text { anchors.centerIn: parent; visible: !tile.n; text: "Empty workspace"; color: "#b5abc9"; font.pixelSize: 16 }
                            Grid {
                                id: previews
                                x: 14; y: 46
                                width: parent.width-28; height: parent.height-60
                                columns: Math.max(1,Math.ceil(Math.sqrt(tile.n)))
                                spacing: 8
                                Repeater {
                                    model: tile.clients
                                    delegate: Rectangle {
                                        id: windowCard
                                        required property var modelData
                                        width: (previews.width+8)/previews.columns-8
                                        height: Math.max(1,(previews.height+8)/Math.max(1,Math.ceil(tile.n/previews.columns))-8)
                                        color: mouse.containsMouse ? "#554861" : "#1a1824"
                                        radius: 11
                                        clip: true
                                        Item {
                                            anchors.fill: parent; anchors.margins: 5; anchors.bottomMargin: 29
                                            ScreencopyView {
                                                id: shot
                                                anchors.centerIn: parent
                                                captureSource: windowCard.modelData?.wayland ?? null
                                                live: false
                                                constraintSize.width: Math.max(1,parent.width)
                                                constraintSize.height: Math.max(1,parent.height)
                                            }
                                            Text {
                                                anchors.centerIn: parent; width: parent.width; horizontalAlignment: Text.AlignHCenter
                                                elide: Text.ElideRight; visible: !shot.hasContent
                                                text: windowCard.modelData?.lastIpcObject?.class || "Window"
                                                font.pixelSize: 17; color: "#c9b5fb"
                                            }
                                        }
                                        Text {
                                            anchors.bottom: parent.bottom; anchors.bottomMargin: 6; x: 9; width: parent.width-18
                                            elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
                                            text: windowCard.modelData?.title || "Untitled"
                                            color: "#f4edff"; font.pixelSize: 13
                                        }
                                        MouseArea {
                                            id: mouse
                                            anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                            onClicked: if (windowCard.modelData) root.choose(tile.modelData,windowCard.modelData)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
'''


NIRI_QML = OVERVIEW_QML.split('        color: "#e811101b"', 1)[0] + r'''        color: "#111321"
        Image {
            anchors.fill: parent
            source: "file://" + Quickshell.env("HOME") + "/.local/state/caelestia/wallpaper/current"
            sourceSize.width: 100
            fillMode: Image.PreserveAspectCrop
            smooth: true
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: "#60101225" }
                GradientStop { position: 1; color: "#ab10101c" }
            }
        }
        MouseArea { anchors.fill: parent; onClicked: Qt.quit() }
        Item {
            id: body
            anchors.centerIn: parent
            width: parent.width * 0.92
            height: parent.height * 0.93
            focus: true
            property int count: root.spaces.length
            property int choice: -1
            readonly property int selected: choice<0 ? Math.max(0,root.spaces.findIndex(w=>w.focused)) : Math.min(choice,count-1)
            readonly property int nextId: root.spaces.reduce((n,w)=>Math.max(n,w.id),0)+1
            readonly property int rowHeight: Math.floor(Math.min(view.height,Math.max(220,(view.height+18)/Math.min(3,Math.max(1,count))-18),width*0.43))
            readonly property int stride: rowHeight+18
            property var moving: null
            property int origin: -1
            property point pointer: Qt.point(0,0)
            property int destinationIndex: -1
            property bool dragging: moving !== null
            property real dx: 0
            property real dy: 0
            scale: 0.95
            opacity: 0
            Component.onCompleted: { scale=1; opacity=1 }
            Behavior on scale { NumberAnimation { duration: 190; easing.type: Easing.OutCubic } }
            Behavior on opacity { NumberAnimation { duration: 140 } }
            function step(d) { choice=Math.max(0,Math.min(count-1,selected+d)) }
            function wheel(e, lane) {
                const x=e.pixelDelta.x || e.angleDelta.x
                const y=e.pixelDelta.y || e.angleDelta.y
                const shift=!!(e.modifiers & Qt.ShiftModifier)
                if (lane && (shift || Math.abs(x)>Math.abs(y))) {
                    dx+=shift ? y : x
                    if (Math.abs(dx)>=75) { lane.shift(dx>0 ? -1 : 1); dx=0 }
                } else {
                    dy+=y
                    if (Math.abs(dy)>=75) { step(dy>0 ? -1 : 1); dy=0 }
                }
                clearWheel.restart()
                e.accepted=true
            }
            Timer { id: clearWheel; interval: 170; onTriggered: {body.dx=0;body.dy=0} }
            function dropAt(p) {
                if (p.x>=plus.x && p.x<=plus.x+plus.width && p.y>=plus.y && p.y<=plus.y+plus.height) return count
                if (p.y<view.y || p.y>view.y+view.height || p.x<0 || p.x>width) return -1
                const ry=p.y-view.y-rows.y
                if (ry<0 || ry%stride>=rowHeight) return -1
                return Math.floor(ry/stride)<count ? Math.floor(ry/stride) : -1
            }
            function cancelDrag() { moving=null; origin=-1; destinationIndex=-1 }
            function drop(p) {
                const index=dropAt(p), c=moving, from=origin
                cancelDrag()
                if (!c || index<0 || index===from) return
                const dest=index===count ? nextId : root.spaces[index]?.id
                const addr=String(c.address || c.lastIpcObject?.address || "").replace(/^0x/i,"")
                if (!Number.isInteger(dest) || dest<=0 || !/^[a-f0-9]+$/i.test(addr)) return
                Hyprland.dispatch(Hyprland.usingLua
                    ? 'hl.dsp.window.move({ window = "address:0x'+addr+'", workspace = "'+dest+'", follow = false })'
                    : "movetoworkspacesilent "+dest+",address:0x"+addr)
                refresh.restart()
            }
            Timer { id: refresh; interval: 160; onTriggered: { Hyprland.refreshWorkspaces(); Hyprland.refreshToplevels() } }
            Timer {
                running: body.dragging && body.pointer.y>=view.y && body.pointer.y<=view.y+view.height
                    && (body.pointer.y<view.y+32 || body.pointer.y>view.y+view.height-32)
                interval: 380; repeat: true
                onTriggered: body.step(body.pointer.y<view.y+32 ? -1 : 1)
            }
            Keys.onPressed: event => {
                const k=event.key, lane=lanes.itemAt(selected)
                if (k===Qt.Key_Escape) { if (dragging) cancelDrag(); else Qt.quit() }
                else if (k===Qt.Key_Down || k===Qt.Key_Up) step(k===Qt.Key_Down ? 1 : -1)
                else if (k===Qt.Key_Left || k===Qt.Key_Right) lane?.shift(k===Qt.Key_Left ? -1 : 1)
                else if (k===Qt.Key_Return || k===Qt.Key_Enter) root.choose(root.spaces[selected],lane?.clients[lane.cursor] ?? null)
                else if (k>=Qt.Key_1 && k<=Qt.Key_9) root.choose(root.spaces.find(w=>w.id===k-Qt.Key_0),null)
                else return
                event.accepted=true
            }
            Text { y: 4; text: "Workspaces"; font.pixelSize: 29; font.weight: Font.DemiBold; color: "#ffffff" }
            Rectangle {
                id: plus
                anchors.right: parent.right
                width: 174; height: 43; radius: 22
                color: body.destinationIndex===body.count ? "#7161cf" : plusMouse.containsMouse ? "#55ffffff" : "#2affffff"
                border.color: "#55ffffff"
                Text { anchors.centerIn: parent; text: "＋  New workspace"; font.pixelSize: 15; font.weight: Font.Medium; color: "white" }
                MouseArea {
                    id: plusMouse
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        const id=body.nextId
                        Hyprland.dispatch(Hyprland.usingLua ? 'hl.dsp.focus({ workspace = "' + id + '" })' : "workspace "+id)
                        panel.visible=false
                        finish.start()
                    }
                }
            }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter; y: 2
                width: strip.width+10; height: 39; radius: 20
                color: "#60201d36"; border.color: "#33ffffff"
                visible: width<body.width-430 && body.count>0
                Row {
                    id: strip
                    anchors.centerIn: parent; spacing: 3
                    Repeater {
                        model: root.spaces
                        Rectangle {
                            id: chip
                            required property int index
                            required property var modelData
                            width: 32; height: 30; radius: 15
                            color: index===body.selected ? "#eff1ff" : numberMouse.containsMouse ? "#40ffffff" : "transparent"
                            Text { anchors.centerIn: parent; text: chip.modelData?.name ?? ""; color: chip.index===body.selected ? "#262538" : "white"; font.pixelSize: 14; font.weight: Font.DemiBold }
                            MouseArea { id: numberMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: body.choice=chip.index }
                        }
                    }
                }
            }
            Item {
                id: view
                y: 62; width: parent.width; height: parent.height-106
                clip: true
                MouseArea { anchors.fill: parent; onWheel: e=>body.wheel(e,null); onClicked: Qt.quit() }
                Item {
                    id: rows
                    width: parent.width; height: Math.max(0,body.count*body.stride-18)
                    y: height<view.height ? (view.height-height)/2 : Math.max(view.height-height,Math.min(0,(view.height-body.rowHeight)/2-body.selected*body.stride))
                    Behavior on y { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                    Repeater {
                        id: lanes
                        model: root.spaces
                        delegate: Rectangle {
                            id: lane
                            required property int index
                            required property var modelData
                            readonly property var clients: Array.from(modelData?.toplevels.values ?? []).filter(c=>c).sort((a,b)=>(a.lastIpcObject?.at?.[0] ?? 0)-(b.lastIpcObject?.at?.[0] ?? 0))
                            readonly property int n: clients.length
                            property int positionIndex: -1
                            readonly property int cursor: positionIndex<0 ? Math.max(0,clients.findIndex(c=>c.activated)) : Math.max(0,Math.min(n-1,positionIndex))
                            readonly property bool selected: body.selected===index
                            readonly property bool receiving: body.dragging && body.destinationIndex===index && body.origin!==index
                            property int cardW: Math.round(Math.min(port.width, (height-28)*(n===1 ? 1.66 : 1.38)))
                            property real pitch: cardW+14
                            function shift(d) {
                                body.choice=index
                                positionIndex=Math.max(0,Math.min(n-1,cursor+d))
                            }
                            y: index*body.stride
                            width: view.width; height: body.rowHeight; radius: 27
                            gradient: Gradient {
                                GradientStop { position: 0; color: lane.receiving ? "#968282ed" : lane.selected ? "#43ffffff" : "#22ffffff" }
                                GradientStop { position: 1; color: lane.receiving ? "#883e4380" : lane.selected ? "#22455b92" : "#29151427" }
                            }
                            border.width: receiving ? 3 : 1
                            border.color: receiving ? "#dadaff" : selected ? "#8cffffff" : "#37ffffff"
                            MouseArea {
                                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                onWheel: e=>body.wheel(e,lane)
                                onClicked: root.choose(lane.modelData,null)
                            }
                            Column {
                                anchors.verticalCenter: parent.verticalCenter
                                width: port.x; spacing: 9
                                Rectangle {
                                    width: 52; height: 52; radius: 17; anchors.horizontalCenter: parent.horizontalCenter
                                    color: lane.selected ? "#f0efff" : "#23ffffff"
                                    Text { anchors.centerIn: parent; width: 48; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: lane.modelData?.name ?? ""; font.pixelSize: 23; font.weight: Font.DemiBold; color: lane.selected ? "#272641" : "white" }
                                }
                                Text { anchors.horizontalCenter: parent.horizontalCenter; text: lane.modelData?.focused ? "Current" : lane.n===1 ? "1 window" : lane.n+" windows"; font.pixelSize: 13; color: "#e0e0ef" }
                            }
                            Item {
                                id: port
                                x: Math.min(136,lane.width*0.12); y: 14
                                height: lane.height-28; width: lane.width-x-16
                                clip: true
                                Text { anchors.centerIn: parent; visible: !lane.n; text: "Drop a window here"; font.pixelSize: 17; color: "#cdd6ed" }
                                Item {
                                    id: rail
                                    height: parent.height
                                    width: Math.max(0,lane.pitch*lane.n-14)
                                    x: width<=port.width ? (port.width-width)/2 : Math.max(port.width-width,Math.min(0,(port.width-lane.cardW)/2-lane.cursor*lane.pitch))
                                    Behavior on x { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
                                    Repeater {
                                        model: lane.clients
                                        delegate: Rectangle {
                                            id: card
                                            required property var modelData
                                            required property int index
                                            property string app: modelData?.lastIpcObject?.class || modelData?.wayland?.appId || "Window"
                                            property var entry: DesktopEntries.heuristicLookup(app)
                                            readonly property bool highlight: mouse.containsMouse || (lane.selected && lane.cursor===index)
                                            readonly property bool nearViewport: rows.y+lane.y+lane.height>=-90 && rows.y+lane.y<view.height+90 && rail.x+x+width>=-80 && rail.x+x<port.width+80
                                            x: index*lane.pitch
                                            width: lane.cardW; height: rail.height
                                            radius: 19; color: highlight ? "#bf313348" : "#a0161929"
                                            border.color: highlight ? "#f1edff" : "#44ffffff"; border.width: highlight ? 2 : 1
                                            opacity: body.moving===modelData ? 0.42 : 1
                                            scale: mouse.containsMouse && !body.dragging ? 1 : 0.985
                                            Behavior on scale { NumberAnimation { duration: 110 } }
                                            Item {
                                                anchors.fill: parent; anchors.margins: 9; anchors.bottomMargin: 43
                                                clip: true
                                                ScreencopyView {
                                                    id: shot
                                                    anchors.centerIn: parent
                                                    captureSource: !root.leaving && card.nearViewport ? (card.modelData?.wayland ?? null) : null
                                                    live: false
                                                    constraintSize.width: Math.max(1,parent.width)
                                                    constraintSize.height: Math.max(1,parent.height)
                                                }
                                                Text {
                                                    anchors.centerIn: parent; visible: !shot.hasContent
                                                    width: parent.width-10; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                                                    color: "#e0deff"; font.pixelSize: 21; text: card.entry?.name || card.app
                                                }
                                            }
                                            Rectangle {
                                                anchors.bottom: parent.bottom; anchors.bottomMargin: 4
                                                anchors.horizontalCenter: parent.horizontalCenter; width: parent.width-10; height: 36; radius: 14
                                                color: "#19ffffff"
                                                Image { x: 10; y: 6; width: 24; height: 24; sourceSize.width: 32; source: Quickshell.iconPath(card.entry?.icon || card.app,"application-x-executable") }
                                                Text { x: 43; width: parent.width-54; anchors.verticalCenter: parent.verticalCenter; text: card.modelData?.title || card.app; elide: Text.ElideRight; color: "white"; font.pixelSize: 14; font.weight: Font.Medium }
                                            }
                                            MouseArea {
                                                id: mouse
                                                anchors.fill: parent; hoverEnabled: true; preventStealing: true
                                                cursorShape: body.dragging ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                                                property point start
                                                property bool moved: false
                                                onWheel: e=>body.wheel(e,lane)
                                                onPressed: e=>{ start=mapToItem(body,e.x,e.y); moved=false }
                                                onPositionChanged: e=>{
                                                    if (!pressed) return
                                                    const p=mapToItem(body,e.x,e.y)
                                                    if (!moved && Math.hypot(p.x-start.x,p.y-start.y)>10) {
                                                        moved=true
                                                        body.moving=card.modelData
                                                        body.origin=lane.index
                                                    }
                                                    if (moved && body.dragging) {
                                                        body.pointer=p
                                                        body.destinationIndex=body.dropAt(p)
                                                    }
                                                }
                                                onCanceled: body.cancelDrag()
                                                onReleased: e=>{ if (moved && body.dragging) body.drop(mapToItem(body,e.x,e.y)) }
                                                onClicked: if (!moved && card.modelData) root.choose(lane.modelData,card.modelData)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Text {
                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                text: body.dragging ? "Drop on a workspace or ＋ New workspace" : "Scroll to browse    ·    Drag to move    ·    Enter to open    ·    Esc to close"
                color: "#e3e4f7"; font.pixelSize: 14
            }
            Rectangle {
                visible: body.dragging; width: 242; height: 44; radius: 16
                x: body.pointer.x-width/2; y: body.pointer.y-53; color: "#f5f1ff"; border.color: "#ffffff"
                Text { anchors.centerIn: parent; width: parent.width-26; elide: Text.ElideRight; color: "#282332"; text: body.moving?.title ?? ""; font.pixelSize: 14 }
            }
        }
    }
}
'''


MATERIAL_QML = r'''pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import Quickshell.Io
import Caelestia.Config as CS
// Orbit Material overview
ShellRoot {
    id: root
    readonly property var spaces: Hyprland.workspaces.values.filter(w => w && !w.name.startsWith("special:") && w.name !== "special").sort((a,b) => a.id-b.id)
    property bool leaving: false
    property var target: null
    property var destination: null
    property string address: ""

    readonly property string home: Quickshell.env("HOME")
    readonly property string stateDir: (Quickshell.env("XDG_STATE_HOME") || home+"/.local/state")+"/caelestia"
    property var colours: ({})
    property real surfaceAlpha: 0.93
    function tone(key,fallback) {
        const hex=String(colours[key] || "").replace(/^#/,"")
        return /^[0-9a-f]{6}$/i.test(hex) ? "#"+hex : fallback
    }
    readonly property color accent: tone("primary","#24bd5c")
    readonly property color ink: tone("onPrimary","#091f11")
    readonly property color paper: tone("surface","#090c0a")
    readonly property color low: tone("surfaceContainerLow","#111713")
    readonly property color high: tone("surfaceContainerHighest","#1f2923")
    readonly property color fg: tone("onSurface","#f4f6f5")
    readonly property color sub: tone("onSurfaceVariant","#c6cec9")
    readonly property color outline: tone("outline","#859188")
    readonly property color tinted: Qt.tint(high,Qt.alpha(accent,0.13))
    readonly property color hovered: Qt.tint(high,Qt.alpha(fg,0.09))
    FileView {
        path: root.stateDir+"/scheme.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const c=JSON.parse(text()).colours
                if (c?.primary && c?.onSurface) root.colours=c
            } catch (_) {}
        }
    }
    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || root.home+"/.config")+"/caelestia/shell.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const tr=JSON.parse(text()).appearance?.transparency
                root.surfaceAlpha=tr?.enabled ? Math.max(0.72,Math.min(1,Number(tr.layers ?? 0.8)+0.16)) : 1
            } catch (_) {}
        }
    }

    component Label: Text {
        color: root.fg
        font.family: CS.Tokens.font.body.medium.family
        font.pixelSize: 15
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
    }
    component SymbolText: Label {
        font.family: CS.Tokens.font.icon.small.family
        font.pixelSize: 23
        font.preferShaping: true
    }
    component Glide: NumberAnimation {
        duration: CS.Tokens.anim.durations.expressiveFastSpatial
        easing: CS.Tokens.anim.expressiveFastSpatial
    }
    component Tint: ColorAnimation {
        duration: CS.Tokens.anim.durations.expressiveFastEffects
        easing: CS.Tokens.anim.expressiveFastEffects
    }
    property real appear: 0
    property real reveal: 0
    property int createId: 0
    IpcHandler {
        target: "overview"
        function close(): void { root.dismiss() }
    }
    function dismiss() {
        if (leaving) return
        leaving=true
        enter.stop()
        exitMotion.start()
    }
    ParallelAnimation {
        id: enter
        running: true
        NumberAnimation { target: root; property: "appear"; to: 1; duration: CS.Tokens.anim.durations.expressiveDefaultEffects; easing: CS.Tokens.anim.expressiveDefaultEffects }
        NumberAnimation { target: root; property: "reveal"; to: 1; duration: CS.Tokens.anim.durations.expressiveFastSpatial+90 }
    }
    ParallelAnimation {
        id: exitMotion
        NumberAnimation { target: root; property: "appear"; to: 0; duration: CS.Tokens.anim.durations.expressiveFastEffects; easing: CS.Tokens.anim.expressiveFastEffects }
        onFinished: {
            panel.visible=false
            if (root.destination || root.target || root.createId) focusDelay.start()
            else Qt.quit()
        }
    }
    function choose(ws, client) {
        if (!ws || leaving) return
        destination = ws
        target = client
        const raw = String(client?.address || client?.lastIpcObject?.address || "").replace(/^0x/i, "")
        address = /^[0-9a-f]+$/i.test(raw) ? "0x" + raw : ""
        dismiss()
    }
    Timer {
        id: focusDelay
        interval: 35
        onTriggered: {
            if (root.createId) {
                Hyprland.dispatch(Hyprland.usingLua ? 'hl.dsp.focus({ workspace = "' + root.createId + '" })' : "workspace "+root.createId)
            } else if (root.address && root.target) {
                const selector = "address:" + root.address
                Hyprland.dispatch(Hyprland.usingLua
                    ? 'hl.dsp.focus({ window = "' + selector + '" })'
                    : "focuswindow " + selector)
                verify.start()
            } else if (root.target?.wayland) root.target.wayland.activate()
            else if (root.destination) root.destination.activate()
            finish.start()
        }
    }
    Timer {
        id: verify
        interval: 160
        onTriggered: {
            if (root.target?.wayland && !root.target.activated && Hyprland.activeToplevel !== root.target)
                root.target.wayland.activate()
        }
    }
    Timer { id: finish; interval: 300; onTriggered: Qt.quit() }
    PanelWindow {
        id: panel
        screen: Quickshell.screens.find(s => s.name === Hyprland.focusedMonitor?.name) ?? Quickshell.screens[0]
        anchors { top: true; bottom: true; left: true; right: true }
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.namespace: "orbit-overview"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: root.leaving ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive
        color: "transparent"
        Item {
            anchors.fill: parent
            opacity: root.appear
            Rectangle { anchors.fill: parent; color: root.paper }
            Image {
                anchors.fill: parent
                source: "file://"+root.stateDir+"/wallpaper/current"
                sourceSize.width: 72
                fillMode: Image.PreserveAspectCrop
                smooth: true
                scale: 1.04+0.05*(1-root.appear)
                opacity: root.surfaceAlpha<1 ? 0.51 : 0
            }
            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.alpha(root.paper,0.65) }
                    GradientStop { position: 0.54; color: Qt.alpha(root.paper,0.27) }
                    GradientStop { position: 1; color: Qt.alpha(root.paper,0.76) }
                }
            }
        }
        MouseArea { anchors.fill: parent; onClicked: root.dismiss() }
        Item {
            id: body
            anchors.centerIn: parent
            width: parent.width * 0.92
            height: parent.height * 0.93
            focus: true
            property int count: root.spaces.length
            property int choice: -1
            readonly property int selected: choice<0 ? Math.max(0,root.spaces.findIndex(w=>w.focused)) : Math.min(choice,count-1)
            readonly property int nextId: root.spaces.reduce((n,w)=>Math.max(n,w.id),0)+1
            readonly property int rowHeight: Math.floor(Math.min(view.height,Math.max(158,(view.height+18)/Math.min(3,Math.max(1,count))-18),width*0.43))
            readonly property int stride: rowHeight+18
            property var moving: null
            property int origin: -1
            property point pointer: Qt.point(0,0)
            property int destinationIndex: -1
            property bool dragging: moving !== null
            property real dx: 0
            property real dy: 0
            enabled: !root.leaving
            opacity: root.appear
            scale: root.leaving ? 0.967+0.033*root.appear : 1
            readonly property bool compact: width<980
            function step(d) { choice=Math.max(0,Math.min(count-1,selected+d)) }
            function wheel(e, lane) {
                const x=e.pixelDelta.x || e.angleDelta.x
                const y=e.pixelDelta.y || e.angleDelta.y
                const shift=!!(e.modifiers & Qt.ShiftModifier)
                if (lane && (shift || Math.abs(x)>Math.abs(y))) {
                    dx+=shift ? y : x
                    if (Math.abs(dx)>=75) { lane.shift(dx>0 ? -1 : 1); dx=0 }
                } else {
                    dy+=y
                    if (Math.abs(dy)>=75) { step(dy>0 ? -1 : 1); dy=0 }
                }
                clearWheel.restart()
                e.accepted=true
            }
            Timer { id: clearWheel; interval: 170; onTriggered: {body.dx=0;body.dy=0} }
            function dropAt(p) {
                if (p.x>=plus.x && p.x<=plus.x+plus.width && p.y>=plus.y && p.y<=plus.y+plus.height) return count
                if (p.y<view.y || p.y>view.y+view.height || p.x<0 || p.x>width) return -1
                const ry=p.y-view.y-rows.y
                if (ry<0 || ry%stride>=rowHeight) return -1
                return Math.floor(ry/stride)<count ? Math.floor(ry/stride) : -1
            }
            function cancelDrag() { moving=null; origin=-1; destinationIndex=-1 }
            function drop(p) {
                const index=dropAt(p), c=moving, from=origin
                cancelDrag()
                if (!c || index<0 || index===from) return
                const dest=index===count ? nextId : root.spaces[index]?.id
                const addr=String(c.address || c.lastIpcObject?.address || "").replace(/^0x/i,"")
                if (!Number.isInteger(dest) || dest<=0 || !/^[a-f0-9]+$/i.test(addr)) return
                Hyprland.dispatch(Hyprland.usingLua
                    ? 'hl.dsp.window.move({ window = "address:0x'+addr+'", workspace = "'+dest+'", follow = false })'
                    : "movetoworkspacesilent "+dest+",address:0x"+addr)
                refresh.restart()
            }
            Timer { id: refresh; interval: 160; onTriggered: { Hyprland.refreshWorkspaces(); Hyprland.refreshToplevels() } }
            Timer {
                running: body.dragging && body.pointer.y>=view.y && body.pointer.y<=view.y+view.height
                    && (body.pointer.y<view.y+32 || body.pointer.y>view.y+view.height-32)
                interval: 380; repeat: true
                onTriggered: body.step(body.pointer.y<view.y+32 ? -1 : 1)
            }
            Keys.onPressed: event => {
                const k=event.key, lane=lanes.itemAt(selected)
                if (k===Qt.Key_Escape) { if (dragging) cancelDrag(); else root.dismiss() }
                else if (k===Qt.Key_Down || k===Qt.Key_Up) step(k===Qt.Key_Down ? 1 : -1)
                else if (k===Qt.Key_Left || k===Qt.Key_Right) lane?.shift(k===Qt.Key_Left ? -1 : 1)
                else if (k===Qt.Key_Return || k===Qt.Key_Enter) root.choose(root.spaces[selected],lane?.clients[lane.cursor] ?? null)
                else if (k>=Qt.Key_1 && k<=Qt.Key_9) root.choose(root.spaces.find(w=>w.id===k-Qt.Key_0),null)
                else return
                event.accepted=true
            }

            Row {
                spacing: 13
                Rectangle {
                    width: 48; height: 48; radius: 17; color: root.tinted
                    SymbolText { anchors.centerIn: parent; text: "dashboard"; color: root.accent; font.pixelSize: 27 }
                }
                Label {
                    height: 48; text: "Workspaces"; font.pixelSize: body.compact ? 24 : 30
                    font.family: CS.Tokens.font.title.large.family; font.weight: Font.DemiBold
                }
            }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: strip.width+12; height: 48; radius: 24
                visible: width<body.width-550 && body.count>0
                color: Qt.alpha(root.low,0.93)
                Row {
                    id: strip
                    anchors.centerIn: parent; spacing: 4
                    Repeater {
                        model: root.spaces
                        Rectangle {
                            id: chip
                            required property int index
                            required property var modelData
                            readonly property bool current: index===body.selected
                            width: current ? 60 : 38; height: 36; radius: current ? 14 : 18
                            color: current ? root.accent : numberMouse.containsMouse ? root.hovered : "transparent"
                            Behavior on width { Glide {} }
                            Behavior on radius { Glide {} }
                            Behavior on color { Tint {} }
                            Label {
                                anchors.centerIn: parent; text: chip.modelData?.name ?? ""
                                width: parent.width-6; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
                                color: chip.current ? root.ink : root.sub; font.weight: Font.DemiBold
                            }
                            MouseArea { id: numberMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: body.choice=chip.index }
                        }
                    }
                }
            }
            Rectangle {
                id: plus
                anchors.right: closeButton.left; anchors.rightMargin: 12
                width: body.compact ? 48 : 190; height: 48; radius: body.destinationIndex===body.count ? 14 : 24
                color: plusMouse.containsMouse ? Qt.tint(root.accent,Qt.alpha(root.ink,0.10)) : root.accent
                scale: plusMouse.pressed ? 0.95 : body.destinationIndex===body.count ? 1.055 : 1
                Behavior on scale { Glide {} }
                Behavior on radius { Glide {} }
                Behavior on color { Tint {} }
                Row {
                    anchors.centerIn: parent; spacing: 7
                    SymbolText { text: "add"; color: root.ink; height: 28 }
                    Label { visible: !body.compact; height: 28; text: "New workspace"; font.weight: Font.DemiBold; color: root.ink }
                }
                MouseArea {
                    id: plusMouse
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    onClicked: { root.createId=body.nextId; root.dismiss() }
                }
            }
            Rectangle {
                id: closeButton
                anchors.right: parent.right; width: 48; height: 48; radius: 24
                color: closeMouse.containsMouse ? root.hovered : root.high
                Behavior on color { Tint {} }
                SymbolText { anchors.centerIn: parent; text: "close" }
                MouseArea { id: closeMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.dismiss() }
            }
            Item {
                id: view
                y: 72; width: parent.width; height: parent.height-132
                clip: true
                MouseArea { anchors.fill: parent; onWheel: e=>body.wheel(e,null); onClicked: root.dismiss() }
                Item {
                    id: rows
                    width: parent.width; height: Math.max(0,body.count*body.stride-18)
                    y: height<view.height ? (view.height-height)/2 : Math.max(view.height-height,Math.min(0,(view.height-body.rowHeight)/2-body.selected*body.stride))
                    Behavior on y { NumberAnimation { duration: CS.Tokens.anim.durations.expressiveDefaultEffects; easing: CS.Tokens.anim.expressiveDefaultEffects } }
                    Repeater {
                        id: lanes
                        model: root.spaces
                        delegate: Rectangle {
                            id: lane
                            required property int index
                            required property var modelData
                            readonly property var clients: Array.from(modelData?.toplevels.values ?? []).filter(c=>c).sort((a,b)=>(a.lastIpcObject?.at?.[0] ?? 0)-(b.lastIpcObject?.at?.[0] ?? 0))
                            readonly property int n: clients.length
                            property int positionIndex: -1
                            readonly property int cursor: positionIndex<0 ? Math.max(0,clients.findIndex(c=>c.activated)) : Math.max(0,Math.min(n-1,positionIndex))
                            readonly property bool selected: body.selected===index
                            readonly property bool receiving: body.dragging && body.destinationIndex===index && body.origin!==index
                            property int cardW: Math.round(Math.min(port.width, (height-28)*(n===1 ? 1.78 : 1.5)))
                            property real pitch: cardW+14
                            function shift(d) {
                                body.choice=index
                                positionIndex=Math.max(0,Math.min(n-1,cursor+d))
                            }
                            y: index*body.stride

                            width: view.width; height: body.rowHeight
                            readonly property real intro: Math.min(1,Math.max(0,(root.reveal-0.095*Math.min(2,Math.max(0,index-Math.max(0,body.selected-1))))/0.81))
                            readonly property real lift: Math.pow(1-intro,3)*Math.cos(1.57*Math.PI*intro)
                            transform: Translate { y: 36*lane.lift }
                            scale: 1-0.038*lift
                            opacity: Math.min(1,intro*2.65)
                            radius: receiving ? 22 : selected ? 36 : 30
                            color: Qt.alpha(receiving ? Qt.tint(root.high,Qt.alpha(root.accent,0.27)) : selected ? root.tinted : root.low,root.surfaceAlpha)
                            border.width: receiving ? 3 : 1
                            border.color: receiving ? root.accent : selected ? Qt.alpha(root.accent,0.62) : Qt.alpha(root.outline,0.22)
                            Behavior on radius { Glide {} }
                            Behavior on color { Tint {} }
                            Behavior on border.color { Tint {} }
                            MouseArea {
                                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                onWheel: e=>body.wheel(e,lane)
                                onClicked: root.choose(lane.modelData,null)
                            }
                            Column {
                                anchors.verticalCenter: parent.verticalCenter
                                width: port.x; spacing: 11
                                Rectangle {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    width: body.compact ? 48 : 62; height: width
                                    radius: lane.selected ? 20 : width/2
                                    color: lane.selected ? root.accent : root.hovered
                                    scale: lane.receiving ? 1.1 : 1
                                    Behavior on radius { Glide {} }
                                    Behavior on scale { Glide {} }
                                    Behavior on color { Tint {} }
                                    Label {
                                        anchors.centerIn: parent; width: parent.width-8; horizontalAlignment: Text.AlignHCenter
                                        elide: Text.ElideRight; text: lane.modelData?.name ?? ""; font.pixelSize: body.compact ? 20 : 26
                                        font.weight: Font.DemiBold; color: lane.selected ? root.ink : root.fg
                                    }
                                }
                                Label {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    text: lane.modelData?.focused ? "Current" : lane.n===0 ? "Empty" : lane.n===1 ? "1 window" : lane.n+" windows"
                                    font.pixelSize: body.compact ? 12 : 14
                                    color: lane.modelData?.focused ? root.accent : root.sub
                                }
                            }
                            Rectangle {
                                x: port.x-4; anchors.verticalCenter: parent.verticalCenter
                                height: parent.height*0.58; width: 1; color: Qt.alpha(root.outline,0.22)
                            }
                            Item {
                                id: port
                                x: Math.min(146,Math.max(88,lane.width*0.115)); y: 14
                                height: lane.height-28; width: lane.width-x-16
                                clip: true
                                Column {
                                    visible: lane.n===0; anchors.centerIn: parent; spacing: 10
                                    SymbolText {
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        text: lane.receiving ? "move_to_inbox" : "desktop_windows"
                                        font.pixelSize: 40; color: lane.receiving ? root.accent : root.sub
                                    }
                                    Label { text: lane.receiving ? "Release to move here" : "Drop a window here"; color: root.sub; font.pixelSize: 16 }
                                }
                                Item {
                                    id: rail
                                    height: parent.height
                                    width: Math.max(0,lane.pitch*lane.n-14)
                                    x: width<=port.width ? (port.width-width)/2 : Math.max(port.width-width,Math.min(0,(port.width-lane.cardW)/2-lane.cursor*lane.pitch))
                                    Behavior on x { NumberAnimation { duration: CS.Tokens.anim.durations.expressiveDefaultEffects; easing: CS.Tokens.anim.expressiveDefaultEffects } }
                                    Repeater {
                                        model: lane.clients
                                        delegate: Rectangle {
                                            id: card
                                            required property var modelData
                                            required property int index
                                            property string app: modelData?.lastIpcObject?.class || modelData?.wayland?.appId || "Window"
                                            readonly property var entry: DesktopEntries.applications.values.length ? DesktopEntries.heuristicLookup(app) : null
                                            readonly property string appName: entry?.name || app.split(".").pop()
                                            readonly property bool highlight: mouse.containsMouse || (lane.selected && lane.cursor===index)
                                            readonly property bool nearViewport: rows.y+lane.y+lane.height>=-90 && rows.y+lane.y<view.height+90 && rail.x+x+width>=-80 && rail.x+x<port.width+80
                                            x: index*lane.pitch
                                            width: lane.cardW; height: rail.height

                                            readonly property bool chosen: lane.selected && lane.cursor===index
                                            readonly property string icon: Quickshell.iconPath(entry?.icon || app,"application-x-executable")
                                            radius: highlight ? 25 : 21
                                            color: chosen ? root.tinted : highlight ? root.hovered : Qt.tint(root.high,Qt.alpha(root.fg,0.035))
                                            border.color: highlight ? root.accent : Qt.alpha(root.outline,0.25)
                                            border.width: highlight ? 2 : 1
                                            opacity: body.moving===modelData ? 0.38 : 1
                                            scale: mouse.pressed && !body.dragging ? 0.95 : mouse.containsMouse && !body.dragging ? 1 : 0.976
                                            Behavior on scale { Glide {} }
                                            Behavior on color { Tint {} }
                                            Behavior on border.color { Tint {} }
                                            Behavior on radius { Glide {} }
                                            Behavior on opacity { NumberAnimation { duration: 100 } }
                                            Rectangle {
                                                anchors.fill: parent; anchors.margins: 9; anchors.bottomMargin: 49
                                                color: Qt.alpha(root.paper,0.7); radius: 15
                                                Item {
                                                    anchors.fill: parent; anchors.margins: 5; clip: true
                                                    ScreencopyView {
                                                        id: shot
                                                        anchors.centerIn: parent
                                                        captureSource: panel.visible && card.nearViewport ? (card.modelData?.wayland ?? null) : null
                                                        live: false
                                                        constraintSize.width: Math.max(1,parent.width)
                                                        constraintSize.height: Math.max(1,parent.height)
                                                        opacity: hasContent ? 1 : 0
                                                        Behavior on opacity { NumberAnimation { duration: 130 } }
                                                    }
                                                    Column {
                                                        anchors.centerIn: parent; spacing: 10; width: parent.width
                                                        visible: !shot.hasContent
                                                        Image {
                                                            anchors.horizontalCenter: parent.horizontalCenter
                                                            width: Math.min(62,card.height*0.26); height: width; sourceSize: Qt.size(72,72)
                                                            source: card.icon; smooth: true
                                                        }
                                                        Label {
                                                            width: parent.width; horizontalAlignment: Text.AlignHCenter
                                                            elide: Text.ElideRight; color: root.sub; font.pixelSize: 16; text: card.appName
                                                        }
                                                    }
                                                }
                                            }
                                            Item {
                                                anchors.bottom: parent.bottom; anchors.bottomMargin: 4
                                                anchors.horizontalCenter: parent.horizontalCenter; width: parent.width-28; height: 42
                                                Image { x: 2; anchors.verticalCenter: parent.verticalCenter; width: 24; height: 24; sourceSize: Qt.size(32,32); source: card.icon }
                                                Label {
                                                    x: 36; width: Math.max(0,parent.width-(card.chosen ? 68 : 38))
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    text: card.modelData?.title || card.appName
                                                    elide: Text.ElideRight; font.weight: Font.Medium; font.pixelSize: 14
                                                }
                                                SymbolText {
                                                    anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                                                    text: "check_circle"; color: root.accent; scale: card.chosen ? 1 : 0
                                                    Behavior on scale { Glide {} }
                                                }
                                            }
                                            MouseArea {
                                                id: mouse
                                                anchors.fill: parent; hoverEnabled: true; preventStealing: true
                                                cursorShape: body.dragging ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                                                property point start
                                                property bool moved: false
                                                onWheel: e=>body.wheel(e,lane)
                                                onPressed: e=>{ start=mapToItem(body,e.x,e.y); moved=false }
                                                onPositionChanged: e=>{
                                                    if (!pressed) return
                                                    const p=mapToItem(body,e.x,e.y)
                                                    if (!moved && Math.hypot(p.x-start.x,p.y-start.y)>10) {
                                                        moved=true
                                                        body.moving=card.modelData
                                                        body.origin=lane.index
                                                    }
                                                    if (moved && body.dragging) {
                                                        body.pointer=p
                                                        body.destinationIndex=body.dropAt(p)
                                                    }
                                                }
                                                onCanceled: body.cancelDrag()
                                                onReleased: e=>{ if (moved && body.dragging) body.drop(mapToItem(body,e.x,e.y)) }
                                                onClicked: if (!moved && card.modelData) root.choose(lane.modelData,card.modelData)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            Rectangle {
                anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
                height: 42; radius: 21; color: Qt.alpha(root.low,0.91)
                width: Math.min(body.width,body.dragging ? dropText.implicitWidth+44 : keys.width+44)
                Behavior on width { Glide {} }
                Row {
                    id: keys
                    anchors.centerIn: parent; spacing: body.compact ? 18 : 32; visible: !body.dragging
                    Repeater {
                        model: [["swap_vert","Browse"],["open_with","Drag to move"],["keyboard_return","Open"],["keyboard_arrow_down","Swipe down to close"]]
                        Row {
                            required property var modelData
                            spacing: 7
                            SymbolText { text: parent.modelData[0]; color: root.accent; height: 27; font.pixelSize: 20 }
                            Label { text: parent.modelData[1]; color: root.sub; height: 27; font.pixelSize: 13 }
                        }
                    }
                }
                Label { id: dropText; anchors.centerIn: parent; visible: body.dragging; text: "Drop on a workspace or + New workspace"; color: root.accent }
            }
            Rectangle {
                visible: body.dragging; width: Math.min(320,body.width); height: 46; radius: 23
                x: Math.min(body.width-width,Math.max(0,body.pointer.x-width/2))
                y: body.pointer.y<64 ? body.pointer.y+18 : body.pointer.y-60
                color: root.accent
                SymbolText { x: 15; anchors.verticalCenter: parent.verticalCenter; text: "open_with"; color: root.ink }
                Label {
                    x: 48; anchors.verticalCenter: parent.verticalCenter
                    width: parent.width-66; elide: Text.ElideRight; color: root.ink
                    text: body.moving?.title || body.moving?.lastIpcObject?.class || "Window"
                    font.weight: Font.DemiBold
                }
            }
        }
    }
}
'''


def material_overview(undo=False, dry=False):
    """Switch just the overview, its downward gesture and Orbit's matching generator."""
    import hashlib
    path = efficiency_files()["Overview.qml"]
    installed = APP / "orbit.py"
    check(os.getuid() != 0, "Run in your usual Hyprland session without sudo.")
    check(all(p.is_file() and not p.is_symlink() for p in (path, installed, CFG / FILES["u"])),
          "Expected Orbit Settings, workspace overview and local Hyprland config.")
    old = path.read_text()
    check(old in (NIRI_QML, MATERIAL_QML), "Overview has local changes. Kept them.")
    previous = installed.read_text()
    source = Path(__file__).read_text()
    base_digest = "29f095a927080550c8788ce06e766fd909e0f4bc2be145fed2474ea272b137f4"
    check(previous == source or hashlib.sha256(previous.encode()).hexdigest() == base_digest,
          "Installed Orbit Settings has changed. Kept your version.")
    before = read()
    old_line = gesture("gesture3down", "Close overview", material=False)
    new_line = gesture("gesture3down", "Close overview", material=True)
    match = re.findall(gestpat("gesture3down"), before["u"])
    check(len(match)==1 and match[0] in (old_line,new_line),
          "Three-finger down has a custom binding. Kept your gesture.")
    after = dict(before,u=before["u"].replace(match[0], old_line if undo else new_line, 1))
    target = NIRI_QML if undo else MATERIAL_QML
    with tempfile.TemporaryDirectory() as td:
        test = Path(td)/"shell.qml"
        test.write_text(target)
        cmd(qt_tool("qmlformat"), str(test))
        cmd(qt_tool("qmlcachegen"), "-o", str(test)+"c", str(test))
    validate(after)
    if dry:
        print("Overview and Hyprland configuration validated. No changes made.")
        return
    if old == target and after == before:
        print("That overview is already selected.")
        return
    check(os.getenv("HYPRLAND_INSTANCE_SIGNATURE"),"Run from your Hyprland session.")
    config_errors()
    backup = STATE/"material-overview"
    check(not backup.is_symlink(),"Unexpected overview backup location.")
    backup.mkdir(mode=0o700, parents=True, exist_ok=True)
    saved = Path(tempfile.mkdtemp(dir=backup))
    for name, data in (("shell.qml",old),("orbit.py",previous),("hypr-user.lua",before["u"])):
        atomic(saved/name, data)
    print("Backup in", saved)
    check(path.read_text()==old and installed.read_text()==previous and read()==before,
          "Configuration changed during validation. Retry.")
    try:
        if old!=target: atomic(path,target)
        if previous!=source and not undo: atomic(installed,source)
        commit(before,after)
    except BaseException:
        if path.read_text()==target: atomic(path,old)
        if previous!=source and installed.read_text()==source: atomic(installed,previous)
        raise
    print("Previous overview restored." if undo else "Material You overview enabled. Swipe up with three fingers.")


def switch_overview(undo=False):
    path = efficiency_files()["Overview.qml"]
    check(path.is_file() and not path.is_symlink(), "Expected the existing Orbit overview.")
    old = path.read_text()
    if old==MATERIAL_QML:
        check(not undo, "Use --undo-material-overview before restoring the old grid.")
        print("Material You workspace rows are active.")
        return
    record = STATE / "niri-original.qml"
    grid = efficient_qml("Overview.qml", OVERVIEW_QML) if (STATE / "efficiency-v1.json").exists() else OVERVIEW_QML
    if undo:
        check(record.exists(), "No previous overview stored.")
        check(old in (NIRI_QML, grid), "The overview has external edits. Kept your changes.")
        target = grid
    else:
        check(old in (OVERVIEW_QML, efficient_qml("Overview.qml", OVERVIEW_QML), NIRI_QML),
              "Unknown local overview. Kept your changes.")
        target = NIRI_QML
    with tempfile.TemporaryDirectory() as td:
        file = Path(td)/"shell.qml"
        file.write_text(target)
        cmd(qt_tool("qmlcachegen"), "-o", str(file)+"c", str(file))
    check(path.read_text()==old, "Overview changed during setup.")
    if not undo and old!=target:
        atomic(record,old)
    if old!=target:
        atomic(path,target)
    if undo:
        record.unlink()
    print("Orbit grid restored." if undo else "Orbit workspace rows ready. Swipe up with three fingers.")


SCROLL_EDGE_V1 = r'''-- Orbit scrolling v1
do
    -- Use column width, never the application's fullscreen state.
    local expanded, pending, suppressed = {}, nil, nil
    local function tiled(w)
        return w and w.mapped and not w.floating and not w.pinned and not w.hidden
    end
    local function context()
        local w = hl.get_active_window()
        if not tiled(w) or not w.workspace or w.workspace.special or
            w.workspace.has_fullscreen or not w.monitor or w.monitor.dpms_status == false or
            w.workspace.tiled_layout ~= "scrolling" then return end
        return w, w.workspace
    end
    local function columns(ws)
        local list = {}
        for _, win in ipairs(ws:get_windows()) do
            if tiled(win) then table.insert(list, win) end
        end
        table.sort(list, function(a,b) return a.at.x < b.at.x end)
        return list
    end
    local function width(fraction)
        hl.dispatch(hl.dsp.layout("colresize " .. fraction))
    end
    local function restore(ws, current)
        local stored = expanded[ws.id]
        if not stored then return end
        expanded[ws.id] = nil
        for _, win in ipairs(ws:get_windows()) do
            if tiled(win) and win.address == stored.address then
                if current and current.address == win.address then
                    width("0.5")
                elseif win.size.x > stored.width + 12 then
                    hl.dispatch(hl.dsp.window.resize({
                        window = win, relative = true, x = stored.width - win.size.x, y = 0
                    }))
                end
                break
            end
        end
    end
    local function evaluate()
        local current, ws = context()
        if not current then pending = nil; return false end
        local stored = expanded[ws.id]
        if stored then
            if current.address == stored.address then return false end
            restore(ws, current)
        end
        local mon = current.monitor
        local span = mon.width / math.max(0.1, mon.scale or 1)
        local left = mon.x
        local list = columns(ws)
        local last, prev = list[#list], list[#list-1]
        if not last then pending = nil; return false end
        -- Ignore a normal pair, a stacked column, and partially completed swipes.
        local alone = last.at.x >= left - span*0.04 and last.at.x <= left + span*0.12
            and last.size.x > span*0.38 and last.size.x < span*0.62
            and (not prev or prev.at.x + prev.size.x <= left + span*0.08)
        if not alone then
            pending, suppressed = nil, nil
            return prev ~= nil and current.address == last.address
        end
        if suppressed == last.address then return true end
        if pending ~= last.address then pending = last.address; return true end
        if current.address ~= last.address then
            hl.dispatch(hl.dsp.focus({window=last}))
            return true
        end
        pending = nil
        expanded[ws.id] = {address=last.address, width=last.size.x}
        width("1.0")
        return false
    end
    -- A native swipe can move the tape without changing focus. Only watch
    -- while the final column is focused, and wait for two settled samples.
    local watch
    local function wake()
        pending = nil
        if not watch then
            watch = hl.timer(function()
                if not evaluate() then watch:set_enabled(false) end
            end, {timeout=260, type="repeat"})
        else
            watch:set_enabled(true)
        end
    end
    for _, event in ipairs({"window.active","window.close","window.open","window.move_to_workspace",
        "window.fullscreen","window.update_state","workspace.active"}) do
        hl.on(event, wake)
    end
    hl.on("config.reloaded", function()
        if hl.get_active_window() then wake() end
    end)
    hl.on("window.open", function(new)
        if not tiled(new) or not new.workspace then return end
        local ws = new.workspace
        local old = expanded[ws.id]
        if old and old.address ~= new.address then restore(ws, hl.get_active_window()) end
        suppressed = nil
    end)
    hl.on("workspace.removed", function(ws) if ws and ws.id then expanded[ws.id] = nil end end)
    local function jump(first)
        local w, ws = context()
        if not w then return end
        restore(ws, w)
        local list = columns(ws)
        local dest = list[first and 1 or #list]
        if dest then hl.dispatch(hl.dsp.focus({window=dest})) end
        wake()
    end
    hl.bind("SUPER + Home", function() jump(true) end)
    hl.bind("SUPER + End", function() jump(false) end)
    hl.bind("SUPER + Backslash", function()
        local w, ws = context()
        if not w or ws.windows < 2 then return end
        restore(ws, w)
        suppressed = w.address
        width("0.5")
        local list = columns(ws)
        if #list > 1 and list[#list].address == w.address then
            hl.dispatch(hl.dsp.focus({window=list[#list-1]}))
        end
        wake()
    end)
end
-- End Orbit scrolling v1
'''


SCROLL_EDGE = r'''-- Orbit scrolling v2
do
    -- Use column width, never the application's fullscreen state.
    local expanded, pending, suppressed = {}, nil, nil
    local function tiled(w)
        return w and w.mapped and not w.floating and not w.pinned and not w.hidden
    end
    local function context()
        local w = hl.get_active_window()
        if not tiled(w) or not w.workspace or w.workspace.special or
            w.workspace.has_fullscreen or not w.monitor or w.monitor.dpms_status == false or
            w.workspace.tiled_layout ~= "scrolling" then return end
        return w, w.workspace
    end
    local function columns(ws)
        local list = {}
        for _, win in ipairs(ws:get_windows()) do
            if tiled(win) then table.insert(list, win) end
        end
        table.sort(list, function(a,b) return a.at.x < b.at.x end)
        return list
    end
    local function width(fraction)
        hl.dispatch(hl.dsp.layout("colresize " .. fraction))
    end
    -- colresize addresses the focused column. Never feed animated pixel
    -- measurements back to the compositor as relative resize requests.
    local function setHalf(win, current)
        if not current or not tiled(win) or not current.workspace or
            current.workspace.id ~= win.workspace.id then return false end
        local switched = current.address ~= win.address
        if switched then hl.dispatch(hl.dsp.focus({window=win})) end
        local selected = hl.get_active_window()
        local ok = selected and selected.address == win.address
        if ok then width("0.5") end
        if switched then hl.dispatch(hl.dsp.focus({window=current})) end
        return ok
    end
    local function restore(ws, current)
        local stored = expanded[ws.id]
        if not stored then return end
        expanded[ws.id] = nil
        for _, win in ipairs(ws:get_windows()) do
            if tiled(win) and win.address == stored.address then
                if not setHalf(win, current) then expanded[ws.id] = stored end
                break
            end
        end
    end
    local repaired = {}
    local function evaluate()
        local current, ws = context()
        if not current then pending = nil; return false end
        local mon = current.monitor
        local span = mon.width / math.max(0.1, mon.scale or 1)
        local left = mon.x
        local list = columns(ws)
        local last, prev = list[#list], list[#list-1]
        if not last then pending = nil; return false end
        local stored = expanded[ws.id]
        if stored then
            if current.address == stored.address and last.address == stored.address
                and current.size.x > span*0.8 then return false end
            restore(ws, current)
            pending = nil
            return true
        end
        -- Check twice so opening animations and intermediate swipes can settle.
        -- Only touch columns that intersect the current monitor.
        for _, win in ipairs(list) do
            local x, w = win.at.x, win.size.x
            if w >= span*0.46 then
                repaired[win.address] = nil
            elseif w > 0 and x < left + span and x+w > left and not repaired[win.address] then
                local key = "repair:" .. win.address
                if pending ~= key then pending = key; return true end
                pending = nil
                repaired[win.address] = true
                setHalf(win, current)
                return true
            end
        end
        local alone = last.at.x >= left - span*0.05 and last.at.x <= left + span*0.15
            and last.size.x > 0 and last.size.x < span*0.7
            and (not prev or prev.at.x + prev.size.x <= left + span*0.08)
        if not alone then
            pending, suppressed = nil, nil
            return prev ~= nil and (current.address == last.address or current.address == prev.address)
        end
        if suppressed == last.address then return true end
        if pending ~= last.address then pending = last.address; return true end
        if current.address ~= last.address then
            hl.dispatch(hl.dsp.focus({window=last}))
            return true
        end
        pending = nil
        expanded[ws.id] = {address=last.address}
        width("1.0")
        return false
    end
    -- A native swipe can move the tape without changing focus. Only watch
    -- while either of the last two columns has focus, and wait for two settled samples.
    local watch
    local function wake()
        pending = nil
        if not watch then
            watch = hl.timer(function()
                if not evaluate() then watch:set_enabled(false) end
            end, {timeout=260, type="repeat"})
        else
            watch:set_enabled(true)
        end
    end
    for _, event in ipairs({"window.active","window.close","window.open","window.move_to_workspace",
        "window.fullscreen","window.update_state","workspace.active"}) do
        hl.on(event, wake)
    end
    hl.on("config.reloaded", function()
        if hl.get_active_window() then wake() end
    end)
    hl.on("window.close", function(w) if w and w.address then repaired[w.address] = nil end end)
    hl.on("window.open", function(new)
        if not tiled(new) or not new.workspace then return end
        -- Wait for the new tile to settle before restoring the old one.
        suppressed = nil
    end)
    hl.on("workspace.removed", function(ws) if ws and ws.id then expanded[ws.id] = nil end end)
    local function jump(first)
        local w, ws = context()
        if not w then return end
        restore(ws, w)
        local list = columns(ws)
        local dest = list[first and 1 or #list]
        if dest and not first and dest.address == w.address then
            -- A second End explicitly fills the final column regardless of offset.
            expanded[ws.id] = {address=w.address}
            width("1.0")
        elseif dest then
            hl.dispatch(hl.dsp.focus({window=dest}))
        end
        wake()
    end
    hl.bind("SUPER + Home", function() jump(true) end)
    hl.bind("SUPER + End", function() jump(false) end)
    hl.bind("SUPER + Backslash", function()
        local w, ws = context()
        if not w then return end
        restore(ws, w)
        suppressed = w.address
        width("0.5")
        local list = columns(ws)
        if #list > 1 and list[#list].address == w.address then
            hl.dispatch(hl.dsp.focus({window=list[#list-1]}))
        end
        wake()
    end)
end
-- End Orbit scrolling v2
'''


def scroll_edge(undo=False):
    before = read()
    s = before["u"]
    # Upgrade the known original block in place. Keep all user edits outside it.
    if s.count(SCROLL_EDGE_V1) == 1:
        s = s.replace(SCROLL_EDGE_V1, "", 1)
        if undo:
            print(commit(before, before | {"u": s}))
            return
    if undo:
        check(s.count(SCROLL_EDGE) == 1, "No matching Orbit scrolling block to remove. Keeping your file.")
        new = s.replace(SCROLL_EDGE, "", 1)
    else:
        if SCROLL_EDGE in s:
            print("Orbit scrolling already enabled.")
            return
        check("-- Orbit scrolling" not in s, "An edited scrolling block exists. Keeping your file.")
        check('layout="scrolling"' in s and values(before)["column_width"] == 0.5
              and values(before)["direction"] == "right", "Select rightward scrolling and 50% width first.")
        for key in ("Home", "End", "Backslash"):
            check(f'"SUPER + {key}"'.lower() not in (s + before["v"] + (CFG / "hypr/variables.lua").read_text()).lower(),
                  f"Super + {key} already assigned.")
        start = s.find(MARK)
        start = len(s) if start < 0 else start
        check(start == 0 or s[start-1] == "\n", "Unexpected Lua file ending.")
        new = s[:start] + SCROLL_EDGE + s[start:]
    after = before | {"u": new}
    check(values(before) == values(after), "Unexpected changes in existing settings.")
    print(commit(before, after))
    print("Orbit scrolling removed." if undo else "Orbit scrolling enabled. Super + Home / End jump, Super + Backslash returns to split.")


def efficiency_files():
    return {
        "Visualiser.qml": CFG / "quickshell/caelestia/modules/background/Visualiser.qml",
        "NotifData.qml": CFG / "quickshell/caelestia/services/NotifData.qml",
        "Overview.qml": CFG / "quickshell/orbit-overview/shell.qml",
    }


def efficient_qml(name, source):
    def once(text, old, new):
        check(text.count(old) == 1, f"{name} has changed. No edits made.")
        return text.replace(old, new, 1)

    if name == "Overview.qml":
        old = "captureSource: windowCard.modelData?.wayland ?? null"
        if "readonly property bool nearViewport:" in source:
            return source
        return once(source, old, """readonly property bool nearViewport: grid.y + tile.y + tile.height >= view.contentY - 96
                                                    && grid.y + tile.y <= view.contentY + view.height + 96
                                                captureSource: !root.leaving && nearViewport ? (windowCard.modelData?.wayland ?? null) : null""")
    if name == "Visualiser.qml":
        source = once(source, "import Quickshell\n", """import Quickshell
import Quickshell.Services.UPower
import Quickshell.Services.Pipewire
""")
        # Incoming sink links also cover non-MPRIS players. The visualiser's
        # own monitor connection goes out of the sink and must not keep it awake.
        source = once(source, "    readonly property bool shouldBeActive: ", """    // Orbit: release the desktop analyser after playback stops on battery.
    readonly property var playbackLinks: UPower.onBattery && Config.background.visualiser.enabled
            ? Pipewire.links.values.filter(link => link?.target?.isSink && !link.target.isStream) : []
    PwObjectTracker { objects: root.playbackLinks }
    readonly property bool needBars: !UPower.onBattery || !Pipewire.ready
            || !Audio.sink || (Players.active?.isPlaying ?? false)
            || root.playbackLinks.some(link => link && link.state !== PwLinkState.Paused
                && link.state !== PwLinkState.Unlinked && link.state !== PwLinkState.Error)
    Timer {
        id: tail
        interval: 2200
    }
    onNeedBarsChanged: {
        if (needBars) tail.stop()
        else tail.restart()
    }
    readonly property bool shouldBeActive: (needBars || tail.running) && """)
        return once(source, "        layer.enabled: true", "        layer.enabled: root.opacity > 0")
    source = once(source, "    Component.onCompleted: {", """    Component.onCompleted: {
        updateTimeStr();""")
    a = source.index("        if (m < 1) {", source.index("    function updateTimeStr()"))
    b = source.index("\n    }", a)
    check("timeStrTimer.interval = 3600000;" in source[a:b], "Notification timing has changed.")
    # Use original upper bounds for long intervals so suspend recovery is no worse.
    return source[:a] + """        // Orbit: wake at the next label boundary instead of polling every 5s.
        const unit = m < 60 ? 60000 : m < 1440 ? 3600000 : 86400000;
        const cap = m < 60 ? 60000 : m < 1440 ? 300000 : 3600000;
        timeStrTimer.interval = Math.max(250, Math.min(cap, unit - (diff % unit) + 30));""" + source[b:]


def efficiency(undo=False):
    paths = efficiency_files()
    record = STATE / "efficiency-v1.json"
    check(all(p.is_file() and not p.is_symlink() for p in paths.values()), "Expected local shell files missing.")
    current = {k: p.read_text() for k, p in paths.items()}
    if record.exists():
        backup = json.loads(record.read_text())
        if current["Overview.qml"] in (NIRI_QML, MATERIAL_QML):
            for version in ("before", "after"):
                backup[version]["Overview.qml"] = current["Overview.qml"]
        elif backup["after"]["Overview.qml"] == NIRI_QML and current["Overview.qml"] == efficient_qml("Overview.qml", OVERVIEW_QML):
            backup["before"]["Overview.qml"] = OVERVIEW_QML
            backup["after"]["Overview.qml"] = current["Overview.qml"]
        check(all(current[k] in (backup["before"][k], backup["after"][k]) for k in paths),
              "Shell files have changed since setup. Keeping your newer edits.")
        target = backup["before" if undo else "after"]
    elif undo:
        print("No efficiency changes to undo.")
        return
    else:
        target = {k: efficient_qml(k, v) for k, v in current.items()}
    changed = [k for k in paths if target[k] != current[k]]
    if not undo and changed:
        with tempfile.TemporaryDirectory() as td:
            for name in changed:
                f = Path(td) / name
                f.write_text(target[name])
                cmd(qt_tool("qmlcachegen"), "-o", str(f)+"c", str(f))
        if not record.exists():
            atomic(record, dump(dict(before=current, after=target)))
    done = []
    try:
        for k in changed:
            check(paths[k].read_text() == current[k], f"{k} changed while applying.")
            atomic(paths[k], target[k])
            done.append(k)
    except Exception:
        for k in done:
            atomic(paths[k], current[k])
        raise
    if undo:
        record.unlink()
    print("Restored previous files." if undo else "Orbit efficiency changes active on next shell reload.")
    print("Updated", ", ".join(changed) or "nothing")


def measure_power(seconds=60):
    import time
    bat = Path("/sys/class/power_supply/BAT0")
    def usage():
        result = {}
        for path in Path("/proc").glob("[0-9]*/stat"):
            try:
                raw = path.read_text()
                parts = raw.rsplit(")", 1)[1].split()
                key = (path.parent.name, parts[19], raw.split("(", 1)[1].rsplit(")", 1)[0])
                result[key] = int(parts[11]) + int(parts[12])
            except (OSError, ValueError, IndexError):
                pass
        return result
    print(f"Sampling for {seconds} seconds. Keep brightness and workload steady.", flush=True)
    start = time.monotonic()
    before = usage()
    watts = []
    while time.monotonic() - start < seconds:
        if (bat / "status").read_text().strip() != "Discharging":
            raise ValueError("Measure while unplugged.")
        watts.append(abs(int((bat/"current_now").read_text())) * int((bat/"voltage_now").read_text()) / 1e12)
        time.sleep(2)
    after = usage()
    elapsed = time.monotonic() - start
    by_name = {}
    for key in before.keys() & after.keys():
        by_name[key[-1]] = by_name.get(key[-1], 0) + after[key] - before[key]
    print(f"Battery draw averaged {sum(watts)/len(watts):.2f} W over {elapsed:.0f} s.")
    print("CPU use by process name (% of one core, processes present at both ends)")
    for name, ticks in sorted(by_name.items(), key=lambda item: -item[1])[:10]:
        print(f"{ticks * 100 / os.sysconf('SC_CLK_TCK') / elapsed:6.2f}%  {name!r}")


def install():
    data = preset_file().read_text()
    load_preset()
    read()
    APP.mkdir(parents=True, exist_ok=True)
    source=Path(__file__).resolve().parent
    for name in ("studio.py","orbit_platform.py","workspace_motion.py","screen_time.py","overview.qml","presets/widget-layout.json","presets/shell-extras.json","docs/caelestia-2.5.json","docs/MODULES.md"):
        atomic(APP/name,(source/name).read_text())
    from desktop_import import files as desktop_files
    for name in ("desktop_import.py", "desktop.json"):
        atomic(APP/name, (source/name).read_text())
    for _, src in desktop_files():
        dest = APP / src.relative_to(source)
        if src != dest:
            dest.parent.mkdir(parents=True, exist_ok=True)
            check(not dest.is_symlink(), "Linked desktop file")
            shutil.copyfile(src, dest)
    atomic(APP/"presets/chandru.json",data)
    overview = NIRI_QML if (STATE / "niri-original.qml").exists() else OVERVIEW_QML
    if (STATE / "efficiency-v1.json").exists():
        overview = efficient_qml("Overview.qml", overview)
    overview_path = CFG / "quickshell/orbit-overview/shell.qml"
    if not overview_path.exists() and "u" in read():
        atomic(overview_path, overview)
    target = APP / "orbit.py"
    atomic(target, Path(__file__).read_text())
    iconfile = APP / "orbit.png"
    check(logo(192).save(str(iconfile)), "Could not save icon")
    desktop = HOME / ".local/share/applications/orbit-settings.desktop"
    atomic(
        desktop,
        f"""[Desktop Entry]
Type=Application
Name=Orbit Settings
Comment=Customise your Caelestia and Hyprland desktop
Exec="{sys.executable}" "{target}"
Icon={iconfile}
Terminal=false
Categories=Settings;DesktopSettings;
Keywords=Hyprland;Caelestia;Gestures;Trackpad;Appearance;
""",
    )
    print("Installed Orbit Settings in your application launcher.", flush=True)


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        print("Orbit Settings   python3 orbit.py [--shell-only] [--presets | --shortcuts] [--install | --install-only]\nSee docs/USAGE.md for optional integrations.")
        sys.exit(0)
    if "--sample-palette" in sys.argv:
        try:
            update_palette(sys.argv[2] if len(sys.argv)>2 else "")
        except Exception as e:
            sys.exit(str(e))
        sys.exit(0)
    palette_setup = "--colours" in sys.argv or "--undo-colours" in sys.argv
    if palette_setup:
        try:
            install_palette("--undo-colours" in sys.argv,"--check" in sys.argv)
            if "--undo-colours" in sys.argv or "--check" in sys.argv:
                sys.exit(0)
        except Exception as e:
            sys.exit(str(e))
    if set(sys.argv[1:]) & {"--material-overview", "--undo-material-overview"}:
        try:
            material_overview("--undo-material-overview" in sys.argv, "--check" in sys.argv)
        except Exception as e:
            sys.exit(str(e))
        sys.exit(0)
    if set(sys.argv[1:]) & {"--niri", "--undo-niri"}:
        try:
            switch_overview("--undo-niri" in sys.argv)
        except Exception as e:
            sys.exit(str(e))
        sys.exit(0)
    if set(sys.argv[1:]) & {"--scroll-edge", "--undo-scroll-edge"}:
        try:
            scroll_edge("--undo-scroll-edge" in sys.argv)
        except Exception as e:
            sys.exit(str(e))
        sys.exit(0)
    if set(sys.argv[1:]) & {"--efficient", "--undo-efficient", "--measure"}:
        try:
            if "--measure" in sys.argv:
                measure_power()
            else:
                efficiency("--undo-efficient" in sys.argv)
        except Exception as e:
            sys.exit(str(e))
        sys.exit(0)
    dynamic = "--dynamic" in sys.argv or "--undo-dynamic" in sys.argv
    if dynamic:
        try:
            install_live("--undo-dynamic" in sys.argv, "--check" in sys.argv)
            if "--check" in sys.argv or "--undo-dynamic" in sys.argv:
                sys.exit(0)
        except Exception as exc:
            sys.exit(str(exc))
    app = setup()
    try:
        if dynamic or palette_setup or "--install-only" in sys.argv or "--install" in sys.argv:
            install()
            if "--install-only" in sys.argv:
                sys.exit(0)
        if "--new-windows" in sys.argv:
            before = read()
            current = values(before)
            changes = {}
            for key, program in (("terminal", "ptyxis"), ("fileExplorer", "nautilus")):
                target = program + " --new-window"
                check(current[key] in (program, target), f"Preferred app changed. Check {key} in Orbit.")
                check(shutil.which(program), f"Missing application {program}")
                if current[key] != target:
                    changes[key] = target
            if changes:
                out = render(before, changes)
                check(all(out[k] == before[k] for k in before if k != "v"), "Unexpected unrelated changes.")
                check(values(out) == current | changes, "Unexpected application settings.")
                print(commit(before, out), flush=True)
            print("Nautilus and Ptyxis shortcuts now request new windows.", flush=True)
            sys.exit(0)
        if "--overview" in sys.argv:
            check((CFG / "quickshell/orbit-overview/shell.qml").exists(), "Run with --install --overview first.")
            before = read()
            keys = {"gesture3up": "Open overview", "gesture3down": "Close overview"}
            current = values(before)
            changes = {k: v for k, v in keys.items() if current[k] != v}
            if changes:
                out = render(before, changes)
                check(all(out[k] == before[k] for k in before if k != "u"), "Unexpected unrelated changes.")
                check(values(out) == current | keys, "Unexpected gesture changes.")
                print(commit(before, out), flush=True)
            print("Three fingers up opens Orbit Overview. Swipe down to close.", flush=True)
            sys.exit(0)
        if "--maximize" in sys.argv:
            before = read()
            keys = {"kbWindowFullscreen": "SUPER + ALT + F", "kbWindowBorderedFullscreen": "SUPER + F"}
            current = values(before)
            changes = {k: v for k, v in keys.items() if current[k] != v}
            if changes:
                out = render(before, changes)
                check(all(out[k] == before[k] for k in before if k != "v"), "Unexpected unrelated changes.")
                print(commit(before, out), flush=True)
            print("Super + F maximizes. Super + Alt + F toggles fullscreen.", flush=True)
            sys.exit(0)
        win = Orbit()
        if "--shortcuts" in sys.argv: win.select("Shortcuts")
        if "--presets" in sys.argv: win.select("Presets")
        if "--studio" in sys.argv: win.select("Studio")
        if dynamic:
            win.select("Live wallpaper")
        if palette_setup:
            win.select("Wallpaper colours")
        win.show()
    except Exception as e:
        QMessageBox.critical(None, "Orbit Settings", str(e))
        raise
    sys.exit(app.exec())
