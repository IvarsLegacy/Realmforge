"""Minimal SSE BSA (v105) reader with pure-python LZ4 frame decoder."""
import struct, sys, os
def lz4_block(src, out):
    i = 0; n = len(src)
    while i < n:
        tok = src[i]; i += 1
        l = tok >> 4
        if l == 15:
            while True:
                b = src[i]; i += 1; l += b
                if b != 255: break
        out += src[i:i+l]; i += l
        if i >= n: break
        off = src[i] | (src[i+1] << 8); i += 2
        m = tok & 15
        if m == 15:
            while True:
                b = src[i]; i += 1; m += b
                if b != 255: break
        m += 4
        s = len(out) - off
        if off >= m: out += out[s:s+m]
        else:
            for k in range(m): out.append(out[s+k])
def lz4_frame(d):
    assert d[:4] == b'\x04\x22\x4d\x18'
    flg = d[4]; p = 6
    if flg & 8: p += 8
    if flg & 1: p += 4
    p += 1
    out = bytearray()
    while True:
        bs = struct.unpack_from('<I', d, p)[0]; p += 4
        if bs == 0: break
        if bs & 0x80000000: out += d[p:p + (bs & 0x7fffffff)]; p += bs & 0x7fffffff
        else: lz4_block(d[p:p+bs], out); p += bs
        if flg & 0x10: p += 4
    return bytes(out)
class BSA:
    def __init__(self, path):
        self.f = open(path, 'rb'); h = self.f.read(36)
        _, ver, off, aflags, nfold, nfile, flen, fnlen, ftype = struct.unpack('<4sIIIIIIII', h)
        self.comp = bool(aflags & 4); self.embed = bool(aflags & 0x100)
        self.f.seek(off); folders = [struct.unpack('<QIIQ', self.f.read(24)) for _ in range(nfold)]
        self.files = {}
        recs = []
        for _, cnt, _, _ in folders:
            ln = self.f.read(1)[0]; name = self.f.read(ln)[:-1].decode('latin1')
            for _ in range(cnt):
                _, size, foff = struct.unpack('<QII', self.f.read(16)); recs.append((name, size, foff))
        names = self.f.read(fnlen).split(b'\0')
        for (folder, size, foff), fn in zip(recs, names):
            self.files[(folder + chr(92) + fn.decode('latin1')).lower()] = (size, foff)
    def read(self, name):
        size, off = self.files[name.lower()]
        comp = self.comp ^ bool(size & 0x40000000); size &= 0x3fffffff
        self.f.seek(off); d = self.f.read(size)
        if self.embed: ln = d[0]; d = d[1+ln:]
        if comp: d = lz4_frame(d[4:])
        return d
def find(name):
    D = r'C:\Steam\steamapps\common\Skyrim Special Edition\Data'
    for b in sorted(os.listdir(D)):
        if b.lower().startswith(('skyrim - ', 'dawnguard', 'dragonborn')) and b.lower().endswith('.bsa'):
            a = BSA(os.path.join(D, b))
            if name.lower() in a.files: return a.read(name)
    raise KeyError(name)
if __name__ == '__main__':
    d = find(sys.argv[1]); open(sys.argv[2], 'wb').write(d); print(len(d))
