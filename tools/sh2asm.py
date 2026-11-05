"""Tiny two-pass SH-2 assembler (big-endian) for hand-written patches.

Usage:
    a = Asm(0x0602BCC0)
    a.label('loop'); a.op('add #1,r4'); a.op('bf loop'); a.ldl('r1', 0x06062598) ...
    a.pool()            # flush literal pool (also done by assemble())
    code = a.assemble()
Supported syntax mirrors sh2dis.py output. Labels may be used as branch targets, in
`ldl rN,label` (32-bit address), `mova label,r0` and `.long label`.
"""
import re, struct

R = lambda s: int(s.strip().lower().lstrip('r'))

class Asm:
    def __init__(self, org):
        self.org = org; self.items = []; self.labels = {}; self.pending = []  # literal pool entries
    def label(self, name): self.items.append(('label', name))
    def op(self, text): self.items.append(('op', text.strip()))
    def ops(self, block):
        for line in block.strip().splitlines():
            line = line.split(';')[0].strip()
            if not line: continue
            if line.endswith(':'): self.label(line[:-1])
            else: self.op(line)
    def ldl(self, reg, value):
        """mov.l @(pool),reg with a pooled 32-bit constant or label."""
        self.items.append(('ldl', reg, value))
    def ldw(self, reg, value):
        self.items.append(('ldw', reg, value))
    def word(self, v): self.items.append(('word', v))
    def long(self, v): self.items.append(('long', v))
    def bytes_(self, b): self.items.append(('bytes', bytes(b)))
    def align(self, n): self.items.append(('align', n))
    def pool(self): self.items.append(('pool',))

    def assemble(self):
        if not self.items or self.items[-1] != ('pool',): self.pool()
        for _ in range(3):  # iterate until label addresses are stable
            out = self._emit()
        return out

    def _emit(self):
        buf = bytearray(); fix = []
        pc = lambda: self.org + len(buf)
        lits = []   # (kind, reg-free entry) awaiting pool: (pos, size, value)
        newlabels = {}
        def val(v):
            if isinstance(v, str): return self.labels.get(v, 0)
            return v
        for it in self.items:
            k = it[0]
            if k == 'label': newlabels[it[1]] = pc()
            elif k == 'op': buf += struct.pack('>H', self.enc(it[1], pc()))
            elif k == 'ldl': lits.append(('l', len(buf), R(it[1]), it[2])); buf += b'\0\0'
            elif k == 'ldw': lits.append(('w', len(buf), R(it[1]), it[2])); buf += b'\0\0'
            elif k == 'word': buf += struct.pack('>H', val(it[1]) & 0xFFFF)
            elif k == 'long':
                while len(buf) % 4: buf += b'\x00\x09'
                buf += struct.pack('>I', val(it[1]) & 0xFFFFFFFF)
            elif k == 'bytes': buf += it[1]
            elif k == 'align':
                while (self.org + len(buf)) % it[1]: buf += b'\0'
            elif k == 'pool':
                words = [l for l in lits if l[0] == 'w']; longs = [l for l in lits if l[0] == 'l']
                wseen = {}
                for kind, pos, reg, v in words:
                    v = val(v) & 0xFFFF
                    if v not in wseen: wseen[v] = pc(); buf += struct.pack('>H', v)
                    a = wseen[v]; disp = (a - (self.org + pos + 4)) // 2
                    assert 0 <= disp < 256, ('mov.w pool too far', hex(self.org + pos))
                    struct.pack_into('>H', buf, pos, 0x9000 | reg << 8 | disp)
                while len(buf) % 4: buf += b'\0\0'
                lseen = {}
                for kind, pos, reg, v in longs:
                    vv = val(v) & 0xFFFFFFFF
                    if vv not in lseen: lseen[vv] = pc(); buf += struct.pack('>I', vv)
                    a = lseen[vv]; disp = (a - ((self.org + pos) & ~3) - 4) // 4
                    assert 0 <= disp < 256, ('mov.l pool too far', hex(self.org + pos))
                    struct.pack_into('>H', buf, pos, 0xD000 | reg << 8 | disp)
                lits = []
        self.labels = newlabels
        return bytes(buf)

    def target(self, s, pc):
        s = s.strip()
        if s in self.labels: return self.labels[s]
        if re.fullmatch(r'(0x)?[0-9a-fA-F]{6,8}', s): return int(s, 16)
        return pc + 4  # unresolved in first pass

    def enc(self, t, pc):
        t = re.sub(r'\s+', ' ', t.lower())
        m, a = (t.split(' ', 1) + [''])[:2]
        a = a.replace(' ', '')
        def imm(s): return int(s.lstrip('#'), 0)
        fixed = {'nop': 0x0009, 'rts': 0x000B, 'clrt': 0x0008, 'sett': 0x0018}
        if m in fixed: return fixed[m]
        if m in ('bra', 'bsr'):
            d = (self.target(a, pc) - pc - 4) // 2
            assert -2048 <= d < 2048, t
            return (0xA000 if m == 'bra' else 0xB000) | (d & 0xFFF)
        if m in ('bt', 'bf', 'bt/s', 'bf/s'):
            d = (self.target(a, pc) - pc - 4) // 2
            assert -128 <= d < 128, ('branch too far', t, hex(pc))
            return {'bt': 0x8900, 'bf': 0x8B00, 'bt/s': 0x8D00, 'bf/s': 0x8F00}[m] | (d & 0xFF)
        if m == 'mova':
            lab = a.split(',')[0]
            tg = self.labels[lab] if lab in self.labels else (pc & ~3) + 4
            d = (tg - ((pc & ~3) + 4)) // 4
            assert 0 <= d < 256 and tg % 4 == 0, t
            return 0xC700 | d
        ops = a.split(',')
        # one-register forms
        one = {'shll': 0x4000, 'shlr': 0x4001, 'shll2': 0x4008, 'shlr2': 0x4009, 'shll8': 0x4018,
               'shlr8': 0x4019, 'shll16': 0x4028, 'shlr16': 0x4029, 'shar': 0x4021, 'shal': 0x4020,
               'dt': 0x4010, 'cmp/pz': 0x4011, 'cmp/pl': 0x4015, 'movt': 0x0029}
        if m in one: return one[m] | R(ops[0]) << 8
        if m == 'jsr': return 0x400B | R(a.strip('@')) << 8
        if m == 'jmp': return 0x402B | R(a.strip('@')) << 8
        if m == 'sts' and ops[0] == 'macl': return 0x001A | R(ops[1]) << 8
        if m == 'sts.l' and a == 'pr,@-r15': return 0x4F22
        if m == 'lds.l' and a == '@r15+,pr': return 0x4F26
        two = {'add': 0x300C, 'sub': 0x3008, 'and': 0x2009, 'or': 0x200B, 'xor': 0x200A, 'tst': 0x2008,
               'cmp/eq': 0x3000, 'cmp/hs': 0x3002, 'cmp/ge': 0x3003, 'cmp/hi': 0x3006, 'cmp/gt': 0x3007,
               'mulu.w': 0x200E, 'muls.w': 0x200F, 'mul.l': 0x0007, 'neg': 0x600B, 'not': 0x6007,
               'extu.b': 0x600C, 'extu.w': 0x600D, 'exts.b': 0x600E, 'exts.w': 0x600F, 'swap.b': 0x6008,
               'swap.w': 0x6009}
        if m in two and not ops[0].startswith('#'):
            return two[m] | R(ops[1]) << 8 | R(ops[0]) << 4
        if m == 'add': return 0x7000 | R(ops[1]) << 8 | (imm(ops[0]) & 0xFF)
        if m == 'cmp/eq': assert ops[1] == 'r0'; return 0x8800 | (imm(ops[0]) & 0xFF)
        if m in ('and', 'or', 'tst', 'xor'):
            assert ops[1] == 'r0'
            return {'tst': 0xC800, 'and': 0xC900, 'xor': 0xCA00, 'or': 0xCB00}[m] | (imm(ops[0]) & 0xFF)
        if m == 'mov':
            if ops[0].startswith('#'): return 0xE000 | R(ops[1]) << 8 | (imm(ops[0]) & 0xFF)
            return 0x6003 | R(ops[1]) << 8 | R(ops[0]) << 4
        if m.startswith('mov.'):
            sz = {'b': 0, 'w': 1, 'l': 2}[m[4]]
            s, d = ops[0], ','.join(ops[1:])
            if s.startswith('@(') and s.endswith(')') is False:  # rejoin "@(disp,rm)"
                pass
            mm = re.fullmatch(r'@\((\w+),(r\d+)\),(r\d+)', a)
            if mm:  # @(disp,Rm),Rn  or @(r0,Rm),Rn
                x, rm, rn = mm.groups()
                if x == 'r0': return 0x000C | sz | R(rn) << 8 | R(rm) << 4
                disp = int(x, 0)
                if sz == 2: return 0x5000 | R(rn) << 8 | R(rm) << 4 | disp // 4
                assert rn == 'r0'; return (0x8400 if sz == 0 else 0x8500) | R(rm) << 4 | disp >> sz
            mm = re.fullmatch(r'(r\d+),@\((\w+),(r\d+)\)', a)
            if mm:
                rm, x, rn = mm.groups()
                if x == 'r0': return 0x0004 | sz | R(rn) << 8 | R(rm) << 4
                disp = int(x, 0)
                if sz == 2: return 0x1000 | R(rn) << 8 | R(rm) << 4 | disp // 4
                assert rm == 'r0'; return (0x8000 if sz == 0 else 0x8100) | R(rn) << 4 | disp >> sz
            mm = re.fullmatch(r'@(r\d+)(\+?),(r\d+)', a)
            if mm:
                rm, inc, rn = mm.groups()
                return (0x6004 if inc else 0x6000) | sz | R(rn) << 8 | R(rm) << 4
            mm = re.fullmatch(r'(r\d+),@(-?)(r\d+)', a)
            if mm:
                rm, dec, rn = mm.groups()
                return (0x2004 if dec else 0x2000) | sz | R(rn) << 8 | R(rm) << 4
        raise ValueError('cannot assemble: ' + t)
