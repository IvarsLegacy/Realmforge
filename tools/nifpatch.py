"""Byte-exact texture-path patcher for Skyrim SE NIFs (20.2.0.7, user 12, stream 100).

Used for the pieces that keep Skyrim's own model (anvil, sharpening wheel, workbench ...): the model, its collision,
furniture markers and animation stay exactly as they are, only the texture paths in the BSShaderTextureSet blocks change.
Nothing else in the file is touched, so there is no export round trip that could lose a block.

    read(path)            -> Nif (header fields, block list)
    Nif.texsets()         -> [(block index, [paths])]
    Nif.set_textures(i, paths)
    Nif.write(path)
"""
import struct


class Nif:
    def __init__(self, data):
        self.data = data
        o = data.index(b'\n') + 1
        self.headline = data[:o]
        self.version, self.endian, self.user, self.nblocks, self.bsver = struct.unpack_from('<IBIII', data, o); o += 17
        if self.version != 0x14020007 or self.bsver != 100:
            raise ValueError('not a Skyrim SE nif: version %08X, stream %d' % (self.version, self.bsver))
        self.export = []
        for _ in range(3):                                   # author, process script, export script
            n = data[o]; self.export.append(data[o + 1:o + 1 + n]); o += 1 + n
        ntypes = struct.unpack_from('<H', data, o)[0]; o += 2
        self.types = []
        for _ in range(ntypes):
            n = struct.unpack_from('<I', data, o)[0]; o += 4
            self.types.append(data[o:o + n].decode('latin1')); o += n
        self.tidx = list(struct.unpack_from('<%dH' % self.nblocks, data, o)); o += 2 * self.nblocks
        self.sizes_off = o
        sizes = list(struct.unpack_from('<%dI' % self.nblocks, data, o)); o += 4 * self.nblocks
        nstr, self.maxstr = struct.unpack_from('<II', data, o); o += 8
        self.strings = []
        for _ in range(nstr):
            n = struct.unpack_from('<I', data, o)[0]; o += 4
            self.strings.append(data[o:o + n]); o += n
        ngroups = struct.unpack_from('<I', data, o)[0]; o += 4
        self.groups = data[o:o + 4 * ngroups]; o += 4 * ngroups
        self.blocks = []
        for s in sizes:
            self.blocks.append(data[o:o + s]); o += s
        self.footer = data[o:]

    def type(self, i):
        return self.types[self.tidx[i] & 0x7FFF]

    def texsets(self):
        out = []
        for i, b in enumerate(self.blocks):
            if self.type(i) == 'BSShaderTextureSet':
                n = struct.unpack_from('<I', b, 0)[0]; o = 4; paths = []
                for _ in range(n):
                    k = struct.unpack_from('<I', b, o)[0]; o += 4
                    paths.append(b[o:o + k].decode('latin1')); o += k
                out.append((i, paths))
        return out

    def set_textures(self, i, paths):
        assert self.type(i) == 'BSShaderTextureSet'
        b = struct.pack('<I', len(paths))
        for p in paths:
            e = p.encode('latin1'); b += struct.pack('<I', len(e)) + e
        self.blocks[i] = b

    def name(self, i):
        """name of a named block (shape, node), '' if it has none."""
        k = struct.unpack_from('<i', self.blocks[i], 0)[0]
        s = self.strings[k] if 0 <= k < len(self.strings) else b''
        return s.decode('latin1') if isinstance(s, bytes) else s

    def hidden(self, i):
        b = self.blocks[i]
        return bool(struct.unpack_from('<I', b, 12 + 4 * struct.unpack_from('<I', b, 4)[0])[0] & 1)

    def hide(self, i):
        """sets the 'hidden' bit of a shape (NiAVObject flags): the game does not draw it. Nothing else changes."""
        assert self.type(i) == 'BSTriShape'
        b = bytearray(self.blocks[i]); o = 12 + 4 * struct.unpack_from('<I', b, 4)[0]
        struct.pack_into('<I', b, o, struct.unpack_from('<I', b, o)[0] | 1)
        self.blocks[i] = bytes(b)

    def children(self, i):
        """child blocks of a node (NiNode and its kin)."""
        b = self.blocks[i]; o = 72 + 4 * struct.unpack_from('<I', b, 4)[0]
        n = struct.unpack_from('<I', b, o)[0]
        return [k for k in struct.unpack_from('<%di' % n, b, o + 4) if k >= 0]

    def translation(self, i):
        b = self.blocks[i]
        return struct.unpack_from('<3f', b, 16 + 4 * struct.unpack_from('<I', b, 4)[0])

    def lift(self, dz):
        """moves everything below the root up by dz (the game replaces the root's own transform by the placed reference,
        so the children carry it). Nothing else changes."""
        for k in self.children(0):
            b = bytearray(self.blocks[k]); o = 24 + 4 * struct.unpack_from('<I', b, 4)[0]
            struct.pack_into('<f', b, o, struct.unpack_from('<f', b, o)[0] + dz)
            self.blocks[k] = bytes(b)

    def seats(self, entry=None, offset=None):
        """furniture markers: sets the ways in (bits: 1 front, 2 behind, 4 right, 8 left) and/or the place of every seat; returns how many."""
        n = 0
        for i in range(len(self.blocks)):
            if self.type(i) != 'BSFurnitureMarkerNode': continue
            b = bytearray(self.blocks[i])
            for k in range(struct.unpack_from('<I', b, 4)[0]):                             # offset 3f, heading f, animation H, entry H
                if offset is not None: struct.pack_into('<3f', b, 8 + 20 * k, *offset)
                if entry is not None: struct.pack_into('<H', b, 8 + 20 * k + 18, entry)
                n += 1
            self.blocks[i] = bytes(b)
        return n

    def lighting(self, i):
        """(r, g, b, multiple) of the emissive colour of a BSLightingShaderProperty."""
        b = self.blocks[i]; o = 44 + 4 * struct.unpack_from('<I', b, 8)[0]
        return struct.unpack_from('<4f', b, o)

    def set_lighting(self, i, rgb=None, mult=None):
        assert self.type(i) == 'BSLightingShaderProperty'
        b = bytearray(self.blocks[i]); o = 44 + 4 * struct.unpack_from('<I', b, 8)[0]
        if rgb is not None:
            struct.pack_into('<3f', b, o, *rgb)
        if mult is not None:
            struct.pack_into('<f', b, o + 12, mult)
        self.blocks[i] = bytes(b)

    def effect(self, i):
        """(source texture, (r, g, b, a) base colour, multiple) of a BSEffectShaderProperty."""
        b = self.blocks[i]; o = 36 + 4 * struct.unpack_from('<I', b, 4)[0]
        k = struct.unpack_from('<I', b, o)[0]; o2 = o + 4 + k + 4 + 16
        return b[o + 4:o + 4 + k].decode('latin1'), struct.unpack_from('<4f', b, o2), struct.unpack_from('<f', b, o2 + 16)[0]

    def set_effect(self, i, source=None, rgb=None, mult=None):
        assert self.type(i) == 'BSEffectShaderProperty'
        b = self.blocks[i]; o = 36 + 4 * struct.unpack_from('<I', b, 4)[0]
        k = struct.unpack_from('<I', b, o)[0]
        head, src, tail = b[:o], b[o + 4:o + 4 + k], bytearray(b[o + 4 + k:])
        if source is not None:
            src = source.encode('latin1')
        if rgb is not None:
            struct.pack_into('<3f', tail, 20, *rgb)
        if mult is not None:
            struct.pack_into('<f', tail, 36, mult)
        self.blocks[i] = head + struct.pack('<I', len(src)) + src + bytes(tail)

    def paths(self):
        """every texture path (length-prefixed '*.dds' string) in any block - texture sets, effect shaders with their gradient,
        environment and normal textures: [(block index, offset of the length field, path)]."""
        out = []
        for i, b in enumerate(self.blocks):
            if self.type(i) in ('BSTriShape', 'BSSubIndexTriShape', 'BSDynamicTriShape', 'NiSkinPartition', 'bhkCompressedMeshShapeData', 'bhkConvexVerticesShape'): continue      # numbers only: '.dds' can turn up in them by chance
            low = b.lower(); e = low.find(b'.dds')
            while e >= 0:
                end = e + 4
                for k in range(min(end, 300), 4, -1):
                    s = end - k
                    if s >= 4 and struct.unpack_from('<I', b, s - 4)[0] == k and all(32 <= c < 127 for c in b[s:end]):
                        out.append((i, s - 4, b[s:end].decode('latin1'))); break
                else:
                    raise ValueError('texture path without a length field in block %d (%s)' % (i, self.type(i)))
                e = low.find(b'.dds', end)
        return out

    def replace_paths(self, fn):
        """fn(path) -> new path, or None to keep it. Rewrites the texture paths of every block; returns how many changed."""
        per = {}
        for i, o, s in self.paths():
            per.setdefault(i, []).append((o, s))
        hit = 0
        for i, lst in per.items():
            b = self.blocks[i]
            for o, s in sorted(lst, reverse=True):
                new = fn(s)
                if new is not None and new != s:
                    e = new.encode('latin1')
                    b = b[:o] + struct.pack('<I', len(e)) + e + b[o + 4 + len(s):]; hit += 1
            self.blocks[i] = b
        return hit

    def count(self, typename):
        return sum(1 for i in range(self.nblocks) if self.type(i) == typename)

    def tobytes(self):
        out = [self.headline, struct.pack('<IBIII', self.version, self.endian, self.user, self.nblocks, self.bsver)]
        for e in self.export:
            out.append(bytes([len(e)]) + e)
        out.append(struct.pack('<H', len(self.types)))
        for t in self.types:
            e = t.encode('latin1'); out.append(struct.pack('<I', len(e)) + e)
        out.append(struct.pack('<%dH' % self.nblocks, *self.tidx))
        out.append(struct.pack('<%dI' % self.nblocks, *[len(b) for b in self.blocks]))
        out.append(struct.pack('<II', len(self.strings), self.maxstr))
        for s in self.strings:
            out.append(struct.pack('<I', len(s)) + s)
        out.append(struct.pack('<I', len(self.groups) // 4) + self.groups)
        out += self.blocks
        out.append(self.footer)
        return b''.join(out)

    def write(self, path):
        with open(path, 'wb') as f:
            f.write(self.tobytes())


def read(path):
    with open(path, 'rb') as f:
        return Nif(f.read())


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]:
        n = read(p)
        assert n.tobytes() == n.data, 'round trip differs: ' + p
        kinds = {}
        for i in range(n.nblocks):
            kinds[n.type(i)] = kinds.get(n.type(i), 0) + 1
        print('==', p.replace('\\', '/').split('/')[-1], n.nblocks, 'blocks, round trip identical')
        print('   ', ', '.join('%s %d' % kv for kv in sorted(kinds.items())))
        for i, paths in n.texsets():
            print('   texset', i, [x for x in paths if x])
