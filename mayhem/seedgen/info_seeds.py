#!/usr/bin/env python3
"""Writes mayhem/fuzz_read_info/testsuite seeds for the formats Schism Tracker only reads info from
(fmt/{mt2,ntk,med,mf,edl,liq,ams,f2r}.c read_info): a header with the magic and a title where the
reader looks for one. The target's other seeds are copies of the three loader targets' seeds.
Run from the repo root; build.sh does not run it."""
import os
import struct

OUT = "mayhem/fuzz_read_info/testsuite"


def pad(b, n):
    return b + b"\0" * (n - len(b))


def title(t, n):
    return pad(t.encode(), n)


seeds = {}
# MadTracker 2: "MT20", title at 42 (64 bytes), at least 106 bytes
seeds["seed_mt2"] = pad(pad(b"MT20", 42) + title("mt2 seed", 64), 128)
# NoiseTrekker: "TWNNSNG2", title at 9 (15 bytes)
seeds["seed_ntk"] = pad(pad(b"TWNNSNG2", 9) + title("ntk seed", 15), 64)
# OctaMED MMD0: expdata pointer at 32; songname ptr/len at exp+44
exp = 64
name = 160
h = bytearray(256)
h[0:4] = b"MMD0"
h[32:36] = struct.pack(">I", exp)
h[exp + 44:exp + 52] = struct.pack(">II", name, 8)
h[name:name + 8] = b"medseed!"
seeds["seed_med"] = bytes(h)
# MoonFish: "MOONFISH", 25 bytes, title length byte, title
seeds["seed_mf"] = pad(b"MOONFISH" + b"\0" * 25 + bytes([7]) + b"mf seed", 64)
# EdLib: "\x00\x06\xFE\xFD" then a Huffman-packed memory dump (magic only here)
seeds["seed_edl"] = pad(b"\x00\x06\xfe\xfd", 64)
# Liquid Tracker: "Liquid Module:", title at 14 (30), artist at 44 (20), 0x1a at 64
liq = bytearray(pad(b"Liquid Module:", 128))
liq[14:44] = title("liq seed", 30)
liq[44:64] = title("liq artist", 20)
liq[64] = 0x1A
seeds["seed_liq"] = bytes(liq)
# Velvet Studio: "AMShdr\x1a", title length at 7, title
seeds["seed_ams"] = pad(b"AMShdr\x1a" + bytes([8]) + b"ams seed", 64)
# Farandole 2 linear: "F2R", title at 6 (40 bytes)
seeds["seed_f2r"] = pad(pad(b"F2R", 6) + title("f2r seed", 40), 64)

os.makedirs(OUT, exist_ok=True)
for n, d in seeds.items():
    with open(os.path.join(OUT, n), "wb") as f:
        f.write(d)
