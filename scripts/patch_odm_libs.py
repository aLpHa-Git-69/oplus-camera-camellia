#!/usr/bin/env python3
"""Reproducible ODM binary patches for OplusCamera MTK APS on Android 12 vendor (camellia).

1. Private libcxx.so (Android 16 /system/lib64/libc++.so -> /odm/lib64/libcxx.so):
   - Patches DT_SONAME "libc++.so\\0" -> "libcxx.so\\0" in libcxx.so
   - Patches DT_NEEDED "libc++.so\\0" -> "libcxx.so\\0" in Android 15/16 ODM libs
   This avoids VNDK v31 (Android 12) libc++.so symbol mismatches (__libcpp_verbose_abort,
   std::basic_ofstream vtables) inside the sphal linker namespace.

2. libAlgoProcess.so (from oppo/op5e8bl1 MTK Android 16):
   - Replaces two blocking `bl AServiceManager_waitForService@plt` (0x6952d0) calls in
     ISPDeviceMgr::init() with non-blocking `bl AServiceManager_checkService@plt` (0x694f90):
       * offset 0x11b7f4: 0x9415e6b7 -> 0x9415e5e7
       * offset 0x11cdbc: 0x9415e145 -> 0x9415e075
   Prevents apsRoutine from hanging forever waiting on Android 14+ MTK AIDL IISPModule/internal/1
   when running on an Android 12 vendor HAL.
"""

import glob
import os
import shutil
import struct
import sys


def patch_libc_ref(path: str) -> int:
    data = bytearray(open(path, "rb").read())
    old = b"libc++.so\x00"
    new = b"libcxx.so\x00"
    count = 0
    idx = 0
    while True:
        idx = data.find(old, idx)
        if idx == -1:
            break
        data[idx : idx + len(old)] = new
        count += 1
        idx += len(old)
    if count:
        open(path, "wb").write(data)
    return count


def patch_algoprocess_wait(path: str) -> None:
    data = bytearray(open(path, "rb").read())
    patches = [
        (0x11B7F4, 0x9415E6B7, 0x9415E5E7),
        (0x11CDBC, 0x9415E145, 0x9415E075),
    ]
    for off, expected, replacement in patches:
        cur = struct.unpack_from("<I", data, off)[0]
        if cur == replacement:
            print(f"  0x{off:x}: already patched (0x{cur:08x})")
            continue
        if cur != expected:
            raise RuntimeError(f"Unexpected instruction at 0x{off:x}: 0x{cur:08x} (expected 0x{expected:08x})")
        struct.pack_into("<I", data, off, replacement)
        print(f"  0x{off:x}: 0x{expected:08x} -> 0x{replacement:08x}")
    open(path, "wb").write(data)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <odm_lib64_dir>")
        sys.exit(1)
    odm_dir = sys.argv[1]
    libcxx = os.path.join(odm_dir, "libcxx.so")
    if not os.path.exists(libcxx) and os.path.exists("/system/lib64/libc++.so"):
        shutil.copy2("/system/lib64/libc++.so", libcxx)
    for so in sorted(glob.glob(os.path.join(odm_dir, "*.so"))):
        n = patch_libc_ref(so)
        if n:
            print(f"Patched {os.path.basename(so)}: {n} libc++.so -> libcxx.so")
    ap = os.path.join(odm_dir, "libAlgoProcess.so")
    if os.path.exists(ap):
        print("Patching libAlgoProcess.so waitForService -> checkService:")
        patch_algoprocess_wait(ap)
