Paste this as a comment on https://github.com/vllm-project/vllm/issues/76292 (your words, edit freely):

---

I'd like to work on this. Plan: pass `out.stride(0)` to `_token_request_mapping_kernel` and store at `output + token * stride`, so strided views work instead of only being rejected, plus a test with strided views of a sentinel-filled parent buffer. PR shortly.
