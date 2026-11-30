"""Record or verify SHA-256 hashes of every raw input file.

    python src/00_manifest.py write    # after downloading: writes data/MANIFEST.sha256
    python src/00_manifest.py check    # later (or on another machine): verifies the same files

The manifest holds hashes and sizes only, never data, so it is safe to commit and lets a reader
confirm they downloaded the same files as the paper.
"""
import sys, hashlib
import config as CF

MAN = CF.DATA / "MANIFEST.sha256"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def files():
    return sorted(p for p in CF.RAW.rglob("*") if p.is_file() and p.name != ".gitkeep")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "write":
        lines = [f"{sha(p)}  {p.stat().st_size}  {p.relative_to(CF.RAW).as_posix()}" for p in files()]
        MAN.write_text("\n".join(lines) + "\n")
        print(f"Wrote {len(lines)} entries to {MAN}")
    else:
        if not MAN.exists():
            raise SystemExit("No manifest yet. Run: python src/00_manifest.py write")
        want = {}
        for ln in MAN.read_text().splitlines():
            h, size, rel = ln.split("  ", 2)
            want[rel] = (h, int(size))
        bad = 0
        for rel, (h, size) in want.items():
            p = CF.RAW / rel
            if not p.exists():
                print("MISSING ", rel); bad += 1
            elif sha(p) != h:
                print("CHANGED ", rel); bad += 1
        extra = [p.relative_to(CF.RAW).as_posix() for p in files() if p.relative_to(CF.RAW).as_posix() not in want]
        for rel in extra: print("NOT IN MANIFEST", rel)
        print("Manifest OK" if not bad and not extra else f"{bad} problem file(s), {len(extra)} extra file(s)")
        sys.exit(1 if bad else 0)
