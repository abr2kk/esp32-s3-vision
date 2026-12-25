"""Prepare a local, hash-checked source tree. Never opens a serial port."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request

BASE = Path(__file__).resolve().parent
WORK = BASE / "work"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare(key, entry):
    dest = WORK / key
    stamp = dest / ".extracted"
    expected = entry["sha256"]
    archive = WORK / ("idftgz.pkg" if key == "idf" else key.replace("/", "_") + ".pkg")
    if not archive.exists() or digest(archive) != expected:
        print("Downloading", key, flush=True)
        part = archive.with_suffix(".pending")
        with urllib.request.urlopen(entry["url"], timeout=120) as response, part.open("wb") as out:
            shutil.copyfileobj(response, out)
        if digest(part) != expected:
            raise ValueError(f"SHA-256 mismatch: {key}")
        part.replace(archive)
    if stamp.exists() and stamp.read_text() == expected:
        return
    print("Extracting", key, flush=True)
    dest.mkdir(parents=True, exist_ok=True)
    flags = [] if "components-file.espressif.com/" in entry["url"] else ["--strip-components=1"]
    subprocess.run(["tar.exe", "-xf", str(archive), "-C", str(dest), *flags], check=True)
    stamp.write_text(expected)


def patch(path, old, new):
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    if text.count(old) != 1:
        raise ValueError(f"Patch mismatch: {path}")
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    WORK.mkdir(exist_ok=True)
    for key, entry in json.loads((BASE / "sources.json").read_text()).items():
        prepare(key, entry)
    (WORK / "idf/version.txt").write_text("v5.5.4\n", encoding="ascii")
    # Component manager is disabled. Declare the managed JPEG dependency explicitly.
    patch(WORK / "components/esp32-camera/CMakeLists.txt",
          "set(req driver)", "set(req driver espressif__esp_jpeg)")
    patch(WORK / "micropython-1.29.0/ports/esp32/esp32_common.cmake",
          "list(APPEND IDF_COMPONENTS\n    app_update",
          "list(APPEND IDF_COMPONENTS\n    espressif__tinyusb espressif__mdns esp32-camera\n    app_update")
    port = WORK / "micropython-1.29.0/ports/esp32"
    # The camera component requires uncompressed error strings.
    patch(port / "esp32_common.cmake", "set(MICROPY_ROM_TEXT_COMPRESSION ON)",
          "set(MICROPY_ROM_TEXT_COMPRESSION OFF)")
    patch(port / "boards/sdkconfig.base", "CONFIG_XTAL_FREQ_AUTO=y", "CONFIG_XTAL_FREQ_40=y")
    # Release archives have no git metadata. Only run the git check in a checkout.
    patch(port / "CMakeLists.txt", 'message("Checking lockfile contents...")',
          'if(NOT EXISTS "${CMAKE_CURRENT_LIST_DIR}/../../.git")\n    return()\nendif()\n'
          'message("Checking lockfile contents...")')
    # Replace long cmd.exe lines and the POSIX cat/sed/touch pipeline.
    rules = WORK / "micropython-1.29.0/py/mkrules.cmake"
    text = rules.read_text(encoding="utf-8")
    if "include(${MICROPY_BOARD_DIR}/../qstr.cmake)" not in text:
        start = text.index("add_custom_command(\n    OUTPUT ${MICROPY_QSTRDEFS_LAST}")
        text = text[:start] + "include(${MICROPY_BOARD_DIR}/../qstr.cmake)\n" + text[start:]
        for marker, replacement in [
            ("COMMAND ${Python3_EXECUTABLE} ${MICROPY_PY_DIR}/makeqstrdefs.py pp ",
             "pp ${CMAKE_C_COMPILER} ${MICROPY_GENHDR_DIR} ${MICROPY_PY_DIR}/makeqstrdefs.py"),
            ("COMMAND cat ${MICROPY_QSTRDEFS_PY}",
             "header ${CMAKE_C_COMPILER} ${MICROPY_GENHDR_DIR} ${MICROPY_QSTRDEFS_PREPROCESSED} "
             "${MICROPY_QSTRDEFS_PY} ${MICROPY_QSTRDEFS_PORT} ${MICROPY_QSTRDEFS_COLLECTED}"),
        ]:
            start = text.index(marker)
            text = text[:start] + "COMMAND ${QSTR_RUN} " + replacement + text[text.index("\n", start):]
        text = text.replace("COMMAND touch ", "COMMAND ${CMAKE_COMMAND} -E touch ")
        text = text.replace("DEPENDS ${MICROPY_MPVERSION}", "DEPENDS ${MICROPY_MPVERSION} ${QSTR_HELPER} "
                            "${MICROPY_GENHDR_DIR}/cpp.flags ${MICROPY_GENHDR_DIR}/cpp.sources")
        rules.write_text(text, encoding="utf-8", newline="\n")
