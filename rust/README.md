# Rust acceleration for cubic Bézier arc length

In this branch, installing the companion wheel speeds up the first call to
`Path.length()` on SVGs containing cubic curves. SciPy's adaptive quadrature
calls the Rust speed function directly at each sample. The Python side passes
the differences between control points once per curve. SciPy controls the
integration interval, error tolerance and subdivision limit.

## Try it

Prebuilt Windows x64 wheels for both packages, installation instructions,
timing data and SHA-256 checksums are on the
[preview release page](https://github.com/xmsnmo444/svgpathtools/releases/tag/rust-v0.1.0-alpha.1).

From the repository root, with Python and Cargo available, run

```sh
python -m pip install . ./rust
python -c "from svgpathtools import parse_path; print(parse_path('M0 0 C0 1 1 1 1 0').length())"
```

The example prints `2.0`. In a clean environment, installing the Python project with
`python -m pip install .` selects the original implementation. Either
installation uses the same public API. Subsequent full-length queries on the
same path use the existing cache.

## Windows measurements

Median wall time for nine pairs of runs on a Ryzen 5 5600, Windows 11 x64,
CPython 3.12.10, SciPy 1.18.1, NumPy 2.5.5 and Rust 1.100.0 in release mode.
The reference checkout was upstream commit `15b500ef3dc23336b114f40fb18d957483d3968f`.

| Workload | Reference | Rust | Speedup |
| --- | ---: | ---: | ---: |
| 495 brand icons, first length calculation on parsed paths | 414.6 ms | 162.8 ms | 2.55× |
| Same icons, from opening the SVGs to all path lengths | 634.8 ms | 381.1 ms | 1.67× |
| Bundled `offset_curves.svg`, from file to lengths | 320.8 ms | 320.0 ms | 1.00× |

The icons contain 13,557 cubic curves among 24,169 segments. The bundled
drawing contains three cubics among 149,853 segments. All 648 path lengths
matched the reference exactly on this machine. Timings include Python-to-native
argument setup. Each worker uses fresh path objects, warms up SciPy before the
timer, and reads from a warm filesystem cache. Startup and imports are outside
the timer.

## Reproduce the comparison

The corpus is the `svgs/brands` directory of Font Awesome Free 6.7.2. From the
repository root, the following commands obtain the published corpus, check out
the reference and run both workloads. They require npm, tar and Git.

```sh
npm pack @fortawesome/fontawesome-free@6.7.2 --pack-destination ..
tar -xf ../fortawesome-fontawesome-free-6.7.2.tgz -C .. package/svgs/brands
git worktree add --detach ../svgpathtools-reference 15b500ef3dc23336b114f40fb18d957483d3968f
python rust/benchmark.py --runs 9 --reference-root ../svgpathtools-reference ../package/svgs/brands
python rust/benchmark.py --runs 9 --reference-root ../svgpathtools-reference offset_curves.svg
```

The benchmark alternates backend order, discards one warm-up pair and checks
each path length in every pair. It reports the maximum absolute difference and
the individual timings. The corpus comes from [Font Awesome Free](https://github.com/FortAwesome/Font-Awesome/releases/tag/6.7.2).
