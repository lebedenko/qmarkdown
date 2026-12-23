hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "1" })
hl.config({
    debug = { disable_logs = false, enable_stdout_logs = true, colored_stdout_logs = false },
    misc = { disable_hyprland_logo = true, disable_splash_rendering = true },
    animations = { enabled = false },
    render = { async_commit = @QUEUE@ },
})
