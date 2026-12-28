pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Io
import ".."
import "../controls"

DwcWidget {
    id: root
    // Keep the previous tick while another card owns the shared clock.
    property date orbitNow: new Date()
    readonly property var orbitTick: root.orbitIdle ? null : DwcData.now
    onOrbitTickChanged: if (orbitTick) orbitNow=orbitTick
    DwcNeed {source:"clock"; interval:60000; enabled:!root.preview && !root.orbitIdle}
    property var db: ({})
    property string warning:""
    FileView {
        id: sourceFile
        path:DwcStore.dir+"/orbit-cse2.json"
        watchChanges:true
        onFileChanged:reload()
        onLoaded:{
            try{
                const value=JSON.parse(text())
                if(value.branch!=="CSE" || value.batch!==2 || value.week.length!==7)throw Error()
                root.db=value
                root.warning=""
                root.reset()
            }catch(e){root.warning="Check timetable PDF"}
        }
        onLoadFailed:root.warning="Import PDF in DWC"
    }
    readonly property bool tall:rows>=8
    readonly property bool big:tall && cols>=12
    readonly property real u:Math.min(height/(tall?346:154),width/(big?538:346))
    readonly property bool english:Str.lang!=="tr"
    function tr2(a,b){return english?a:b}
    readonly property color accent:tone("color")
    readonly property color second:DwcTheme.acc2
    readonly property var names:english?["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]:["Pzt","Sal","Çar","Per","Cum","Cmt","Paz"]
    readonly property date now:root.orbitNow
    readonly property int minute:now.getHours()*60+now.getMinutes()
    readonly property int weekday:(now.getDay()+6)%7
    readonly property string today:Qt.formatDate(now,"yyyy-MM-dd")
    readonly property int overrideDay:cfg.swapDate===today?Number(cfg.swapDay??-1):-1
    readonly property int current:overrideDay>=0?overrideDay:weekday
    readonly property var week:db.week||[[],[],[],[],[],[],[]]
    readonly property int countDays:week[6].length?7:week[5].length?6:5
    readonly property var holidays:String(cfg.holidays||"").split(/[,;\s]+/).filter(s=>/^\d{4}-\d{2}-\d{2}$/.test(s))
    function dateAt(i){return new Date(now.getFullYear(),now.getMonth(),now.getDate()+i,12)}
    property var term: ({})
    FileView {
        path:DwcStore.dir+"/orbit-academic.json"
        watchChanges:true
        onFileChanged:reload()
        onLoaded:{
            try{const v=JSON.parse(text());if(v.days?.length && v.events){root.term=v;root.reset()}}catch(e){}
        }
    }
    readonly property bool loaded:!!term.days
    readonly property var eventToday:term.events?.[today]||[]
    function schedule(i){
        const key=i?Qt.formatDate(dateAt(i),"yyyy-MM-dd"):today
        if(holidays.includes(key))return -1
        const swap=Number(cfg.swapDay??-1)
        if(cfg.swapDate===key && swap>=0 && swap<7)return swap
        if(loaded && !term.days.includes(key))return -1
        return (weekday+i)%7
    }
    readonly property bool holiday:holidays.includes(today) || (eventToday[0]==="holiday" && overrideDay<0)
    readonly property int todayPlan:schedule(0)
    readonly property bool off:loaded && !!db.week && (todayPlan<0 || !week[todayPlan]?.length)
    readonly property int future:{
        if(!loaded || !db.week)return -1
        const candidates=term.days.slice()
        if(cfg.swapDate && Number(cfg.swapDay)>=0)candidates.push(cfg.swapDate)
        for(const k of candidates.sort()){
            if(k<=today || holidays.includes(k))continue
            const d=new Date(k+"T12:00:00")
            const n=Math.round((d-dateAt(0))/86400000)
            if(n>0 && week[schedule(n)]?.length)return n
        }
        return -1
    }
    readonly property int ahead:{
        if(!db.week)return 0
        if(todayPlan>=0 && week[todayPlan]?.some(s=>s.end>minute))return 0
        if(loaded)return Math.max(0,future)
        for(let i=1;i<=7*(holidays.length+2);i++)if(week[schedule(i)]?.length)return i
        return 0
    }
    readonly property bool showArt:!browsing && (off || (loaded && future<0 && !!db.week && !week[current]?.some(s=>s.end>minute)))
    property int shuffle:0
    readonly property string occasion:eventToday[1]||""
    readonly property string art:{
        const kinds=[[/christmas/i,"tree"],[/pongal|gobind/i,"sun"],[/republic|independence/i,"wheel"],[/fitr|ramzan/i,"moon"],[/holi\b/i,"paint"],[/good friday/i,"cross"],[/mahavir/i,"lotus"],[/bakrid|zuha/i,"lamp"],[/purnima/i,"full"],[/sports/i,"ball"],[/cultural/i,"music"],[/examination/i,"book"]]
        for(const a of kinds)if(a[0].test(occasion))return a[1]
        if(holiday)return "stars"
        return ["forest","coast","night"][(now.getDate()+now.getMonth()+shuffle)%3]
    }
    readonly property bool weekend:weekday>=5 && !occasion && !holiday
    readonly property string sceneTitle:{
        if(occasion)return occasion.replace(/\s*\*$/,"").replace("Budha Purnima","Buddha Purnima").replace("Pongal/ ","Pongal & ").replace("End Semester Examination","End-sem exams")
        if(holiday)return tr2("Holiday","Tatil")
        if(weekend)return ["Into the hills","Slow tide","Under the stars"][["forest","coast","night"].indexOf(art)]
        if(today>term.end)return tr2("Calendar ended","Takvim bitti")
        if(today<term.days?.[0])return tr2("Before term","Dönem öncesi")
        if(today>=term.days?.[term.days.length-1])return tr2("Classes complete","Dersler bitti")
        return tr2("A day off","Boş gün")
    }
    readonly property string caption:{
        if(occasion.includes("*"))return "Date subject to moon sighting"
        if(holiday)return ({tree:"Merry Christmas!",sun:"Harvest wishes and a day of celebration",wheel:"Celebrating India’s Constitution",paint:"A little more colour today",cross:"A quiet day of reflection",lotus:"A day for kindness and nonviolence",full:"A day of peace and reflection"})[art]||tr2("No classes today","Bugün ders yok")
        if(art==="book")return "Check your exam timetable for timings"
        if(art==="ball")return "Campus sports · no regular classes"
        if(art==="music")return "Campus festival · no regular classes"
        if(weekend)return ({forest:"Take the long way home",coast:"A little time away from the screen",night:"No lectures. Just a little stargazing."})[art]
        return tr2("No more classes today","Bugün başka ders yok")
    }
    readonly property int automatic:ahead?schedule(ahead):current
    readonly property bool browsing:manual>=0 || selected>=0
    readonly property string actualDate:Qt.formatDate(dateAt(ahead),"ddd, d MMM")
    readonly property string headline:{
        if(browsing)return tr2("Schedule preview","Program önizleme")
        if(!db.week)return tr2("Timetable","Ders programı")
        if(holiday)return tr2("Holiday today","Bugün tatil")
        if(!week[current].length)return tr2("No classes today","Bugün ders yok")
        if(ahead)return tr2("Done for today","Dersler bitti")
        if(ongoing)return tr2("Class in progress","Ders devam ediyor")
        if(indexNow>0)return tr2("On a break","Moladasınız")
        return tr2("Upcoming class","Sıradaki ders")
    }
    property int manual:-1
    property int selected:-1
    readonly property int day:manual<0?automatic:manual
    readonly property bool live:manual<0 && ahead===0 && !off
    readonly property var lessons:week[day]||[]
    readonly property int indexNow:live?Math.max(0,lessons.findIndex(s=>s.end>minute)):0
    readonly property int idx:selected>=0 && selected<lessons.length?selected:indexNow
    readonly property var item:lessons[idx]||null
    readonly property bool ongoing:live && item && item.start<=minute && item.end>minute
    readonly property var rest:lessons.map((s,i)=>i).filter(i=>i!==idx)
    readonly property bool animate:!preview && visible && !orbitIdle && !DwcStore.editing && !DwcStore.orbitLocked && pixelStyle.motion!=="none"
    readonly property bool quiet:pixelStyle.motion==="quiet"
    readonly property bool eco:DwcData.orbitSaving && pixelStyle.eco!==false
    readonly property real pace:100/Math.max(50,Math.min(200,Number(pixelStyle.speedPct)||100))
    property real phase:1
    property real sparkle:1
    property int direction:1
    property int previousDay:-1
    property bool pendingMotion:false
    readonly property string changeKey:[today,showArt,day,manual,selected,item?.code,item?.start,ongoing,headline,showArt?art:"",showArt?occasion:""].join("|")
    function step(t,start,span){
        const v=Math.max(0,Math.min(1,(t-start)/span))
        return 1-Math.pow(1-v,3)
    }
    function play(){
        if(!db.week || preview)return
        if(!animate){pendingMotion=true;return}
        pendingMotion=false
        direction=previousDay<0 || day>=previousDay ? 1 : -1
        previousDay=day
        entry.restart()
        if(showArt && !quiet)celebrate.restart()
        else{celebrate.stop();sparkle=1}
    }
    onChangeKeyChanged:Qt.callLater(root.play)
    Component.onCompleted:Qt.callLater(root.play)
    onAnimateChanged:{
        if(!animate){
            entry.stop();celebrate.stop();phase=1;sparkle=1
        }else if(pendingMotion || showArt)Qt.callLater(root.play)
    }
    NumberAnimation{id:entry;target:root;property:"phase";from:0;to:1;duration:Math.round((root.quiet?250:root.eco?350:560)*root.pace)}
    NumberAnimation{id:celebrate;target:root;property:"sparkle";from:0;to:1;duration:Math.round((root.eco?780:1550)*root.pace)}
    readonly property string modeLabel:manual>=0?names[day]:ahead?actualDate:tr2("Today","Bugün")
    onAheadChanged:if(manual<0)selected=-1
    onHolidaysChanged:reset()
    function reset(){manual=-1;selected=-1}
    onTodayChanged:{shuffle=0;reset()}
    onOverrideDayChanged:reset()
    onIndexNowChanged:if(manual<0)selected=-1
    function fmt(m){return ("0"+Math.floor(m/60)).slice(-2)+":"+("0"+(m%60)).slice(-2)}
    function span(s){return s?fmt(s.start)+" – "+fmt(s.end):""}
    function leftFor(n){return (n>=60?Math.floor(n/60)+"h ":"")+(n%60)+"m"}
    function faculty(s){return db.courses?.[s?.code]?.faculty||""}
    function name(s){return db.courses?.[s?.code]?.name||""}
    function colorFor(s){return s?.kind==="LAB"?second:s?.kind==="TUT"?DwcTheme.mix(accent,DwcTheme.fg,.55):accent}
    function select(i){selected=i}
    function go(i){manual=i; selected=-1}
    readonly property string status:{
        if(!item)return warning||tr2("Free day","Boş gün")
        if(browsing)return (manual>=0?names[day]:actualDate)+"   ·   P"+item.first
        if(ahead)return tr2("Next class · ","Sonraki · ")+actualDate
        if(ongoing)return tr2("Now · ","Şimdi · ")+leftFor(item.end-minute)+tr2(" left"," kaldı")
        return (indexNow>0?tr2("Next in ","Sonraki "):tr2("Starts in ","Başlıyor "))+leftFor(item.start-minute)
    }
    component Label: DText {
        property real pt:14
        font.pixelSize:Math.max(7,Math.round(pt*root.u))
        elide:Text.ElideRight
        verticalAlignment:Text.AlignVCenter
    }
    component Tag: Rectangle {
        id:tag
        required property string label
        property bool chosen:false
        signal clicked()
        radius:height/2
        color:chosen?root.accent:DwcTheme.alpha(root.accent,over.hovered ? .24:.10)
        Behavior on color{enabled:root.animate;ColorAnimation{duration:140}}
        Label{anchors.centerIn:parent;width:parent.width-4;horizontalAlignment:Text.AlignHCenter;text:tag.label;pt:13;font.weight:Font.DemiBold;color:tag.chosen?DwcTheme.onAcc:root.accent}
        HoverHandler{id:over;cursorShape:Qt.PointingHandCursor}
        scale:root.animate && !root.quiet && finger.pressed ? .91 : 1
        Behavior on scale{enabled:root.animate;NumberAnimation{duration:Math.round(110*root.pace);easing.type:Easing.OutCubic}}
        TapHandler{id:finger;enabled:!root.preview;onTapped:tag.clicked()}
    }
    Item {
        anchors.fill:parent;visible:!root.showArt
    Row {
        id:header
        width:parent.width;height:30*root.u;spacing:5*root.u
        Label {
            width:parent.width-(root.countDays+1)*(navWidth+parent.spacing)
            readonly property real navWidth:(root.big?50:root.countDays>5?27:33)*root.u
            height:parent.height
            pt:root.big?15:13;font.weight:Font.DemiBold
            opacity:.64+.36*root.step(root.phase,0,.45)
            transform:Translate{y:root.quiet?0:-4*root.u*(1-root.step(root.phase,0,.44))}
            text:root.headline
            color:root.browsing?DwcTheme.sub:root.ongoing?root.accent:DwcTheme.fg
            fontSizeMode:Text.HorizontalFit;minimumPixelSize:Math.round(9*root.u)
        }
        Repeater {
            model:root.countDays
            delegate:Tag {
                required property int index
                width:(root.big?50:root.countDays>5?27:33)*root.u;height:header.height;label:root.names[index];chosen:index===root.day
                onClicked:root.go(index)
            }
        }
        Tag {width:(root.big?50:root.countDays>5?27:33)*root.u;height:header.height;label:root.tr2("Live","Anlık");chosen:root.manual<0 && root.selected<0;onClicked:{root.reset()}}
    }
    Rectangle {
        id:hero
        y:39*root.u
        width:parent.width;height:(root.tall?105:82)*root.u
        color:DwcTheme.alpha(root.colorFor(root.item),.16)
        radius:23*root.u
        Behavior on color {enabled:root.animate;ColorAnimation{duration:200}}
        readonly property real arrived:root.step(root.phase,0,.65)
        opacity:.64+.36*arrived
        scale:root.quiet ? 1 : 1-(1-arrived)*.045+(root.pixelStyle.motion==="spring" ? .022:.009)*Math.sin(Math.PI*root.phase*2)
        transform:Translate{x:root.quiet?0:root.direction*root.u*16*(1-hero.arrived)}
        Label {
            x:14*root.u;y:9*root.u;width:parent.width*.59;pt:13
            color:DwcTheme.fg;font.weight:Font.Bold
            text:root.status
            fontSizeMode:Text.HorizontalFit;minimumPixelSize:Math.round(10*root.u)
        }
        Label {anchors.right:parent.right;anchors.rightMargin:14*root.u;y:9*root.u;pt:13;font.weight:Font.DemiBold;text:root.span(root.item)}
        Label {
            x:14*root.u;y:29*root.u;width:parent.width-28*root.u;height:(root.tall?34:24)*root.u
            text:root.name(root.item);pt:root.big?24:18;font.weight:Font.Bold;fontSizeMode:Text.HorizontalFit;minimumPixelSize:Math.round(root.u*12)
        }
        Label {
            x:14*root.u;y:(root.tall?67:55)*root.u;width:parent.width-28*root.u;pt:13;color:DwcTheme.sub
            text:root.item?[(root.item.kind+" · "+root.item.code+"   /   ")+root.item.room,root.cfg.showFaculty===false?"":root.faculty(root.item)].filter(Boolean).join("    ·    "):""
        }
        Rectangle{
            x:16*root.u;y:92*root.u;height:4*root.u;radius:height/2;width:parent.width-32*root.u
            visible:root.tall && root.ongoing
            color:DwcTheme.alpha(root.accent,.18)
            Rectangle{height:parent.height;radius:height/2;color:root.colorFor(root.item);width:root.ongoing?parent.width*(root.minute-root.item.start)/(root.item.end-root.item.start):0
                Behavior on width{enabled:root.animate;NumberAnimation{duration:300;easing.type:Easing.OutCubic}}}
        }
        TapHandler {enabled:!root.preview && root.lessons.length>1;onTapped:root.select((root.idx+1)%root.lessons.length)}
    }
    Row{
        id:meta
        y:hero.y+hero.height+6*root.u;height:23*root.u;width:parent.width
        Label {
            width:parent.width*.62;height:parent.height;pt:13;color:root.accent;font.weight:Font.Medium
            text:{
                if(!root.browsing && root.term.notices?.[root.today])return root.term.notices[root.today]
                const next=root.lessons[root.idx+1]
                if(!root.tall && next)return root.fmt(next.start)+"  ·  "+root.name(next)
                if(root.item && !root.browsing && root.live && !root.ongoing && root.indexNow>0 && root.idx===root.indexNow)return root.tr2("Break until ","Ara sonu ")+root.fmt(root.item.start)
                if(!root.item)return ""
                if(root.ahead && root.manual<0)return root.names[root.day]+root.tr2(" schedule · "," programı · ")+root.lessons.length+root.tr2(" classes"," ders")
                if(root.browsing)return root.names[root.day]+"   ·   "+root.lessons.length+root.tr2(" classes"," ders")
                if(root.ongoing && root.big && next)return root.tr2("Next · ","Sonraki · ")+root.fmt(next.start)+"  "+root.name(next)
                if(root.ongoing && !next)return root.tr2("Last class today","Bugünün son dersi")
                if(root.overrideDay>=0 && root.live)return root.tr2("Today follows ","Bugün ")+root.names[root.current]
                return root.names[root.day]+"   ·   "+(root.live?root.lessons.length-root.indexNow:root.lessons.length)+(root.live?root.tr2(" remaining"," kaldı"):root.tr2(" classes"," ders"))
            }
        }
        Label {width:parent.width*.38;height:parent.height;horizontalAlignment:Text.AlignRight;pt:13;color:DwcTheme.sub
            text:root.item?root.tr2("Finish ","Bitiş ")+root.fmt(root.lessons[root.lessons.length-1].end):""}
    }
    Column {
        id:agenda
        visible:root.tall
        y:meta.y+meta.height+5*root.u;width:parent.width
        spacing:3*root.u
        readonly property real lineHeight:Math.min(47*root.u,(root.height-y+spacing)/Math.max(1,root.rest.length)-spacing)
        Repeater{
            model:root.rest.length
            delegate:Rectangle{
                id:line
                required property int index
                readonly property int n:root.rest[index]??0
                readonly property var lesson:root.lessons[n]
                readonly property bool past:root.live && lesson && lesson.end<=root.minute
                width:agenda.width;height:Math.max(1,agenda.lineHeight);radius:height*.38
                readonly property real entryPart:root.step(root.phase,Math.min(.54,.09+index*.074),.46)
                opacity:(past ? .55:1)*(.46+.54*entryPart)
                transform:Translate{y:root.quiet?0:root.u*8*(1-line.entryPart)}
                color:DwcTheme.alpha(root.colorFor(lesson),hot.hovered ? .19:.065)
                Behavior on color{enabled:root.animate;ColorAnimation{duration:110}}
                Label{x:10*root.u;height:parent.height;width:(root.big?113:54)*root.u;pt:root.big?13:12
                    text:line.lesson?(root.big?root.span(line.lesson):root.fmt(line.lesson.start)):""}
                Rectangle {
                    id:badge
                    x:(root.big?119:59)*root.u;anchors.verticalCenter:parent.verticalCenter
                    color:DwcTheme.alpha(root.colorFor(line.lesson),.17);width:42*root.u;height:Math.min(parent.height-2,22*root.u);radius:height/2
                    Label{anchors.centerIn:parent;pt:11;font.weight:Font.Bold;color:root.colorFor(line.lesson);text:line.lesson?.kind||""}
                }
                Label{x:badge.x+badge.width+8*root.u;width:parent.width-x-(root.big?71:8)*root.u;height:parent.height
                    pt:root.big?14:13;text:root.name(line.lesson);fontSizeMode:Text.HorizontalFit;minimumPixelSize:Math.max(8,Math.round(11*root.u))}
                Label{visible:root.big;anchors.right:parent.right;anchors.rightMargin:11*root.u;height:parent.height;pt:12;color:DwcTheme.sub;text:line.lesson?.room||""}
                HoverHandler{id:hot;cursorShape:Qt.PointingHandCursor}
                TapHandler{enabled:!root.preview;onTapped:root.select(line.n)}
            }
        }
    }
    Label {
        visible:root.tall && root.rest.length<=2
        y:agenda.y+agenda.implicitHeight+10*root.u;width:parent.width;horizontalAlignment:Text.AlignHCenter;color:DwcTheme.sub;pt:13
        text:root.manual<0 && root.db.week ? "CSE · Batch 2   /   S"+root.db.semester+"    ·    "+root.actualDate : root.lessons.length?root.tr2("Next class day · ","Sonraki ders · ")+root.names[(root.day+([1,2,3,4,5,6,7].find(n=>root.week[(root.day+n)%7].length)||0))%7]:""
    }
    }
    Loader {
        active:root.showArt
        anchors.fill:parent
        sourceComponent:Component {
            Item {
                id:scene
                readonly property color ink:DwcTheme.fg
                readonly property real v:root.u
                readonly property real inset:root.tall?17*v:10*v
                readonly property real space:foot.y-7*v
                Rectangle {
                    width:parent.width;height:scene.space;radius:(DwcStore.expressive ? 36 : 24)*scene.v
                    color:DwcTheme.alpha(root.accent,.095)
                    clip:true
                    Canvas {
                        id:picture
                        readonly property real pop:Math.sin(Math.PI*root.sparkle)
                        readonly property real drift:Math.sin(2*Math.PI*root.sparkle)*pop
                        rotation:root.quiet?0:drift*(burst.spokes?13:burst.spray?8:burst.surf?2:4)
                        scale:root.quiet?1:1-.11*(1-root.step(root.sparkle,0,.34))+.025*pop
                        transform:Translate{y:root.quiet?0:picture.drift*scene.v*(burst.surf?7:burst.halo?2:4)}
                        HoverHandler{enabled:root.animate && !root.quiet;cursorShape:Qt.PointingHandCursor}
                        TapHandler{enabled:root.animate && !root.quiet;onTapped:celebrate.restart()}
                        readonly property string motif:root.art
                        readonly property color tint:root.accent
                        onMotifChanged:requestPaint()
                        onTintChanged:requestPaint()
                        height:Math.min(parent.height*.94,parent.width*(root.big ? .46 : .415))
                        width:height;anchors.right:parent.right;anchors.rightMargin:5*scene.v;anchors.verticalCenter:parent.verticalCenter
                        onPaint:{
                            if(!width)return
                            const c=getContext("2d"),pi=Math.PI,m=motif
                            c.reset();c.scale(width/240,height/240)
                            const gold="#ffda83",mint="#97edc1",ice="#dcf5ff",pink="#ff8b9e",blue="#89c4ff",navy="#172e48"
                            function dot(x,y,r,col){c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,2*pi);c.fill()}
                            function box(x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h)}
                            function petal(x,y,w,h,rot,col){c.save();c.translate(x,y);c.rotate(rot);c.fillStyle=col;c.beginPath();c.ellipse(-w/2,-h/2,w,h);c.fill();c.restore()}
                            function poly(points,col){c.beginPath();c.moveTo(points[0],points[1]);for(let i=2;i<points.length;i+=2)c.lineTo(points[i],points[i+1]);c.closePath();c.fillStyle=col;c.fill()}
                            function star(x,y,r,col){let p=[];for(let i=0;i<8;i++){let a=i*pi/4,b=i%2?r*.28:r;p.push(x+b*Math.cos(a),y+b*Math.sin(a))}poly(p,col)}
                            const sky=({tree:"#16443b",sun:"#743f37",paint:"#453260",cross:"#534266",lotus:"#24445a",coast:"#23546b",forest:"#245343",lamp:"#4f365b",ball:"#684029"})[m]||navy
                            c.save();c.translate(120,120)
                            for(let i=0;i<12;i++){c.rotate(pi/6);dot(0,-79,29,sky)}
                            c.restore();dot(120,120,93,sky)
                            for(let i=0;i<17;i++)star(120+86*Math.cos(i*2.4),120+86*Math.sin(i*2.4),i%3?2:5,i%2?gold:ice)
                            if(m==="tree"||m==="forest"||m==="night"){
                                if(m!=="tree"){dot(148,80,31,m==="forest"?gold:ice);if(m==="night")dot(134,68,27,sky)
                                    poly([28,144,88,65,134,145,166,99,212,154,120,195],"#578d9b")
                                    poly([61,100,88,65,107,98,85,88],ice)}
                                for(let j=0;j<(m==="tree"?1:3);j++){
                                    c.save()
                                    if(m!=="tree"){c.translate(39+j*42,88-j%2*28);c.scale(.32+j%2*.16,.56+j%2*.15)}
                                    box(112,167,16,25,gold)
                                    for(let i=0;i<3;i++)poly([120,50+i*28,80-11*i,109+i*33,160+11*i,109+i*33],[mint,"#62cd9e","#35ad86"][i])
                                    if(m==="tree"){star(120,48,22,gold);for(let i=0;i<8;i++)dot(120+(i%2?1:-1)*(10+i*3),89+i*10,5,[pink,gold,ice][i%3])}
                                    c.restore()
                                }
                                petal(120,188,111,19,0,m==="tree"?ice:mint)
                            }else if(m==="coast"){
                                dot(120,96,46,gold)
                                for(let i=0;i<5;i++)petal(120+Math.sin(i*3)*20,123+i*14,161-i*18,20,.045*Math.cos(i),[blue,ice,"#42a7c1",mint,blue][i])
                            }else if(m==="wheel"){
                                for(let j=0;j<3;j++)petal(120,78+42*j,165,48,-.08,["#ffa447",ice,"#43bf84"][j])
                                dot(120,120,29,navy);dot(120,120,26,ice);c.save();c.translate(120,120)
                                for(let j=0;j<24;j++){c.rotate(pi/12);box(-.9,0,1.8,27,navy)}c.restore()
                            }else if(m==="moon"||m==="lamp"){
                                if(m==="moon"){dot(112,120,66,gold);dot(137,98,60,sky);star(147,108,23,gold)}
                                else{box(118,20,4,51,gold);box(87,87,66,68,"#ea9457");dot(120,119,22,gold)
                                    for(let i=0;i<4;i++)box(86+i*21,87,4,68,sky)
                                    poly([78,87,120,54,162,87],gold);poly([78,155,162,155,120,186],gold)}
                            }else if(m==="lotus"||m==="full"){
                                if(m==="full")dot(120,96,52,ice)
                                for(let i=-3;i<=3;i++)petal(120+i*15,139+Math.abs(i)*7,35,94,i*.42,i%2?pink:"#ffd3d5")
                                petal(120,183,132,12,0,mint)
                            }else if(m==="cross"){dot(120,110,69,"#74638a");box(111,54,18,132,ice);box(73,92,94,17,ice);petal(120,187,112,14,0,gold)}
                            else if(m==="ball"){dot(120,120,65,"#ff965e");box(56,118,128,4,sky);box(118,56,4,128,sky)
                                for(let i of [-1,1]){c.beginPath();c.arc(120+94*i,120,65,i<0?-.8:pi-.8,i<0?.8:pi+.8);c.strokeStyle=sky;c.lineWidth=4;c.stroke()}}
                            else if(m==="book"){for(let i of [-1,1])poly([120,90,120+i*68,65,120+i*68,156,120,180],i===1?gold:ice)}
                            else if(m==="music"){box(89,80,8,81,mint);box(154,63,8,81,mint);poly([89,80,162,60,162,79,89,99],mint);dot(78,161,19,pink);dot(143,144,19,gold)}
                            else if(m==="sun"){for(let i=0;i<16;i++)petal(120+58*Math.cos(i*pi/8),112+58*Math.sin(i*pi/8),15,42,i*pi/8+pi/2,gold)
                                dot(120,112,41,"#ff975c");petal(120,173,112,18,0,mint)}
                            else{for(let i=0;i<26;i++){let a=i*2.4,r=14+2.4*i;star(120+Math.cos(a)*r,120+Math.sin(a)*r,m==="paint"?14+i%5:9,[gold,pink,blue,mint][i%4]);if(m==="paint")dot(120+Math.cos(a)*r,120+Math.sin(a)*r,10,[gold,pink,blue,mint][i%4])}}
                            star(214,58,12,tint);star(24,181,9,tint)
                        }
                    }
                    Item {
                        id:burst
                        anchors.fill:picture
                        readonly property string kind:root.art
                        readonly property bool snow:kind==="tree"
                        readonly property bool leaf:kind==="forest"
                        readonly property bool surf:kind==="coast"
                        readonly property bool meteor:kind==="night"
                        readonly property bool halo:["cross","lotus","full","book"].includes(kind)
                        readonly property bool lantern:kind==="lamp" || kind==="moon"
                        readonly property bool spray:kind==="paint" || kind==="music" || kind==="ball"
                        readonly property bool spokes:kind==="wheel" || kind==="sun"
                        readonly property real r:width/240
                        readonly property real q:root.sparkle
                        visible:q<1 && root.animate && !root.quiet
                        Repeater {
                            model:burst.visible ? (root.eco ? 7 : burst.meteor ? 6 : 16) : 0
                            delegate:Item{
                                id:bit
                                required property int index
                                readonly property real seed:((index*73+19)%101)/101
                                readonly property real p:Math.min(1,Math.max(0,(burst.q-((index*37+7)%59)/59*.30)/.70))
                                readonly property real a:index*2.39996+(burst.spokes?1.2:burst.spray ? .2:.46)*p
                                readonly property real distance:burst.spray?25+91*(1-Math.pow(1-p,3)):burst.spokes?44+68*p:97+9*Math.sin(index+p*4)
                                readonly property real dx:{
                                    if(burst.snow || burst.leaf)return 24+seed*190+12*Math.sin(p*5+index)
                                    if(burst.meteor)return 200-135*p+25*(seed-.5)
                                    if(burst.surf)return 34+seed*166+9*Math.sin(5*p+index)
                                    if(burst.lantern || burst.halo)return 32+176*seed+8*Math.sin(p*5+index)
                                    return 120+distance*Math.cos(a)
                                }
                                readonly property real dy:{
                                    if(burst.snow || burst.leaf)return 10+(index*43%56)+p*(110+40*seed)
                                    if(burst.meteor)return 12+seed*65+88*p
                                    if(burst.surf)return 142+index%4*12-34*Math.sin(Math.PI*p)
                                    if(burst.lantern || burst.halo)return 192-142*p+16*Math.sin(index)
                                    return 120+distance*Math.sin(a)
                                }
                                readonly property color ink:{
                                    if(burst.snow||burst.meteor)return "#edf7ff"
                                    if(burst.surf)return index%2?"#adf5ff":"#f4ffff"
                                    if(burst.leaf)return index%2?"#a4f8b9":"#ffd693"
                                    if(burst.spray)return ["#ff8ab6","#75e7fb","#ffe589","#bfa3ff"][index%4]
                                    if(burst.kind==="wheel")return ["#ffad60","#ffffff","#89efb4"][index%3]
                                    return index%3?"#ffdf91":"#ffffff"
                                }
                                x:dx*burst.r;y:dy*burst.r
                                rotation:burst.meteor?-33:burst.surf?0:burst.leaf?index*35+p*190:burst.spokes?a*57.296:90*p
                                opacity:Math.sin(p*Math.PI)*(burst.halo ? .68:1)
                                scale:burst.r*(.5+seed*.67)*Math.pow(Math.sin(Math.PI*p),.45)
                                Rectangle {
                                    anchors.centerIn:parent
                                    width:burst.meteor?35:burst.surf?17:burst.leaf?14:burst.spokes?14:burst.spray?9:4
                                    height:burst.meteor||burst.surf?3:burst.leaf?7:burst.spokes?4:burst.spray?9:12
                                    radius:height/2;color:bit.ink
                                }
                                Rectangle {
                                    visible:!burst.spray && !burst.leaf && !burst.spokes && !burst.surf
                                    x:burst.meteor?-20:-6;y:-2;width:burst.meteor?6:12;height:4;radius:2;color:bit.ink
                                }
                            }
                        }
                    }
                    Column {
                        id:sceneCopy
                        readonly property real reveal:root.step(root.phase,.04,.74)
                        opacity:.5+.5*reveal
                        transform:Translate{x:root.quiet?0:-10*scene.v*(1-sceneCopy.reveal)}
                        x:scene.inset;width:picture.x-x-2*scene.v;anchors.verticalCenter:parent.verticalCenter;spacing:(root.tall?10:4)*scene.v
                        Label{
                            id:indicator
                            transformOrigin:Item.Left
                            scale:root.quiet?1:1+.045*picture.pop
                            color:DwcTheme.mix(root.accent,DwcTheme.fg,1-picture.pop*.55)
                            Rectangle{
                                anchors.top:parent.bottom;anchors.topMargin:scene.v
                                width:parent.width*root.step(root.sparkle,0,.62)
                                height:2*scene.v;radius:height/2;color:root.accent
                                opacity:picture.pop*.72
                            }
                            width:parent.width;pt:root.big?14:12;font.weight:Font.DemiBold;text:Qt.formatDate(root.now,"ddd, d MMM")+"  ·  "+(root.weekend?root.tr2("Weekend","Hafta sonu"):root.holiday?root.tr2("Holiday","Tatil"):root.tr2("Campus","Kampüs"));fontSizeMode:Text.HorizontalFit;minimumPixelSize:8*scene.v}
                        Label{width:parent.width;text:root.sceneTitle;font.weight:Font.Bold;pt:root.big?35:root.tall?24:20;wrapMode:Text.WordWrap;maximumLineCount:3;height:Math.min(implicitHeight,scene.space*.43);fontSizeMode:Text.Fit;minimumPixelSize:10*scene.v}
                        Label{width:parent.width;text:root.caption;color:DwcTheme.sub;pt:root.big?15:12;wrapMode:Text.WordWrap;maximumLineCount:2;visible:root.tall}
                        Row{
                            spacing:5*scene.v
                            Tag{width:84*scene.v;height:(root.tall?30:20)*scene.v;label:root.tr2("Schedule","Program");onClicked:root.go(root.automatic)}
                            Tag{visible:root.weekend;width:root.big?84*scene.v:48*scene.v;height:(root.tall?30:20)*scene.v;label:root.big?root.tr2("Shuffle","Karıştır"):"↻";onClicked:root.shuffle++}
                        }
                    }
                }
                Rectangle {
                    id:foot
                    readonly property real arrive:root.step(root.phase,.26,.74)
                    opacity:.55+.45*arrive
                    transform:Translate{y:root.quiet?0:10*scene.v*(1-foot.arrive)}
                    Behavior on color {enabled:root.animate;ColorAnimation{duration:130}}
                    anchors.bottom:parent.bottom;width:parent.width;height:(root.tall?68:45)*scene.v;radius:18*scene.v
                    color:DwcTheme.alpha(root.accent,hotFoot.hovered ? .31 : DwcStore.expressive ? .22 : .14)
                    Label{x:scene.inset;width:parent.width-2*x;y:(root.tall?9:3)*scene.v;pt:root.tall?13:11;color:root.accent;font.weight:Font.DemiBold
                        text:root.future>0?root.tr2("Next class   ·   ","Sonraki ders   ·   ")+root.actualDate+"   ·   "+root.span(root.item):root.tr2("No upcoming class listed","Planlanmış ders yok")}
                    Label{x:scene.inset;width:parent.width-2*x;y:(root.tall?30:18)*scene.v;pt:root.tall?18:14;font.weight:Font.DemiBold;fontSizeMode:Text.HorizontalFit;minimumPixelSize:9*scene.v
                        text:root.future>0?root.name(root.item)+(root.big?"   ·   "+(root.item?.room||""):""):root.tr2("Update the calendar in DWC","Takvimi DWC’de güncelleyin")}
                    HoverHandler{id:hotFoot;cursorShape:Qt.PointingHandCursor}
                    TapHandler{enabled:!root.preview;onTapped:root.go(root.automatic)}
                }
            }
        }
    }
}
