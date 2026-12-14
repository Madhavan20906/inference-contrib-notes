# CPU results (no GPU), 2026-12-14

Machine: 4 CPUs, 15 GB RAM, Triton 3.8.0, torch 2.14.0, `TRITON_INTERPRET=1`. vLLM base `bded28aa`.

| Run | Result |
|---|---|
| prefill attention, main, sequence at token 174,000 (just under 2**31) | control OK, overflow-side sequence OK |
| prefill attention, main, sequence at token 174,763 | segfault (exit 139) |
| prefill attention, fix, at 174,763 | control 0.001065 OK, overflow 0.001089 OK |
| prefill attention, fix, at 174,755 (tile straddles 2**31) | both OK |
| per_token_quant_int8, fix, 262145×8192 | row 0 err 0.0161 OK, row 262144 err 0.0171 OK (11 min) |
| per_token_quant_int8, main, 262145×8192 | segfault (exit 139) after 11.6 min |
| mxfp8, relu2 | not runnable on CPU (fp8); see `ttir/ttir_check.out` |
