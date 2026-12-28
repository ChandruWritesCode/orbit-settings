pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Widgets
import Caelestia.Config
import qs.services
import qs.components
import qs.utils

Item {
    id: page
    required property bool showing
    readonly property bool live: visible && showing
    property int mode: 0
    property int period: 0
    property int day: 0
    property string app: ""
    property string hint: ""
    property int hoverIndex: -1
    property real progress: 1
    property int direction: 1
    readonly property color pink: Colours.palette.m3primary
    readonly property color lilac: Colours.palette.m3tertiary
    readonly property color ink: Colours.palette.m3onSurface
    readonly property color muted: Colours.palette.m3onSurfaceVariant
    readonly property color bg: Colours.tPalette.m3surfaceContainer
    readonly property var paints: [pink,lilac,Colours.palette.m3secondary,Qt.tint(pink,"#8851deb5"),Qt.tint(lilac,"#8876bafa")]
    readonly property bool weekly: mode===0 && period===2
    readonly property bool detail: app!==""
    readonly property var week: {
        const revision=live ? OrbitScreenTime.revision : 0
        const out=[]
        for(let i=0;i<7;i++){
            const d=OrbitScreenTime.dateBack(i)
            const row=live ? OrbitScreenTime.days[OrbitScreenTime.key(d)] : null
            const hours=row?.hours || Array(24).fill(0)
            out.push({date:d,short:Qt.formatDate(d,"ddd"),stamp:Qt.formatDate(d,"d MMM"),hours:hours.slice(),
                sum:hours.reduce((a,b)=>a+b,0),apps:row?.apps||{},sessions:(row?.sessions||[]).slice(),known:!!row})
        }
        return out
    }
    readonly property var chosen: week[day]
    readonly property var recorded: week.filter(d=>d.known)
    readonly property var entries: {
        const map={}
        for(const d of (weekly?week:[chosen]))
            for(const k of Object.keys(d.apps)) map[k]=(map[k]||0)+d.apps[k]
        return Object.keys(map).map(k=>({key:k,ms:map[k]})).sort((a,b)=>b.ms-a.ms)
    }
    readonly property real total: entries.reduce((n,a)=>n+a.ms,0)
    readonly property var segments: {
        let s=0
        return entries.slice(0,5).map((e,i)=>{
            const group=i===4 && entries.length>5
            const n=group?total-s:e.ms
            const a={from:s/(total||1),to:(s+n)/(total||1),key:group?"":e.key,ms:n}
            s+=n
            return a
        })
    }
    readonly property var focusPart: segments[hoverIndex] || null
    readonly property bool byDay: weekly || detail
    readonly property var bars: byDay ? week.slice().reverse().map(d=>detail?(d.apps[app]||0):d.sum) : chosen.hours
    readonly property real peak: Math.max(...bars)
    readonly property int peakIndex: bars.indexOf(peak)
    readonly property real weekSum: bars.reduce((s,v)=>s+v,0)
    readonly property int seen: Math.max(1,recorded.length)
    function duration(v){ return OrbitScreenTime.duration(Math.round(v)) }
    function clock(h){return ("0"+h).slice(-2)+":00"}
    function nameOf(k){
        if(!k)return "Other apps"
        const id=k.slice(1)
        return id ? (DesktopEntries.heuristicLookup(id)?.name||id) : "Desktop"
    }
    function part(i){return paints[Math.min(i,4)]}
    function ease(start,length){
        const t=Math.max(0,Math.min(1,(progress-start)/length))
        return 1-Math.pow(1-t,3)
    }
    function tint(col,a){return Qt.tint(bg,Qt.alpha(col,a))}
    function reveal(dir){
        direction=dir; hint=""; hoverIndex=-1
        if(live) enter.restart()
    }
    property var nextPage: null
    property real exitPhase: 0
    function choose(m,p,d,k,dir){
        if(m===mode && p===period && d===day && k===app && !nextPage)return
        nextPage={m,p,d,k,dir}
        if(!leave.running) leave.start()
    }
    NumberAnimation {
        id:leave; target:page; property:"exitPhase"; from:0; to:1; duration:95; easing.type:Easing.InQuad
        onFinished:{
            const n=page.nextPage
            if(!n)return
            if(n.d!==page.day||n.p!==page.period) usage.positionViewAtBeginning()
            page.mode=n.m; page.period=n.p; page.day=n.d; page.app=n.k
            page.nextPage=null;page.exitPhase=0
            page.reveal(n.dir)
        }
    }
    function timeline(d){ choose(1,period,d,"",1) }
    function pick(k){if(k)choose(mode,period,day,k,1);else usage.positionViewAtIndex(4,ListView.Beginning)}
    onLiveChanged: {
        if(live) reveal(1)
        else {leave.stop();nextPage=null;exitPhase=0;enter.stop();progress=1;hint="";hoverIndex=-1}
    }
    Component.onCompleted: if(live) reveal(1)
    NumberAnimation { id: enter; target:page;property:"progress";from:0;to:1;duration:610;easing.type:Easing.Linear }
    component Txt: StyledText {
        color:page.ink
        font.pixelSize:14
        elide:Text.ElideRight
        verticalAlignment:Text.AlignVCenter
    }
    component Small: Txt { color:page.muted;font.pixelSize:12 }
    component Card: Rectangle {
        id:panel
        property real delay:0
        readonly property real arrival:page.ease(delay,.51)
        radius:28;color:page.tint(page.pink,.055)
        opacity:arrival
        transform:Translate { x:page.direction*15*(1-panel.arrival); y:6*(1-panel.arrival) }
        height:332
    }
    component Heading: Row {
        required property string glyph
        required property string label
        spacing:8
        MaterialIcon { text:parent.glyph;color:page.pink;anchors.verticalCenter:parent.verticalCenter }
        Txt { text:parent.label;font.pixelSize:16;font.weight:Font.Medium;anchors.verticalCenter:parent.verticalCenter }
    }
    component Selector: Rectangle {
        id:sel
        required property var names
        required property int selected
        required property int cell
        signal chooseIndex(int idx)
        width:names.length*cell+6;height:38;radius:20
        color:page.tint(page.pink,.07)
        Rectangle {
            width:sel.cell;height:32;y:3;radius:18
            x:3+sel.selected*sel.cell;color:page.pink
            Behavior on x { enabled:page.live; NumberAnimation {duration:235;easing.type:Easing.OutCubic} }
        }
        Repeater {
            model:sel.names.length
            delegate: Rectangle {
                required property int index
                x:3+index*sel.cell;y:3;width:sel.cell;height:32;radius:18
                color:Qt.alpha(page.ink,over.hovered ? .09:0)
                Txt {anchors.centerIn:parent;text:sel.names[parent.index]||"";font.pixelSize:13
                    color:parent.index===sel.selected?Colours.palette.m3onPrimary:page.ink
                    Behavior on color {enabled:page.live;ColorAnimation {duration:130}}}
                HoverHandler {id:over;cursorShape:Qt.PointingHandCursor}
                TapHandler {onTapped:sel.chooseIndex(parent.index)}
            }
        }
    }
    Selector {
        y:6;cell:96;names:["Overview","Timeline","Insights"];selected:page.mode
        onChooseIndex:i=>page.choose(i,page.period,page.period===1?1:0,"",i<page.mode?-1:1)
    }
    Selector {
        y:6;anchors.right:parent.right;visible:page.mode!==2
        cell:page.mode===1?54:95
        names:page.mode===1?page.week.slice().reverse().map(d=>d.short):["Today","Yesterday","7 days"]
        selected:page.mode===1?6-page.day:page.period
        onChooseIndex:i=>{
            if(page.mode===1)page.timeline(6-i)
            else page.choose(0,i,i===1?1:0,"",i<page.period?-1:1)
        }
    }
    Small { x:315;y:15;width:320;horizontalAlignment:Text.AlignHCenter
        text:OrbitScreenTime.failed?"History unavailable · check local storage":!OrbitScreenTime.ready?"Loading history…":"" }
    Small {anchors.right:parent.right;y:15;visible:page.mode===2;text:page.week[6].stamp+"  –  "+page.week[0].stamp}
    Item {
        y:56;width:parent.width;height:332
        opacity:1-page.exitPhase
        scale:1-page.exitPhase*.025
        Loader {active:page.live && page.mode===0 && !page.detail;sourceComponent:summary}
        Loader {active:page.live && (page.mode===0||page.detail);x:page.detail?0:285;sourceComponent:graph}
        Loader {active:page.live && page.mode===1 && !page.detail;sourceComponent:timelineView}
        Loader {active:page.live && page.mode===2;sourceComponent:insights}
        Card {
            x:683;width:357;delay:.12;visible:page.mode!==2
            Heading {x:18;y:16;glyph:"apps";label:"App usage"}
            Small {anchors.right:parent.right;anchors.rightMargin:18;y:19;text:page.weekly?"7 days":page.chosen.stamp}
            ListView {
                id:usage
                x:14;y:52;width:parent.width-28;height:264
                clip:true;boundsBehavior:Flickable.StopAtBounds
                model:page.entries.length
                cacheBuffer:60
                Small { anchors.centerIn:parent;visible:!usage.count;text:"No recorded app activity" }
                delegate: Rectangle {
                    id:entry
                    required property int index
                    readonly property var obj:page.entries[index]||{key:"",ms:0}
                    readonly property real stage:page.ease(.10+.056*Math.min(index,5),.45)
                    width:usage.width;height:52;radius:15
                    opacity:stage
                    x:18*(1-stage)
                    color:Qt.alpha(page.pink,page.app===obj.key ? .16:hot.hovered ? .09:0)
                    Behavior on color {enabled:page.live;ColorAnimation{duration:150}}
                    IconImage {
                        x:7;anchors.verticalCenter:parent.verticalCenter;implicitSize:29
                        source:entry.obj.key.length>1?Icons.getAppIcon(entry.obj.key.slice(1),"application-x-executable"):Quickshell.iconPath("user-desktop")
                        scale:hot.hovered?1.12:1
                        Behavior on scale {enabled:page.live; NumberAnimation {duration:210;easing.type:Easing.OutBack}}
                    }
                    Txt {x:47;y:7;width:parent.width-138;text:page.nameOf(entry.obj.key)}
                    Txt {anchors.right:parent.right;anchors.rightMargin:9;y:7;text:page.duration(entry.obj.ms);font.pixelSize:13}
                    Rectangle {
                        x:47;y:33;width:parent.width-56;height:6;radius:3;color:Qt.alpha(page.ink,.10)
                        Rectangle {height:6;radius:3;color:page.part(entry.index)
                            width:parent.width*entry.stage*entry.obj.ms/Math.max(1,page.total)}
                    }
                    HoverHandler{id:hot;cursorShape:Qt.PointingHandCursor}
                    TapHandler{onTapped:page.pick(entry.obj.key)}
                }
            }
        }
    }
    Component {
        id:summary
        Card {
            width:275;color:page.tint(page.pink,.135)
            Heading {x:18;y:16;glyph:"timelapse";label:["Today","Yesterday","Last 7 days"][page.period]}
            Canvas {
                id:wheel
                x:24;y:46;width:227;height:227
                readonly property real reveal:page.ease(.05,.94)
                readonly property var parts:page.segments
                readonly property var paletteList:page.paints
                readonly property int selected:page.hoverIndex
                property real swell:0
                onRevealChanged:requestPaint()
                onPartsChanged:requestPaint()
                onPaletteListChanged:requestPaint()
                onSelectedChanged:{pop.restart();requestPaint()}
                onSwellChanged:requestPaint()
                NumberAnimation{id:pop;target:wheel;property:"swell";from:0;to:1;duration:155;easing.type:Easing.OutCubic}
                onPaint:{
                    const c=getContext("2d"), full=Math.PI*2, start=-Math.PI/2
                    c.clearRect(0,0,width,height)
                    c.lineCap="round";c.lineWidth=14;c.strokeStyle=Qt.alpha(page.ink,.08)
                    c.beginPath();c.arc(113.5,113.5,96,0,full);c.stroke()
                    for(let i=0;i<parts.length;i++){
                        const a=parts[i],span=(a.to-a.from)*full
                        const gap=parts.length===1?0:Math.min(.098,span*.22)
                        const end=Math.min(a.to*full-gap,reveal*full)
                        if(end<=a.from*full+gap)continue
                        c.lineWidth=Math.min(span*42,14+(selected===i?5*swell:0))
                        c.strokeStyle=paletteList[i];c.beginPath()
                        c.arc(113.5,113.5,96,start+a.from*full+gap,start+end);c.stroke()
                    }
                }
                MouseArea {
                    anchors.fill:parent;hoverEnabled:true
                    cursorShape:page.hoverIndex>=0?Qt.PointingHandCursor:Qt.ArrowCursor
                    onPositionChanged:m=>{
                        const x=m.x-width/2,y=m.y-height/2,r=Math.sqrt(x*x+y*y)
                        const f=(Math.atan2(y,x)/(2*Math.PI)+1.25)%1
                        page.hoverIndex=r>69 && r<114?wheel.parts.findIndex(s=>f<s.to):-1
                    }
                    onExited:page.hoverIndex=-1
                    onClicked:if(page.focusPart)page.pick(page.focusPart.key)
                }
                Column {
                    width:151;anchors.centerIn:parent;spacing:5
                    Small {width:parent.width;horizontalAlignment:Text.AlignHCenter;text:page.focusPart?page.nameOf(page.focusPart.key):"Screen time"}
                    Txt {width:parent.width;height:44;horizontalAlignment:Text.AlignHCenter;font.pixelSize:35;minimumPixelSize:22;fontSizeMode:Text.HorizontalFit
                        font.weight:Font.Medium;text:page.duration((page.focusPart?.ms??page.total)*wheel.reveal)}
                    Small {anchors.horizontalCenter:parent.horizontalCenter;text:page.weekly?page.week[6].stamp+" – "+page.week[0].stamp:page.chosen.stamp+" · "+page.chosen.short}
                }
            }
            Rectangle {
                x:18;y:280;width:239;height:34;radius:18;color:Qt.alpha(page.ink,.08)
                Txt {anchors.centerIn:parent;font.pixelSize:13
                    text:{
                        if(page.weekly)return page.recorded.length?"Daily average · "+page.duration(page.total/page.seen):"No history yet"
                        const prev=page.week[page.day+1]
                        if(!prev.known||!page.chosen.known)return "No comparison yet"
                        const diff=page.total-prev.sum
                        return Math.abs(diff)<60000?"About the same as "+prev.short:page.duration(Math.abs(diff))+(diff>0?" more than ":" less than ")+(page.day?prev.short:"yesterday")
                    }}
            }
        }
    }
    component Metric: Rectangle {
        id:metric
        required property string title
        required property string value
        required property color accent
        property real delay:.22
        radius:19;height:72;color:page.tint(accent,.13)
        readonly property real entryScale:page.ease(delay,.55)
        scale:.86+.14*entryScale;opacity:entryScale
        Small {x:14;y:10;width:parent.width-24;text:metric.title}
        Txt {x:14;y:30;width:parent.width-24;height:30;font.pixelSize:21;font.weight:Font.Medium;color:metric.accent;text:metric.value}
    }
    Component {
        id:graph
        Card {
            id:plot
            width:page.detail?673:388;delay:.06
            Heading {visible:!page.detail;x:18;y:16;glyph:"bar_chart";label:page.weekly?"Daily activity":"Hourly activity"}
            Rectangle {
                visible:page.detail;x:16;y:11;width:80;height:32;radius:17;color:Qt.alpha(page.pink,bh.hovered ? .24:.12)
                Txt {anchors.centerIn:parent;text:"‹  Back";color:page.pink}
                HoverHandler{id:bh;cursorShape:Qt.PointingHandCursor}
                TapHandler{onTapped:page.choose(page.mode,page.period,page.day,"",-1)}
            }
            Txt {visible:page.detail;x:106;y:17;width:330;text:page.nameOf(page.app);font.pixelSize:16;font.weight:Font.Medium}
            Small {anchors.right:parent.right;anchors.rightMargin:18;y:19;text:page.hint||(page.byDay?"7 days":"24 hours")}
            Item {
                x:18;y:65;height:145;width:parent.width-36
                Repeater {
                    model:4
                    Rectangle {required property int index;width:parent.width;y:parent.height*index/3;height:1;color:Qt.alpha(page.ink,.09)}
                }
                Row {
                    anchors.fill:parent
                    Repeater {
                        model:page.bars.length
                        delegate: Item {
                            id:bar
                            required property int index
                            width:(plot.width-36)/page.bars.length;height:145
                            readonly property real value:page.bars[index]||0
                            readonly property real lift:page.ease(.09+.32*index/page.bars.length,.57)
                            readonly property int offset:page.byDay?6-index:page.day
                            Rectangle {
                                anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom
                                width:Math.min(38,parent.width-4);radius:width/2
                                height:Math.max(4,(parent.height-2)*bar.value/Math.max(1,page.peak)*bar.lift)
                                color:!bar.value?Qt.alpha(page.ink,.15):bhit.hovered?page.ink:bar.value===page.peak?page.lilac:Qt.alpha(page.pink,bar.value>page.peak*.55?1:.62)
                                Behavior on color {enabled:page.live;ColorAnimation {duration:120}}
                            }
                            Small {
                                anchors.horizontalCenter:parent.horizontalCenter;y:153
                                font.pixelSize:11
                                text:page.byDay?(page.week[bar.offset]?.short||""):indexLabel(bar.index)
                                function indexLabel(i){return i%4===0||i===23?("0"+i).slice(-2):""}
                            }
                            HoverHandler {
                                id:bhit;cursorShape:Qt.PointingHandCursor
                                onHoveredChanged:page.hint=hovered?((page.byDay?page.week[bar.offset]?.stamp:page.clock(bar.index))+" · "+page.duration(bar.value)):""
                            }
                            TapHandler {onTapped:page.timeline(bar.offset)}
                        }
                    }
                }
                Small {anchors.centerIn:parent;visible:!page.peak;text:"No recorded activity"}
            }
            Metric {
                x:18;y:243;width:(parent.width-44)/2;accent:page.pink
                title:page.detail?"Seven-day total":page.weekly?"Busiest day":"Peak hour"
                value:page.detail?page.duration(page.weekSum):!page.peak?"—":page.weekly?page.week[6-page.peakIndex].short:page.clock(page.peakIndex)
            }
            Metric {
                anchors.right:parent.right;anchors.rightMargin:18;y:243;width:(parent.width-44)/2;accent:page.lilac;delay:.36
                title:page.detail?"Avg. per recorded day":"Top app share"
                value:page.detail?page.duration(page.weekSum/page.seen):page.total?Math.round(100*(page.entries[0]?.ms||0)/page.total)+"%":"—"
            }
        }
    }
    Component {
        id:timelineView
        Card {
            id:timeline
            width:673
            readonly property var sessions:page.chosen.sessions
            readonly property var order:page.entries.map(e=>e.key)
            readonly property var pieces:{
                const a=[]
                for(const s of sessions){
                    const dt=new Date(s[0])
                    const start=dt.getHours()*60+dt.getMinutes()+dt.getSeconds()/60
                    a.push({left:start,right:start+(s[1]-s[0])/60000,key:s[2],ms:s[1]-s[0],
                        title:Qt.formatTime(dt,"HH:mm")+" – "+Qt.formatTime(new Date(s[1]),"HH:mm")})
                }
                return a
            }
            Heading {x:18;y:16;glyph:"schedule";label:page.chosen.stamp+" · "+page.duration(page.total)}
            Small {anchors.right:parent.right;anchors.rightMargin:18;y:19;text:"Muted bars show hourly totals without session detail"}
            Repeater {
                model:3
                delegate: Item {
                    id:lane
                    required property int index
                    x:18;y:53+index*62;width:637;height:60
                    readonly property int base:index*480
                    readonly property real sweep:page.ease(.04+index*.14,.63)
                    Canvas {
                        id:stripe
                        width:637;height:34
                        readonly property var blocks:timeline.pieces
                        readonly property var paletteList:page.paints
                        readonly property real fraction:lane.sweep
                        onFractionChanged:requestPaint()
                        onBlocksChanged:requestPaint()
                        onPaletteListChanged:requestPaint()
                        onPaint:{
                            const c=getContext("2d")
                            c.clearRect(0,0,width,height)
                            c.save();c.beginPath();c.rect(0,0,width*fraction,height);c.clip()
                            const w=width/8
                            for(let i=0;i<8;i++){
                                const n=page.chosen.hours[lane.index*8+i]
                                c.fillStyle=Qt.alpha(page.ink,.05)
                                c.fillRect(i*w+1,0,w-2,height)
                                let missing=n
                                for(const b of blocks)if(b.left>=lane.base+i*60&&b.left<lane.base+(i+1)*60)missing-=b.ms
                                if(missing>0){
                                    c.fillStyle=Qt.alpha(page.muted,.38)
                                    c.fillRect(i*w+1,height*(1-missing/3600000),w-2,height*missing/3600000)
                                }
                            }
                            for(const b of blocks){
                                const l=Math.max(b.left-lane.base,0),r=Math.min(480,b.right-lane.base)
                                if(r<=l)continue
                                c.fillStyle=page.part(Math.max(0,timeline.order.indexOf(b.key)))
                                c.fillRect(l*width/480,0,Math.max(1,(r-l)*width/480-.7),height)
                            }
                            c.restore()
                        }
                        MouseArea {
                            id:scan
                            anchors.fill:parent;hoverEnabled:true
                            readonly property real minute:lane.base+mouseX*480/width
                            readonly property var block:containsMouse?stripe.blocks.find(b=>b.left<=minute&&b.right>minute):null
                            cursorShape:block?Qt.PointingHandCursor:Qt.ArrowCursor
                            onPositionChanged:{
                                const h=Math.floor(minute/60)
                                page.hint=block?block.title+"   ·   "+page.nameOf(block.key)+"   ·   "+page.duration(block.ms):
                                    page.clock(h)+"  ·  "+page.duration(page.chosen.hours[h]||0)+" active this hour"
                            }
                            onExited:page.hint=""
                            onClicked:if(block)page.pick(block.key)
                            Rectangle {x:scan.mouseX;width:2;height:parent.height;visible:scan.containsMouse;color:page.ink}
                        }
                    }
                    Repeater {
                        model:9
                        Small {required property int index;y:38;x:index*(lane.width-width)/8;text:page.clock(lane.index*8+index);font.pixelSize:11}
                    }
                }
            }
            Row {
                x:18;y:244;spacing:8
                Repeater {
                    model:Math.min(5,page.entries.length)
                    delegate: Row {
                        required property int index
                        spacing:5
                        Rectangle {width:9;height:9;radius:5;y:3;color:page.part(parent.index)}
                        Small {width:104;text:parent.index===4&&page.entries.length>5?"Other apps":page.nameOf(page.entries[parent.index]?.key||"")}
                    }
                }
            }
            Rectangle {
                x:18;y:277;width:637;height:36;radius:18;color:Qt.alpha(page.pink,.10)
                Txt {anchors.centerIn:parent;width:parent.width-30;horizontalAlignment:Text.AlignHCenter;font.pixelSize:13
                    text:page.hint||(timeline.sessions.length?"Hover for duration · Select a session for app history":page.total?"Hourly history only · App sessions start after this update":"No activity recorded on this day")}
            }
        }
    }
    Component {
        id:insights
        Item {
            width:1040;height:332
            Card {
                width:673
                Heading{x:18;y:16;glyph:"calendar_month";label:"Weekly rhythm"}
                Small {anchors.right:parent.right;anchors.rightMargin:18;y:19;text:page.hint||"Select a day to explore"}
                Repeater {
                    model:7
                    Small {required property int index;x:59+index*87;y:51;text:("0"+index*4).slice(-2);font.pixelSize:11}
                }
                Repeater {
                    model:7
                    delegate: Item {
                        id:heat
                        required property int index
                        readonly property var d:page.week[6-index]
                        x:18;y:74+index*30;width:637;height:26
                        Small {anchors.verticalCenter:parent.verticalCenter;text:heat.d.short}
                        Txt {anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;text:heat.d.known?page.duration(heat.d.sum):"—";font.pixelSize:13}
                        Repeater {
                            model:24
                            delegate: Rectangle {
                                required property int index
                                readonly property real amount:heat.d.hours[index]/3600000
                                x:41+index*22;width:19;height:24;radius:6
                                scale:page.ease(.025*heat.index+.013*index,.48)*(index===heat.hot?1.1:1)
                                color:index===heat.hot?page.ink:Qt.alpha(page.pink,.08+.92*amount)
                                Behavior on color {enabled:page.live;ColorAnimation {duration:110}}
                            }
                        }
                        readonly property int hot:probe.containsMouse?Math.floor((probe.mouseX-41)/22):-1
                        MouseArea {
                            id:probe;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                            onPositionChanged:page.hint=heat.d.stamp+(heat.hot>=0&&heat.hot<24?" · "+page.clock(heat.hot)+" · "+page.duration(heat.d.hours[heat.hot]):"")
                            onExited:page.hint=""
                            onClicked:page.timeline(6-heat.index)
                        }
                    }
                }
                Small{x:18;y:294;text:"Brighter cells mean more active minutes. A dash indicates missing history."}
            }
            Card {
                x:683;width:357;delay:.1
                Heading{x:18;y:16;glyph:"insights";label:"Week at a glance"}
                readonly property real sum:page.week.reduce((s,d)=>s+d.sum,0)
                readonly property var best:page.week.slice().sort((a,b)=>b.sum-a.sum)[0]
                readonly property real coding:page.week.reduce((s,d)=>s+Object.keys(d.apps).filter(k=>/^(code|code-oss|codium|dev.zed.Zed|kitty|alacritty|konsole|foot|wezterm|ptyxis|org.gnome.ptyxis|com.mitchellh.ghostty)$/i.test(k.slice(1))).reduce((a,k)=>a+d.apps[k],0),0)
                Metric{x:18;y:56;width:321;title:"Average per recorded day";value:parent.sum?page.duration(parent.sum/page.seen):"—";accent:page.pink}
                Metric{x:18;y:142;width:321;title:"Busiest day";value:parent.sum?parent.best.short+" · "+page.duration(parent.best.sum):"—";accent:page.lilac;delay:.28}
                Metric{x:18;y:228;width:321;title:"Recognized editors & terminals";value:page.duration(parent.coding);accent:page.paints[3];delay:.38}
            }
        }
    }
}
