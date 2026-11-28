"""Compare first-call path lengths and file-to-length time in fresh workers."""

import argparse
import json
import math
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter


def sample():
    source, native, filenames = json.load(sys.stdin)
    sys.path.insert(0, source)
    from svgpathtools import CubicBezier, parse_path, svg2paths
    from svgpathtools import path as path_module

    if native and getattr(path_module, "_rust_cubic_speed", None) is None:
        sys.exit("Install the local Rust wheel before running the benchmark.")
    if not native:
        path_module._rust_cubic_speed = None
    parse_path("M0 0 C0 1 1 1 1 0").length()  # warm up SciPy

    start = perf_counter()
    paths = [path for name in filenames for path in svg2paths(name)[0]]
    parsed = perf_counter()
    lengths = [path.length() for path in paths]
    end = perf_counter()
    return {
        "length_ms": (end - parsed) * 1000,
        "total_ms": (end - start) * 1000,
        "lengths": lengths,
        "segments": sum(len(path) for path in paths),
        "cubics": sum(isinstance(seg, CubicBezier) for path in paths for seg in path),
    }


def benchmark():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="SVG files or directories")
    parser.add_argument("--runs", type=int, default=7, help="timed pairs after warm-up")
    parser.add_argument("--reference-root", type=Path, help="pristine upstream checkout")
    args = parser.parse_args()
    files = sorted({str(svg.resolve()) for p in args.inputs
                    for svg in (p.glob("*.svg") if p.is_dir() else [p])})
    if not files or args.runs < 1:
        parser.error("provide SVG files and at least one timed pair")

    root = Path(__file__).resolve().parents[1]
    reference = (args.reference_root or root).resolve()
    results = {False: [], True: []}
    max_error = 0.0
    for run in range(args.runs + 1):
        pair = {}
        for native in ((False, True) if run % 2 == 0 else (True, False)):
            request = [str(root if native else reference), native, files]
            output = subprocess.check_output(
                [sys.executable, __file__, "--sample"], input=json.dumps(request),
                text=True,
            )
            pair[native] = json.loads(output)
            if run:  # discard the first pair so the input files are warm
                results[native].append(pair[native])
        before, after = pair[False]["lengths"], pair[True]["lengths"]
        if len(before) != len(after):
            raise ValueError("path counts differ")
        for index, (a, b) in enumerate(zip(before, after)):
            if not math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-12):
                raise ValueError(f"path {index}: reference={a}, native={b}")
            max_error = max(max_error, abs(a - b))

    print(f"{len(files)} files, {len(before)} paths, {pair[True]['segments']} segments, "
          f"{pair[True]['cubics']} cubics; {args.runs} timed pairs")
    for key in ("length_ms", "total_ms"):
        a, b = (median(row[key] for row in results[native]) for native in (False, True))
        print(f"{key:10s}  reference {a:9.3f}   Rust {b:9.3f}   {a / b:.2f}x")
        for native, label in ((False, "reference"), (True, "Rust")):
            print(f"  {label}: " + ", ".join(f"{row[key]:.3f}" for row in results[native]))
    print(f"max absolute difference in path length: {max_error:.6g}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--sample"]:
        print(json.dumps(sample()))
    else:
        benchmark()
