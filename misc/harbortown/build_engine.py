#!/usr/bin/env python3
"""Build desktop artifacts for the pinned Harbortown engine workflow."""
import os
from pathlib import Path
import shutil
import subprocess

platform = os.environ["ENGINE_PLATFORM"]
target = os.environ["ENGINE_TARGET"]
assert platform in {"linuxbsd", "windows", "macos"}
assert target in {"editor", "template_release", "template_debug"}
out = Path("harbortown-build")
out.mkdir(exist_ok=True)
mode = target.removeprefix("template_")
for arch in (["x86_64", "arm64"] if platform == "macos" else ["x86_64"]):
    command = ["scons", f"platform={platform}", f"target={target}", f"arch={arch}",
               "debug_symbols=no", "lto=none", "-j2"]
    if target != "template_release":
        command.append("disable_path_overrides=no")
    if platform == "macos" and arch == "x86_64":
        command.append("metal=no")
    subprocess.run(command, check=True)
    suffix = ".exe" if platform == "windows" else ""
    binary = Path("bin") / f"godot.{platform}.{target}.{arch}{suffix}"
    assert binary.is_file(), binary
    if target == "editor":
        destination = "godot-harbortown-linux.x86_64"
    elif platform == "windows":
        destination = f"windows_{mode}_x86_64.exe"
    elif platform == "linuxbsd":
        destination = f"linux_{mode}.x86_64"
    else:
        destination = f"godot_macos_{mode}.{arch}"
    shutil.copy2(binary, out / destination)
    if platform == "windows":
        console = binary.with_name(binary.stem + ".console.exe")
        if console.exists():
            shutil.copy2(console, out / f"windows_{mode}_x86_64.console.exe")
    if platform != "macos" or arch == "arm64":
        run = subprocess.run([str(binary.resolve()), "--headless", "--version"],
                             check=True, capture_output=True, text=True)
        print(run.stdout)
        assert "4.8.rc2_harbortown1.harbortown" in run.stdout
if platform == "windows":
    for dll in Path("bin").rglob("*.dll"):
        name = dll.name if ".x86_64." in dll.name else dll.stem + ".x86_64.dll"
        shutil.copy2(dll, out / name)
