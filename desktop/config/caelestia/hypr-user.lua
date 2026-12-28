
-- Keep one full-width column or two half-width columns in view.
hl.config({
 general={ layout="scrolling", resize_on_border=false },
 scrolling={ direction="right", column_width=0.5, explicit_column_widths="0.5, 1.0",
   fullscreen_on_one_column=false, focus_fit_method=0, follow_focus=1,
   follow_min_visible=1.0, wrap_focus=true, wrap_swapcol=false },
 gestures={ scrolling={move_snap_to_grid=false,move_snap_cursor=false} },
 input={follow_mouse=1, touchpad={natural_scroll=true, tap_to_click=true}},
})
-- Orbit: follow the same workspace as Hyprland's layout dispatcher.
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
-- Coalesce geometry requests in Quickshell, without spawning a process per swipe.
local function orbitBounds()
    hl.dispatch(hl.dsp.event("orbitBounds"))
end
-- Orbit touch scrolling
-- Orbit transition controls {"fx.border.ac":600,"fx.border.bat":600,"fx.border.curve":"standard","fx.border.on":true,"fx.border.x1":0.2,"fx.border.x2":0.1,"fx.border.y1":0.0,"fx.border.y2":1.0,"fx.fadeDim.ac":600,"fx.fadeDim.bat":600,"fx.fadeDim.curve":"standard","fx.fadeDim.on":true,"fx.fadeDim.x1":0.2,"fx.fadeDim.x2":0.1,"fx.fadeDim.y1":0.0,"fx.fadeDim.y2":1.0,"fx.fadeIn.ac":600,"fx.fadeIn.bat":600,"fx.fadeIn.curve":"standard","fx.fadeIn.on":false,"fx.fadeIn.x1":0.2,"fx.fadeIn.x2":0.1,"fx.fadeIn.y1":0.0,"fx.fadeIn.y2":1.0,"fx.fadeLayers.ac":500,"fx.fadeLayers.bat":500,"fx.fadeLayers.curve":"standard","fx.fadeLayers.on":true,"fx.fadeLayers.x1":0.2,"fx.fadeLayers.x2":0.1,"fx.fadeLayers.y1":0.0,"fx.fadeLayers.y2":1.0,"fx.fadeOut.ac":600,"fx.fadeOut.bat":600,"fx.fadeOut.curve":"standard","fx.fadeOut.on":true,"fx.fadeOut.x1":0.2,"fx.fadeOut.x2":0.1,"fx.fadeOut.y1":0.0,"fx.fadeOut.y2":1.0,"fx.fadeSwitch.ac":600,"fx.fadeSwitch.bat":600,"fx.fadeSwitch.curve":"standard","fx.fadeSwitch.on":false,"fx.fadeSwitch.x1":0.2,"fx.fadeSwitch.x2":0.1,"fx.fadeSwitch.y1":0.0,"fx.fadeSwitch.y2":1.0,"fx.layersIn.ac":500,"fx.layersIn.bat":500,"fx.layersIn.curve":"emphasizedDecel","fx.layersIn.on":true,"fx.layersIn.style":"slide","fx.layersIn.x1":0.2,"fx.layersIn.x2":0.1,"fx.layersIn.y1":0.0,"fx.layersIn.y2":1.0,"fx.layersOut.ac":400,"fx.layersOut.bat":400,"fx.layersOut.curve":"emphasizedAccel","fx.layersOut.on":true,"fx.layersOut.style":"slide","fx.layersOut.x1":0.2,"fx.layersOut.x2":0.1,"fx.layersOut.y1":0.0,"fx.layersOut.y2":1.0,"fx.specialWorkspace.ac":400,"fx.specialWorkspace.bat":400,"fx.specialWorkspace.curve":"specialWorkSwitch","fx.specialWorkspace.on":true,"fx.specialWorkspace.style":"slidevert 15%","fx.specialWorkspace.x1":0.2,"fx.specialWorkspace.x2":0.1,"fx.specialWorkspace.y1":0.0,"fx.specialWorkspace.y2":1.0,"fx.windowsIn.ac":405,"fx.windowsIn.bat":200,"fx.windowsIn.curve":"specialWorkSwitch","fx.windowsIn.on":true,"fx.windowsIn.style":"auto","fx.windowsIn.x1":0.2,"fx.windowsIn.x2":0.1,"fx.windowsIn.y1":0.0,"fx.windowsIn.y2":1.0,"fx.windowsMove.ac":405,"fx.windowsMove.bat":200,"fx.windowsMove.curve":"specialWorkSwitch","fx.windowsMove.on":true,"fx.windowsMove.x1":0.2,"fx.windowsMove.x2":0.1,"fx.windowsMove.y1":0.0,"fx.windowsMove.y2":1.0,"fx.windowsOut.ac":405,"fx.windowsOut.bat":200,"fx.windowsOut.curve":"specialWorkSwitch","fx.windowsOut.on":true,"fx.windowsOut.style":"auto","fx.windowsOut.x1":0.2,"fx.windowsOut.x2":0.1,"fx.windowsOut.y1":0.0,"fx.windowsOut.y2":1.0,"fx.workspaces.ac":320,"fx.workspaces.bat":250,"fx.workspaces.curve":"orbitFinger","fx.workspaces.on":true,"fx.workspaces.style":"slide","fx.workspaces.x1":0.2,"fx.workspaces.x2":0.1,"fx.workspaces.y1":0.0,"fx.workspaces.y2":1.0}

