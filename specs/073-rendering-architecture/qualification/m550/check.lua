-- Evaluate declarations with no access to Lua globals or compositor APIs.
local calls = {}
local hl = {}
for _, key in ipairs({ "monitor", "workspace_rule", "config" }) do
    hl[key] = function(value)
        assert(calls[key] == nil)
        calls[key] = value
    end
end
assert(loadfile(arg[1], "t", { hl = hl }))()
local m, w, c = calls.monitor, calls.workspace_rule, calls.config
assert(m.output == "eDP-1" and m.mode == "2560x1600@240.001")
assert(m.scale == "1.25" and m.position == "0x0")
assert(w.workspace == "6" and w.monitor == m.output and w.default == true)
assert(c.misc.vrr == 0 and c.animations.enabled == false and c.xwayland.enabled == false)
