"""对 mdict v2 的 MDD 做「按 key 随机取一条」，只解压命中的块。

mdict_utils 的 items() 会把全部 record block 解压一遍（MWU 是 652 MB），
只取几十条样本时纯属浪费。record 的起始偏移在 _key_list 里，块大小表在
_record_block_offset 之后，两者一对就能定位到块，只解那几块。
"""
from mdict_utils.reader import MDD


class FastMDD:
    def __init__(self, path):
        self.m = MDD(path)
        self.index = {}
        for i, (_off, key) in enumerate(self.m._key_list):
            full = key.decode("utf-8", "replace")
            base = full.replace("\\", "/").split("/")[-1].lower()
            self.index.setdefault(base, i)
        self._load_blocks()

    def _load_blocks(self):
        m = self.m
        if m._version < 2:
            raise ValueError("Random access requires a version 2 MDD archive")
        with open(m._fname, "rb") as f:
            f.seek(m._record_block_offset)
            num_blocks = m._read_number(f)
            m._read_number(f)          # num entries
            m._read_number(f)          # info size
            m._read_number(f)          # block size
            info = []
            for _ in range(num_blocks):
                cs = m._read_number(f)
                ds = m._read_number(f)
                info.append((cs, ds))
            self.body_offset = f.tell()
        self.blocks = []
        dec, comp = 0, 0
        for cs, ds in info:
            self.blocks.append((dec, dec + ds, comp, cs))
            dec += ds
            comp += cs
        self.total_dec = dec

    def _block_for(self, off):
        lo, hi = 0, len(self.blocks) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if self.blocks[mid][1] <= off:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def get(self, name):
        i = self.index.get(name.lower())
        if i is None:
            return None
        kl = self.m._key_list
        start = kl[i][0]
        end = kl[i + 1][0] if i + 1 < len(kl) else self.total_dec
        b0 = self._block_for(start)
        b1 = self._block_for(max(start, end - 1))
        with open(self.m._fname, "rb") as f:
            buf = b""
            base = self.blocks[b0][0]
            for bi in range(b0, b1 + 1):
                dec0, dec1, comp0, cs = self.blocks[bi]
                f.seek(self.body_offset + comp0)
                buf += self.m._decode_block(f.read(cs), dec1 - dec0)
        return self.m._treat_record_data(buf[start - base:end - base])
