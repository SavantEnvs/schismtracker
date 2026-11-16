#!/usr/bin/env python3
"""Seeds for the unpackers and the FLAC sample loader, made from the checked-in seeds:
gzip/bzip2/xz via the standard library, zstd as a stored-block (raw) frame, and a FLAC file with one
VERBATIM frame. Neither zstd nor FLAC needs an encoder library, so this has no dependencies.
Usage: packed_seeds.py <mayhem-dir>  (reads and writes <mayhem-dir>/fuzz_load_*/testsuite)."""
import bz2, gzip, lzma, os, struct, sys


def zstd_raw(data):
    # magic, descriptor: single segment + 4-byte content size, then raw blocks (<= 128 KiB each)
    out = struct.pack("<IBI", 0xFD2FB528, 0xA0, len(data))
    chunks = [data[i : i + 0x20000] for i in range(0, len(data), 0x20000)] or [b""]
    for i, c in enumerate(chunks):
        out += struct.pack("<I", (len(c) << 3) | (i == len(chunks) - 1))[:3] + c
    return out


def crc(data, poly, bits):
    top, mask, r = 1 << (bits - 1), (1 << bits) - 1, 0
    for b in data:
        r ^= b << (bits - 8)
        for _ in range(8):
            r = ((r << 1) ^ poly) if r & top else (r << 1)
            r &= mask
    return r


def flac(rate=22050, n=64):
    samples = [((i * 1024) % 32768) - 16384 for i in range(n)]
    info = struct.pack(">HH", n, n) + bytes(6)
    info += ((rate << 44) | (0 << 41) | (15 << 36) | n).to_bytes(8, "big") + bytes(16)
    head = b"fLaC" + bytes([0x80]) + len(info).to_bytes(3, "big") + info
    # sync + fixed blocking, blocksize from 8-bit field, rate from STREAMINFO, mono 16-bit, frame 0
    fh = bytes([0xFF, 0xF8, 0x60, 0x08, 0x00, n - 1])
    fh += bytes([crc(fh, 0x07, 8)])
    frame = fh + bytes([0x02]) + b"".join(struct.pack(">h", s) for s in samples)
    frame += struct.pack(">H", crc(frame, 0x8005, 16))
    return head + frame


packers = {"gz": lambda b: gzip.compress(b, mtime=0), "bz2": bz2.compress, "xz": lzma.compress, "zst": zstd_raw}
plan = {
    "fuzz_load_song": [("seed_s3m", "gz"), ("seed_mod", "bz2"), ("seed_xm", "xz"), ("seed_it", "zst")],
    "fuzz_load_sample": [("seed_wav", "gz"), ("seed_wav16", "zst")],
    "fuzz_load_instrument": [("seed_xi", "xz"), ("seed_iti", "gz")],
}
root = sys.argv[1]
for target, items in plan.items():
    d = os.path.join(root, target, "testsuite")
    for src, ext in items:
        blob = packers[ext](open(os.path.join(d, src), "rb").read())
        open(os.path.join(d, src + "." + ext), "wb").write(blob)
        print(target, src + "." + ext, len(blob))
blob = flac()
open(os.path.join(root, "fuzz_load_sample", "testsuite", "seed_flac"), "wb").write(blob)
print("fuzz_load_sample seed_flac", len(blob))
