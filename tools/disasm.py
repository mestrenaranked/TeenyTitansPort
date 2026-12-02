import sys, json, bisect, capstone
so, sj = sys.argv[1], sys.argv[2]
targets = [int(x, 16) for x in sys.argv[3:]]
data = open(so, 'rb').read()
js = json.load(open(sj, encoding='utf8'))
names = {m['Address']: m['Name'] for m in js['ScriptMethod']}
meta = {}
for k in ('ScriptMetadata', 'ScriptMetadataMethod'):
    for m in js.get(k, []):
        meta[m['Address']] = m['Name']
addrs = sorted(names)
md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
md.detail = True
for t in targets:
    i = bisect.bisect_right(addrs, t)
    end = addrs[i] if i < len(addrs) else t + 0x400
    end = min(end, t + 0x600)
    print(f'===== {names.get(t, hex(t))} @ {t:#x}')
    adrp = {}
    for ins in md.disasm(data[t:end], t):
        c = ''
        if ins.mnemonic == 'adrp':
            adrp[ins.op_str.split(',')[0]] = ins.operands[1].imm
        elif ins.mnemonic in ('ldr', 'add') and ins.operands and len(ins.operands) >= 2:
            ops = ins.op_str.replace(' ', '').split(',')
            base = ops[1].strip('[]')
            if base in adrp:
                try:
                    off = int(ops[-1].strip('#]!'), 16) if '0x' in ops[-1] else int(ops[-1].strip('#]!'))
                    a = adrp[base] + off
                    if a in meta: c = '  ; ' + meta[a]
                except ValueError:
                    pass
        if ins.mnemonic in ('bl', 'b') and ins.operands[0].type == capstone.arm64.ARM64_OP_IMM:
            c = '  ; ' + names.get(ins.operands[0].imm, '')
        print(f'{ins.address:#x}: {ins.bytes.hex():8} {ins.mnemonic:6} {ins.op_str}{c}')
        if ins.mnemonic == 'ret' and ins.address > t + 0x40 and False:
            break
