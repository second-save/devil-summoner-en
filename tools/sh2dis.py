#!/usr/bin/env python3
"""Minimal SH-2 disassembler (big-endian). usage: sh2dis.py file base start_addr end_addr
Resolves PC-relative literals (mov.w/mov.l @(disp,PC)) and branch targets."""
import struct, sys
def dis(d, base, addr):
    off = addr - base
    op = struct.unpack_from('>H', d, off)[0]
    n = (op >> 8) & 0xF; m = (op >> 4) & 0xF; i8 = op & 0xFF; d4 = op & 0xF
    s8 = i8 - 256 if i8 & 0x80 else i8
    def lit(size):
        if size == 2: a = addr + 4 + i8*2; v = struct.unpack_from('>H', d, a-base)[0] if 0 <= a-base < len(d) else None
        else: a = (addr & ~3) + 4 + i8*4; v = struct.unpack_from('>I', d, a-base)[0] if 0 <= a-base < len(d) else None
        return a, v
    t = op >> 12
    fixed = {0x0009:'nop',0x000B:'rts',0x0008:'clrt',0x0018:'sett',0x0019:'div0u',0x002B:'rte',0x0028:'clrmac',0x001B:'sleep'}
    if op in fixed: return fixed[op]
    if t == 0:
        lo = op & 0xF; mid = (op>>4)&0xF
        if lo == 2 and mid in (0,1,2): return f'stc {["sr","gbr","vbr"][mid]},r{n}'
        if lo == 3 and mid == 0: return f'bsrf r{n}'
        if lo == 3 and mid == 2: return f'braf r{n}'
        if lo == 4: return f'mov.b r{m},@(r0,r{n})'
        if lo == 5: return f'mov.w r{m},@(r0,r{n})'
        if lo == 6: return f'mov.l r{m},@(r0,r{n})'
        if lo == 7: return f'mul.l r{m},r{n}'
        if lo == 0xA: return f'sts {["mach","macl","pr"][mid] if mid<3 else "?"},r{n}'
        if lo == 0xC: return f'mov.b @(r0,r{m}),r{n}'
        if lo == 0xD: return f'mov.w @(r0,r{m}),r{n}'
        if lo == 0xE: return f'mov.l @(r0,r{m}),r{n}'
        if lo == 0xF: return f'mac.l @r{m}+,@r{n}+'
        if op & 0xFF == 0x29: return f'movt r{n}'
    if t == 1: return f'mov.l r{m},@({d4*4},r{n})'
    if t == 2:
        names = ['mov.b r{m},@r{n}','mov.w r{m},@r{n}','mov.l r{m},@r{n}','?','mov.b r{m},@-r{n}','mov.w r{m},@-r{n}','mov.l r{m},@-r{n}','div0s r{m},r{n}','tst r{m},r{n}','and r{m},r{n}','xor r{m},r{n}','or r{m},r{n}','cmp/str r{m},r{n}','xtrct r{m},r{n}','mulu.w r{m},r{n}','muls.w r{m},r{n}']
        return names[d4].format(m=m, n=n)
    if t == 3:
        names = ['cmp/eq','?','cmp/hs','cmp/ge','div1','dmulu.l','cmp/hi','cmp/gt','sub','?','subc','subv','add','dmuls.l','addc','addv']
        return f'{names[d4]} r{m},r{n}'
    if t == 4:
        lo = op & 0xFF
        tbl = {0x00:'shll',0x01:'shlr',0x04:'rotl',0x05:'rotr',0x08:'shll2',0x09:'shlr2',0x18:'shll8',0x19:'shlr8',0x28:'shll16',0x29:'shlr16',0x10:'dt',0x11:'cmp/pz',0x15:'cmp/pl',0x20:'shal',0x21:'shar',0x24:'rotcl',0x25:'rotcr',0x0B:'jsr @',0x2B:'jmp @',0x1B:'tas.b @'}
        if lo in tbl:
            x = tbl[lo]
            return (x + f'r{n}') if x.endswith('@') else f'{x} r{n}'
        if lo == 0x22: return f'sts.l pr,@-r{n}'
        if lo == 0x26: return f'lds.l @r{n}+,pr'
        if lo == 0x2A: return f'lds r{n},pr'
        if lo == 0x0E: return f'ldc r{n},sr'
        if lo == 0x1E: return f'ldc r{n},gbr'
        if lo == 0x03: return f'stc.l sr,@-r{n}'
        if lo == 0x07: return f'ldc.l @r{n}+,sr'
        if lo == 0x12: return f'sts.l macl,@-r{n}'
        if lo == 0x16: return f'lds.l @r{n}+,macl'
        if d4 == 0xF: return f'mac.w @r{m}+,@r{n}+'
    if t == 5: return f'mov.l @({d4*4},r{m}),r{n}'
    if t == 6:
        names = ['mov.b @r{m},r{n}','mov.w @r{m},r{n}','mov.l @r{m},r{n}','mov r{m},r{n}','mov.b @r{m}+,r{n}','mov.w @r{m}+,r{n}','mov.l @r{m}+,r{n}','not r{m},r{n}','swap.b r{m},r{n}','swap.w r{m},r{n}','negc r{m},r{n}','neg r{m},r{n}','extu.b r{m},r{n}','extu.w r{m},r{n}','exts.b r{m},r{n}','exts.w r{m},r{n}']
        return names[d4].format(m=m, n=n)
    if t == 7: return f'add #{s8},r{n}'
    if t == 8:
        sub = n
        if sub == 0: return f'mov.b r0,@({d4},r{m})'
        if sub == 1: return f'mov.w r0,@({d4*2},r{m})'
        if sub == 4: return f'mov.b @({d4},r{m}),r0'
        if sub == 5: return f'mov.w @({d4*2},r{m}),r0'
        if sub == 8: return f'cmp/eq #{s8},r0'
        tgt = addr + 4 + s8*2
        if sub in (9, 0xB, 0xD, 0xF): return f'{ {9:"bt",0xB:"bf",0xD:"bt/s",0xF:"bf/s"}[sub]} {tgt:08X}'
    if t == 9:
        a, v = lit(2); return f'mov.w @({a:08X}),r{n}    ; ={v:04X}' if v is not None else f'mov.w @({a:08X}),r{n}'
    if t == 0xA or t == 0xB:
        disp = op & 0xFFF; disp = disp - 0x1000 if disp & 0x800 else disp
        return f'{"bra" if t==0xA else "bsr"} {addr+4+disp*2:08X}'
    if t == 0xC:
        sub = n
        names = {0:'mov.b r0,@({},gbr)',1:'mov.w r0,@({},gbr)',2:'mov.l r0,@({},gbr)',3:'trapa #{}',4:'mov.b @({},gbr),r0',5:'mov.w @({},gbr),r0',6:'mov.l @({},gbr),r0',8:'tst #{},r0',9:'and #{},r0',0xA:'xor #{},r0',0xB:'or #{},r0'}
        if sub == 7: return f'mova @({(addr&~3)+4+i8*4:08X}),r0'
        if sub in names: return names[sub].format(hex(i8))
    if t == 0xD:
        a, v = lit(4); return f'mov.l @({a:08X}),r{n}    ; ={v:08X}' if v is not None else f'mov.l @({a:08X}),r{n}'
    if t == 0xE: return f'mov #{s8},r{n}'
    return f'.word {op:04X}'
if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read(); base = int(sys.argv[2], 16)
    a = int(sys.argv[3], 16); e = int(sys.argv[4], 16)
    while a < e:
        op = struct.unpack_from('>H', d, a-base)[0]
        print(f'{a:08X}: {op:04X}  {dis(d, base, a)}'); a += 2
