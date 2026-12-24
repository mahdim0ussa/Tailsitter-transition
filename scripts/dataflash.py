"""Minimal ArduPilot DataFlash (.bin) parser. Usage: df.parse(path) -> {name: {col: np.array}}"""
import struct, sys, pickle
import numpy as np

FMTMAP = {'b':('b',1),'B':('B',1),'h':('h',2),'H':('H',2),'i':('i',4),'I':('I',4),
          'f':('f',4),'d':('d',8),'n':('4s',4),'N':('16s',16),'Z':('64s',64),
          'c':('h',2),'C':('H',2),'e':('i',4),'E':('I',4),'L':('i',4),'M':('B',1),
          'q':('q',8),'Q':('Q',8),'a':('32h',64)}
SCALE = {'c':0.01,'C':0.01,'e':0.01,'E':0.01,'L':1e-7}

def parse(path):
    data = open(path,'rb').read()
    fmts = {128:('FMT',89,'BBnNZ',['Type','Length','Name','Format','Columns'])}
    out = {}
    i, n = 0, len(data)
    while i < n-3:
        if data[i]!=0xA3 or data[i+1]!=0x95:
            i += 1; continue
        t = data[i+2]
        if t not in fmts:
            i += 1; continue
        name, length, fstr, cols = fmts[t]
        if i+length > n: break
        body = data[i+3:i+length]
        try:
            st = '<' + ''.join(FMTMAP[c][0] for c in fstr)
            vals = struct.unpack(st, body)
        except Exception:
            i += 1; continue
        i += length
        if t == 128:
            typ, ln, nm, fm, co = vals
            nm = nm.rstrip(b'\0').decode(errors='ignore')
            fm = fm.rstrip(b'\0').decode(errors='ignore')
            co = co.rstrip(b'\0').decode(errors='ignore').split(',')
            fmts[typ] = (nm, ln, fm, co)
            continue
        # flatten (array type 'a' expands to 32 values; keep as tuple)
        row = []; k = 0
        for c in fstr:
            if c == 'a':
                row.append(vals[k:k+32]); k += 32
            else:
                v = vals[k]; k += 1
                if isinstance(v, bytes): v = v.rstrip(b'\0').decode(errors='ignore')
                elif c in SCALE: v = v*SCALE[c]
                row.append(v)
        out.setdefault(name, {'_cols':cols, 'rows':[]})['rows'].append(row)
    res = {}
    for nm, d in out.items():
        cols = d['_cols']; rows = d['rows']
        res[nm] = {}
        for j, c in enumerate(cols):
            col = [r[j] for r in rows]
            try: res[nm][c] = np.array(col, dtype=float)
            except Exception: res[nm][c] = np.array(col, dtype=object)
    return res

if __name__ == "__main__":  # usage: python dataflash.py log.bin out.pkl
    r = parse(sys.argv[1])
    pickle.dump(r, open(sys.argv[2],'wb'))
    for k in sorted(r): print(k, len(next(iter(r[k].values()))), list(r[k].keys())[:12])
