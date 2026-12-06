#!/system/bin/sh
set -eu

SRC=/data/data/com.termux/files/home/oplus-cam-camellia
MOD=/data/adb/modules/oplus-camera-camellia

echo "=== Installing OplusCamera 6.020.291 SukiSU module for camellia ==="
rm -rf "$MOD"
mkdir -p \
  "$MOD/overlay/product/priv-app/OplusCamera/lib/arm64" \
  "$MOD/overlay/product/framework" \
  "$MOD/overlay/product/etc/permissions" \
  "$MOD/overlay/product/lib64" \
  "$MOD/overlay/odm/etc/camera" \
  "$MOD/overlay/odm/lib64"

# 1. module.prop
cat > "$MOD/module.prop" <<'EOF'
id=oplus-camera-camellia
name=OplusCamera 6 Port (camellia)
version=v1.0-cam6
versionCode=100
author=camellia-port (based on Pedestrian oplus-camera-8t)
description=OplusCamera 6.020.291 with patched Camera Unit SDK (320 camellia MT6833 vendor tags) and MTK APS ODM overlay
EOF

# 2. OplusCamera APK + extracted arm64 native libs
cp "$SRC/work/cam6/my_product/app/OplusCamera/OplusCamera.apk" \
   "$MOD/overlay/product/priv-app/OplusCamera/OplusCamera.apk"
/data/data/com.termux/files/usr/bin/unzip -q -o -j \
   "$MOD/overlay/product/priv-app/OplusCamera/OplusCamera.apk" \
   "lib/arm64-v8a/*.so" \
   -d "$MOD/overlay/product/priv-app/OplusCamera/lib/arm64"

# 3. Patched Camera Unit SDK jar + stock adapter jar (no oat/odex/vdex)
cp "$SRC/out/com.oplus.camera.unit.sdk.jar" \
   "$MOD/overlay/product/framework/com.oplus.camera.unit.sdk.jar"
cp "$SRC/work/cam6/my_product/product_overlay/framework/com.oplus.camera.unit.sdk.adapter.jar" \
   "$MOD/overlay/product/framework/com.oplus.camera.unit.sdk.adapter.jar"

# 4. Shared library XML + privapp permissions whitelist + default grants
cat > "$MOD/overlay/product/etc/permissions/com.oplus.camera.unit.sdk_product.xml" <<'EOF'
<?xml version="1.0" encoding="utf-8"?>
<permissions>
    <library name="com.oplus.camera.unit.sdk"
        file="/product/framework/com.oplus.camera.unit.sdk.jar" />
    <library name="com.oppo.camera.unit.sdk"
        file="/product/framework/com.oplus.camera.unit.sdk.jar" />
    <library name="com.oplus.camera.unit.sdk.adapter"
        file="/product/framework/com.oplus.camera.unit.sdk.adapter.jar" />
    <library name="androidx.camera.extensions.impl"
        file="/system/system_ext/framework/androidx.camera.extensions.impl.jar" />
</permissions>
EOF

cat > "$MOD/overlay/product/etc/permissions/privapp-permissions-com.oplus.camera.xml" <<'EOF'
<?xml version="1.0" encoding="utf-8"?>
<permissions>
    <privapp-permissions package="com.oplus.camera">
        <permission name="android.permission.DUMP" />
        <permission name="android.permission.INTERACT_ACROSS_USERS" />
        <permission name="android.permission.SUBSCRIBE_TO_KEYGUARD_LOCKED_STATE" />
        <permission name="android.permission.SYSTEM_CAMERA" />
        <permission name="android.permission.TURN_SCREEN_ON" />
        <permission name="android.permission.UPDATE_DEVICE_STATS" />
        <permission name="android.permission.WRITE_MEDIA_STORAGE" />
        <permission name="android.permission.WRITE_SECURE_SETTINGS" />
        <permission name="com.oplus.permission.safe.AI_APP" />
        <permission name="com.oplus.permission.safe.APP_MANAGER" />
        <permission name="com.oplus.permission.safe.ASSISTANT" />
        <permission name="com.oplus.permission.safe.CAMERA" />
        <permission name="com.oplus.permission.safe.LOG" />
        <permission name="com.oplus.permission.safe.PHONE" />
        <permission name="com.oplus.permission.safe.POWER" />
        <permission name="com.oplus.permission.safe.PROTECT" />
        <permission name="com.oplus.permission.safe.READ_COMMON" />
        <permission name="com.oplus.permission.safe.SETTINGS" />
        <permission name="com.oplus.permission.safe.WINDOW" />
    </privapp-permissions>
</permissions>
EOF

# 5. Copy OPlus camera JNI / APS / LUT libs from /my_product/lib64 -> /product/lib64
#    so the [product] linker namespace can dlopen them cleanly.
for f in /my_product/lib64/*.so; do
  bn=$(basename "$f")
  [ "$bn" = "libmpbase.so" ] && continue
  cp "$f" "$MOD/overlay/product/lib64/$bn"
done

# 6. Copy camellia ODM camera configs, LUTs, fb_default, and 28 MTK+APS .so libs
cp -a "$SRC/out/odm/etc/camera/." "$MOD/overlay/odm/etc/camera/"
cp -a "$SRC/out/odm/lib64/." "$MOD/overlay/odm/lib64/"

# 7. system.prop (optional blur support)
cat > "$MOD/system.prop" <<'EOF'
oplus.camera.cross.window.blur.support=true
EOF

# 8. post-fs-data.sh: mount read-only overlayfs layers BEFORE zygote/system_server start
cat > "$MOD/post-fs-data.sh" <<'EOF'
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
EOF

# 9. Permissions, ownership, and SELinux contexts
chown -R 0:0 "$MOD"
find "$MOD/overlay" -type d -exec chmod 0755 {} +
find "$MOD/overlay" -type f -exec chmod 0644 {} +
chmod 0755 "$MOD" "$MOD/post-fs-data.sh"
chmod 0644 "$MOD/module.prop" "$MOD/system.prop"

/system/bin/chcon -R u:object_r:system_file:s0 "$MOD/overlay/product" 2>/dev/null || true
/system/bin/chcon -R u:object_r:vendor_configs_file:s0 "$MOD/overlay/odm/etc/camera" 2>/dev/null || true
/system/bin/chcon -R u:object_r:same_process_hal_file:s0 "$MOD/overlay/odm/lib64" 2>/dev/null || true

echo "MODULE_INSTALL_DONE"
du -sh "$MOD"
