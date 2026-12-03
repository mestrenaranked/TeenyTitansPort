"""Leitura e regravacao minima de SerializedFile do Unity (formato 17, Unity 2018.4, sem type tree).

So o necessario para trocar o conteudo de um objeto por outro de tamanho diferente:
le a tabela de objetos, devolve os bytes de cada objeto e regrava o arquivo recalculando
byteStart/byteSize e o tamanho total. O resto dos metadados e copiado sem mudanca.
"""
import struct
from pathlib import Path


class SerializedFile:
    def __init__(self, path):
        self.path = Path(path)
        self.raw = bytearray(self.path.read_bytes())
        d = self.raw
        self.meta_size, self.file_size, self.version, self.data_offset = struct.unpack_from('>IIII', d, 0)
        if self.version != 17 or d[16] != 0:
            raise ValueError(f'{self.path.name}: formato nao suportado (versao {self.version}, endian {d[16]})')
        o = 20
        o = d.index(b'\x00', o) + 1          # unityVersion
        o += 4                               # targetPlatform
        if d[o]:
            raise ValueError('arquivo com type tree nao suportado')
        o += 1
        ntypes, = struct.unpack_from('<i', d, o); o += 4
        for _ in range(ntypes):
            class_id, = struct.unpack_from('<i', d, o)
            o += 4 + 1 + 2                   # classID, isStrippedType, scriptTypeIndex
            if class_id == 114:
                o += 16                      # scriptID
            o += 16                          # oldTypeHash
        nobj, = struct.unpack_from('<i', d, o); o += 4
        self.objects = []                    # [pathID, byteStart, byteSize, typeID, offset_da_entrada]
        for _ in range(nobj):
            o = (o + 3) & ~3
            pid, start, size, tid = struct.unpack_from('<qIIi', d, o)
            self.objects.append([pid, start, size, tid, o])
            o += 20
        self._data = {pid: bytes(d[self.data_offset + s:self.data_offset + s + n]) for pid, s, n, _, _ in self.objects}

    def data(self, pid):
        return self._data[pid]

    def set_data(self, pid, blob):
        if pid not in self._data:
            raise KeyError(pid)
        self._data[pid] = bytes(blob)

    def save(self, path=None):
        d = bytearray(self.raw[:self.data_offset])
        body = bytearray()
        for obj in sorted(self.objects, key=lambda x: x[1]):
            pid = obj[0]
            while len(body) % 8:
                body.append(0)
            start = len(body)
            body += self._data[pid]
            struct.pack_into('<qIIi', d, obj[4], pid, start, len(self._data[pid]), obj[3])
            obj[1], obj[2] = start, len(self._data[pid])
        d += body
        struct.pack_into('>I', d, 4, len(d))
        Path(path or self.path).write_bytes(d)
        self.raw = d


def read_string(d, o):
    n, = struct.unpack_from('<i', d, o)
    s = bytes(d[o + 4:o + 4 + n])
    return s, (o + 4 + n + 3) & ~3


def pack_string(s):
    b = s.encode('utf-8') if isinstance(s, str) else bytes(s)
    out = struct.pack('<i', len(b)) + b
    return out + b'\x00' * (-len(out) % 4)
