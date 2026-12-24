-- Owner review only. Set all three NO_SD guards before exec.
hl.monitor({
    output = "eDP-1",
    mode = "2560x1600@240.001",
    position = "0x0",
    scale = "1.25",
})
hl.workspace_rule({ workspace = "6", monitor = "eDP-1", default = true })
hl.config({
    misc = {
        vrr = 0,
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        disable_hyprland_guiutils_check = true,
        disable_watchdog_warning = true,
    },
    animations = { enabled = false },
    xwayland = { enabled = false },
})
