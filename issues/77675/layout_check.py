"""CPU-only check of the Marlin shared-memory layout for the bias buffer (#77675).

Recomputes, for every thread config, stage count, thread_m_blocks and weight
width, where sh_red and sh_bias sit (in int4 units, as in marlin_template.h)
with the layout on main and with the fix, and reports overlaps. The global
reduction writes sh_red after the bias was loaded, so sh_bias must not
overlap the part of sh_red that the reduction uses.
"""

CONFIGS = [(128, 128), (64, 128), (128, 64), (64, 256)]  # (thread_k, thread_n)


def layout(thread_k, thread_n, thread_m_blocks, stages, bits, fixed):
    pack_factor = 32 // bits
    thread_n_blocks, thread_k_blocks = thread_n // 16, thread_k // 16
    b_sh_stride = ((thread_n_blocks * 16) * 16 // pack_factor) // 4
    sh_b_size = stages * b_sh_stride * thread_k_blocks
    sh_red_size = (2 * thread_n_blocks + 1) * 16 * thread_m_blocks
    sh_bias_size = thread_n_blocks * 16 // 8
    if fixed:
        bias_start = sh_red_size
        total = max(sh_b_size, sh_red_size + sh_bias_size)
    else:
        lo, hi = min(sh_red_size, sh_b_size), max(sh_red_size, sh_b_size)
        bias_start = lo
        total = max(hi, lo + sh_bias_size)
    return sh_red_size, bias_start, bias_start + sh_bias_size, total


for fixed in (False, True):
    overlaps = []
    for thread_k, thread_n in CONFIGS:
        for stages in (2, 4):
            for thread_m_blocks in (1, 2, 3, 4):
                for bits in (4, 8):
                    red, b0, b1, total = layout(
                        thread_k, thread_n, thread_m_blocks, stages, bits, fixed
                    )
                    assert b1 <= total
                    if b0 < red:
                        overlaps.append(
                            (thread_k, thread_n, stages, thread_m_blocks, bits,
                             f"bias {b0 * 16}-{b1 * 16} B inside sh_red 0-{red * 16} B")
                        )
    label = "with the fix" if fixed else "on main"
    print(f"{label}: {len(overlaps)} configs put sh_bias inside sh_red")
    for row in overlaps[:8]:
        print("   thread_k=%d thread_n=%d stages=%d thread_m_blocks=%d bits=%d: %s" % row)
