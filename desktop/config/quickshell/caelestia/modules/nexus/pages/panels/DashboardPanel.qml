pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Caelestia.Config
import Caelestia.I18n
import qs.modules.nexus.common
import qs.services

PageBase {
    id: root

    title: Tr.tr("Dashboard")
    isSubPage: true

    ColumnLayout {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        width: root.cappedWidth
        spacing: Tokens.spacing.extraSmall / 2

        // General
        SectionHeader {
            first: true
            text: Tr.tr("General")
        }

        ToggleRow {
            first: true
            text: Tr.trCtx("Enabled", "toggle label")
            checked: Config.dashboard.enabled
            onToggled: GlobalConfig.dashboard.enabled = checked
        }

        ToggleRow {
            text: Tr.tr("Show on hover")
            subtext: Tr.tr("Reveal when the cursor reaches the screen edge")
            checked: Config.dashboard.showOnHover
            onToggled: GlobalConfig.dashboard.showOnHover = checked
        }

        ToggleRow {
            last: true
            text: Tr.tr("Show clock seconds")
            subtext: Tr.tr("Display seconds for the clock in the main panel")
            checked: Config.dashboard.showClockSeconds
            onToggled: GlobalConfig.dashboard.showClockSeconds = checked
        }

        // Tabs
        SectionHeader {
            text: Tr.tr("Tabs")
        }

        ToggleRow {
            first: true
            text: Tr.tr("Dashboard")
            checked: Config.dashboard.showDashboard
            onToggled: GlobalConfig.dashboard.showDashboard = checked
        }

        ToggleRow {
            text: Tr.tr("Media")
            checked: Config.dashboard.showMedia
            onToggled: GlobalConfig.dashboard.showMedia = checked
        }

        ToggleRow {
            text: Tr.tr("Performance")
            checked: Config.dashboard.showPerformance
            onToggled: GlobalConfig.dashboard.showPerformance = checked
        }

        ToggleRow {
            last: true
            text: Tr.tr("Weather")
            checked: Config.dashboard.showWeather
            onToggled: GlobalConfig.dashboard.showWeather = checked
        }

        SectionHeader { text: "Phone" }
        ToggleRow {
            first: true
            text: "Phone tab"
            checked: OrbitDashboard.cards.phoneTab
            onToggled: OrbitDashboard.cards.phoneTab = checked
        }
        ToggleRow {
            last: true
            text: "Phone shortcuts on Dashboard"
            checked: OrbitDashboard.cards.phoneStrip
            onToggled: OrbitDashboard.cards.phoneStrip = checked
        }

        SectionHeader { text: "Dashboard cards" }
        ToggleRow {
            first: true
            text: "Profile"
            checked: OrbitDashboard.cards.profile
            onToggled: OrbitDashboard.cards.profile = checked
        }
        ToggleRow {
            text: "Weather summary"
            checked: OrbitDashboard.cards.weatherTile
            onToggled: OrbitDashboard.cards.weatherTile = checked
        }
        ToggleRow {
            text: "Clock"
            checked: OrbitDashboard.cards.clock
            onToggled: OrbitDashboard.cards.clock = checked
        }
        ToggleRow {
            text: "Calendar"
            checked: OrbitDashboard.cards.calendar
            onToggled: OrbitDashboard.cards.calendar = checked
        }
        ToggleRow {
            text: "Resource rings"
            checked: OrbitDashboard.cards.resources
            onToggled: OrbitDashboard.cards.resources = checked
        }
        ToggleRow {
            text: "Mini player"
            checked: OrbitDashboard.cards.mini
            onToggled: OrbitDashboard.cards.mini = checked
        }
        ToggleRow {
            last: true
            text: "Mirror the card layout"
            checked: OrbitDashboard.cards.flipDash
            onToggled: OrbitDashboard.cards.flipDash = checked
        }

        SectionHeader { text: "Media" }
        ToggleRow {
            first: true
            text: "Cover art"
            checked: OrbitDashboard.cards.art
            onToggled: OrbitDashboard.cards.art = checked
        }
        ToggleRow {
            disabled: !OrbitDashboard.cards.art
            text: "Audio visualiser"
            checked: OrbitDashboard.cards.spectrum
            onToggled: OrbitDashboard.cards.spectrum = checked
        }
        ToggleRow {
            text: "Animated background"
            checked: OrbitDashboard.cards.shapes
            onToggled: OrbitDashboard.cards.shapes = checked
        }
        ToggleRow {
            text: "Artist name"
            checked: OrbitDashboard.cards.artist
            onToggled: OrbitDashboard.cards.artist = checked
        }
        ToggleRow {
            text: "Album title"
            checked: OrbitDashboard.cards.album
            onToggled: OrbitDashboard.cards.album = checked
        }
        ToggleRow {
            text: "Lyrics and player selector"
            checked: OrbitDashboard.cards.lyrics
            onToggled: OrbitDashboard.cards.lyrics = checked
        }
        ToggleRow {
            last: true
            text: "Cover on the right"
            checked: OrbitDashboard.cards.flipMedia
            onToggled: OrbitDashboard.cards.flipMedia = checked
        }

        // Performance widgets
        SectionHeader {
            text: Tr.tr("Performance widgets")
        }

        ToggleRow {
            first: true
            text: Tr.tr("Battery")
            checked: Config.dashboard.performance.showBattery
            onToggled: GlobalConfig.dashboard.performance.showBattery = checked
        }

        ToggleRow {
            text: Tr.tr("GPU")
            checked: Config.dashboard.performance.showGpu
            onToggled: GlobalConfig.dashboard.performance.showGpu = checked
        }

        ToggleRow {
            text: Tr.tr("CPU")
            checked: Config.dashboard.performance.showCpu
            onToggled: GlobalConfig.dashboard.performance.showCpu = checked
        }

        ToggleRow {
            text: Tr.tr("Memory")
            checked: Config.dashboard.performance.showMemory
            onToggled: GlobalConfig.dashboard.performance.showMemory = checked
        }

        ToggleRow {
            text: Tr.tr("Storage")
            checked: Config.dashboard.performance.showStorage
            onToggled: GlobalConfig.dashboard.performance.showStorage = checked
        }

        ToggleRow {
            last: true
            text: Tr.tr("Network")
            checked: Config.dashboard.performance.showNetwork
            onToggled: GlobalConfig.dashboard.performance.showNetwork = checked
        }

        SectionHeader { text: "Performance details" }
        ToggleRow {
            first: true
            text: "Processor and GPU names"
            checked: OrbitDashboard.cards.modelName
            onToggled: OrbitDashboard.cards.modelName = checked
        }
        ToggleRow {
            text: "Temperature and gauge"
            checked: OrbitDashboard.cards.thermal
            onToggled: OrbitDashboard.cards.thermal = checked
        }
        ToggleRow {
            text: "Network graph"
            checked: OrbitDashboard.cards.graph
            onToggled: OrbitDashboard.cards.graph = checked
        }
        ToggleRow {
            text: "Network session totals"
            checked: OrbitDashboard.cards.totals
            onToggled: OrbitDashboard.cards.totals = checked
        }
        ToggleRow {
            text: "Battery time and status"
            checked: OrbitDashboard.cards.estimate
            onToggled: OrbitDashboard.cards.estimate = checked
        }
        ToggleRow {
            text: "Battery on the left"
            checked: OrbitDashboard.cards.leftBattery
            onToggled: OrbitDashboard.cards.leftBattery = checked
        }
        ToggleRow {
            last: true
            text: "Reverse storage, network and memory"
            checked: OrbitDashboard.cards.reverseCards
            onToggled: OrbitDashboard.cards.reverseCards = checked
        }

        SectionHeader { text: "Weather" }
        ToggleRow {
            first: true
            text: "Sunrise and sunset"
            checked: OrbitDashboard.cards.sun
            onToggled: OrbitDashboard.cards.sun = checked
        }
        ToggleRow {
            text: "Current conditions"
            checked: OrbitDashboard.cards.current
            onToggled: OrbitDashboard.cards.current = checked
        }
        ToggleRow {
            text: "Humidity"
            checked: OrbitDashboard.cards.humidity
            onToggled: OrbitDashboard.cards.humidity = checked
        }
        ToggleRow {
            text: "Feels like"
            checked: OrbitDashboard.cards.feels
            onToggled: OrbitDashboard.cards.feels = checked
        }
        ToggleRow {
            text: "Wind speed"
            checked: OrbitDashboard.cards.wind
            onToggled: OrbitDashboard.cards.wind = checked
        }
        ToggleRow {
            last: true
            text: "Daily forecast"
            checked: OrbitDashboard.cards.forecast
            onToggled: OrbitDashboard.cards.forecast = checked
        }

        TextFieldRow {
            id: orbitCity
            first: true
            label: "Weather city"
            subtext: "Apply to look up this city with Open-Meteo"
            value: GlobalConfig.services.weatherLocation || ""
            placeholderText: "City name"
            maximumLength: 96
        }
        RowButton {
            id: applyCity
            last: true
            icon: "location_on"
            text: "Apply city"
            subtext: "Leave blank for automatic location"
            property bool waiting: false
            disabled: waiting
            onClicked: {
                const city = orbitCity.field.text.trim();
                if (!city) {
                    GlobalConfig.services.weatherLocation = "";
                    subtext = "Automatic location selected";
                    return;
                }
                if (city === GlobalConfig.services.weatherLocation)
                    return;
                const req = new XMLHttpRequest();
                waiting = true;
                subtext = "Looking up city…";
                req.onreadystatechange = () => {
                    if (req.readyState !== XMLHttpRequest.DONE)
                        return;
                    applyCity.waiting = false;
                    if (city !== orbitCity.field.text.trim()) {
                        applyCity.subtext = "Apply to look up the new city";
                        return;
                    }
                    try {
                        const found = JSON.parse(req.responseText).results?.[0];
                        if (!found || !Number.isFinite(found.latitude) || !Number.isFinite(found.longitude)) {
                            applyCity.subtext = "No city found. Check the spelling.";
                            return;
                        }
                        GlobalConfig.services.weatherLocation = city;
                        applyCity.subtext = [found.name, found.admin1, found.country].filter(Boolean).join(", ");
                    } catch (err) {
                        applyCity.subtext = "Lookup failed. Previous location kept.";
                    }
                };
                req.open("GET", "https://geocoding-api.open-meteo.com/v1/search?count=1&language=" +
                         Qt.locale().name.split("_")[0] + "&name=" + encodeURIComponent(city));
                req.send();
            }
        }

        SectionHeader { text: "Restore layout" }
        RowButton {
            first: true
            last: true
            icon: "restart_alt"
            text: "Reset extra widget controls"
            subtext: "Keep city, tabs and built-in settings"
            onClicked: OrbitDashboard.restore()
        }

        // Behaviour
        SectionHeader {
            text: Tr.tr("Behaviour")
        }

        StepperRow {
            first: true
            last: true
            label: Tr.tr("Drag threshold")
            subtext: Tr.tr("Pixels dragged before the dashboard opens")
            value: Config.dashboard.dragThreshold
            from: 0
            to: 200
            stepSize: 5
            onMoved: v => GlobalConfig.dashboard.dragThreshold = v
        }
    }
}
