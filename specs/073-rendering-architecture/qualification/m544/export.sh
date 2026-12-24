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
: >/run/trace
for i in "${!roles[@]}"; do
    role=${roles[i]}
    owner=${owners[i]}
    [[ $owner =~ ^[1-9][0-9]{0,6}$ ]] || finish owner
    program=/client
    [[ $role == 2560 ]] && program=/$hl/Hyprland
    binary=$(sha256sum <"$program") || finish binary
    collect542 "$TRACE542/$role.$owner" "$role" "$owner" >/run/lane || finish collect
    hash=$(sha256sum </run/lane) || finish hash
    bytes=$((role * 64))
    if [[ $role == 2560 ]]; then
        bytes=$((bytes + 320 * 64))
    fi
    printf 'writer544 %s %s %s %s %s\n' "$role" "$owner" "$bytes" "${binary%% *}" "${hash%% *}"
    cat /run/lane >>/run/trace || finish concatenate
done
payload=$(base64 -w0 /run/trace) || finish trace
(( ${#payload} <= 262144 )) || finish encoded
printf 'payload544 %s\n' "$payload"
