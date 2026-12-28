import QtQuick
import Quickshell
import Quickshell.Io
import ".."
import "../controls"
import "../js/Modules.js" as Modules

DwcWidget {
    id: tile
    readonly property string kind: pixelType.slice(6)
    readonly property var spec: Modules.byType(pixelType)
    readonly property bool run: !!wid && !preview && !orbitIdle && visible && !DwcStore.orbitLocked && !DwcStore.editing && !!spec
    readonly property bool power: pixelStyle.eco!==false && DwcData.orbitSaving
    readonly property color accent: tone("color")
    readonly property real u: Math.max(8,Math.min(width/(small?12:25),height/11,21))
    readonly property bool calc: kind==="calculator"
    readonly property bool picture: kind==="photos"
    readonly property int rate: {
        const fixed=({glance:600,air:1200,sun:1200,contests:1800,github:600,leetcode:1800,codeforces:900,updates:21600,water:60,break:60,world:60,classes:60,photos:300,energy:10,gpu:10,mixer:12,workspace:8,quick:30,devices:60,bluetooth:45,display:30,clips:45,services:60,screen:60,coding:60,storage:120,countdown:60,tasks:300,focus:30,habits:300})[kind]||0
        const min=({air:600,sun:600,glance:180,contests:600,github:120,leetcode:300,codeforces:120,updates:3600})[kind]||4
        return fixed?Math.max(min,Number(cfg.refresh)||fixed)*(power && fixed<60?3:1)*1000:0
    }
    property var result: ({})
    property string expression:""
    property int frame:0
    readonly property var samples:({glance:"Tue · 24°",screen:"2h 14m",tasks:"Tasks",keep:"Keep",focus:"Focus",countdown:"12d 8h",habits:"4 / 6",classes:"09:00",clips:"Clipboard",contests:"18:00",codeforces:"1,420",leetcode:"120 solved",github:"GitHub",coding:"1h 20m",projects:"Projects",services:"Local",terminal:"Terminal",devices:"72%",energy:"6.4 W",storage:"88 GiB",gpu:"18%",quick:"Wi-Fi",mixer:"64%",updates:"Updates",display:"65%",workspace:"01  02  03",bluetooth:"Audio",world:"12:34",air:"42 AQI",sun:"06:20",launch:"Launch",water:"3 / 8",break:"20 min",wallpaper:"Wallpaper",photos:"Photos"})
    readonly property var rows: demo && clipboard && DwcStore.expressive ? [{t:"RankForge",v:Str.lang==="tr"?"Kopyala":"Copy"},{t:"flutter run",v:Str.lang==="tr"?"Kopyala":"Copy"},{t:"IIIT Kottayam",v:Str.lang==="tr"?"Kopyala":"Copy"}] : demo && !calc?[{t:samples[kind]||heading,v:""}]:result.rows||[]
    readonly property var series:result.series||[]
    readonly property string heading:spec?Str.pick(spec.name):""
    readonly property bool demo:preview||!wid||(DwcStore.editing && !result.rows)
    readonly property bool compact:cfg.variant==="compact"||small
    readonly property real head:cfg.titleOn===false?0:u*2.05
    readonly property bool hasHero:!(demo && clipboard && DwcStore.expressive) && cfg.variant!=="list" && (!!result.big||demo) && !picture && !calc
    readonly property real hero:hasHero?Math.min(height*.36,u*(compact?3:2.55)):0
    readonly property string script:decodeURIComponent(Qt.resolvedUrl("../scripts/pixel.py").toString().replace("file://",""))
    property string payload:""
    property bool rerun:false
    property var pending:[]
    property bool acting:false
    property bool watching:false
    property double lastRead:0
    property string resultKey:""
    readonly property bool clipboard:kind==="clips"
    Process {
        id:watch
        command:["/usr/bin/python3","-S",tile.script,"watch-clips"]
        running:tile.clipboard && tile.run && !Number(tile.cfg.refresh)
        stdout:SplitParser{onRead:line=>{
            if(line==="ready")tile.watching=true
            if(tile.run)later.restart()
        }}
        onExited:tile.watching=false
    }
    Timer{id:resume;onTriggered:tile.update()}
    Timer{id:feedback;interval:1250}
    function wake(){
        const cached=["air","sun","github","contests","leetcode","codeforces","glance","updates"].includes(kind)
        const left=lastRead+rate-Date.now()
        if(cached && lastRead && left>350 && left<=rate){resume.interval=left;resume.restart()}
        else later.restart()
    }
    function update(action){
        if(!run||calc)return
        if(job.running || acting){
            if(action)pending=pending.concat([action])
            else rerun=true
            return
        }
        resume.stop()
        acting=!!action
        if(action)later.stop()
        payload=JSON.stringify({kind:kind,id:wid,cfg:cfg,action:action||[],frame:frame,lang:Str.lang})
        job.running=true
    }
    onRunChanged:{if(run)wake();else{resume.stop();later.stop();rerun=false;pending=[];if(job.running&&!acting)job.running=false}}
    onCfgChanged:{lastRead=0;if(run)later.restart()}
    Component.onCompleted:if(run)later.restart()
    Timer{id:later;interval:350;onTriggered:tile.update()}
    Timer{running:tile.run && tile.rate>0 && !tile.watching && !resume.running;interval:Math.max(4000,tile.rate);repeat:true;onTriggered:{if(tile.picture)tile.frame++;tile.update()}}
    Process {
        id:job
        command:["/usr/bin/python3",tile.script]
        stdinEnabled:true
        onStarted:{write(tile.payload+"\n")}
        stdout:SplitParser {
            onRead:line=>{
                try {const d=JSON.parse(line);if(d.rows && tile.run){
                    if(d.copied){feedback.restart();delete d.copied}
                    const key=JSON.stringify(d)
                    if(key!==tile.resultKey){tile.resultKey=key;tile.result=d}
                    tile.lastRead=Date.now()
                    tile.payload=""
                }}
                catch(e){console.warn("Pixel data error",tile.kind)}
            }
        }
        onExited:(code,status)=>{
            tile.acting=false
            if(code)tile.resultKey=""
            if(code && tile.run)tile.result={rows:[],big:"",note:Str.lang==="tr"?"Veri alınamadı":"Source unavailable"}
            if(tile.run && tile.pending.length){
                const a=tile.pending[0]
                tile.pending=tile.pending.slice(1)
                Qt.callLater(()=>tile.update(a))
            }else if(tile.rerun && tile.run){tile.rerun=false;later.restart()}
        }
    }
    Rectangle {
        width:tile.u*1.8;height:width;visible:tile.head>0
        radius:tile.family==="pixel"?width*.38:width/2;color:DwcTheme.alpha(tile.accent,.19)
        DIcon {
            anchors.centerIn:parent;size:parent.width*.66;color:tile.accent
            name:({glance:"partly",screen:"grid",tasks:"check",keep:"note",focus:"lock",countdown:"flame",habits:"check",classes:"note",clips:"copy",contests:"star",codeforces:"flame",leetcode:"check",github:"fork",coding:"repo",projects:"repo",services:"gear",terminal:"chevright",devices:"orbitPhone",energy:"cellBolt",storage:"grid",gpu:"cellPower",quick:"gear",mixer:"music",updates:"reset",display:"sun",workspace:"grid",bluetooth:"orbitPhone",photos:"star",world:"grid",air:"cloud",sun:"sun",calculator:"plus",launch:"grid",water:"rain",break:"pause",wallpaper:"partly"})[tile.kind]||"grid"
        }
    }
    DText {
        visible:tile.head>0
        x:tile.u*2.15;width:parent.width-tile.u*4.2;height:tile.head
        color:tile.accent; font.pixelSize:tile.u*1.06;font.weight:Font.DemiBold
        text:feedback.running?(Str.lang==="tr"?"Kopyalandı":"Copied"):tile.heading
    }
    Rectangle{
        anchors.right:parent.right;height:tile.u*1.8;width:height;radius:height/2
        visible:tile.head>0 && !tile.calc
        color:DwcTheme.alpha(tile.accent,hover.hovered ? .26:.14)
        DIcon {name:"reset";size:parent.width*.64;color:tile.accent;anchors.centerIn:parent;rotation:job.running?160:0
            Behavior on rotation{enabled:tile.run && !tile.power;NumberAnimation{duration:230;easing.type:Easing.OutCubic}}}
        HoverHandler{id:hover;cursorShape:Qt.PointingHandCursor}
        TapHandler{enabled:tile.run;onTapped:{if(tile.picture)tile.frame++;tile.update(["refresh"])}}
    }
    Item {
        visible:tile.hasHero;y:tile.head;height:tile.hero;width:parent.width
        DText {
            width:parent.width;height:parent.height
            font.pixelSize:tile.u*1.95; font.weight:Font.DemiBold;fontSizeMode:Text.HorizontalFit;minimumPixelSize:tile.u
            text:tile.demo?(tile.samples[tile.kind]||tile.heading):String(tile.result.big||"")
        }
        Rectangle{
            visible:tile.result.progress!==undefined
            width:parent.width;height:tile.u*.26;radius:height/2;anchors.bottom:parent.bottom
            color:DwcTheme.track
            Rectangle{height:parent.height;radius:height/2;color:tile.accent;width:parent.width*Math.max(0,Math.min(1,tile.result.progress||0))
                Behavior on width{enabled:tile.run && !tile.power; NumberAnimation{duration:290;easing.type:Easing.OutCubic}}}
        }
    }
    DText{
        id:note
        y:tile.head+tile.hero; width:parent.width
        height:text?tile.u*1.8:0
        color:DwcTheme.sub;font.pixelSize:tile.u*.87
        text:tile.demo?"":(!tile.rows.length||tile.cfg.details!==false?tile.result.note||"":"")
    }
    Row {
        id:spark
        x:0;y:note.y+note.height
        height:tile.series.length && tile.cfg.details!==false && !tile.compact?tile.u*1.55:0
        visible:height>0
        spacing:tile.u*.17
        Repeater{
            model:tile.series.length
            delegate:Rectangle {
                required property int index
                width:Math.max(1,(tile.width+spark.spacing)/Math.max(1,tile.series.length)-spark.spacing)
                height:Math.max(2,spark.height*tile.series[index]);y:spark.height-height
                radius:Math.min(height,width)*.5
                color:DwcTheme.alpha(tile.accent,tile.series[index] ? .9:.16)
                Behavior on height{enabled:tile.run && !tile.power && tile.pixelStyle.motion!=="none";NumberAnimation{duration:220;easing.type:Easing.OutCubic}}
            }
        }
    }
    Image {
        visible:tile.picture && !!source.toString();x:0;y:note.y+note.height;width:parent.width;height:parent.height-y
        source:tile.run && tile.picture?tile.result.image||"":""
        sourceSize.width:Math.round(width*1.4);asynchronous:true;cache:false;autoTransform:true;fillMode:Image.PreserveAspectCrop;clip:true
        TapHandler{onTapped:{tile.frame++;tile.update()}}
    }
    ListView {
        id:feed
        y:spark.y+spark.height+tile.u*.18;width:parent.width;height:Math.max(0,parent.height-y)
        visible:!tile.calc && (!tile.demo || (tile.clipboard && DwcStore.expressive)) && !(tile.picture&&tile.result.image)
        clip:true;spacing:tile.u*.25;boundsBehavior:Flickable.StopAtBounds
        model:tile.rows.length
        delegate:Rectangle {
            id:line
            required property int index
            readonly property var dataRow:tile.rows[index]||{}
            readonly property bool clickable:!!dataRow.a
            width:feed.width;height:Math.min(feed.height,Math.max(tile.u*1.95,(feed.height-(Math.min(feed.count,3)-1)*feed.spacing)/Math.min(3,Math.max(2,feed.count))))
            radius:DwcStore.expressive && tile.clipboard ? height*.33 : tile.cfg.variant==="list"?tile.u*.4:height/2
            color:DwcTheme.alpha(tile.accent,hot.hovered&&clickable ? .23:DwcStore.expressive ? .14:.095)
            DText {x:tile.u*.72;height:parent.height;width:Math.max(0,value.x-x-tile.u*.4);font.pixelSize:tile.u*.95
                textFormat:Text.PlainText; text:String(line.dataRow.t||"")}
            DText {id:value;anchors.right:parent.right;anchors.rightMargin:tile.u*.72;height:parent.height
                width:Math.min(implicitWidth,parent.width*.49);color:tile.accent;font.pixelSize:tile.u*.89
                textFormat:Text.PlainText; text:String(line.dataRow.v||"")}
            HoverHandler{id:hot;cursorShape:line.clickable?Qt.PointingHandCursor:Qt.ArrowCursor}
            TapHandler{enabled:tile.run && line.clickable;onTapped:tile.update(line.dataRow.a)}
        }
    }
    Loader{
        active:tile.calc; y:tile.head;width:parent.width;height:parent.height-y
        sourceComponent:Component{
            Item{
                DText{width:parent.width;height:parent.height*.19;horizontalAlignment:Text.AlignRight;font.pixelSize:height*.62;text:tile.expression||"0";elide:Text.ElideLeft}
                Grid{
                    y:parent.height*.2;columns:4;spacing:tile.u*.22
                    Repeater{
                        model:["C","(",")","÷","7","8","9","×","4","5","6","−","1","2","3","+","0",".","⌫","="]
                        delegate:Rectangle{
                            required property string modelData
                            required property int index
                            width:(tile.width-tile.u*.66)/4;height:((tile.height-tile.head)*.8-tile.u*.88)/5;radius:height/2
                            color:index===19?tile.accent:DwcTheme.alpha(tile.accent,down.pressed ? .42:index%4===3 ? .26:.11)
                            DText{anchors.centerIn:parent;text:parent.modelData;color:parent.index===19?DwcTheme.onAcc:DwcTheme.fg;font.pixelSize:tile.u*1.12}
                            TapHandler{id:down;enabled:tile.run;onTapped:{
                                const key=parent.modelData
                                if(key==="C")tile.expression=""
                                else if(key==="⌫")tile.expression=tile.expression.slice(0,-1)
                                else if(key==="=")tile.updateMath()
                                else if(tile.expression.length<70)tile.expression+=key
                            }}
                        }
                    }
                }
            }
        }
    }
    function updateMath(){
        let a=expression.replace(/×/g,"*").replace(/÷/g,"/").replace(/−/g,"-"),i=0
        function atom(){
            if(a[i]==="-"){i++;return -atom()}
            if(a[i]==="("){i++;let v=sum();if(a[i++]!==")")throw Error();return v}
            let m=a.slice(i).match(/^(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:e[+-]?[0-9]+)?/)
            if(!m)throw Error()
            i+=m[0].length;return Number(m[0])
        }
        function product(){let n=atom();while(a[i]==="*"||a[i]==="/"){let op=a[i++],v=atom();n=op==="*"?n*v:n/v}return n}
        function sum(){let n=product();while(a[i]==="+"||a[i]==="-"){let op=a[i++],v=product();n=op==="+"?n+v:n-v}return n}
        try{let n=sum();expression=i===a.length&&isFinite(n)?String(Number(n.toPrecision(12))):""}catch(e){expression=""}
    }
}
