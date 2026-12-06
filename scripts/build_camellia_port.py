#!/usr/bin/env python3
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = "/data/data/com.termux/files/home/oplus-cam-camellia"
REPO = os.path.join(ROOT, "oplus-camera-8t")
TOOLS = os.path.join(ROOT, "tools")
WORK = os.path.join(ROOT, "work")
OUT = os.path.join(ROOT, "out")


def generate_vendor_tags_smali(dumpsys_path: str, out_smali: str) -> int:
    with open(dumpsys_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    m = re.search(
        r"Dumping configured vendor tag descriptors:\s*(\d+)\s*entries(.*?)(?:\n\n|\Z)",
        text,
        re.S,
    )
    assert m, "Could not find vendor tag descriptors in dumpsys"
    entries = re.findall(
        r"0x([0-9a-fA-F]+)\s+\(([^)]+)\)\s+with type \d+ \([^)]+\) defined in section (\S+)",
        m.group(2),
    )
    assert len(entries) > 0, "Zero vendor tags parsed"

    arr_len = len(entries) * 2
    lines = [
        ".class public final Lcom/oplus/ocs/camera/producer/info/Port8tVendorTags;",
        ".super Ljava/lang/Object;",
        "",
        "# Auto-generated for camellia (MT6833) from dumpsys media.camera",
        "",
        "# direct methods",
        ".method public static build(Ljava/lang/Object;Ljava/util/Map;)[Ljava/lang/String;",
        "    .registers 6",
        "",
        f"    const/16 v0, {hex(arr_len)}",
        "",
        "    new-array v0, v0, [Ljava/lang/String;",
        "",
    ]
    for i, (hex_id, name, section) in enumerate(entries):
        full_name = f"{section}.{name}"
        val = int(hex_id, 16)
        signed = val if val < 0x80000000 else val - 0x100000000
        idx_k = i * 2
        idx_v = i * 2 + 1
        lbl = f":skip_{i}"
        lines.extend([
            f"    const/16 v1, {hex(idx_k)}",
            f'    const-string v2, "{full_name}"',
            "    aput-object v2, v0, v1",
            f"    const/16 v1, {hex(idx_v)}",
            f'    const-string v3, "{signed}"',
            "    aput-object v3, v0, v1",
            f"    if-eqz p1, {lbl}",
            "    invoke-static {v3}, Ljava/lang/Integer;->valueOf(Ljava/lang/String;)Ljava/lang/Integer;",
            "    move-result-object v3",
            "    invoke-interface {p1, v2, v3}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;",
            f"    {lbl}",
            "",
        ])
    lines.extend([
        "    return-object v0",
        ".end method",
        "",
    ])
    os.makedirs(os.path.dirname(out_smali), exist_ok=True)
    with open(out_smali, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return len(entries)


def write_camellia_camtype_smali(out_smali: str) -> None:
    # camellia camera IDs:
    # 0 -> 0x0  (rear_main, OV48B 4000x3000)
    # 1 -> 0x1  (front_main, OV8856 3264x2448)
    # 2 -> -1   (depth, unmapped)
    # 3 -> 0x11 (17 = rear_macro, HI259 1600x1200)
    # 4 -> -1   (bokeh logical [0,2], unmapped)
    content = """.class public final Lcom/oplus/ocs/camera/producer/info/Port8tCamType;
.super Ljava/lang/Object;
.source "Port8tCamType.java"


# direct methods
.method public static get(Ljava/lang/String;)[I
    .registers 4

    const/4 v1, -0x1

    if-eqz p0, :cond_done

    :try_start_0
    invoke-static {p0}, Ljava/lang/Integer;->parseInt(Ljava/lang/String;)I

    move-result v0
    :try_end_0
    .catch Ljava/lang/NumberFormatException; {:try_start_0 .. :try_end_0} :catch_0

    if-nez v0, :check_1
    const/4 v1, 0x0
    goto :cond_done

    :check_1
    const/4 v2, 0x1
    if-ne v0, v2, :check_3
    const/4 v1, 0x1
    goto :cond_done

    :check_3
    const/4 v2, 0x3
    if-ne v0, v2, :cond_done
    const/16 v1, 0x11

    :catch_0
    :cond_done
    if-gez v1, :ret_arr

    const/4 v2, 0x0

    return-object v2

    :ret_arr
    const/4 v2, 0x1

    new-array v2, v2, [I

    const/4 v0, 0x0

    aput v1, v2, v0

    return-object v2
.end method
"""
    os.makedirs(os.path.dirname(out_smali), exist_ok=True)
    with open(out_smali, "w", encoding="utf-8") as f:
        f.write(content)


def write_camellia_bokeh_smali(out_smali: str) -> None:
    # Keep portraitBokehOn as safe no-op on camellia (single-cam portrait uses
    # aps_algo_single_portrait instead of dual-cam HAL-RTB aps_algo_bokeh).
    content = """.class public Lcom/oplus/ocs/camera/consumer/apsAdapter/config/Port8tBokeh;
.super Ljava/lang/Object;


# direct methods
.method public static portraitBokehOn(Ljava/lang/String;)Ljava/lang/String;
    .registers 1

    return-object p0
.end method

.method public static strip([Ljava/lang/String;)[Ljava/lang/String;
    .registers 1

    return-object p0
.end method
"""
    os.makedirs(os.path.dirname(out_smali), exist_ok=True)
    with open(out_smali, "w", encoding="utf-8") as f:
        f.write(content)


def write_camellia_safe_smali(out_smali: str) -> None:
    content = """.class public final Lcom/oplus/ocs/camera/producer/info/Port8tSafe;
.super Ljava/lang/Object;
.source "Port8tSafe.java"


# static fields
.field private static final K_3DNR:Landroid/hardware/camera2/CaptureRequest$Key;

.field private static final K_AIS:Landroid/hardware/camera2/CaptureRequest$Key;

.field private static final K_EIS:Landroid/hardware/camera2/CaptureRequest$Key;

.field private static final K_HQ_YUV:Landroid/hardware/camera2/CaptureRequest$Key;

.field private static final K_MFB:Landroid/hardware/camera2/CaptureRequest$Key;

.field private static final K_MI_MFNR:Landroid/hardware/camera2/CaptureRequest$Key;

.field private static final V_B1:[B

.field private static final V_I1:[I

.field private static final V_I255:[I


# direct methods
.method static constructor <clinit>()V
    .registers 4

    const-class v0, [I

    const-class v1, [B

    new-instance v2, Landroid/hardware/camera2/CaptureRequest$Key;

    const-string v3, "com.mediatek.control.capture.highQualityYuv"

    invoke-direct {v2, v3, v0}, Landroid/hardware/camera2/CaptureRequest$Key;-><init>(Ljava/lang/String;Ljava/lang/Class;)V

    sput-object v2, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_HQ_YUV:Landroid/hardware/camera2/CaptureRequest$Key;

    new-instance v2, Landroid/hardware/camera2/CaptureRequest$Key;

    const-string v3, "com.mediatek.nrfeature.3dnrmode"

    invoke-direct {v2, v3, v0}, Landroid/hardware/camera2/CaptureRequest$Key;-><init>(Ljava/lang/String;Ljava/lang/Class;)V

    sput-object v2, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_3DNR:Landroid/hardware/camera2/CaptureRequest$Key;

    new-instance v2, Landroid/hardware/camera2/CaptureRequest$Key;

    const-string v3, "com.mediatek.mfnrfeature.mfbmode"

    invoke-direct {v2, v3, v0}, Landroid/hardware/camera2/CaptureRequest$Key;-><init>(Ljava/lang/String;Ljava/lang/Class;)V

    sput-object v2, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_MFB:Landroid/hardware/camera2/CaptureRequest$Key;

    new-instance v2, Landroid/hardware/camera2/CaptureRequest$Key;

    const-string v3, "com.mediatek.mfnrfeature.aismode"

    invoke-direct {v2, v3, v0}, Landroid/hardware/camera2/CaptureRequest$Key;-><init>(Ljava/lang/String;Ljava/lang/Class;)V

    sput-object v2, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_AIS:Landroid/hardware/camera2/CaptureRequest$Key;

    new-instance v2, Landroid/hardware/camera2/CaptureRequest$Key;

    const-string v3, "com.mediatek.eisfeature.eismode"

    invoke-direct {v2, v3, v0}, Landroid/hardware/camera2/CaptureRequest$Key;-><init>(Ljava/lang/String;Ljava/lang/Class;)V

    sput-object v2, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_EIS:Landroid/hardware/camera2/CaptureRequest$Key;

    new-instance v2, Landroid/hardware/camera2/CaptureRequest$Key;

    const-string v3, "xiaomi.mfnr.enabled"

    invoke-direct {v2, v3, v1}, Landroid/hardware/camera2/CaptureRequest$Key;-><init>(Ljava/lang/String;Ljava/lang/Class;)V

    sput-object v2, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_MI_MFNR:Landroid/hardware/camera2/CaptureRequest$Key;

    const/4 v0, 0x1

    new-array v1, v0, [I

    const/4 v2, 0x0

    aput v0, v1, v2

    sput-object v1, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->V_I1:[I

    new-array v1, v0, [I

    const/16 v3, 0xff

    aput v3, v1, v2

    sput-object v1, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->V_I255:[I

    new-array v1, v0, [B

    aput-byte v0, v1, v2

    sput-object v1, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->V_B1:[B

    return-void
.end method

.method public static builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V
    .registers 3

    :try_start_0
    invoke-virtual {p0, p1, p2}, Landroid/hardware/camera2/CaptureRequest$Builder;->set(Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V
    :try_end_3
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_3} :catch_4

    return-void

    :catch_4
    return-void
.end method

.method public static charGet(Landroid/hardware/camera2/CameraCharacteristics;Landroid/hardware/camera2/CameraCharacteristics$Key;)Ljava/lang/Object;
    .registers 3

    :try_start_0
    invoke-virtual {p0, p1}, Landroid/hardware/camera2/CameraCharacteristics;->get(Landroid/hardware/camera2/CameraCharacteristics$Key;)Ljava/lang/Object;

    move-result-object v0
    :try_end_4
    .catch Ljava/lang/IllegalArgumentException; {:try_start_0 .. :try_end_4} :catch_5

    return-object v0

    :catch_5
    const/4 v0, 0x0

    return-object v0
.end method

.method public static enhanceMtk(Landroid/hardware/camera2/CaptureRequest$Builder;)V
    .registers 5

    if-nez p0, :cond_3

    return-void

    :cond_3
    :try_start_3
    const/4 v0, 0x2

    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    sget-object v1, Landroid/hardware/camera2/CaptureRequest;->NOISE_REDUCTION_MODE:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v1, v0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v1, Landroid/hardware/camera2/CaptureRequest;->EDGE_MODE:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v1, v0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v1, Landroid/hardware/camera2/CaptureRequest;->COLOR_CORRECTION_ABERRATION_MODE:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v1, v0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v1, Landroid/hardware/camera2/CaptureRequest;->TONEMAP_MODE:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v1, v0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v1, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_3DNR:Landroid/hardware/camera2/CaptureRequest$Key;

    sget-object v2, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->V_I1:[I

    invoke-static {p0, v1, v2}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v1, Landroid/hardware/camera2/CaptureRequest;->CONTROL_CAPTURE_INTENT:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-virtual {p0, v1}, Landroid/hardware/camera2/CaptureRequest$Builder;->get(Landroid/hardware/camera2/CaptureRequest$Key;)Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/lang/Integer;

    if-eqz v1, :cond_66

    invoke-virtual {v1}, Ljava/lang/Integer;->intValue()I

    move-result v1

    const/4 v3, 0x2

    if-eq v1, v3, :cond_3d

    const/4 v3, 0x4

    if-ne v1, v3, :cond_54

    :cond_3d
    sget-object v3, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_HQ_YUV:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v3, v2}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v3, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_MFB:Landroid/hardware/camera2/CaptureRequest$Key;

    sget-object v0, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->V_I255:[I

    invoke-static {p0, v3, v0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v3, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_AIS:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v3, v2}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v3, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_MI_MFNR:Landroid/hardware/camera2/CaptureRequest$Key;

    sget-object v0, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->V_B1:[B

    invoke-static {p0, v3, v0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    :cond_54
    const/4 v3, 0x3

    if-ne v1, v3, :cond_66

    const/4 v3, 0x1

    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v0

    sget-object v3, Landroid/hardware/camera2/CaptureRequest;->CONTROL_VIDEO_STABILIZATION_MODE:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v3, v0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V

    sget-object v3, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->K_EIS:Landroid/hardware/camera2/CaptureRequest$Key;

    invoke-static {p0, v3, v2}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->builderSet(Landroid/hardware/camera2/CaptureRequest$Builder;Landroid/hardware/camera2/CaptureRequest$Key;Ljava/lang/Object;)V
    :try_end_66
    .catch Ljava/lang/Throwable; {:try_start_3 .. :try_end_66} :catch_66

    :catch_66
    :cond_66
    return-void
.end method

.method public static fixSize(Landroid/util/Size;)Landroid/util/Size;
    .registers 4

    if-nez p0, :cond_3

    return-object p0

    :cond_3
    invoke-virtual {p0}, Landroid/util/Size;->getWidth()I

    move-result v0

    invoke-virtual {p0}, Landroid/util/Size;->getHeight()I

    move-result v1

    # 1088x1088 -> 1080x1080 (camellia 1:1 preview)
    const/16 v2, 0x440

    if-ne v0, v2, :check_960

    if-ne v1, v2, :check_960

    new-instance v2, Landroid/util/Size;

    const/16 v0, 0x438

    const/16 v1, 0x438

    invoke-direct {v2, v0, v1}, Landroid/util/Size;-><init>(II)V

    return-object v2

    :check_960
    # 1280x960 -> 1440x1080 (camellia 4:3 preview)
    const/16 v2, 0x500

    if-ne v0, v2, :check_3000

    const/16 v2, 0x3c0

    if-ne v1, v2, :check_3000

    new-instance v2, Landroid/util/Size;

    const/16 v0, 0x5a0

    const/16 v1, 0x438

    invoke-direct {v2, v0, v1}, Landroid/util/Size;-><init>(II)V

    return-object v2

    :check_3000
    # 3000x3000 -> 2992x2992 (camellia 1:1 picture)
    const/16 v2, 0xbb8

    if-ne v0, v2, :ret_orig

    if-ne v1, v2, :ret_orig

    new-instance v2, Landroid/util/Size;

    const/16 v0, 0xbb0

    const/16 v1, 0xbb0

    invoke-direct {v2, v0, v1}, Landroid/util/Size;-><init>(II)V

    return-object v2

    :ret_orig
    return-object p0
.end method

.method public static requestGet(Landroid/hardware/camera2/CaptureRequest;Landroid/hardware/camera2/CaptureRequest$Key;)Ljava/lang/Object;
    .registers 3

    :try_start_0
    invoke-virtual {p0, p1}, Landroid/hardware/camera2/CaptureRequest;->get(Landroid/hardware/camera2/CaptureRequest$Key;)Ljava/lang/Object;

    move-result-object v0
    :try_end_4
    .catch Ljava/lang/IllegalArgumentException; {:try_start_0 .. :try_end_4} :catch_5

    return-object v0

    :catch_5
    const/4 v0, 0x0

    return-object v0
.end method

.method public static resultGet(Landroid/hardware/camera2/CaptureResult;Landroid/hardware/camera2/CaptureResult$Key;)Ljava/lang/Object;
    .registers 3

    :try_start_0
    invoke-virtual {p0, p1}, Landroid/hardware/camera2/CaptureResult;->get(Landroid/hardware/camera2/CaptureResult$Key;)Ljava/lang/Object;

    move-result-object v0
    :try_end_4
    .catch Ljava/lang/IllegalArgumentException; {:try_start_0 .. :try_end_4} :catch_5

    return-object v0

    :catch_5
    const/4 v0, 0x0

    return-object v0
.end method
"""
    os.makedirs(os.path.dirname(out_smali), exist_ok=True)
    with open(out_smali, "w", encoding="utf-8") as f:
        f.write(content)


def build_sdk_jar() -> str:
    stock_jar = os.path.join(
        WORK, "cam6/my_product/product_overlay/framework/com.oplus.camera.unit.sdk.jar"
    )
    out_jar = os.path.join(OUT, "com.oplus.camera.unit.sdk.jar")
    os.makedirs(OUT, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="sdk_build_") as tmp:
        with zipfile.ZipFile(stock_jar, "r") as z:
            z.extract("classes.dex", tmp)
        smali_dir = os.path.join(tmp, "s")
        print("[1/4] Disassembling stock unit.sdk.jar with baksmali 3.0.9...")
        subprocess.run(
            ["java", "-jar", os.path.join(TOOLS, "baksmali.jar"), "d", os.path.join(tmp, "classes.dex"), "-o", smali_dir],
            check=True,
        )
        print("[2/4] Applying p8t51.patch...")
        with open(os.path.join(REPO, "sdk/p8t51.patch"), "rb") as pf:
            subprocess.run(
                ["patch", "-p1", "--no-backup-if-mismatch", "-s"],
                cwd=smali_dir,
                stdin=pf,
                check=True,
            )
        print("[3/4] Copying reference bridge classes & generating camellia overrides...")
        shutil.copytree(os.path.join(REPO, "sdk/smali"), smali_dir, dirs_exist_ok=True)
        n_tags = generate_vendor_tags_smali(
            os.path.join(WORK, "camellia_dumpsys.txt"),
            os.path.join(smali_dir, "com/oplus/ocs/camera/producer/info/Port8tVendorTags.smali"),
        )
        print(f"      Generated Port8tVendorTags.smali with {n_tags} camellia vendor tags")
        write_camellia_camtype_smali(
            os.path.join(smali_dir, "com/oplus/ocs/camera/producer/info/Port8tCamType.smali")
        )
        write_camellia_bokeh_smali(
            os.path.join(smali_dir, "com/oplus/ocs/camera/consumer/apsAdapter/config/Port8tBokeh.smali")
        )
        write_camellia_safe_smali(
            os.path.join(smali_dir, "com/oplus/ocs/camera/producer/info/Port8tSafe.smali")
        )
        # Hook CaptureRequestBuilderProxy.lambda$build$5 to inject MTK HAL quality tags
        crb_path = os.path.join(smali_dir, "com/oplus/ocs/camera/metadata/parameter/CaptureRequestBuilderProxy.smali")
        crb_txt = open(crb_path, "r", encoding="utf-8").read()
        target_line = "    invoke-virtual {p0}, Landroid/hardware/camera2/CaptureRequest$Builder;->build()Landroid/hardware/camera2/CaptureRequest;"
        assert target_line in crb_txt, "CaptureRequestBuilderProxy build() line not found"
        crb_txt = crb_txt.replace(
            target_line,
            "    invoke-static {p0}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->enhanceMtk(Landroid/hardware/camera2/CaptureRequest$Builder;)V\n\n" + target_line,
            1,
        )
        open(crb_path, "w", encoding="utf-8").write(crb_txt)
        print("      Hooked CaptureRequestBuilderProxy.build() -> Port8tSafe.enhanceMtk()")

        # Hook SurfaceWrapper.<init> to remap unsupported OPlus sizes (1088x1088 -> 1080x1080, etc.)
        sw_path = os.path.join(smali_dir, "com/oplus/ocs/camera/common/surface/SurfaceWrapper.smali")
        sw_txt = open(sw_path, "r", encoding="utf-8").read()
        sw_target = "    iput-object p3, p0, Lcom/oplus/ocs/camera/common/surface/SurfaceWrapper;->mAppSurfaceSize:Landroid/util/Size;"
        assert sw_target in sw_txt, "SurfaceWrapper mAppSurfaceSize line not found"
        sw_repl = (
            "    invoke-static {p3}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->fixSize(Landroid/util/Size;)Landroid/util/Size;\n\n"
            "    move-result-object p3\n\n"
            "    invoke-static {p4}, Lcom/oplus/ocs/camera/producer/info/Port8tSafe;->fixSize(Landroid/util/Size;)Landroid/util/Size;\n\n"
            "    move-result-object p4\n\n"
            + sw_target
        )
        sw_txt = sw_txt.replace(sw_target, sw_repl, 1)
        open(sw_path, "w", encoding="utf-8").write(sw_txt)
        print("      Hooked SurfaceWrapper.<init>() -> Port8tSafe.fixSize()")

        print("[4/4] Assembling patched classes.dex with smali 3.0.9...")
        out_dex = os.path.join(tmp, "out_classes.dex")
        subprocess.run(
            ["java", "-jar", os.path.join(TOOLS, "smali.jar"), "a", smali_dir, "--api", "28", "-o", out_dex],
            check=True,
        )
        # Package as jar with STORED (uncompressed) classes.dex
        with zipfile.ZipFile(out_jar, "w", compression=zipfile.ZIP_STORED) as zout:
            zout.write(out_dex, arcname="classes.dex")
    print(f"SDK_BUILD_DONE: {out_jar} ({os.path.getsize(out_jar)} bytes)")
    return out_jar


def build_odm_tree() -> str:
    out_odm = os.path.join(OUT, "odm")
    if os.path.exists(out_odm):
        shutil.rmtree(out_odm)
    os.makedirs(os.path.join(out_odm, "etc/camera/config"), exist_ok=True)
    os.makedirs(os.path.join(out_odm, "lib64"), exist_ok=True)

    # 1. Meishe LUTs from OP4E3F_camera5.0-fix_odm.zip (listed in from_c5.txt)
    with open(os.path.join(REPO, "odm/from_c5.txt")) as f:
        for line in f:
            rel = line.strip()
            if not rel:
                continue
            src = os.path.join(WORK, "c5_odm/odm", rel)
            dst = os.path.join(out_odm, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)

    # 2. CPH2745 odm_assets (configs, fb_default, extra meishe_lut, algorithm .so libs)
    shutil.copytree(os.path.join(WORK, "odm_assets"), out_odm, dirs_exist_ok=True)

    # 3. MTK Android 16 APS core libs (libAlgoProcess, libAlgoInterface, libPreviewDecisionOld, libaps*, etc.)
    for fn in os.listdir(os.path.join(WORK, "mtk_odm_libs")):
        if fn.endswith(".so"):
            shutil.copy2(
                os.path.join(WORK, "mtk_odm_libs", fn),
                os.path.join(out_odm, "lib64", fn),
            )

    # 4. Tune oplus_camera_algo_switch_config for camellia
    algo_path = os.path.join(out_odm, "etc/camera/config/oplus_camera_algo_switch_config")
    with open(algo_path, "r", encoding="utf-8") as f:
        algo = json.load(f)
    for item in algo.get("aps_capture_configs", []):
        if item.get("mode") == "portrait":
            for ent in item.get("entity", []):
                if ent.get("id") == 0:
                    ent["aps_algo_bokeh"] = 0
                    ent["aps_algo_single_portrait"] = 1
                    ent["aps_algo_single_blur"] = 0
        for ent in item.get("entity", []):
            # Keep unsafe/unsupported algos disabled
            for bad in ("aps_algo_turbo_hdr", "aps_algo_rectify", "aps_algo_face_rectify", "aps_algo_video_blur"):
                if bad in ent:
                    ent[bad] = 0
    with open(algo_path, "w", encoding="utf-8") as f:
        json.dump(algo, f, indent=2)

    # 5. Build camellia camera_unit_config, oplus_camera_config, oplus_camera_aps_config directly in Python
    c5_cfg = os.path.join(WORK, "c5_odm/odm/etc/camera/config")

    # 5a. camera_unit_config
    with open(os.path.join(c5_cfg, "camera_unit_config"), "r", encoding="utf-8") as f:
        cu = json.loads(f.read().replace("\r", ""), strict=False)
    cu["camera_id_list"] = ["0", "1", "3"]
    cu["mode_type_list"] = {
        "rear_main": [
            "video_mode", "photo_mode", "portrait_mode", "super_text_mode",
            "fastvideo_mode", "professional_mode", "id_photo_mode",
            "slowvideo_mode", "movie_mode", "xpan_mode", "panorama_mode",
            "night_mode", "tilt_shift_mode"
        ],
        "front_main": [
            "video_mode", "photo_mode", "portrait_mode", "fastvideo_mode",
            "id_photo_mode", "night_mode", "panorama_mode"
        ],
        "rear_macro": ["macro_mode"],
    }
    # Zero out ALL proprietary OPlus/QTI operation modes so standard Camera2 HAL accepts sessions
    if isinstance(cu.get("mode_operation_mode"), dict):
        for k in list(cu["mode_operation_mode"].keys()):
            cu["mode_operation_mode"][k] = "1" if k == "slowvideo_mode" else "0"
    if isinstance(cu.get("feature_operation_mode"), dict):
        for mode_k, feats in cu["feature_operation_mode"].items():
            if isinstance(feats, dict):
                for feat_k, vals in feats.items():
                    if isinstance(vals, dict):
                        for vk in list(vals.keys()):
                            vals[vk] = "0"
    cu["usecase_info"]["portrait_bokeh_case"] = [
        {"preview": "var_camera"}, {"capture": "var_camera"}
    ]
    cu["usecase_info"]["single_portrait_case"] = [
        {"preview": "var_camera"}, {"capture": "var_camera"}
    ]
    cu["usecase_info"]["none_sat_night_case"] = [
        {"preview": "rear_main"}, {"capture": "rear_main"}
    ]
    cu["usecase_info"]["front_night_case"] = [
        {"preview": "front_main"}, {"capture": "front_main"}
    ]
    cu["usecase_info"]["long_exposure_case"] = [
        {"preview": "var_camera"}, {"capture": "var_camera"}
    ]
    if isinstance(cu.get("mode_cameraType_sensor_number"), dict):
        cu["mode_cameraType_sensor_number"]["portrait_mode"] = [
            {"rear_main": "1"}, {"front_main": "1"}
        ]
    if not isinstance(cu.get("portrait_mode_featureTable"), dict):
        cu["portrait_mode_featureTable"] = {}
    cu["portrait_mode_featureTable"]["rear_main"] = {
        "focus/[1,3,4]": ["0", "0"],
        "portrait_body_type/[full_body, half_body]": ["0", "0"]
    }
    cu["portrait_mode_featureTable"]["front_main"] = {
        "focus/[1,3,4]": ["0", "0"],
        "portrait_body_type/[full_body, half_body]": ["0", "0"]
    }
    if "device_info" in cu and isinstance(cu["device_info"], dict):
        cu["device_info"]["com.oplus.front.night.raw.picturesize"] = "3264x2448"
        cu["device_info"]["com.oplus.xpan.main.picturesize"] = "4000x1792"
        cu["device_info"]["com.oplus.high.picturesize.rear.wide"] = "4000x3000"
        cu["device_info"]["com.oplus.sat.need.set.zoomratio"] = "0"
        cu["device_info"]["com.oplus.flash.wide.tel.support"] = "0"
    cu_path = os.path.join(out_odm, "etc/camera/config/camera_unit_config")
    with open(cu_path, "w", encoding="utf-8") as f:
        json.dump(cu, f, indent=2)

    # 5b. oplus_camera_aps_config (plain JSON + autoPipeline=1 + meishe filter=1)
    with open(os.path.join(c5_cfg, "oplus_camera_aps_config"), "r", encoding="utf-8") as f:
        aps_cfg = json.loads(f.read().replace("\r", ""), strict=False)
    aps_overrides = {
        "com.oplus.aps.autoPipeline": ("Int32", "1", "1"),
        "com.ocs.camera.ipu.meishe.filter.support": ("Int32", "1", "1"),
    }
    aps_seen = set()
    for item in aps_cfg:
        tag = item.get("VendorTag")
        if tag in aps_overrides:
            t, c, v = aps_overrides[tag]
            item["Type"], item["Count"], item["Value"] = t, c, v
            aps_seen.add(tag)
    for tag, (t, c, v) in aps_overrides.items():
        if tag not in aps_seen:
            aps_cfg.append({"VendorTag": tag, "Type": t, "Count": c, "Value": v})
    with open(os.path.join(out_odm, "etc/camera/config/oplus_camera_aps_config"), "w", encoding="utf-8") as f:
        json.dump(aps_cfg, f, indent=2)

    # 5c. oplus_camera_config (tuned for camellia MT6833)
    with open(os.path.join(c5_cfg, "oplus_camera_config"), "r", encoding="utf-8") as f:
        oc = json.loads(f.read().replace("\r", ""), strict=False)
    oc_path = os.path.join(out_odm, "etc/camera/config/oplus_camera_config")

    overrides = {
        "com.oplus.feature.hw.manufacturer.qualcomm": ("Byte", "1", "0"),
        "com.oplus.feature.hw.manufacturer.mtk": ("Byte", "1", "1"),
        "com.oplus.qualcomm.physical.id.support": ("Byte", "1", "0"),
        "com.oplus.ultrawide.support": ("Byte", "1", "0"),
        "com.oplus.feature.wide.angle.open.default": ("Byte", "1", "0"),
        "com.oplus.feature.ultra.wide.af.support": ("Byte", "1", "0"),
        "com.oplus.feature.ai.scene.ultrawide.hint.support": ("Byte", "1", "0"),
        "com.oplus.ultra.wide.high.picturesize": ("Byte", "1", "0"),
        "com.oplus.track.focus.ultra.wide.support": ("Byte", "1", "0"),
        "com.oplus.tele.small.preview.support": ("Byte", "1", "0"),
        "com.oplus.feature.video.sat.support": ("Byte", "1", "0"),
        "com.oplus.feature.fast.video.sat.support": ("Byte", "1", "0"),
        "com.oplus.sat.use.hal": ("Byte", "1", "0"),
        "com.oplus.sat.need.set.zoomratio": ("Byte", "1", "0"),
        "com.oplus.feature.video.4k.support": ("Byte", "1", "0"),
        "com.oplus.feature.video.4k.60fps.support": ("Byte", "1", "0"),
        "com.oplus.feature.video.1080p.60fps.support": ("Byte", "1", "0"),
        "com.oplus.feature.video.720p.60fps.support": ("Byte", "1", "0"),
        "com.oplus.feature.slowvideo.1080p.support": ("Byte", "1", "0"),
        "com.oplus.feature.slow.video.support": ("Byte", "1", "1"),
        "com.oplus.feature.video.super.eis.wide.support": ("Byte", "1", "0"),
        "com.oplus.feature.video.super.eis.wide.open.default": ("Byte", "1", "0"),
        "com.oplus.feature.video.old.super.eis.wide.support": ("Byte", "1", "0"),
        "com.oplus.feature.video.hyper.lapse.ultra.wide.support": ("Byte", "1", "0"),
        "com.oplus.feature.ultra.night.video.wide.angle.support": ("Byte", "1", "0"),
        "com.oplus.feature.video.4k60fps.ultrawide.support": ("Byte", "1", "0"),
        "com.oplus.feature.front.eis.support": ("Byte", "1", "0"),
        "com.oplus.high.picturesize": ("Int32", "2", "4000x3000"),
        "com.oplus.tunning.back.portrait.normal.picturesize": ("Int32", "2", "4000x3000"),
        "com.oplus.front.night.raw.picturesize": ("Int32", "2", "3264x2448"),
        "com.oplus.portrait.mode.picture.size.1x": ("Int32", "4", "4000x3000x1440x1080"),
        "com.oplus.portrait.mode.picture.size.2x": ("Int32", "4", "4000x3000x4000x3000"),
        "com.oplus.portrait.half.body.remosaic.support": ("Byte", "1", "0"),
        "com.oplus.portrait.mode.default.logic.camera.type": ("Byte", "1", "0"),
        "com.oplus.rear.portrait.previewsize": ("Int32", "2", "1440x1080"),
        "com.oplus.feature.portrait.sat.camera.id.support": ("Byte", "1", "1"),
        "com.oplus.portrait.blur.level.enable": ("Byte", "1", "1"),
        "com.ocs.camera.ipu.frontblur.support": ("Byte", "1", "1"),
        "com.ocs.camera.ipu.meishe.filter.support": ("Byte", "1", "1"),
        "com.oplus.feature.none.sat.rear.mode": ("String", "1", "night,common,portrait,professional,video,fastvideo,slowvideo,panorama,macro,xpan"),
        "com.oplus.xpan.main.picturesize": ("Int32", "2", "4000x1792"),
        "com.oplus.mono.filter.support": ("Byte", "1", "0"),
        "com.oplus.mono.id.include.in.sat": ("Byte", "1", "0"),
        "com.oplus.long.exposure.support": ("Byte", "1", "0"),
        "com.oplus.track.focus.support": ("Byte", "1", "0"),
        "com.oplus.feature.professional.raw.support": ("Byte", "1", "0"),
        "com.oplus.zsl.capture.no.need.preview.stream": ("Byte", "1", "0"),
    }
    seen = set()
    for item in oc:
        tag = item.get("VendorTag")
        if tag in overrides:
            t, c, v = overrides[tag]
            item["Type"] = t
            item["Count"] = c
            item["Value"] = v
            seen.add(tag)
    for tag, (t, c, v) in overrides.items():
        if tag not in seen:
            oc.insert(0, {"VendorTag": tag, "Type": t, "Count": c, "Value": v})
    with open(oc_path, "w", encoding="utf-8") as f:
        json.dump(oc, f, indent=2)

    so_count = len([x for x in os.listdir(os.path.join(out_odm, "lib64")) if x.endswith(".so")])
    print(f"ODM_TREE_OK: {out_odm} ({so_count} .so libs in odm/lib64)")
    return out_odm


if __name__ == "__main__":
    build_sdk_jar()
    build_odm_tree()
