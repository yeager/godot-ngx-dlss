# Harbortown engine work

This development branch starts at upstream Godot 4.8 RC 2, commit
`5ba7e0ac415f3c73859c42241a0c4c174f7d29a1`. The existing DLSS branches in
this fork are preserved. This branch does not yet merge their changes.
All game-engine development stays in the yeager fork; no upstream pull requests
are part of this work.

## First correction: perspective occlusion far plane

The perspective occlusion ray generator used a radial far limit for a
camera-space far plane. Objects near a screen corner could disappear even
with no occluder in front of them. Convert the far limit by the ray's forward
dot product, as the near limit already does. Orthographic rays are unchanged.

The corrected source matches the separately compiled local RC2 runtime used
for the project's verification. A two-box probe passes on Compatibility,
Forward+ and Mobile, and a 20-case camera matrix passes. The previously missing
villa roof is restored. Enabling corrected occlusion in four local driving
captures reduced median frame intervals from about 84 ms to 64–67 ms. That is
still slow and is not a Windows RTX result or proof that the engine work is done.

## Reproduce the regression

The asset-free diagnostic project is in `misc/harbortown`. Run a stock RC2
runtime with:

```sh
godot-4.8 --headless --editor --path misc/harbortown --import
godot-4.8 --path misc/harbortown --script res://occlusion_far_plane_probe.gd -- --expect-rc2-bug
```

Run the corrected runtime with `--expect-fixed` instead. A graphical renderer
is required. Each test checks the corner object, a nearer control object and
an orthographic view; it uses no game assets or player saves.

The local runtime build used SCons 4.11.1:

```sh
BUILD_NAME=occlusion_test GODOT_VERSION_STATUS=rc2 scons platform=linuxbsd target=template_debug disable_path_overrides=no debug_symbols=no lto=none -j4
```

This target builds a test runtime, not the editor. An editor build needs
`target=editor`. Installed editors and released export templates have not
been replaced by this branch.

## Performance work still required

- Profile rendering submission and dirty-instance/BVH updates under real driving.
- Preserve scene appearance while reducing draw calls and repeated state changes.
- Complete light-budget, emergency-light and weather checks. The global OpenGL
  light cap is separate from the per-object cap. Raising it from 32 to 64 fixed
  a parking-night discrepancy but added light passes; it is not itself a speed fix.
- Resolve the remaining small occlusion image differences and measure memory.
- Build and verify Windows/NVIDIA as well as Linux before adopting game defaults.

Verification details and limitations are tracked in the
[game review](https://github.com/yeager/harbortownrollabout/blob/main/docs/test-reviews/godot-occlusion-far-plane-fixed-20261212.md)
and [native profiling report](https://github.com/yeager/harbortownrollabout/blob/main/docs/test-reviews/native-render-cost-20261212.md).


## Matched desktop builds for the game

The dedicated `Harbortown engine builds` workflow builds the Linux editor and
matched Linux/Windows/macOS debug and release templates. Engine prerelease tags
start with `harbortown-4.8-rc2-`. The first build uses engine status
`rc2_harbortown1`, so its templates do not overwrite official RC2 templates.
Artifacts contain source metadata and SHA-256 checksums. The game must pin the
published revision and asset hashes before switching its local editor or CI.
No automatic upstream PR is configured or requested.
