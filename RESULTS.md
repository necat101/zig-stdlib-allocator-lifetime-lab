# zig-stdlib-allocator-lifetime-lab — RESULTS

Zig: zig — 0.14.1

Compile ok: True, compile_time: 19.258s

Cases: 48, methods: 14, rows: 271

Python: 3.12.3, platform: Linux-6.17.0-1009-aws-x86_64-with-glibc2.39

cases.json: 60336 bytes, harness.zig: 2995 bytes, binary: 2739840 bytes

## Per-Method Breakdown

| Method | success | fail | skip | not_tested |
|---|---|---|---|---|
| preserve_original_case_baseline | 29 | 0 | 6 | 10 |
| zig_compiler_discovery_checker | 29 | 0 | 6 | 10 |
| zig_harness_compile_checker | 29 | 0 | 6 | 10 |
| arena_allocator_observer | 4 | 0 | 0 | 0 |
| fixed_buffer_allocator_observer | 3 | 0 | 0 | 0 |
| fallback_allocator_policy_marker | 2 | 0 | 0 | 0 |
| clone_lifetime_policy_marker | 2 | 0 | 0 | 0 |
| arraylist_allocator_marker | 3 | 0 | 0 | 0 |
| zeroing_scope_marker | 2 | 0 | 1 | 1 |
| debug_test_allocator_context_marker | 0 | 0 | 1 | 2 |
| no_destructor_policy_marker | 3 | 0 | 0 | 0 |
| external_memory_model_not_tested_marker | 0 | 0 | 0 | 4 |
| copy_size_timing_marker | 29 | 0 | 6 | 10 |
| naive_allocator_policy_marker | 29 | 1 | 6 | 10 |

## Naive Failures

Naive allocator failed 1 cases (expected).

| case_id | fail_reason |
|---|---|
| missing_deinit_expected_naive_fail_01 | missing_deinit_expected_naive_fail |

## Skip Matrix

| category | reason | count |
|---|---|---|
| debug_allocator_context | debug_allocator_context_not_tested | 6 |
| debug_allocator_context | leak_intentionally_not_run | 6 |
| debug_allocator_context | test_allocator_leak_detection_context | 6 |
| lifetime_policy | arena_value_not_retained_after_deinit | 5 |
| lifetime_policy | double_free_not_run | 5 |
| lifetime_policy | free_wrong_owner_not_run | 5 |
| lifetime_policy | use_after_arena_deinit_not_run | 5 |
| production_service_not_tested | actor_or_coroutine_lifetime_context_not_tested | 6 |
| production_service_not_tested | gc_raii_rust_context_not_tested | 6 |
| production_service_not_tested | http_server_not_tested | 6 |
| production_service_not_tested | production_allocator_not_tested | 6 |
| safety_scope | toy_lab_safety_caveats | 5 |
| std_json_context | json_parse_lifetime_context_not_tested | 5 |
| std_json_context | std_json_not_required | 5 |
| zeroing_caveat | sensitive_data_zeroization_not_proved | 6 |
| zeroing_caveat | stale_memory_read_not_run | 6 |

## Environment

- zig: zig
- zig_version: 0.14.1
- compile_ok: True
- binary_size: 2739840
- peak memory (tracemalloc): 317971

## Scope / Honesty

- HN thread accessed: yes, via Hacker News API CLI
- network/API/package manager: none during run, except HN pre-read
- invalid memory not run: yes
- allocator lifetime scope: arena, fixed_buffer, fallback, clone tested
- zeroing not proved: yes
- portability not tested: Zig version specific
- production service not tested: HTTP server, GC/RAII/Rust, async lifetimes not tested

## Conclusions

Allocator lifetimes must be explicit in Zig. ArenaAllocator simplifies request-scoped cleanup. Values outliving an arena must be cloned. FixedBufferAllocator gives bounded OOM behavior. Zig has explicit deinit, no automatic destructors. Zeroing is not guaranteed.
