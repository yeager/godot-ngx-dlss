#!/usr/bin/env python3
"""Assemble matched editor/templates and checksums from CI build artifacts."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import zipfile

source = os.environ["GITHUB_SHA"]
assert re.fullmatch(r"[0-9a-f]{40}", source)
version = "4.8.rc2_harbortown1"
inputs = Path("harbortown-build")
out = Path("harbortown-dist")
out.mkdir()
editor = inputs / "godot-harbortown-linux.x86_64"
assert editor.read_bytes()[:4] == b"\x7fELF"
editor.chmod(0o755)
with zipfile.ZipFile(out / "godot-harbortown-linux-x86_64.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    archive.write(editor, editor.name)
    archive.write("LICENSE.txt", "LICENSE.txt")
    archive.write("COPYRIGHT.txt", "COPYRIGHT.txt")
work = out / "template-work"
app = work / "macos_template.app"
shutil.copytree("misc/dist/macos_template.app", app)
(app / "Contents/MacOS").mkdir()
for mode in ("release", "debug"):
    for arch in ("x86_64", "arm64"):
        binary = inputs / f"godot_macos_{mode}.{arch}"
        assert binary.is_file()
        assert binary.read_bytes()[:4] == b"\xcf\xfa\xed\xfe"
        dest = app / "Contents/MacOS" / binary.name
        shutil.copy2(binary, dest)
        dest.chmod(0o755)
with zipfile.ZipFile(work / "macos.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for file in sorted(app.rglob("*")):
        if file.is_file():
            archive.write(file, file.relative_to(work).as_posix())
with zipfile.ZipFile(out / "godot-harbortown-export-templates.tpz", "w", zipfile.ZIP_DEFLATED) as archive:
    archive.writestr("templates/version.txt", version + "\n")
    archive.write("LICENSE.txt", "templates/LICENSE.txt")
    archive.write("COPYRIGHT.txt", "templates/COPYRIGHT.txt")
    for mode in ("release", "debug"):
        for name in (f"linux_{mode}.x86_64", f"windows_{mode}_x86_64.exe"):
            file = inputs / name
            assert file.is_file(), file
            assert file.read_bytes()[:4] == b"\x7fELF" if name.startswith("linux") else file.read_bytes()[:2] == b"MZ"
            if name.startswith("linux"):
                file.chmod(0o755)
            archive.write(file, "templates/" + name)
        console = inputs / f"windows_{mode}_x86_64.console.exe"
        if console.exists():
            archive.write(console, "templates/" + console.name)
    for dll in sorted(inputs.glob("*.dll")):
        archive.write(dll, "templates/" + dll.name)
    archive.write(work / "macos.zip", "templates/macos.zip")
shutil.rmtree(work)
for archive_path in out.iterdir():
    with zipfile.ZipFile(archive_path) as archive:
        assert all(not n.startswith("/") and ".." not in Path(n).parts for n in archive.namelist())
        assert archive.testzip() is None
manifest = {"repository": "yeager/godot-harbortown", "source_revision": source,
            "template_version": version, "assets": {}}
for file in sorted(out.iterdir()):
    manifest["assets"][file.name] = {"sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                                    "size": file.stat().st_size}
(out / "engine-build.json").write_text(json.dumps(manifest, indent=2) + "\n")
(out / "SHA256SUMS").write_text("".join(
    hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n"
    for p in sorted(out.iterdir()) if p.is_file()))
