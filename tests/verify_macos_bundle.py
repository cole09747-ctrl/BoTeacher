"""Kiểm tra toàn diện gói ứng dụng EnglishTeachingCenter.app trên macOS ARM64.

Thực hiện trên macOS runner sau bước PyInstaller:
1. Kiểm tra cấu trúc .app và Info.plist (LSMinimumSystemVersion <= 13.0).
2. Kiểm tra kiến trúc ARM64 của file thực thi và mọi binary Mach-O bên trong .app.
3. Dùng `otool -arch arm64 -l` kiểm tra `LC_BUILD_VERSION` (minos) và
   `LC_VERSION_MIN_MACOSX` trên TOÀN BỘ binary (.dylib, .so, frameworks, executable),
   đảm bảo không có binary nào yêu cầu cao hơn macOS 13.0.
4. Dùng `nm -u` kiểm tra toàn bộ binary để đảm bảo không còn tham chiếu symbol
   C++ runtime mới như `__ZNSt3__122__libcpp_verbose_abortEPKcz`.
5. Xác minh đầy đủ Qt frameworks, Qt plugins (cocoa, multimedia, printsupport, styles),
   tài nguyên và không chứa database/backup cá nhân.
6. Chạy smoke test khởi động file thực thi đóng gói ở chế độ offscreen.
"""

import os
import plistlib
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_ALLOWED_MACOS = (13, 0, 0)
FORBIDDEN_SYMBOLS = (
    "__ZNSt3__122__libcpp_verbose_abortEPKcz",
    "__libcpp_verbose_abort",
)

MACHO_MAGICS = {
    0xFEEDFACE,
    0xCEFAEDFE,
    0xFEEDFACF,
    0xCFFAEDFE,
}


