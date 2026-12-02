#!/usr/bin/env python3
"""pyghidra helper for the SH-2 program files (needs .venv with pyghidra; GHIDRA_INSTALL_DIR set).
Each file is imported once into work/ghidra/<FILE> (raw binary, SH-2 BE, loaded at its base) and analysed.
  .venv/bin/python tools/gh.py FILE dec ADDR..        decompile the function containing ADDR
  .venv/bin/python tools/gh.py FILE refs ADDR..       code that references ADDR (incl. literal-pool loads)
  .venv/bin/python tools/gh.py FILE func ADDR..       function entry containing ADDR
  .venv/bin/python tools/gh.py FILE callargs ADDR      every call to function ADDR with its constant arguments
Base defaults to 0x06020000 (overlays); A.BIN 0x06004000, MSGR.COF 0x06060000; override with --base."""
import os, sys, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('GHIDRA_INSTALL_DIR', '/opt/homebrew/opt/ghidra/libexec')
BASES = {'A.BIN': 0x06004000, 'MSGR.COF': 0x06060000}

def fold(c, src, base):
    """Ghidra keeps SH-2 literal-pool loads as PTR_x/DAT_x reads: substitute the 32-bit pool value."""
    import re, struct
    d = open(src, 'rb').read()
    def val(a):
        o = int(a, 16) - base
        return struct.unpack_from('>I', d, o)[0] if 0 <= o <= len(d) - 4 and o % 2 == 0 else None
    c = re.sub(r'\(\*\(code \*\)PTR_\w+?_([0-9a-f]{8})\)', lambda m: f'FUN_{val(m[1]):08x}' if val(m[1]) is not None else m[0], c)
    c = re.sub(r'\bPTR_\w+?_([0-9a-f]{8})\b', lambda m: f'0x{val(m[1]):08x}' if val(m[1]) is not None else m[0], c)
    def dat(m):
        v = val(m[1])
        if v is None or int(m[1], 16) % 4: return m[0]
        return f'0x{v:08x}' if v >= 0x10000 else m[0]
    return re.sub(r'\bDAT_([0-9a-f]{8})\b', dat, c)

