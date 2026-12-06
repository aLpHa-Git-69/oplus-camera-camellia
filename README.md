# OplusCamera 6 Port for Redmi Note 10 5G / POCO M3 Pro 5G (`camellia`)

A working **OplusCamera 6.020.291** port packaged as a **SukiSU Ultra / KernelSU / Magisk** overlay module for **`camellia` / `camelliain` (MediaTek Dimensity 700 / `mt6833`)** running a ported **OxygenOS 16** ROM on top of Xiaomi's Android 12 (`V14.0.3.0`) MediaTek camera HAL (`mtkcam-dev3`).

> **Ready-to-flash ZIP** (`oplus-camera-camellia-v1.0.zip` — includes APK, patched SDK JAR, and MTK APS ODM libraries) is available under [**Releases**](https://github.com/aLpHa-Git-69/oplus-camera-camellia/releases).
>
> **Based on [oplus-camera-8t](https://github.com/fahmid1603/oplus-camera-8t) by Pedestrian (`t.me/pedestrian1603`)** · Licensed under **GPL-3.0** with attribution (see [LICENSE](LICENSE) and [NOTICE](NOTICE)).

---

## Target Environment

- **Device:** Redmi Note 10 5G / POCO M3 Pro 5G (`camellia` / `camelliain`, MT6833)
- **ROM:** Ported OxygenOS 16.1 (Android 16 / SDK 36)
- **Vendor HAL:** MIUI 14 Android 12 MediaTek `camerahalserver` (`mtkcam-dev3`, 320 MTK + Xiaomi vendor tags, 0 OPlus vendor tags)
- **Root:** SukiSU Ultra / KernelSU / Magisk (self-mounts read-only kernel overlays in `post-fs-data.sh` — works even with no metamodule installed)

---

## What Works

- **Photo (12MP `4000x3000`)** with MediaTek P2 / MFNR / 3DNR / AIS quality tuning
- **48MP Hi-Res (`8000x6000`)**
- **1:1 Aspect Ratio** (`1080x1080` preview / `2992x2992` capture)
- **Back Portrait** (single-sensor portrait pipeline, `1440x1080` preview, `selfbokehmodel.bin`)
- **Video (`1080p` @ 21 Mbps)** with native MediaTek EIS
- **Movie Mode (`2400x1080`)**
- **Slow-Mo (`720p` @ 120fps)**
- **Filters & LUTs** (`filters_lut` + 118 Meishe LUTs)
- **Hasselblad & Standard Watermarks** (MTK Android 16 `libWaterMark.so` + `libwatermark_photo.so` with modern `ApsPreviewDecision`)
- **Front Camera (8MP `3264x2448`)**, **Night**, **Panorama**, **Time-Lapse**, **Macro**

### Intentionally Disabled (Unsupported by `camellia` Hardware / A12 HAL)

- **10-bit HEIC** (`oplus.software.camera.10bit=0`) — requires Android 14+ MTK AIDL `IISPModule` HW encoder
- **RAW / RAW+ in Master Mode** — requires `libarcsoft_turbo_raw`
- **Ultra Steady (Super EIS)** — requires `libarc_sateis` + ultrawide crop (standard Video keeps native MTK EIS)
- **Microscope Mode** — no microscope sensor
- **Dual-View Video** — MT6833 HAL does not support concurrent back + front camera streaming

---

## How to Add / Install

### Option 1: Flash as a SukiSU / KernelSU / Magisk Module (Recommended)

1. Download **`oplus-camera-camellia-v1.0.zip`** from [**Releases**](https://github.com/aLpHa-Git-69/oplus-camera-camellia/releases).
2. If you previously installed any third-party `com.oplus.camera` APK as a user app (`/data/app`), uninstall it first (`pm uninstall com.oplus.camera`).
3. Open **SukiSU Ultra**, **KernelSU**, or **Magisk** → **Modules** → **Install from storage** → select `oplus-camera-camellia-v1.0.zip`.
4. Reboot your phone.
5. *(Optional verification)* Confirm all 6 overlays mounted cleanly:
   ```bash
   su -c "cat /data/adb/modules/oplus-camera-camellia/mount.log"
   ```
   All 6 mount points (`/product/priv-app`, `/product/framework`, `/product/etc/permissions`, `/product/lib64`, `/vendor/odm/etc/camera`, `/vendor/odm/lib64`) should show `OK`.

### Option 2: Integrate Directly into a Ported OxygenOS 16 ROM

Unzip `oplus-camera-camellia-v1.0.zip` and copy the `overlay/` tree into your ROM partitions:

| Source in ZIP | Destination in ROM | Required SELinux Context / Notes |
| --- | --- | --- |
| `overlay/product/priv-app/OplusCamera/` | `/product/priv-app/OplusCamera/` | `u:object_r:system_file:s0` (must be in `/product`, **not** `/system_ext` or `/data/app`) |
| `overlay/product/framework/*.jar` | `/product/framework/` | `u:object_r:system_file:s0` (`classes.dex` inside `com.oplus.camera.unit.sdk.jar` must stay uncompressed / `STORED`) |
| `overlay/product/etc/permissions/*.xml` | `/product/etc/permissions/` | `u:object_r:system_file:s0` (required when `ro.control_privapp_permissions=enforce`) |
| `overlay/product/lib64/*.so` | `/product/lib64/` | `u:object_r:system_file:s0` (copied from `/my_product/lib64/`, excluding `libmpbase.so`; symlinks fail `[product]` linker namespace `permitted.paths`) |
| `overlay/odm/etc/camera/*` | `/vendor/odm/etc/camera/` | `u:object_r:vendor_configs_file:s0` |
| `overlay/odm/lib64/*.so` | `/vendor/odm/lib64/` | `u:object_r:same_process_hal_file:s0` (do **not** add `libc++.so`, `libBasicTonePhoto.so`, or `libmpbase.so`) |

Also append these properties to your ROM's `product` / `system` `build.prop` (from [`module/system.prop`](module/system.prop)):

```ini
oplus.camera.cross.window.blur.support=true
oplus.software.camera.10bit=0
```

If updating an existing ROM installation with older OplusCamera data, clear the cached mode list database so disabled modes don't linger in the UI:

```bash
rm -f /data/user/0/com.oplus.camera/databases/mode_data.db*
rm -f /data/user/0/com.oplus.camera/files/snapshot_ui_*.dat
```

### Option 3: Build / Customize from Source

This repository contains all scripts, XML permissions, and final tuned ODM JSON configs (no proprietary binaries are committed to Git):

- [`scripts/build_camellia_port.py`](scripts/build_camellia_port.py) — patches `com.oplus.camera.unit.sdk.jar` (using Pedestrian's `oplus-camera-8t` SDK bridge + `camellia` MT6833 vendor tags, MTK quality tuning, and stream-size remapping) and generates base ODM configs.
- [`scripts/patch_odm_libs.py`](scripts/patch_odm_libs.py) — creates private `/odm/lib64/libcxx.so` (patching `DT_SONAME`/`DT_NEEDED` from `libc++.so` -> `libcxx.so` to bypass VNDK v31 C++ ABI gaps) and patches the two blocking `AServiceManager_waitForService` calls in `libAlgoProcess.so` (`ISPDeviceMgr::init`) to non-blocking `AServiceManager_checkService`.
- [`module/overlay/odm/etc/camera/config/`](module/overlay/odm/etc/camera/config/) — final tuned `oplus_camera_config`, `camera_unit_config`, `oplus_camera_aps_config`, and `oplus_camera_algo_switch_config`.
- [`scripts/install_module.sh`](scripts/install_module.sh) — assembles and installs the module directory on-device via Termux + root.

Required third-party inputs if rebuilding from scratch:
1. `common_camera6.0-fix_cos.zip` & `OP4E3F_camera5.0-fix_odm.zip` from [toraidl/coloros_port](https://github.com/toraidl/coloros_port)
2. `odm_assets.zip` from [fahmid1603/oplus-camera-8t](https://github.com/fahmid1603/oplus-camera-8t/releases)
3. MediaTek Android 16 APS core libraries (`libAlgoProcess.so`, `libAlgoInterface.so`, `libPreviewDecisionOld.so`, `libWaterMark.so`, `libwatermark_photo.so`, `libaps*.so`, `libalog.so`, `libsharebuffer.so`, `libmtkisp_metadata_v3.so`, `vendor.mediatek.hardware.camera.isphal-V1-ndk.so`, `android.hardware.graphics.common-V5-ndk.so`) from the `oppo/op5e8bl1` dump
4. `smali.jar` / `baksmali.jar` **3.0.9** from [JesusFreke/smali](https://github.com/baksmali/smali)

---

## Technical Summary of Fixes

- **Camera Unit SDK Bridge (`com.oplus.camera.unit.sdk.jar`):** Maps 320 `camellia` MTK/Xiaomi vendor tags, strips unsupported `com.oplus.*` tags, injects MediaTek `HIGH_QUALITY` NR/Edge/Aberration/Tonemap + `3dnrmode` + still `highQualityYuv` / Auto `MFNR` / `AIS` + video `EIS` (`Port8tSafe.enhanceMtk`), and remaps unsupported sizes (`1088x1088 -> 1080x1080`, `1280x960 -> 1440x1080`, `3000x3000 -> 2992x2992`) via `Port8tSafe.fixSize`.
- **Android 12 Vendor `sphal` C++ ABI Bridge:** Bundles Android 16 `/system/lib64/libc++.so` as private `/odm/lib64/libcxx.so` so Android 15/16 APS `.so` files resolve `__libcpp_verbose_abort` and A16 vtables cleanly without conflicting with VNDK v31.
- **Non-Blocking MTK AIDL ISP Init:** Patches two `bl AServiceManager_waitForService@plt` instructions (`0x11b7f4`, `0x11cdbc`) in `libAlgoProcess.so` to `bl AServiceManager_checkService@plt` so captures save immediately on A12 vendor HALs without `IISPModule/internal/1`.
- **Modern APS Watermark Pipeline:** Removes legacy `com.oplus.aps.decision.override` (`20031`) from `oplus_camera_aps_config` so APS uses `ApsPreviewDecision`, enabling `aps_algo_watermark` with `libWaterMark.so` + `libwatermark_photo.so`.

---

## Credits & License

- **Pedestrian (Md Fahmidur Rahman Priyo — [t.me/pedestrian1603](https://t.me/pedestrian1603))** — Author of [oplus-camera-8t](https://github.com/fahmid1603/oplus-camera-8t), whose Camera Unit SDK bridge (`p8t51`), ODM patching methodology, and documentation made this port possible.
- **Bruce Teng ([toraidl/coloros_port](https://github.com/toraidl/coloros_port))** — ColorOS port toolkit, `common_camera6.0-fix_cos.zip`, and `OP4E3F_camera5.0-fix_odm.zip`.
- **Ben Gruver ([JesusFreke / baksmali/smali](https://github.com/baksmali/smali))** — `smali` / `baksmali` 3.0.9 (BSD license).
- **Tadiphone Dumps (`oppo/op5e8bl1`)** — MediaTek Android 16 APS native libraries.
- **aLpHa-Git-69** — `camellia` (MT6833) OxygenOS 16 porting, MediaTek APS adaptation, binary patching, and testing.
- **OPPO / OnePlus** — Proprietary OplusCamera APK, SDK JARs, LUTs, and native libraries (not included in Git; property of their respective owners).

The port scripts and original code in this repository are licensed under the **GNU General Public License v3.0** with Pedestrian's section 7(b) attribution terms — see [LICENSE](LICENSE) and [NOTICE](NOTICE).
