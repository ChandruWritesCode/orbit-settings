pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services

Singleton {
    id: meter
    readonly property bool recording: false
    property bool ready: false
    property bool failed: false
    property var days: ({})
    property double since: 0
    property string previous: ""
    property int revision: 0
    property bool dirty: false
    readonly property string current: ShellState.orbitSecure || OrbitLive.off || OrbitLive.asleep || idle.isIdle
        ? "" : "@" + (Hypr.activeToplevel?.lastIpcObject?.class || Hypr.activeToplevel?.wayland?.appId || "")
    IdleMonitor { id: idle; timeout: 300; respectInhibitors: true }
    FileView {
        id: history
        path: Quickshell.env("HOME") + "/.local/state/orbit-screen-time/usage.json"
        atomicWrites: true
        blockLoading: true
        onSaveFailed: { meter.failed=true; meter.dirty=true }
        onSaved: meter.failed=false
    }
    Component.onCompleted: {
        if (!recording) return
        try {
            const db=JSON.parse(history.text())
            if (!db || typeof db!=="object" || Array.isArray(db)) throw Error("Invalid history")
            for (const k of Object.keys(db)) {
                const d=db[k]
                if (!Array.isArray(d.hours) || d.hours.length!==24 || !d.apps) throw Error("Invalid day")
            }
            days=db
            since=Date.now()
            previous=current
            ready=true
            revision++
        } catch(e) { failed=true; console.warn("Screen time:",e) }
    }
    Component.onDestruction: if (ready) { history.blockWrites=true; tick(true) }
    onCurrentChanged: if (ready) tick(!current)
    Timer { interval: 30000; repeat: true; running: meter.ready && !!meter.current; onTriggered: meter.tick(true) }

    function key(d) { return Qt.formatDate(d,"yyyy-MM-dd") }
    function dateBack(n) {
        const d=new Date()
        return new Date(d.getFullYear(),d.getMonth(),d.getDate()-n,12)
    }
    function record(start,end,app) {
        if (!app || end-start>90000) return
        while (start<end) {
            const d=new Date(start), k=key(d)
            const stop=Math.min(end,start+3600000-d.getMinutes()*60000-d.getSeconds()*1000-d.getMilliseconds())
            const day=days[k] || (days[k]={hours:Array(24).fill(0),apps:{}})
            // Store only local timestamps and the existing app class, never window titles.
            const spans=day.sessions || (day.sessions=[])
            const last=spans[spans.length-1]
            if(last && last[1]===start && last[2]===app && new Date(last[0]).getHours()===d.getHours())
                last[1]=stop
            else spans.push([start,stop,app])
            day.hours[d.getHours()]+=stop-start
            day.apps[app]=(day.apps[app]||0)+stop-start
            start=stop
            dirty=true
        }
    }
    function tick(save) {
        if (!recording || !ready) return
        const now=Date.now()
        record(since,now,previous)
        since=now
        previous=current
        if (save && dirty) {
            const oldest=key(dateBack(6))
            for (const k of Object.keys(days)) if (k<oldest) delete days[k]
            dirty=false
            history.setText(JSON.stringify(days))
        }
        revision++
    }
    function duration(ms) {
        const m=Math.floor(ms/60000)
        return m>=60 ? Math.floor(m/60)+"h "+(m%60)+"m" : m ? m+"m" : ms>0 ? "<1m" : "0m"
    }
    function report(period) {
        const serial=revision
        const week=period===2, bars=[], apps={}
        let total=0, peak=0
        for (let n=week?6:period;n>=(week?0:period);n--) {
            const d=dateBack(n), day=days[key(d)]
            let sum=0
            for (let i=0;i<24;i++) {
                const v=day?.hours[i] || 0
                sum+=v
                if (!week) bars.push({v:v,label:i%4===0?String(i):"",detail:("0"+i).slice(-2)+":00"})
            }
            if (week) bars.push({v:sum,label:Qt.formatDate(d,"ddd"),detail:Qt.formatDate(d,"ddd d MMM")})
            total+=sum
            if (day) for (const a of Object.keys(day.apps)) apps[a]=(apps[a]||0)+day.apps[a]
        }
        for (const b of bars) peak=Math.max(peak,b.v)
        const list=Object.keys(apps).map(a=>({app:a.slice(1),ms:apps[a]})).sort((a,b)=>b.ms-a.ms)
        return {bars:bars,total:total,peak:peak,list:list,date:dateBack(period)}
    }
    readonly property string today: failed ? "Unavailable" : duration(report(0).total)
}