def callargs(api, prog, target, src, base):
    """Decompile every caller of `target`; print each CALL's arguments (constants, or ? when computed).
    Pool constants come through as values because the image is marked read-only."""
    import struct
    from ghidra.app.decompiler import DecompInterface
    from ghidra.util.task import ConsoleTaskMonitor
    from ghidra.program.model.pcode import PcodeOp
    d = open(src, 'rb').read()
    fm, rm = prog.getFunctionManager(), prog.getReferenceManager()
    callers = set()
    for r in rm.getReferencesTo(target):
        f = fm.getFunctionContaining(r.getFromAddress())
        if f: callers.add(f)
    o = target.getOffset().to_bytes(4, 'big')   # pool entries holding the address
    for k in range(0, len(d) - 3, 2):
        if d[k:k + 4] == o:
            for r in rm.getReferencesTo(api.toAddr(base + k)):
                f = fm.getFunctionContaining(r.getFromAddress())
                if f: callers.add(f)
    di = DecompInterface(); di.openProgram(prog)
    def val(vn, depth=0):
        if vn is None: return '?'
        if vn.isConstant(): return hex(vn.getOffset())
        df = vn.getDef()
        if df is not None and depth < 4:
            if df.getOpcode() in (PcodeOp.COPY, PcodeOp.INT_ZEXT, PcodeOp.INT_SEXT, PcodeOp.CAST): return val(df.getInput(0), depth + 1)
            if df.getOpcode() == PcodeOp.LOAD:
                a = df.getInput(1)
                if a.isConstant() or (a.getDef() is None and a.isAddress()):
                    pass
                av = val(a, depth + 1)
                if av != '?':
                    off = int(av, 16) - base
                    if 0 <= off <= len(d) - 4: return hex(struct.unpack_from('>I', d, off)[0])
        if vn.isAddress():
            off = vn.getOffset() - base
            if 0 <= off <= len(d) - 4 and vn.getSize() == 4: return hex(struct.unpack_from('>I', d, off)[0])
        return '?'
    for f in sorted(callers, key=lambda f: f.getEntryPoint().getOffset()):
        hf = di.decompileFunction(f, 60, ConsoleTaskMonitor()).getHighFunction()
        if hf is None: continue
        for op in hf.getPcodeOps():
            if op.getOpcode() == PcodeOp.CALL:
                if op.getInput(0).getOffset() != target.getOffset(): continue
            elif op.getOpcode() == PcodeOp.CALLIND:
                if val(op.getInput(0)) != hex(target.getOffset()): continue
            else: continue
            args = [val(op.getInput(i)) for i in range(1, op.getNumInputs())]
            print(op.getSeqnum().getTarget(), f.getName(), ' '.join(args))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file'); ap.add_argument('cmd', choices=['dec', 'refs', 'func', 'callargs'])
    ap.add_argument('addrs', nargs='+'); ap.add_argument('--base', type=lambda x: int(x, 0))
    ap.add_argument('--src', help='path of the binary (default extracted/FILE)')
    a = ap.parse_args()
    name = os.path.basename(a.file)
    base = a.base if a.base is not None else BASES.get(name, 0x06020000)
    src = a.src or os.path.join(ROOT, 'extracted', a.file)
    import pyghidra
    pyghidra.start()
    from ghidra.app.util.importer import MessageLog
    from ghidra.program.flatapi import FlatProgramAPI
    from ghidra.app.decompiler import DecompInterface
    from ghidra.util.task import ConsoleTaskMonitor
    pdir = os.path.join(ROOT, 'work', 'ghidra'); os.makedirs(pdir, exist_ok=True)
    tag = f'{name}_{base:08X}'
    with pyghidra.open_program(src, project_location=pdir, project_name=tag, language='SuperH:BE:32:SH-2',
                               loader='ghidra.app.util.opinion.BinaryLoader', analyze=False) as api:
        prog = api.getCurrentProgram()
        mem = prog.getMemory()
        if mem.getMinAddress().getOffset() != base:
            from ghidra.program.model.address import Address
            tx = prog.startTransaction('rebase')
            mem.getBlocks()[0].setName('ram')
            prog.setImageBase(api.toAddr(base), True)
            prog.endTransaction(tx, True)
        blk = mem.getBlocks()[0]
        if blk.isWrite():  # read-only image: the decompiler then folds literal-pool loads into real addresses
            tx = prog.startTransaction('ro'); blk.setWrite(False); prog.endTransaction(tx, True)
        if not prog.getOptions('Program Information').getBoolean('Analyzed', False):
            api.analyzeAll(prog)
            tx = prog.startTransaction('mark'); prog.getOptions('Program Information').setBoolean('Analyzed', True)
            prog.endTransaction(tx, True)
        fm = prog.getFunctionManager()
        for s in a.addrs:
            ad = api.toAddr(int(s, 16))
            if a.cmd == 'callargs':
                callargs(api, prog, ad, src, base); continue
            if a.cmd in ('dec', 'func'):
                f = fm.getFunctionContaining(ad)
                if f is None:
                    api.disassemble(ad); f = api.createFunction(ad, None) or fm.getFunctionContaining(ad)
                if f is None: print(f'{s}: no function'); continue
                if a.cmd == 'func': print(s, f.getEntryPoint()); continue
                di = DecompInterface(); di.openProgram(prog)
                r = di.decompileFunction(f, 60, ConsoleTaskMonitor())
                print(f'// {f.getName()} @ {f.getEntryPoint()}'); print(fold(r.getDecompiledFunction().getC(), src, base))
            else:
                rm = prog.getReferenceManager()
                hits = [(str(r.getFromAddress()), str(r.getReferenceType())) for r in rm.getReferencesTo(ad)]
                # literal pools: 32-bit words equal to ADDR, and who loads them
                pat = int(s, 16).to_bytes(4, 'big')
                d = open(src, 'rb').read()
                for o in range(0, len(d) - 3, 2):
                    if d[o:o + 4] == pat:
                        lit = api.toAddr(base + o)
                        users = [str(r.getFromAddress()) for r in rm.getReferencesTo(lit)]
                        hits.append((f'pool {lit}', 'used by ' + ','.join(users)))
                for h in hits:
                    f = fm.getFunctionContaining(api.toAddr(h[0].split()[-1])) if not h[0].startswith('pool') else None
                    print(s, *h, f.getName() if f else '')

if __name__ == '__main__':
    main()
