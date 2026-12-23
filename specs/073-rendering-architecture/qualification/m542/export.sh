# Included by PID 1 after all three waits. No live mappings are exported.
[[ $manifest =~ ^[a-f0-9]{64}$ ]] || finish manifest
echo "manifest $manifest"
trace_files=("$TRACE542"/*)
roles=(32 160)
owners=("$(cat /run/withdraw.pid)" "$(cat /run/client.pid)")
if [[ $hl == modified ]]; then
    roles+=(2560)
    owners+=("$pid")
fi
[[ ${#trace_files[@]} == ${#roles[@]} ]] || finish extra
for i in "${!roles[@]}"; do
    role=${roles[i]}
    owner=${owners[i]}
    [[ $owner =~ ^[1-9][0-9]{0,6}$ ]] || finish owner
    program=/client
    [[ $role == 2560 ]] && program=/$hl/Hyprland
    binary=$(sha256sum <"$program") || finish binary
    collect542 "$TRACE542/$role.$owner" "$role" "$owner" >/run/lane || finish collect
    hash=$(sha256sum </run/lane) || finish hash
    printf 'trace %s %s %s %s ' "$role" "$owner" "${binary%% *}" "${hash%% *}"
    base64 -w0 /run/lane || finish trace
    echo
done
