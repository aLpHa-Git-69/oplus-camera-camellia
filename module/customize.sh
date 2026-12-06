#!/system/bin/sh
SKIPUNZIP=0

ui_print "- Installing OplusCamera 6 Port for camellia (MT6833)..."

# Ensure executable permissions on boot script and proper perms on overlay tree
chmod 0755 "$MODPATH/post-fs-data.sh"
set_perm_recursive "$MODPATH/overlay" 0 0 0755 0644

# Clear cached SDK dalvik artifacts so patched com.oplus.camera.unit.sdk.jar loads fresh
rm -f /data/dalvik-cache/arm64/product@framework@com.oplus.camera.unit.sdk.jar@* 2>/dev/null

# Clear stale cached mode list DB on upgrade so disabled modes stay hidden
rm -f /data/user/0/com.oplus.camera/databases/mode_data.db* 2>/dev/null
rm -f /data/user/0/com.oplus.camera/files/snapshot_ui_*.dat 2>/dev/null

ui_print "- Overlay mounts are handled automatically in post-fs-data.sh"
ui_print "- Reboot to activate OplusCamera."