def parse_version_tuple(ver_str: str) -> tuple[int, int, int]:
    parts = [int(p) for p in ver_str.strip().split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def is_macho_file(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            head = f.read(8)
        if len(head) < 8:
            return False
        magic_be = struct.unpack_from(">I", head, 0)[0]
        magic_le = struct.unpack_from("<I", head, 0)[0]
        if magic_le in MACHO_MAGICS or magic_be in MACHO_MAGICS:
            return True
        if magic_be == 0xCAFEBABE:
            nfat = struct.unpack_from(">I", head, 4)[0]
            # Phân biệt Mach-O fat binary với Java .class
            return 1 <= nfat <= 10
    except OSError:
        return False
    return False


def run_cmd(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, check=False)


def inspect_otool_load_commands(binary_path: Path) -> list[tuple[str, str, str]]:
    """Trả về danh sách (command_type, minos, sdk) từ otool -arch arm64 -l."""
    res = run_cmd(["otool", "-arch", "arm64", "-l", str(binary_path)])
    if res.returncode != 0:
        res = run_cmd(["otool", "-l", str(binary_path)])
    if res.returncode != 0:
        raise RuntimeError(f"otool thất bại trên {binary_path}: {res.stderr.strip()}")

    results = []
    lines = res.stdout.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line == "cmd LC_BUILD_VERSION":
            minos = None
            sdk = None
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("Load command "):
                s = lines[j].strip()
                if s.startswith("minos "):
                    minos = s.split(None, 1)[1]
                elif s.startswith("sdk "):
                    sdk = s.split(None, 1)[1]
                j += 1
            results.append(("LC_BUILD_VERSION", minos or "", sdk or ""))
            i = j
            continue
        if line == "cmd LC_VERSION_MIN_MACOSX":
            ver = None
            sdk = None
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("Load command "):
                s = lines[j].strip()
                if s.startswith("version "):
                    ver = s.split(None, 1)[1]
                elif s.startswith("sdk "):
                    sdk = s.split(None, 1)[1]
                j += 1
            results.append(("LC_VERSION_MIN_MACOSX", ver or "", sdk or ""))
            i = j
            continue
        i += 1
    return results


def check_forbidden_symbols(binary_path: Path) -> list[str]:
    """Kiểm tra symbol cấm trong bảng import/undefined của Mach-O binary."""
    found = []
    res = run_cmd(["nm", "-u", "-arch", "arm64", str(binary_path)])
    text = res.stdout if res.returncode == 0 else ""
    if res.returncode != 0:
        res2 = run_cmd(["otool", "-arch", "arm64", "-Iv", str(binary_path)])
        text = res2.stdout

    for sym in FORBIDDEN_SYMBOLS:
        if sym in text:
            found.append(sym)
    return found


def verify_app_bundle(app_path: Path) -> None:
    if sys.platform != "darwin":
        raise RuntimeError("verify_macos_bundle.py chỉ chạy trên macOS.")

    if not app_path.is_dir():
        raise AssertionError(f"Không tìm thấy bundle: {app_path}")

    contents_dir = app_path / "Contents"
    exec_path = contents_dir / "MacOS" / "EnglishTeachingCenter"
    info_plist_path = contents_dir / "Info.plist"

    if not exec_path.is_file():
        raise AssertionError(f"Không tìm thấy tệp thực thi chính: {exec_path}")
    if not info_plist_path.is_file():
        raise AssertionError(f"Không tìm thấy Info.plist: {info_plist_path}")

    with info_plist_path.open("rb") as f:
        plist_data = plistlib.load(f)

    min_sys = str(plist_data.get("LSMinimumSystemVersion", ""))
    if not min_sys:
        raise AssertionError("Info.plist thiếu LSMinimumSystemVersion!")
    if parse_version_tuple(min_sys) > MAX_ALLOWED_MACOS:
        raise AssertionError(
            f"LSMinimumSystemVersion={min_sys} vượt quá 13.0!"
        )
    print(f"[PASS] Info.plist LSMinimumSystemVersion = {min_sys}")

    # Kiểm tra file cấm (database cá nhân / backups / exports)
    forbidden_bundled = []
    for p in app_path.rglob("*"):
        if p.is_symlink():
            continue
        name = p.name.lower()
        if name.endswith((".db", ".sqlite", ".sqlite3")):
            forbidden_bundled.append(str(p.relative_to(app_path)))
        if p.is_dir() and name in {"backups", "exports"}:
            forbidden_bundled.append(str(p.relative_to(app_path)))
    if forbidden_bundled:
        raise AssertionError(
            f"Phát hiện file/thư mục dữ liệu cá nhân trong .app: {forbidden_bundled}"
        )
    print("[PASS] Không có database hoặc backup cá nhân trong .app")

    # Kiểm tra tài nguyên & Qt frameworks/plugins bắt buộc
    all_rel_paths = [str(p.relative_to(app_path)).replace("\\", "/") for p in app_path.rglob("*")]
    required_patterns = [
        ("resources/app_icon.png", lambda s: s.endswith("resources/app_icon.png")),
        ("QtCore", lambda s: re.search(r"QtCore(\.framework|.*\.dylib|.*\.so)", s) is not None),
        ("QtGui", lambda s: re.search(r"QtGui(\.framework|.*\.dylib|.*\.so)", s) is not None),
        ("QtWidgets", lambda s: re.search(r"QtWidgets(\.framework|.*\.dylib|.*\.so)", s) is not None),
        ("QtPrintSupport", lambda s: re.search(r"QtPrintSupport(\.framework|.*\.dylib|.*\.so)", s) is not None),
        ("QtMultimedia", lambda s: re.search(r"QtMultimedia(\.framework|.*\.dylib|.*\.so)", s) is not None),
        ("shiboken6", lambda s: "shiboken6" in s),
        ("Qt platform cocoa (libqcocoa.dylib)", lambda s: s.endswith("platforms/libqcocoa.dylib")),
        ("Qt macOS style (libqmacstyle.dylib)", lambda s: s.endswith("styles/libqmacstyle.dylib")),
        ("Qt multimedia plugin", lambda s: "plugins/multimedia/" in s and s.endswith(".dylib")),
    ]
    for label, matcher in required_patterns:
        if not any(matcher(p) for p in all_rel_paths):
            raise AssertionError(f"Thiếu thành phần bắt buộc trong .app: {label}")
        print(f"[PASS] Đã tìm thấy thành phần: {label}")

    # Quét toàn bộ file nhị phân Mach-O trong .app
    macho_files = []
    for p in sorted(app_path.rglob("*")):
        if p.is_symlink() or not p.is_file():
            continue
        if is_macho_file(p):
            macho_files.append(p)

    if not macho_files:
        raise AssertionError("Không tìm thấy file nhị phân Mach-O nào trong .app!")

    print(f"\nĐang kiểm tra {len(macho_files)} tệp nhị phân Mach-O bằng lipo, otool -l và nm -u...")
    arch_failures = []
    minos_failures = []
    symbol_failures = []
    qtwidgets_details = []

    for mf in macho_files:
        rel = str(mf.relative_to(app_path))
        lipo_res = run_cmd(["lipo", "-archs", str(mf)])
        archs = lipo_res.stdout.strip().split() if lipo_res.returncode == 0 else []
        if "arm64" not in archs:
            arch_failures.append((rel, lipo_res.stdout.strip() or lipo_res.stderr.strip()))

        cmds = inspect_otool_load_commands(mf)
        for cmd_name, minos, sdk in cmds:
            if minos and parse_version_tuple(minos) > MAX_ALLOWED_MACOS:
                minos_failures.append((rel, cmd_name, minos, sdk))
            if "QtWidgets" in rel:
                qtwidgets_details.append((rel, cmd_name, minos, sdk, archs))

        bad_syms = check_forbidden_symbols(mf)
        if bad_syms:
            symbol_failures.append((rel, bad_syms))

    print("\n--- Chi tiết QtWidgets ---")
    for item in qtwidgets_details:
        print(f"  {item[0]} | {item[1]} | minos={item[2]} | sdk={item[3]} | archs={item[4]}")

    if arch_failures:
        raise AssertionError(f"Các binary thiếu kiến trúc arm64: {arch_failures}")
    print(f"[PASS] Toàn bộ {len(macho_files)} binary đều có kiến trúc arm64")

    if minos_failures:
        details = "\n".join(f"  - {r}: {c} minos={m} sdk={s}" for r, c, m, s in minos_failures)
        raise AssertionError(f"Phát hiện binary yêu cầu macOS > 13.0:\n{details}")
    print(f"[PASS] Toàn bộ {len(macho_files)} binary đều có minimum OS <= 13.0")

    if symbol_failures:
        details = "\n".join(f"  - {r}: {syms}" for r, syms in symbol_failures)
        raise AssertionError(f"Phát hiện binary tham chiếu symbol C++ mới không tương thích Ventura 13.0:\n{details}")
    print(f"[PASS] Không có binary nào tham chiếu __ZNSt3__122__libcpp_verbose_abortEPKcz")

    # Smoke test chạy thực thi bản đóng gói với HOME tạm và QT_QPA_PLATFORM=offscreen
    print("\n--- Smoke test khởi động tệp thực thi đóng gói (QT_QPA_PLATFORM=offscreen) ---")
    with tempfile.TemporaryDirectory() as tmp_home:
        env = os.environ.copy()
        env["HOME"] = tmp_home
        env["QT_QPA_PLATFORM"] = "offscreen"
        try:
            proc = subprocess.run(
                [str(exec_path)],
                env=env,
                capture_output=True,
                text=True,
                timeout=4,
            )
            raise AssertionError(
                f"Ứng dụng thoát sớm với mã {proc.returncode}!\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )
        except subprocess.TimeoutExpired:
            # Ứng dụng khởi tạo xong MainWindow và chạy event loop ổn định qua 4s không crash
            app_support = Path(tmp_home) / "Library" / "Application Support" / "EnglishTeachingCenter"
            db_file = app_support / "english_teaching.db"
            if not db_file.is_file():
                raise AssertionError(
                    f"Ứng dụng không tạo SQLite database tại {db_file}!"
                )
            print(f"[PASS] Tệp thực thi đóng gói khởi động ổn định và đã khởi tạo DB tại {db_file}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dist/EnglishTeachingCenter.app")
    verify_app_bundle(target)
