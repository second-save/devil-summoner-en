"""Minimal SH-2 interpreter for unit-testing routines from the game (no MMIO, no exceptions).
Memory: 1 MiB work RAM-H at 0x06000000 plus 1 MiB low RAM at 0x00200000."""
import struct

class SH2:
    def __init__(self):
        self.hi = bytearray(0x100000); self.lo = bytearray(0x100000); self.vdp1 = bytearray(0x80000); self.vdp2 = bytearray(0x80000)
        self.r = [0] * 16; self.pc = 0; self.pr = 0; self.t = 0; self.macl = 0; self.mach = 0; self.gbr = 0
        self.steps = 0
    def _m(self, a):
        a &= 0x0FFFFFFF  # ignore cache-through bits
        if 0x06000000 <= a < 0x06100000: return self.hi, a - 0x06000000
        if 0x00200000 <= a < 0x00300000: return self.lo, a - 0x00200000
        if 0x05C00000 <= a < 0x05C80000: return self.vdp1, a - 0x05C00000
        if 0x05E00000 <= a < 0x05E80000: return self.vdp2, a - 0x05E00000
        raise MemoryError(hex(a))
    def rb(self, a): m, o = self._m(a); return m[o]
    def rw(self, a): m, o = self._m(a); assert o % 2 == 0, hex(a); return struct.unpack_from('>H', m, o)[0]
    def rl(self, a): m, o = self._m(a); assert o % 4 == 0, hex(a); return struct.unpack_from('>I', m, o)[0]
    def wb(self, a, v): m, o = self._m(a); m[o] = v & 0xFF
    def ww(self, a, v): m, o = self._m(a); assert o % 2 == 0, hex(a); struct.pack_into('>H', m, o, v & 0xFFFF)
    def wl(self, a, v): m, o = self._m(a); assert o % 4 == 0, hex(a); struct.pack_into('>I', m, o, v & 0xFFFFFFFF)
    def load(self, a, data): m, o = self._m(a); m[o:o + len(data)] = data

    def call(self, addr, *args, sp=0x060FFF00, limit=5_000_000):
        """Call a routine; returns r0. Stops when it returns to the magic address."""
        RET = 0x060FFFF0
        self.wl(RET, 0x0009000B)  # never executed
        for i, v in enumerate(args): self.r[4 + i] = v & 0xFFFFFFFF
        self.r[15] = sp; self.pr = RET; self.pc = addr
        n = 0
        while self.pc != RET:
            self.step(); n += 1
            if n > limit: raise RuntimeError('step limit')
        self.steps += n
        return self.r[0]

    def step(self):
        pc = self.pc; op = self.rw(pc)
        target = self.exec(op, pc)
        if target is None: self.pc = pc + 2
        elif isinstance(target, tuple):   # delayed branch
            slot = self.rw(pc + 2)
            assert self.exec(slot, pc + 2) is None, 'branch in delay slot'
            self.pc = target[0]
        else: self.pc = target

    def exec(self, op, pc):
        r = self.r; n = (op >> 8) & 15; m = (op >> 4) & 15; i8 = op & 0xFF
        s8 = i8 - 256 if i8 & 0x80 else i8
        M = 0xFFFFFFFF
        sx16 = lambda v: (v & 0xFFFF) - 0x10000 if v & 0x8000 else v & 0xFFFF
        sx8 = lambda v: (v & 0xFF) - 0x100 if v & 0x80 else v & 0xFF
        s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
        hi = op >> 12; lo = op & 15
        if op == 0x0009: return None
        if op == 0x000B: return (self.pr,)
        if op == 0x0008: self.t = 0; return None
        if op == 0x0018: self.t = 1; return None
        if hi == 0:
            if lo == 4: self.wb(r[0] + r[n], r[m]); return None
            if lo == 5: self.ww(r[0] + r[n], r[m]); return None
            if lo == 6: self.wl(r[0] + r[n], r[m]); return None
            if lo == 7: self.macl = (r[n] * r[m]) & M; return None
            if lo == 0xC: r[n] = sx8(self.rb(r[0] + r[m])) & M; return None
            if lo == 0xD: r[n] = sx16(self.rw(r[0] + r[m])) & M; return None
            if lo == 0xE: r[n] = self.rl(r[0] + r[m]); return None
            if op & 0xFF == 0x1A: r[n] = self.macl; return None
            if op & 0xFF == 0x0A: r[n] = self.mach; return None
            if op & 0xFF == 0x2A: r[n] = self.pr; return None
            if op & 0xFF == 0x29: r[n] = self.t; return None
        if hi == 1: self.wl(r[n] + lo * 4, r[m]); return None
        if hi == 2:
            if lo == 0: self.wb(r[n], r[m]); return None
            if lo == 1: self.ww(r[n], r[m]); return None
            if lo == 2: self.wl(r[n], r[m]); return None
            if lo in (4, 5, 6):
                sz = 1 << (lo - 4); r[n] = (r[n] - sz) & M
                (self.wb, self.ww, self.wl)[lo - 4](r[n], r[m]); return None
            if lo == 8: self.t = int(r[n] & r[m] == 0); return None
            if lo == 9: r[n] &= r[m]; return None
            if lo == 0xA: r[n] ^= r[m]; return None
            if lo == 0xB: r[n] |= r[m]; return None
            if lo == 0xE: self.macl = (r[n] & 0xFFFF) * (r[m] & 0xFFFF); return None
            if lo == 0xF: self.macl = (sx16(r[n]) * sx16(r[m])) & M; return None
        if hi == 3:
            a, b = r[n], r[m]
            if lo == 0: self.t = int(a == b); return None
            if lo == 2: self.t = int(a >= b); return None
            if lo == 3: self.t = int(s32(a) >= s32(b)); return None
            if lo == 6: self.t = int(a > b); return None
            if lo == 7: self.t = int(s32(a) > s32(b)); return None
            if lo == 8: r[n] = (a - b) & M; return None
            if lo == 0xA: res = a - b - self.t; self.t = int(res < 0); r[n] = res & M; return None
            if lo == 0xE: res = a + b + self.t; self.t = int(res > M); r[n] = res & M; return None
            if lo == 0xC: r[n] = (a + b) & M; return None
        if hi == 4:
            x = op & 0xFF; v = r[n]
            if x == 0x00 or x == 0x20: self.t = v >> 31; r[n] = (v << 1) & M; return None
            if x == 0x01: self.t = v & 1; r[n] = v >> 1; return None
            if x == 0x21: self.t = v & 1; r[n] = (v >> 1) | (v & 0x80000000); return None
            if x == 0x08: r[n] = (v << 2) & M; return None
            if x == 0x09: r[n] = v >> 2; return None
            if x == 0x18: r[n] = (v << 8) & M; return None
            if x == 0x19: r[n] = v >> 8; return None
            if x == 0x28: r[n] = (v << 16) & M; return None
            if x == 0x29: r[n] = v >> 16; return None
            if x == 0x24: c = v >> 31; r[n] = ((v << 1) | self.t) & M; self.t = c; return None
            if x == 0x25: c = v & 1; r[n] = (v >> 1) | (self.t << 31); self.t = c; return None
            if x == 0x10: r[n] = (v - 1) & M; self.t = int(r[n] == 0); return None
            if x == 0x11: self.t = int(s32(v) >= 0); return None
            if x == 0x15: self.t = int(s32(v) > 0); return None
            if x == 0x0B: self.pr = pc + 4; return (v,)
            if x == 0x2B: return (v,)
            if x == 0x22: r[15] = (r[15] - 4) & M; self.wl(r[15], self.pr); return None
            if x == 0x26: self.pr = self.rl(r[15]); r[15] = (r[15] + 4) & M; return None
            if x == 0x2A: self.pr = v; return None
        if hi == 5: r[n] = self.rl(r[m] + lo * 4); return None
        if hi == 6:
            v = r[m]
            if lo == 0: r[n] = sx8(self.rb(v)) & M; return None
            if lo == 1: r[n] = sx16(self.rw(v)) & M; return None
            if lo == 2: r[n] = self.rl(v); return None
            if lo == 3: r[n] = v; return None
            if lo in (4, 5, 6):
                sz = 1 << (lo - 4)
                val = (self.rb, self.rw, self.rl)[lo - 4](v)
                if lo == 4: val = sx8(val) & M
                if lo == 5: val = sx16(val) & M
                if n != m: r[m] = (v + sz) & M
                r[n] = val; return None
            if lo == 7: r[n] = (~v) & M; return None
            if lo == 8: r[n] = (v & 0xFFFF0000) | ((v & 0xFF) << 8) | ((v >> 8) & 0xFF); return None
            if lo == 9: r[n] = ((v << 16) | (v >> 16)) & M; return None
            if lo == 0xB: r[n] = (-v) & M; return None
            if lo == 0xC: r[n] = v & 0xFF; return None
            if lo == 0xD: r[n] = v & 0xFFFF; return None
            if lo == 0xE: r[n] = sx8(v) & M; return None
            if lo == 0xF: r[n] = sx16(v) & M; return None
        if hi == 7: r[n] = (r[n] + s8) & M; return None
        if hi == 8:
            d4 = op & 15
            if n == 0: self.wb(r[m] + d4, r[0]); return None
            if n == 1: self.ww(r[m] + d4 * 2, r[0]); return None
            if n == 4: r[0] = sx8(self.rb(r[m] + d4)) & M; return None
            if n == 5: r[0] = sx16(self.rw(r[m] + d4 * 2)) & M; return None
            if n == 8: self.t = int(r[0] == (s8 & M)); return None
            tg = pc + 4 + s8 * 2
            if n == 9: return tg if self.t else None
            if n == 0xB: return tg if not self.t else None
            if n == 0xD: return (tg,) if self.t else (pc + 4,)
            if n == 0xF: return (tg,) if not self.t else (pc + 4,)
        if hi == 9: r[n] = sx16(self.rw(pc + 4 + i8 * 2)) & M; return None
        if hi in (0xA, 0xB):
            d = op & 0xFFF; d = d - 0x1000 if d & 0x800 else d
            if hi == 0xB: self.pr = pc + 4
            return (pc + 4 + d * 2,)
        if hi == 0xC:
            if n == 7: r[0] = ((pc & ~3) + 4 + i8 * 4) & M; return None
            if n == 8: self.t = int(r[0] & i8 == 0); return None
            if n == 9: r[0] &= i8; return None
            if n == 0xA: r[0] ^= i8; return None
            if n == 0xB: r[0] |= i8; return None
        if hi == 0xD: r[n] = self.rl(((pc & ~3) + 4 + i8 * 4)); return None
        if hi == 0xE: r[n] = s8 & M; return None
        raise NotImplementedError(f'{pc:08X}: {op:04X}')
