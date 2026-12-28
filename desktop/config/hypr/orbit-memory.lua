-- Orbit window memory. No background service or polling.
local json = require("utils.json")
local path = os.getenv("HOME") .. "/.local/state/orbit-window-memory/windows.json"
local db, live, timers = {seq=0, apps={}}, {}, {}
local file = io.open(path, "r")
if file then
    local ok, data = pcall(json.decode, file:read("*a"))
    file:close()
    if ok and type(data)=="table" and type(data.apps)=="table" and type(data.seq)=="number" then
        db = data
    end
end
local dirty = false
local function flush()
    if not dirty then return end
    local tmp = path .. ".tmp"
    local f, err = io.open(tmp,"w")
    if not f then print("Orbit memory: "..tostring(err)); return end
    local ok = f:write(json.encode(db))
    local closed = f:close()
    if ok and closed and os.rename(tmp,path) then dirty=false
    else print("Orbit memory could not save window sizes"); os.remove(tmp) end
end

local function later(ms,fn)
    local token = {}
    timers[token]=hl.timer(function()
        timers[token]=nil
        fn()
    end,{timeout=ms,type="oneshot"})
end
local function round(x) return math.floor(x+0.5) end
local function clamp(x,a,b) return math.max(a,math.min(b,x)) end
local function bounds(m)
    local r = m.reserved or {}
    local scale = math.max(m.scale or 1,0.1)
    local width,height = m.width,m.height
    if (m.transform or 0)%2==1 then width,height=height,width end
    local left,top = r.left or 0,r.top or 0
    return m.x+left,m.y+top,round(width/scale-left-(r.right or 0)),
           round(height/scale-top-(r.bottom or 0))
end
local function identity(w)
    if not w or w.pinned or w.hidden or w.group or w.swallowing then return end
    local app = w.initial_class
    if not app or app=="" then app=w.class end
    if not app or app=="" or app=="org.freedesktop.impl.portal.desktop.gtk"
        or app:match("^xdg%-desktop%-portal") then return end
    -- Never use document titles as persistent identifiers. Keep transient
    -- dialogs and PiP from overwriting the parent application's geometry.
    local title=(w.initial_title or w.title or ""):lower()
    if title:match("^picture.in.picture$") or title=="save as" or title=="save as…"
        or title:match("^open a? ?files?$") or title:match("^select a? ?folders?$")
        or title:match(" properties$") or title:match("^rename ") or title=="authentication required"
        or (w.floating and (title=="open" or title=="save" or title=="choose a file")) then return end
    if w.xdg_tag and w.xdg_tag~="" then app=app.."|"..w.xdg_tag end
    return app
end

-- Assign the last closed available slot. Simultaneous windows of one app
-- get independent slots, even when their titles and process IDs change.
local function claim(w,restore)
    if not w or not w.address then return end
    if live[w.address] then return live[w.address] end
    local app=identity(w)
    if not app then return end
    local slots=db.apps[app] or {}
    db.apps[app]=slots
    local used={}
    for _,other in pairs(live) do
        if other.app==app then used[other.slot]=true end
    end
    local n
    for i,s in ipairs(slots) do
        if not used[i] and (not n or (s.stamp or 0)>(slots[n].stamp or 0)) then n=i end
    end
    if not n then n=#slots+1; slots[n]={} end
    local s=slots[n]
    local e={app=app,slot=n,state=s,pending=restore and s.mode~=nil,addr=w.address,
             box=w.monitor and {bounds(w.monitor)},
             scrolling=w.workspace and w.workspace.tiled_layout=="scrolling"}
    live[w.address]=e
    return e
end

