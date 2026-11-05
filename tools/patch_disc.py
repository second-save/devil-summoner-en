#!/usr/bin/env python3
"""Write modified files into a copy of the raw MODE1/2352 track, regenerating EDC/ECC.
usage: patch_disc.py original_track1.bin patched_track1.bin files.tsv  NAME=path [NAME=path ...]
A file may grow only up to its allocated sectors (ceil(size/2048)); the ISO9660 size field is
updated when the size changes. Never modifies the original image."""
import sys, struct, shutil, os
SECT = 2352
# --- EDC / ECC (ECMA-130) ---
EDC = []
for i in range(256):
    e = i
    for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC.append(e)
F = [0]*256; B = [0]*256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0); F[i] = j & 0xFF; B[i ^ j & 0xFF] = i
def edc(data):
    e = 0
    for b in data: e = EDC[(e ^ b) & 0xFF] ^ (e >> 8)
    return e
def ecc_block(sec, major, minor, mmul, minc, dest):
    size = major * minor
    for ma in range(major):
        idx = (ma >> 1) * mmul + (ma & 1); a = b = 0
        for mi in range(minor):
            t = sec[12 + idx]; idx += minc
            if idx >= size: idx -= size
            a ^= t; b ^= t; a = F[a]
        a = B[F[a] ^ b]
        sec[dest + ma] = a; sec[dest + ma + major] = a ^ b
def fix_sector(sec):
    struct.pack_into('<I', sec, 0x810, edc(sec[0:0x810]))
    sec[0x814:0x81C] = bytes(8)
    ecc_block(sec, 86, 24, 2, 86, 0x81C)   # P
    ecc_block(sec, 52, 43, 86, 88, 0x8C8)  # Q
def find_record(f, name):
    """Locate the ISO9660 directory record of `name` (e.g. 'COMBDATA/TLK_BOY.EVE'): (lba, offset)."""
    def read(lba, n=1):
        out = b''
        for i in range(n): f.seek((lba + i) * SECT + 16); out += f.read(2048)
        return out
    pvd = read(16); lba = struct.unpack_from('<I', pvd, 158)[0]; size = struct.unpack_from('<I', pvd, 166)[0]
    parts = name.split('/')
    for depth, part in enumerate(parts):
        data = read(lba, (size + 2047) // 2048); pos = 0; hit = None
        while pos < size:
            l = data[pos]
            if l == 0: pos = (pos // 2048 + 1) * 2048; continue
            nm = data[pos + 33:pos + 33 + data[pos + 32]].decode('latin1').split(';')[0]
            if nm == part: hit = pos; break
            pos += l
        if hit is None: raise KeyError(name)
        if depth == len(parts) - 1: return lba + hit // 2048, hit % 2048
        lba = struct.unpack_from('<I', data, hit + 2)[0]; size = struct.unpack_from('<I', data, hit + 10)[0]

def set_size(f, name, new_size):
    lba, off = find_record(f, name)
    f.seek(lba * SECT); sec = bytearray(f.read(SECT))
    struct.pack_into('<I', sec, 16 + off + 10, new_size); struct.pack_into('>I', sec, 16 + off + 14, new_size)
    fix_sector(sec); f.seek(lba * SECT); f.write(sec)

def main():
    src, dst, tsv = sys.argv[1:4]
    table = {}
    for line in open(tsv):
        p, lba, size = line.rstrip('\n').split('\t'); table[p] = (int(lba), int(size))
    if os.path.abspath(src) == os.path.abspath(dst): sys.exit('refusing to overwrite the original image')
    shutil.copyfile(src, dst)
    f = open(dst, 'r+b')
    for arg in sys.argv[4:]:
        name, path = arg.split('=', 1)
        lba, size = table[name]
        data = open(path, 'rb').read()
        alloc = (size + 2047) // 2048
        if (len(data) + 2047) // 2048 > alloc: sys.exit(f'{name}: {len(data)} bytes exceeds {alloc} allocated sectors')
        data += bytes(alloc*2048 - len(data))
        for k in range(alloc):
            f.seek((lba + k) * SECT); sec = bytearray(f.read(SECT))
            sec[16:16+2048] = data[k*2048:(k+1)*2048]; fix_sector(sec)
            f.seek((lba + k) * SECT); f.write(sec)
        print(f'{name}: wrote {alloc} sectors at LBA {lba}')
        if os.path.getsize(path) != size:
            set_size(f, name, os.path.getsize(path))
            print(f'  directory size updated {size} -> {os.path.getsize(path)}')
if __name__ == '__main__': main()
