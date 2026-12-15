python3 -c '
LIMIT = 0xffff << 208                    # mainnet powLimit, compact 0x1d00ffff
PERIOD = 2016

def expand(c):                           # arith_uint256::SetCompact, positive values
    return (c & 0x7fffff) << (8 * ((c >> 24) - 3))

def compact(x):                          # arith_uint256::GetCompact
    size = (x.bit_length() + 7) // 8
    mant = x >> (8 * (size - 3))
    if mant & 0x800000:
        mant, size = mant >> 8, size + 1
    return (size << 24) | mant

def proof(c):                            # GetBlockProof: 2^256 / (target + 1)
    return (1 << 256) // (expand(c) + 1)

def cost(headers, left, bits=0x17023774):  # bits of block 900,000
    """Work to add `headers` headers when `left` remain in the checkpoint period and every
    retarget takes the full factor 4 that pow.cpp allows, capped at the target limit."""
    unit, total, drops = proof(bits), 0, 0
    while headers:
        take = min(headers, left)
        total += take * proof(bits)
        headers, left = headers - take, PERIOD
        if headers and expand(bits) < LIMIT:
            bits = compact(min(expand(bits) * 4, LIMIT))
            drops += 1
    return total / unit, drops

for headers in (144, 2016, 52560, 525600, 9436608, 2**32 - 1 - 900000):
    one, drops = cost(headers, 1)
    full, _ = cost(headers, PERIOD)
    print(f"{headers:>10} headers: {one:.6f} / {full:.6f} checkpoint blocks; difficulty drops used: {drops}")
print("headers at the limit per checkpoint block:", proof(0x17023774) // proof(compact(LIMIT)))
'
