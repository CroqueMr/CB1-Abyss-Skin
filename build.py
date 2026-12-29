#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a reproducible Kodi add-on using only upstream Piers and this tree."""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile

sys.dont_write_bytecode = True
import generate
import variant

KODI = "d686683a55d50e576dd282f53fb2bf9914931b38"
SHA256 = "3e97709c21193f75213fe5b62604be10bfb1c6fe640cc7fc18117337c99dab42"


def unpack(archive, directory):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise ValueError(f"Expected the exact Piers archive for {KODI}")
    with tarfile.open(archive, "r:gz") as source:
        for member in source:
            if not member.isfile() or not member.name.startswith(f"xbmc-{KODI}/addons/skin.estuary/"):
                continue
            path = directory.joinpath(*Path(member.name).parts[3:])
            path.parent.mkdir(parents=True, exist_ok=True)
            with source.extractfile(member) as content, path.open("wb") as target:
                shutil.copyfileobj(content, target)
    if ET.parse(directory / "addon.xml").getroot().get("id") != "skin.estuary":
        raise ValueError("Estuary not found")


def package(source, out):
    name = ET.parse(source / "addon.xml").getroot()
    if name.get("id") != variant.ID:
        raise ValueError("Check add-on ID")
    out.mkdir(parents=True, exist_ok=True)
    file = out / (variant.ID + "-" + name.get("version") + ".zip")
    with zipfile.ZipFile(file.with_suffix(".tmp"), "w", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(source.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            if path.suffix in (".xml", ".xsp"):
                ET.parse(path)
            if path.suffix == ".py":
                compile(path.read_bytes(), str(path), "exec")
            item = zipfile.ZipInfo(path.relative_to(source.parent).as_posix(), (2020, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(item, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    file.with_suffix(".tmp").replace(file)
    return file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path, default=Path("dist"), nargs="?")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        base, skin = Path(temp) / "skin.estuary", Path(temp) / variant.ID
        unpack(args.archive, base)
        generate.build(base, skin)
        print(package(skin, args.out))


if __name__ == "__main__":
    main()