local orbitTransitions={
    {leaf="windowsIn",enabled=true,ac=405,bat=200,bezier="specialWorkSwitch"},
    {leaf="windowsOut",enabled=true,ac=405,bat=200,bezier="specialWorkSwitch"},
    {leaf="windowsMove",enabled=true,ac=405,bat=200,bezier="specialWorkSwitch"},
    {leaf="workspaces",enabled=true,ac=320,bat=250,bezier="orbitFinger",style="slide"},
    {leaf="specialWorkspace",enabled=true,ac=400,bat=400,bezier="specialWorkSwitch",style="slidevert 15%"},
    {leaf="layersIn",enabled=true,ac=500,bat=500,bezier="emphasizedDecel",style="slide"},
    {leaf="layersOut",enabled=true,ac=400,bat=400,bezier="emphasizedAccel",style="slide"},
    {leaf="fadeLayers",enabled=true,ac=500,bat=500,bezier="standard"},
    {leaf="border",enabled=true,ac=600,bat=600,bezier="standard"},
    {leaf="fadeDim",enabled=true,ac=600,bat=600,bezier="standard"},
    {leaf="fadeIn",enabled=false,ac=600,bat=600,bezier="standard"},
    {leaf="fadeOut",enabled=true,ac=600,bat=600,bezier="standard"},
    {leaf="fadeSwitch",enabled=false,ac=600,bat=600,bezier="standard"},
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
-- End transition controls
local orbitWorkspaceSpeed = 3.2
local orbitMoveSpeed = 4.05
do
    local gain = 1.28
    local drag
    -- Smooth the input between frames without running a long transition
    -- for each touchpad sample. Only the end callback selects a snap target.
    hl.curve("orbitFinger", {type="bezier",points={{0.22,0.75},{0.30,1.0}}})
    local tracking=false
    local function track(on)
        if tracking==on then return end
        hl.animation({leaf="windowsMove", enabled=true,
            speed=on and 0.05 or orbitMoveSpeed,
            bezier=on and "orbitFinger" or "specialWorkSwitch"})
        if not on then orbitTransition("windowsMove") end
        tracking=on
    end
    -- Orbit: layout move requests focus even for the already active tile.
    -- Suppress these requests only while moving the strip.
    local freeze=hl.window_rule({name="orbit-drag-focus",enabled=false,
                                match={float=false},no_focus=true})
    local watchdog
    local function thaw()
        if freeze:is_enabled() then freeze:set_enabled(false) end
        if watchdog then
            watchdog:set_enabled(false)
            watchdog=nil
        end
    end
    local function abandon()
        drag=nil
        thaw()
        track(false)
    end
    local function hold()
        if freeze:is_enabled() then return end
        -- If the compositor loses an end event, always restore normal focus.
        -- A subsequent motion sample resumes tracking after a long hold.
        watchdog=hl.timer(function()
            watchdog=nil
            if freeze:is_enabled() then freeze:set_enabled(false) end
            track(false)
        end,{timeout=8000,type="oneshot"})
        freeze:set_enabled(true)
    end
    hl.on("workspace.active",abandon)
    hl.on("workspace.special_active",abandon)
    hl.on("monitor.focused",abandon)
    hl.on("window.open",abandon)
    hl.on("window.close",abandon)
    hl.on("config.unload",abandon)
    local function tiled(w)
        return w and w.mapped and not (w.floating or w.hidden or w.pinned)
    end
    local function viewport(mon)
        local r = mon.reserved or {}
        local left = r.left or 0
        return mon.x + left, mon.width / mon.scale - left - (r.right or 0)
    end
    local function layout(msg)
        hl.dispatch(hl.dsp.layout(msg))
        orbitBounds()
    end
    local function begin()
        abandon()
        local ws = orbitScrollWorkspace()
        if not ws or ws.has_fullscreen or ws.tiled_layout ~= "scrolling" then return end
        local first, last
        for _,w in ipairs(ws:get_windows()) do
            if tiled(w) then
                if not first or w.at.x < first.at.x then first = w end
                if not last or w.at.x > last.at.x then last = w end
            end
        end
        if not first then return end
        local left, span = viewport(first.monitor)
        if span <= 0 then return end
        local step = span / 4
        -- Use the column centre to cancel symmetric borders and gaps.
        local function half(w) return w.size.x > span * 0.75 and 2*step or step end
        local x = first.at.x + first.size.x/2 - half(first) - left
        local length = last.at.x + last.size.x/2 + half(last) - left - x
        -- Orbit shared swipe gain
        drag = {id=ws.id, anchor=first, address=first.address, origin=first.at.x, x=x, step=step,
                sum=0, low=-math.floor(length/step+0.5)*step, high=span}
    end
    local function place(d, x)
        local ws = orbitScrollWorkspace()
        if not ws or ws.id ~= d.id or ws.has_fullscreen or not tiled(d.anchor)
            or not d.anchor.workspace or d.anchor.workspace.id ~= d.id then
            abandon()
            return
        end
        local goal = math.floor(d.origin + x - d.x + 0.5)
        -- Changing focus at a column boundary can recenter the tape.
        -- Read the layout goal again, independent of the animation frame.
        for _=1,2 do
            local current=orbitScrollWorkspace()
            if not current or current.id~=d.id then abandon(); return end
            local dx = goal - d.anchor.at.x
            if math.abs(dx) < 1 then break end
            layout("move " .. string.format("%.0f",dx))
        end
    end
    local function update(e)
        local d=drag
        if not d or not e.delta then return end
        local before=d.sum
        d.sum=math.max(d.low-d.x,math.min(d.high-d.x,before+e.delta.x*gain))
        if before==d.sum then return end
        hold()
        track(true)
        place(d,d.x+d.sum)
    end
    local function finish(e)
        local d=drag
        if not d or not tracking or (e and e.cancelled) then return end
        local ws=orbitScrollWorkspace()
        if not ws or ws.id~=d.id or ws.has_fullscreen or not tiled(d.anchor) then return end
        local x=d.x+math.floor(d.sum+0.5)
        local left,right=d.high-4*d.step,d.low+4*d.step
        local nearest=math.floor(x/d.step+0.5)*d.step
        if x>left or x<right then
            local sign=x>left and 1 or -1
            local edge=sign==1 and left or right
            local exposed=sign*(x-edge)/d.step
            local stop=exposed<0.5 and 0 or (exposed<1.5 and 1 or (exposed<3 and 2 or 4))
            nearest=edge+sign*stop*d.step
        end
        -- No fling or forced desktop reveal. Align only very close to a stop.
        if math.abs(x-nearest)<=d.step*0.415 then x=nearest end
        -- Transfer keyboard focus once when the old tile has left the view.
        -- Focus may recenter the strip, so restore its position under guard.
        local w=orbitScrollWindow()
        local origin,span=viewport(d.anchor.monitor)
        if x>d.low+1 and x<d.high-1 and (not w or
            (tiled(w) and (w.at.x+w.size.x<=origin or w.at.x>=origin+span))) then
            thaw()
            layout("move 0")
            if drag~=d then return end
            hold()
        end
        place(d,x)
    end
    local function guarded(fn,final)
        return function(e)
            local ok,err=pcall(fn,e)
            if final or not ok then abandon() end
            if not ok then error(err) end
        end
    end
    hl.gesture({fingers=3,direction="horizontal",action={start=begin,update=guarded(update,false),finish=guarded(finish,true)}})
    -- Orbit desktop steps. Use native focus navigation between columns.
    local function wheel(sign)
        if drag then return end
        local function native()
            layout(sign==1 and "focus l" or "focus r")
        end
        local w=orbitScrollWindow()
        if w and not tiled(w) then return native() end
        begin()
        local d=drag
        drag=nil
        if not d then
            if hl.get_active_special_workspace() then return end
            return native()
        end
        local step=d.step
        local edge=sign==1 and d.high-4*step or d.low+4*step
        local opposite=sign==1 and d.low+4*step or d.high-4*step
        local out=sign*(d.x-edge)/step
        local back=sign*(opposite-d.x)/step
        local target
        if back>1.01 then
            -- Coming back from a full or half desktop.
            target=opposite-sign*(back>2.01 and 2 or 1)*step
        elseif back>0.01 and (not w or w.size.x>3*step) then
            target=opposite
        else
            -- Do not intercept the normal trip to the first or last column.
            if out<1.99 then
                if not w then return native() end
                for _,other in ipairs(d.anchor.workspace:get_windows()) do
                    if tiled(other) and sign*(w.at.x-other.at.x)>2 then return native() end
                end
            end
            if out>=3.999 then return end
            local nextStop=out<0.99 and 1 or (out<1.99 and 2 or 4)
            target=edge+sign*nextStop*step
        end
        hold()
        place(d,target)
    end
    local function wheelAction(sign)
        return function()
            if drag then return end
            local ok,err=pcall(wheel,sign)
            thaw()
            if not ok then error(err) end
        end
    end
    hl.bind("SUPER + mouse_down",wheelAction(-1))
    hl.bind("SUPER + mouse_up",wheelAction(1))
    hl.bind("SUPER + F",function()
        local w=orbitScrollWindow()
        if not w or not w.workspace then return end
        if not tiled(w) or w.workspace.tiled_layout ~= "scrolling" or w.workspace.has_fullscreen then
            hl.dispatch(hl.dsp.window.fullscreen({mode="maximized"}))
            return
        end
        local _,span=viewport(w.monitor)
        layout(w.size.x > span*0.75 and "colresize 0.5" or "colresize 1.0")
    end)
end
-- End Orbit touch scrolling
-- Orbit overview backdrop
hl.layer_rule({ match = { namespace = "^orbit-overview$" }, blur = true, xray = false, ignore_alpha = 0.01 })
hl.gesture({fingers=3,direction="up",action=function() hl.dispatch(hl.dsp.exec_cmd("/usr/bin/qs -n -c orbit-overview")) end})
hl.gesture({fingers=3,direction="down",action=function() hl.dispatch(hl.dsp.exec_cmd("/usr/bin/qs ipc -c orbit-overview call overview close || /usr/bin/qs kill -c orbit-overview")) end})
-- Orbit four-finger zoom
do
    hl.layer_rule({match={namespace="orbit-zoom"},no_anim=true})
    local drag, restoreTimer
    local function emit(payload)
        hl.dispatch(hl.dsp.event("orbitZoom:"..payload))
    end
    hl.on("config.reloaded",function() emit("ready") end)
    local function preference(key,default)
        local v=hl.get_config("gestures.workspace_swipe_"..key)
        if v==nil then return default end
        return v
    end
    local function cancel()
        if drag then drag=nil; emit("cancel") end
    end
    local function restore()
        restoreTimer=nil
        hl.animation({leaf="workspaces",enabled=true,speed = orbitWorkspaceSpeed,
            bezier="standard",style="slide"})
        orbitTransition("workspaces")
    end
    local function begin()
        cancel()
        local ws,m=hl.get_active_workspace(),hl.get_active_monitor()
        if not ws or not m or not ws.id or ws.id<1 or ws.special or hl.get_active_special_workspace() then return end
        local prev,nextId,used=nil,nil,{}
        for _,w in ipairs(hl.get_workspaces()) do
            local id=w.id
            if id and id>0 and not w.special then
                used[id]=true
                if w.monitor and w.monitor.id==m.id then
                    if id<ws.id and (not prev or id>prev) then prev=id end
                    if id>ws.id and (not nextId or id<nextId) then nextId=id end
                end
            end
        end
        if not nextId and preference("create_new",true) then
            nextId=ws.id+1
            while used[nextId] do nextId=nextId+1 end
        end
        if not prev and ws.id>1 and not used[ws.id-1] then prev=ws.id-1 end
        drag={origin=ws.id,monitor=m.id,prev=prev,nextId=nextId,dx=0,
              direction=preference("invert",true) and -1 or 1,
              span=math.max(1,preference("distance",360)),
              threshold=preference("cancel_ratio",0.5)}
        emit("start:"..m.id..":"..ws.id)
    end
    local function move(e)
        local d=drag
        if not d or not e or not e.delta then return end
        d.dx=math.max(-d.span,math.min(d.span,d.dx+e.delta.x*d.direction))
        local target
        if d.dx>0 then target=d.nextId elseif d.dx<0 then target=d.prev end
        local amount=math.abs(d.dx)/d.span
        -- Push back gently at the first workspace without accumulating overscroll.
        if not target then
            d.dx=math.max(-0.15*d.span,math.min(0.15*d.span,d.dx))
            amount=math.abs(d.dx)/d.span
        end
        d.target=target
        local msg="progress:"..(target or d.origin)..":"..math.floor(amount*10000+0.5)
        if msg~=d.last then emit(msg); d.last=msg end
    end
    local function finish(e)
        local d=drag
        if not d then return end
        local ws,m=hl.get_active_workspace(),hl.get_active_monitor()
        if (e and e.cancelled) or not ws or ws.id~=d.origin or not m or m.id~=d.monitor
           or hl.get_active_special_workspace() or not d.target or math.abs(d.dx)<d.span*d.threshold then
            cancel(); return
        end
        drag=nil
        -- Only this focus change is covered by the preview. Avoid a second slide.
        if restoreTimer then restoreTimer:set_enabled(false) end
        hl.animation({leaf="workspaces",enabled=false})
        local ok=pcall(function() hl.dispatch(hl.dsp.focus({workspace=d.target})) end)
        restoreTimer=hl.timer(restore,{timeout=50,type="oneshot"})
        local now=hl.get_active_workspace()
        if ok and now and now.id==d.target then emit("commit:"..d.target) else emit("cancel") end
    end
    hl.on("workspace.active",cancel)
    hl.on("workspace.special_active",cancel)
    hl.on("monitor.focused",cancel)
    hl.on("config.unload",cancel)
    hl.gesture({fingers=4,direction="horizontal",action={start=begin,update=move,finish=finish}})
end
-- End Orbit four-finger zoom
for _,pair in ipairs({{"Left","l"},{"Right","r"}}) do
 local key,side=pair[1],pair[2]
 hl.bind("SUPER + "..key,hl.dsp.layout("focus "..side))
 hl.bind("SUPER + SHIFT + "..key,hl.dsp.layout("swapcol "..side))
end
hl.bind("SUPER + I",hl.dsp.global("caelestia:nexus"))
hl.bind("SUPER + A",hl.dsp.exec_cmd("gtk-launch android-studio"))
hl.bind("SUPER + Return",hl.dsp.exec_cmd("foot"))
hl.bind("SUPER + G",hl.dsp.exec_cmd("gapplication action org.gnome.Shell.Extensions.GSConnect preferences"))
hl.on("hyprland.start",function()
 hl.exec_cmd("gapplication launch org.gnome.Shell.Extensions.GSConnect")
 hl.exec_cmd("busctl --system get-property org.freedesktop.UPower.PowerProfiles /org/freedesktop/UPower/PowerProfiles org.freedesktop.UPower.PowerProfiles ActiveProfile")
end)
-- Leave TLP policy alone. Reduce GPU effects when the AC adapter is unplugged.
local last=nil
local function power()
 local f=io.open("/sys/class/power_supply/ADP0/online","r")
 if not f then return end
 local online=f:read("*l")
 f:close()
 if last==online then return end
 last=online
 local bat=online=="0"
 orbitWorkspaceSpeed=bat and 2.5 or 3.2
 orbitMoveSpeed=bat and 2 or 4.05
 hl.config({decoration={active_opacity=1.0,inactive_opacity=1.0,fullscreen_opacity=1.0,blur={enabled=false},
 shadow={enabled=bat and false or (not bat and true), range=0}}})
 hl.animation({leaf="workspaces",enabled=true,speed = bat and 2.5 or 3.2,bezier="orbitFinger",style="slide"})
 for _,leaf in ipairs({"windowsMove","windowsIn","windowsOut"}) do
   hl.animation({leaf=leaf,enabled=true,speed=bat and 2 or 4.05,bezier="specialWorkSwitch"})
 end
 orbitOnBattery=bat
 orbitTransition()
end
power()
hl.on("window.active",power)
hl.on("workspace.active",power)

hl.gesture({fingers=4,direction="up",action=function() hl.dispatch(hl.dsp.global("caelestia:sidebar")) end})

hl.gesture({fingers=4,direction="down",action=function() hl.dispatch(hl.dsp.global("caelestia:sidebar")) end})
-- Orbit manual scrolling
do
    local function jump(first)
        local ws = orbitScrollWorkspace()
        if not ws or ws.has_fullscreen or ws.tiled_layout ~= "scrolling" then return end
        local dest
        for _, w in ipairs(ws:get_windows()) do
            if w.mapped and not w.floating and not w.pinned and not w.hidden then
                if not dest or (first and w.at.x < dest.at.x) or
                    (not first and w.at.x > dest.at.x) then dest = w end
            end
        end
        if not dest then return end
        hl.dispatch(hl.dsp.focus({window=dest}))
        -- Also recenter when the offscreen window already has focus.
        local w = orbitScrollWindow()
        if w and w.address == dest.address then hl.dispatch(hl.dsp.layout("center")) end
        orbitBounds()
    end
    hl.bind("SUPER + Home", function() jump(true) end)
    hl.bind("SUPER + End", function() jump(false) end)
    hl.bind("SUPER + Backslash", function()
        local w = orbitScrollWindow()
        if not w or w.floating or w.pinned or not w.workspace then return end
        local ws = w.workspace
        if ws.has_fullscreen or ws.tiled_layout ~= "scrolling" or ws.windows < 2 then return end
        hl.dispatch(hl.dsp.layout("colresize 0.5"))
        orbitBounds()
        hl.dispatch(hl.dsp.layout("center"))
        orbitBounds()
        -- Align the selected half with an edge, keeping a neighbour visible.
        local right = false
        for _, other in ipairs(ws:get_windows()) do
            if other.mapped and not other.floating and not other.pinned and not other.hidden
                and other.at.x > w.at.x then right = true end
        end
        local span = w.monitor.width / math.max(0.1, w.monitor.scale or 1)
        hl.dispatch(hl.dsp.layout("move " .. math.floor((right and -1 or 1) * span / 4)))
        orbitBounds()
    end)
end
-- End Orbit manual scrolling
-- Orbit Super mouse drags
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true })
-- End Orbit Super mouse drags
-- Orbit managed settings {"input.touchpad.clickfinger_behavior": true, "misc.animate_manual_resizes": true, "misc.animate_mouse_windowdragging": true, "decoration.dim_inactive": true, "input.accel_profile": "flat", "input.sensitivity": 1}
hl.config({input={touchpad={clickfinger_behavior=true}}})
hl.config({misc={animate_manual_resizes=true}})
hl.config({misc={animate_mouse_windowdragging=true}})
hl.config({decoration={dim_inactive=true}})
hl.config({input={accel_profile="flat"}})
hl.config({input={sensitivity=1}})
-- End Orbit

