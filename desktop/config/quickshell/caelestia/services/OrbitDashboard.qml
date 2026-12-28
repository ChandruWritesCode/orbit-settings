pragma Singleton

import QtQuick
import QtCore as Core
import Quickshell
import qs.utils

Singleton {
    readonly property Core.Settings cards: Core.Settings {
        location: Qt.resolvedUrl("file://" + Paths.config + "/orbit-dashboard.ini")
        category: "Widgets"
        property bool phoneTab: true
        property bool phoneStrip: true
        property bool profile: true
        property bool weatherTile: true
        property bool clock: true
        property bool calendar: true
        property bool resources: true
        property bool mini: true
        property bool flipDash: false
        property bool art: true
        property bool spectrum: true
        property bool shapes: true
        property bool artist: true
        property bool album: true
        property bool lyrics: true
        property bool flipMedia: false
        property bool modelName: true
        property bool thermal: true
        property bool graph: true
        property bool totals: true
        property bool estimate: true
        property bool leftBattery: false
        property bool reverseCards: false
        property bool sun: true
        property bool current: true
        property bool humidity: true
        property bool feels: true
        property bool wind: true
        property bool forecast: true
    }
    function restore(): void {
        cards.phoneTab = true;
        cards.phoneStrip = true;
        cards.profile = true;
        cards.weatherTile = true;
        cards.clock = true;
        cards.calendar = true;
        cards.resources = true;
        cards.mini = true;
        cards.flipDash = false;
        cards.art = true;
        cards.spectrum = true;
        cards.shapes = true;
        cards.artist = true;
        cards.album = true;
        cards.lyrics = true;
        cards.flipMedia = false;
        cards.modelName = true;
        cards.thermal = true;
        cards.graph = true;
        cards.totals = true;
        cards.estimate = true;
        cards.leftBattery = false;
        cards.reverseCards = false;
        cards.sun = true;
        cards.current = true;
        cards.humidity = true;
        cards.feels = true;
        cards.wind = true;
        cards.forecast = true;
        cards.sync();
    }
}
