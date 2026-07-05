# zig-stdlib-allocator-lifetime-lab — RESULTS

## Compiler

| Field | Value |
|---|---|
| Zig path | `zig` |
| Zig version | 0.14.1 |
| Compile command | `zig build-exe allocator_lifetime_lab.zig -O ReleaseSafe -femit-bin=./allocator_lifetime_lab` |
| Compile ok | ✅ true |
| Compile time | 19.258s |
| Binary size | 2,739,840 bytes |

## Run summary

| Metric | Value |
|---|---|
| Cases | 48 |
| Methods | 14 |
| Result rows | 271 |
| Python | 3.12.3 |
| Platform | Linux-6.17.0-1009-aws-x86_64-with-glibc2.39 |

## Artifact sizes

| File | Size |
|---|---|
| `cases.json` | 60,336 bytes |
| `allocator_lifetime_lab.zig` | 2,995 bytes |
| `allocator_lifetime_lab` (binary) | 2,739,840 bytes |
| `results_rows.csv` | – |
| `results_rows.json` | – |

## Per-method breakdown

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

## Naive failures

Naive allocator failed **1 case** (expected).

| Case ID | Fail Reason |
|---|---|
| `missing_deinit_expected_naive_fail_01` | missing_deinit_expected_naive_fail |

The naive allocator policy forgets `deinit`, assumes arena-owned values can safely outlive the arena, assumes fixed buffers never run out, assumes reset zeroes memory, assumes fallback allocation has no ownership consequences, and assumes debug allocator proof equals production safety.

## Skip / not-run matrix

Invalid memory operations and out-of-scope contexts are intentionally marked `skip` or `not_tested` – never executed.

### Lifetime / memory safety – not run

| Category | Reason | Count |
|---|---|---|
| `lifetime_policy` | arena_value_not_retained_after_deinit | 5 |
| `lifetime_policy` | double_free_not_run | 5 |
| `lifetime_policy` | free_wrong_owner_not_run | 5 |
| `lifetime_policy` | use_after_arena_deinit_not_run | 5 |
| `debug_allocator_context` | leak_intentionally_not_run | 6 |
| `zeroing_caveat` | stale_memory_read_not_run | 6 |

### Context markers – not tested

| Category | Reason | Count |
|---|---|---|
| `debug_allocator_context` | debug_allocator_context_not_tested | 6 |
| `debug_allocator_context` | test_allocator_leak_detection_context | 6 |
| `std_json_context` | json_parse_lifetime_context_not_tested | 5 |
| `std_json_context` | std_json_not_required | 5 |
| `zeroing_caveat` | sensitive_data_zeroization_not_proved | 6 |
| `production_service_not_tested` | actor_or_coroutine_lifetime_context_not_tested | 6 |
| `production_service_not_tested` | gc_raii_rust_context_not_tested | 6 |
| `production_service_not_tested` | http_server_not_tested | 6 |
| `production_service_not_tested` | production_allocator_not_tested | 6 |
| `safety_scope` | toy_lab_safety_caveats | 5 |

## Environment

| Field | Value |
|---|---|
| Zig path | `zig` |
| Zig version | 0.14.1 |
| Compile ok | ✅ true |
| Binary size | 2,739,840 bytes |
| Peak memory (tracemalloc) | 317,971 bytes |
| Python | 3.12.3 |
| Platform | Linux-6.17.0-1009-aws-x86_64-with-glibc2.39 |

## Scope / Honesty checklist

| Claim | Status |
|---|---|
| HN thread accessed via HN API CLI | ✅ Yes – thread 40682863, before README |
| Network / API / package manager during run | ❌ None (except HN pre-read) |
| Invalid memory executed | ❌ No – use-after-free, stale reads, double free, etc. marked `not_run` |
| Allocator lifetime scope tested | ✅ Arena, FixedBuffer, fallback, clone |
| Zeroing proved secure | ❌ No – zeroing caveats marked not_tested |
| Portability tested | ❌ No – Zig 0.14.1 only |
| Production service tested | ❌ No – HTTP server, GC/RAII/Rust, async lifetimes are HN discussion context only |

## Conclusions

| Finding | Detail |
|---|---|
| Allocator lifetimes must be explicit | Zig passes `std.mem.Allocator` as a parameter – policy is visible |
| ArenaAllocator simplifies cleanup | Request-scoped allocations freed in O(1) via `arena.deinit()` |
| Values outliving an arena must be cloned | Into a longer-lived allocator |
| FixedBufferAllocator bounds allocations | Deterministic OOM behavior, no heap |
| Explicit deinit, no automatic destructors | `defer` helps but programmer chooses boundaries |
| Zeroing is NOT guaranteed | Allocator reuse / stale memory caveats apply |

---

**Artifacts:** [`results_rows.csv`](results_rows.csv) · [`results_rows.json`](results_rows.json) · [`cases.json`](cases.json)
