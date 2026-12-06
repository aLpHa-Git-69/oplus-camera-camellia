#!/system/bin/sh
MODDIR=${0%/*}
PATH=/data/adb/ksu/bin:/system/bin:/vendor/bin:$PATH
LOG="$MODDIR/mount.log"

echo "=== oplus-camera-camellia post-fs-data $(date) ===" > "$LOG"

# Ensure SELinux contexts on overlay lowerdirs
chcon -R u:object_r:system_file:s0 "$MODDIR/overlay/product" >> "$LOG" 2>&1 || true
chcon -R u:object_r:vendor_configs_file:s0 "$MODDIR/overlay/odm/etc/camera" >> "$LOG" 2>&1 || true
chcon -R u:object_r:same_process_hal_file:s0 "$MODDIR/overlay/odm/lib64" >> "$LOG" 2>&1 || true

ovl_mount() {
  local lower="$1" target="$2"
  if [ ! -d "$lower" ] || [ ! -d "$target" ]; then
    echo "SKIP missing: $lower -> $target" >> "$LOG"
    return 0
  fi
  if mount -t overlay overlay -o "ro,lowerdir=${lower}:${target}" "$target" >> "$LOG" 2>&1; then
    echo "OK: $target" >> "$LOG"
  else
    echo "FAIL: $target" >> "$LOG"
  fi
}

ovl_mount "$MODDIR/overlay/product/priv-app"        /product/priv-app
ovl_mount "$MODDIR/overlay/product/framework"       /product/framework
ovl_mount "$MODDIR/overlay/product/etc/permissions" /product/etc/permissions
ovl_mount "$MODDIR/overlay/product/lib64"           /product/lib64
ovl_mount "$MODDIR/overlay/odm/etc/camera"          /vendor/odm/etc/camera
ovl_mount "$MODDIR/overlay/odm/lib64"               /vendor/odm/lib64

echo "=== done ===" >> "$LOG"