-- Desktop Widget Control
hl.on("hyprland.start", function() hl.exec_cmd("/usr/bin/qs -n -d -c desktop-widget-control") end)
require("orbit-memory") -- Orbit window memory
-- Orbit custom shortcuts v1 [{"kind": "app", "target": "md.obsidian.Obsidian.desktop", "key": "SUPER + O", "name": "Obsidian", "trigger": "press", "enabled": true}, {"kind": "app", "target": "chatgpt.desktop", "key": "SUPER + B", "name": "ChatGPT", "trigger": "press", "enabled": true}, {"kind": "action", "target": "Overview", "key": "SUPER + Up", "name": "Open workspace overview", "trigger": "press", "enabled": true}, {"kind": "command", "target": "/usr/bin/qs ipc -c orbit-overview call overview close", "key": "SUPER + Down", "name": "Close workspace overview", "trigger": "press", "enabled": true}]
hl.bind( "SUPER + O", hl.dsp.exec_cmd("/usr/bin/gtk-launch md.obsidian.Obsidian.desktop"), {description="Orbit · Obsidian"} )
hl.bind( "SUPER + B", hl.dsp.exec_cmd("/usr/bin/gtk-launch chatgpt.desktop"), {description="Orbit · ChatGPT"} )
hl.bind( "SUPER + Up", hl.dsp.exec_cmd("/usr/bin/qs -n -c orbit-overview"), {description="Orbit · Open workspace overview"} )
hl.bind( "SUPER + Down", hl.dsp.exec_cmd("/bin/sh -c '/usr/bin/qs ipc -c orbit-overview call overview close'"), {description="Orbit · Close workspace overview"} )
-- End Orbit custom shortcuts
