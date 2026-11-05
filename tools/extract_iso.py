#!/usr/bin/env python3
"""Extract ISO9660 files from a raw MODE1/2352 Saturn track. Writes files.tsv (name, lba, size)."""
import sys, os, struct
SECT = 2352
def main(binpath, outdir):
    f = open(binpath, 'rb')
    def read(lba, n=1):
        out = b''
        for i in range(n):
            f.seek((lba + i) * SECT + 16)
            out += f.read(2048)
        return out
    pvd = read(16)
    assert pvd[1:6] == b'CD001', pvd[:8]
    root = pvd[156:156+34]
    os.makedirs(outdir, exist_ok=True)
    listing = []
    def walk(lba, size, path):
        data = read(lba, (size + 2047) // 2048)
        pos = 0
        while pos < size:
            l = data[pos]
            if l == 0:
                pos = (pos // 2048 + 1) * 2048; continue
            rec = data[pos:pos+l]
            elba = struct.unpack_from('<I', rec, 2)[0]
            esize = struct.unpack_from('<I', rec, 10)[0]
            flags = rec[25]
            nl = rec[32]
            name = rec[33:33+nl]
            pos += l
            if name in (b'\0', b'\1'): continue
            name = name.decode('ascii').split(';')[0]
            p = os.path.join(path, name)
            if flags & 2:
                os.makedirs(os.path.join(outdir, p), exist_ok=True)
                walk(elba, esize, p)
            else:
                with open(os.path.join(outdir, p), 'wb') as o:
                    o.write(read(elba, (esize + 2047)//2048)[:esize])
                listing.append((p, elba, esize))
    walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '')
    # system area (IP.BIN)
    with open(os.path.join(outdir, '_IP.BIN'), 'wb') as o: o.write(read(0, 16))
    with open(os.path.join(outdir, '..', 'files.tsv'), 'w') as o:
        for p, lba, s in listing: o.write(f'{p}\t{lba}\t{s}\n')
    print(len(listing), 'files')
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
