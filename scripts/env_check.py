"""Read-only preflight. A valid CUDA driver is only the first test."""
import argparse
import ctypes as ct
from importlib import metadata
import os
from pathlib import Path
import re
import sys


def supported(version):
    # Accept stable releases, post releases and local wheel tags only.
    match = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?(?:\.post\d+)?(?:\+[\w.-]+)?", version)
    return bool(match and tuple(map(int, match.groups("0"))) >= (1, 0, 1))


def cuda_inventory():
    lib = ct.WinDLL("nvcuda.dll") if os.name == "nt" else ct.CDLL("libcuda.so.1")

    def call(name, *args):
        status = getattr(lib, name)(*args)
        if status:
            raise RuntimeError(f"{name} returned CUDA error {status}")

    call("cuInit", 0)
    count = ct.c_int()
    call("cuDeviceGetCount", ct.byref(count))
    for ordinal in range(count.value):
        device, size = ct.c_int(), ct.c_size_t()
        name = ct.create_string_buffer(256)
        call("cuDeviceGet", ct.byref(device), ordinal)
        call("cuDeviceGetName", name, len(name), device)
        call("cuDeviceTotalMem_v2", ct.byref(size), device)
        yield ordinal, name.value.decode(errors="replace"), size.value // (1 << 20)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="additional project, input or output paths")
    parser.add_argument("--device", type=int, default=0, help="visible CUDA ordinal")
    parser.add_argument("--min-mib", type=int, default=11000, help="total memory threshold")
    args = parser.parse_args()
    if args.min_mib <= 0 or args.device < 0:
        parser.error("invalid threshold or ordinal")
    failures = []
    print("Python", sys.version.split()[0])
    if not (3, 10) <= sys.version_info[:2] < (3, 15):
        failures.append("outside baseline Python 3.10-3.14")
    paths = [os.getcwd(), sys.prefix, sys.base_prefix, __file__, *args.paths]
    for path in dict.fromkeys(os.path.abspath(p) for p in paths):
        if not path.isascii():
            print("WARN non-ASCII path", ascii(path))
        if not Path(path).exists():
            print("WARN missing path", ascii(path))
    try:
        version = metadata.version("pyuipc")
        print("pyuipc", version)
        if not supported(version):
            failures.append("need stable pyuipc >= 1.0.1")
        else:
            import uipc.core as core
            print("uipc.core binding", core.Engine.__name__)
    except Exception as error:
        failures.append(f"pyuipc lookup/import failed: {error!a}")
    try:
        devices = list(cuda_inventory())
        for ordinal, name, mib in devices:
            print(f"CUDA {ordinal} {name} total {mib} MiB")
        if args.device >= len(devices):
            failures.append("selected CUDA device unavailable")
        elif devices[args.device][2] < args.min_mib:
            failures.append("selected device below total memory threshold")
    except Exception as error:
        failures.append(f"CUDA driver check failed: {error!a}")
    for message in failures:
        print("FAIL", message, file=sys.stderr)
    if not failures:
        print("PASS preflight only. Check free VRAM and run a contact step separately.")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