local function capture(w,e,closing)
    if not e or e.pending or e.busy or w.pinned or w.group or w.swallowing then return end
    if not closing and (not w.mapped or w.hidden) then return end
    local s=e.state
    local m=w.monitor
    local mode=w.floating and "float" or "tile"
    local fs=w.fullscreen or 0
    local changed=false
    local function put(k,v)
        if s[k]~=v then s[k]=v; changed=true end
    end
    -- Keep the underlying rectangle while temporarily maximized/fullscreen.
    -- On unmap the monitor may already have been detached from the window.
    if m then e.box={bounds(m)} end
    if e.box and w.size and w.size.x>0 and w.size.y>0 then
        local x,y,span,h=table.unpack(e.box)
        if span<=0 or h<=0 then return end
        if fs==0 then
            if w.floating then
                put("w",round(w.size.x)); put("h",round(w.size.y))
                put("x",round(w.at.x-x)); put("y",round(w.at.y-y))
            elseif (w.workspace and w.workspace.tiled_layout=="scrolling") or
                   (closing and e.scrolling) then
                local ratio=w.size.x/span
                -- Ignore borders and small gaps around the two Orbit presets.
                if ratio<0.52 then ratio=0.5 elseif ratio>0.98 then ratio=1
                elseif s.width and math.abs(s.width-ratio)*span<=12 then ratio=s.width end
                put("width",clamp(round(ratio*1000)/1000,0.5,1))
            end
        end
        if w.workspace then e.scrolling=w.workspace.tiled_layout=="scrolling" end
        put("mode",mode)
        put("fs",fs)
    end
    if (changed or closing) and s.mode then
        db.seq=db.seq+1; s.stamp=db.seq; dirty=true
    end
end

local function apply(w,e)
    if not e.pending or e.busy or not w.mapped or not w.monitor or not w.workspace
        or w.hidden or w.pinned or w.group or w.swallowing then return end
    local s=e.state
    local float=s.mode=="float"
    local scroll=not float and s.width and w.workspace.tiled_layout=="scrolling"
    -- The colresize dispatcher targets the current column. A background
    -- launch waits for its own focus and must never resize a neighbour.
    if scroll then
        local a=hl.get_active_window()
        local ws=hl.get_active_special_workspace() or hl.get_active_workspace()
        if not a or a.address~=w.address or not ws or ws.id~=w.workspace.id then return end
    end
    e.busy=true
    local function fullscreen(n,action)
        hl.dispatch(hl.dsp.window.fullscreen({window=w,action=action,
            mode=n==1 and "maximized" or "fullscreen"}))
    end
    local fs=w.fullscreen or 0
    if fs~=0 then fullscreen(fs,"unset") end
    if w.floating~=float then
        hl.dispatch(hl.dsp.window.float({window=w,action=float and "on" or "off"}))
    end
    if float and s.w and s.h then
        local x,y,span,h=bounds(w.monitor)
        local width,height=clamp(s.w,1,span),clamp(s.h,1,h)
        hl.dispatch(hl.dsp.window.resize({window=w,x=width,y=height,relative=false}))
        hl.dispatch(hl.dsp.window.move({window=w,relative=false,
            x=x+clamp(s.x or 0,0,span-width),y=y+clamp(s.y or 0,0,h-height)}))
    elseif scroll then
        local a=hl.get_active_window()
        if not a or a.address~=w.address then e.busy=false; return end
        hl.dispatch(hl.dsp.layout("colresize "..tostring(clamp(s.width,0.5,1))))
    end
    if (s.fs or 0)~=0 then fullscreen(s.fs,"set") end
    e.pending=false
    e.busy=false
end

local function sample()
    for _,w in ipairs(hl.get_windows()) do
        local e=live[w.address]
        if e then capture(w,e,false) end
    end
    flush()
end
local scheduled=false
local function settle()
    if scheduled then return end
    scheduled=true
    later(220,function() scheduled=false; sample() end)
end
local function opened(w)
    local e=claim(w,true)
    if not e then return end
    e.starting=true
    later(10,function()
        if live[e.addr]~=e then return end
        e.starting=false
        if e.pending then apply(w,e) end
        settle()
    end)
end
hl.on("window.open",opened)
hl.on("window.class",function(w)
    if w and w.mapped and not live[w.address] then opened(w) end
end)
hl.on("window.active",function(w)
    local e=w and live[w.address]
    if e and e.pending and not e.starting and not e.busy then
        later(15,function() if live[e.addr]==e then apply(w,e) end end)
    end
    settle()
end)
hl.on("window.close",function(w)
    if not w then return end
    local e=live[w.address]
    if not e then return end
    live[w.address]=nil
    capture(w,e,true)
    flush()
end)
hl.on("window.destroy",function(w) if w then live[w.address]=nil end end)
for _,name in ipairs({"window.update_state","window.fullscreen","window.move_to_workspace","workspace.active"}) do
    hl.on(name,settle)
end
-- Adopt windows already running at install or reload without moving them.
hl.on("config.reloaded",function()
    for _,w in ipairs(hl.get_windows()) do
        if w.mapped then claim(w,false) end
    end
    sample()
end)
hl.on("config.unload",sample)
hl.on("hyprland.shutdown",sample)
