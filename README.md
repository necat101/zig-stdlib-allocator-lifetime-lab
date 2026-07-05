# zig-stdlib-allocator-lifetime-lab

Toy local correctness and safety lab about **Zig `std.mem.Allocator` lifetimes** – driven by [HN thread 40682863: "Leveraging Zig's Allocators"](https://news.ycombinator.com/item?id=40682863).

The linked article is about using Zig allocators in a small HTTP-server-style example. The HN discussion broadens into allocator lifetimes, request-scoped arenas, retaining values after parse/request scope, clone-versus-retain decisions, arena reset, fixed-buffer fallback, allocator wrappers, zeroing, stale memory, sensitive data, explicit deinit, lack of destructors, O(1) freeing, debug/test allocators, GC tradeoffs, RAII tradeoffs, Rust ownership comparisons, real web-server complexity, async/coroutine/request lifetime concerns, and whether the real problem is Zig, manual memory management, or unclear ownership policy.

## Hacker News thread access

The HN Firebase API CLI (`python3 ./hackernews get-item --id 40682863`) was used to read the linked HN thread before writing the sentiment summary below.

- **Thread:** https://news.ycombinator.com/item?id=40682863
- **Article:** https://www.openmymind.net/Leveraging-Zigs-Allocators/
- **HN evidence:** [`hn_thread_evidence.md`](hn_thread_evidence.md), `hn_nodes_sanitized.json` (~57 KB, 120 nodes)

## What Hacker News users were actually debating

HN commenters discussed Zig allocator design far beyond the article's HTTP-server example. Paraphrased themes (not direct quotes):

### Allocator composition & explicit parameters

- **`std.mem.Allocator` as interface** — Allocator composition came up repeatedly. Commenters liked that allocation policy is explicit in function signatures.

### ArenaAllocator

- **Per-request lifetimes** — Arenas are attractive for request-scoped data.
- **`arena.deinit()` vs `arena.reset()`** — `retain_with_limit` came up.
- **O(1) teardown** — "You can have an arbitrary number of object that can all be freed in O(1), instead of traversing a tree and calling individual destructors."

### FixedBufferAllocator / fallback

- **Bounded allocations** — Deterministic OOM behavior.
- **Fallback allocation** — Preferring a fixed buffer then arena/root allocator.

### JSON parse lifetimes

- **Retaining values after parse** — "When I read json I always end up holding onto values from some of the keys."
- **Clone vs retain** — Receiver must know it has to clone values if they need to outlive the parse arena.
- **Allocator-per-lifetime** — "You can pass the json deserializer an allocator that is appropriate for the lifetime of the object you want to get out of it, so often no copying is required." But: "Need varies. Some memory needs to be still alive after the parse process."

### No destructors in Zig

- **Explicit deinit** — "There are no automatically-invoked destructors in Zig." `defer deinit` helps but programmer still chooses lifetime boundaries.
- **RAII / value semantics debate** — HashMap.put is "sort of terrifying" because ownership/lifetimes are separate from the container.

### Zeroing memory / stale data

- **Zero on alloc vs zero on free** — Extended debate with performance numbers (8KB zeroing ~70 ns on Xeon).
- **Sensitive data leakage** — "Generally, you 0 on free in secure environments to avoid leaking secrets."
- **Allocator responsibility?** — "I think it is not the responsibility of memory allocators to do the zero work."
- **Cost debate** — "Zeroing memory is very cheap, but not zeroing it is even cheaper."

### Test allocators

- **Leak detection** — Debug/test allocators came up.
- **Unit tests** — "Unit tests are trivial because you can probably use a single arena that is only reset once at the end of the test."

### Language comparisons

- **GC / RAII / Rust / C malloc** — "Zig really leaves open ONE door, which is temporal memory safety." "Dangling references is about the only C problem that Zig doesn't fix." Rust stdlib aborts on allocation failure.

### Ownership policies

- **Per-request state vs long-lived caches** — "It's probably normal in Zig to use one allocator for your caches, and another allocator for your per-request state."
- **Cache value cloning** — Values that outlive request scope need to be cloned to a longer-lived allocator. "You're going to have to keep the allocator alive for the entire lifetime you use any data whatsoever from the JSON. Or clone it manually."

### Async / coroutines

- **Request lifetime concerns** — Arena per request/connection, actor-style memory.

The README reflects the actual HN discussion themes, not just the article title.

## What this lab does

A tiny reproducible Zig stdlib harness testing allocator lifetimes:

| Policy | Observation |
|---|---|
| Allocator is an explicit parameter | `std.mem.Allocator` makes allocation policy visible |
| ArenaAllocator simplifies cleanup | Many allocations freed in O(1) via `arena.deinit()` |
| Arena reset vs deinit | `reset()` with `retain_capacity` reduces repeated upstream allocation |
| Values outliving an arena must be cloned | Into a longer-lived allocator |
| FixedBufferAllocator bounds allocations | Deterministic OOM behavior, no heap |
| Fallback allocation | Fixed buffer first, then arena/root allocator |
| Explicit deinit, no automatic destructors | `defer` helps but programmer chooses boundaries |
| Zeroing is NOT guaranteed | Allocator reuse / stale memory caveats |
| Test/debug allocators | Leak detection context, not production safety proof |

## Test cases (48 total)

### Valid allocator usage

| Case ID | Description |
|---|---|
| `allocator_explicit_parameter_marker_01` | Allocator as explicit function parameter |
| `fmt_allocPrint_requires_allocator_marker_01` | `std.fmt.allocPrint` requires allocator |
| `arraylist_with_allocator_marker_01` | `std.ArrayList` with allocator |
| `arraylist_deinit_marker_01` | ArrayList explicit deinit |
| `arraylist_items_lifetime_marker_01` | ArrayList item lifetime |
| `page_allocator_context_marker_01` | Page allocator context |
| `root_allocator_context_marker_01` | Root allocator context |
| `allocation_failure_handled_marker_01` | Allocation failure handling |
| `oom_not_panic_policy_marker_01` | OOM as error union, not panic |

### ArenaAllocator

| Case ID | Description |
|---|---|
| `arena_per_request_deinit_marker_01` | Per-request arena + deinit |
| `arena_reset_scope_marker_01` | Arena reset scope |
| `arena_reset_retain_capacity_marker_01` | Arena reset with retain_capacity |
| `arena_reuse_local_observation_marker_01` | Arena reuse |
| `arena_value_not_retained_after_deinit_not_run_01` | Arena value not retained after deinit (not_run) |

### Clone / lifetime policy

| Case ID | Description |
|---|---|
| `clone_to_long_lived_allocator_marker_01` | Clone to long-lived allocator |
| `retain_entire_arena_scope_marker_01` | Retain entire arena scope |
| `request_scoped_temp_value_marker_01` | Request-scoped temp value |
| `long_lived_cache_value_marker_01` | Long-lived cache value |
| `cache_value_must_clone_marker_01` | Cache value must clone |
| `per_request_arena_vs_global_allocator_marker_01` | Per-request arena vs global allocator |

### FixedBufferAllocator

| Case ID | Description |
|---|---|
| `fixed_buffer_exact_fit_marker_01` | Fixed buffer exact fit |
| `fixed_buffer_out_of_memory_marker_01` | Fixed buffer OOM |
| `fixed_buffer_reset_marker_01` | Fixed buffer reset |
| `fixed_buffer_no_heap_policy_marker_01` | Fixed buffer no-heap policy |

### Fallback allocation

| Case ID | Description |
|---|---|
| `fallback_fixed_then_arena_marker_01` | Fallback: fixed buffer → arena |
| `fallback_records_primary_or_fallback_marker_01` | Fallback records primary/fallback source |
| `fallback_oversized_allocation_marker_01` | Fallback oversized allocation (OOM) |

### Ownership / free

| Case ID | Description |
|---|---|
| `allocator_free_owned_slice_marker_01` | Free owned slice |

### Invalid memory – not run

| Case ID | Reason |
|---|---|
| `allocator_free_wrong_owner_not_run_01` | Free with wrong allocator |
| `double_free_not_run_01` | Double free |
| `use_after_arena_deinit_not_run_01` | Use after arena deinit |
| `stale_memory_read_not_run_01` | Stale memory read |
| `leak_intentionally_not_run_01` | Intentional leak |

### Zeroing / security caveats

| Case ID | Description |
|---|---|
| `zeroing_not_guaranteed_marker_01` | Zeroing not guaranteed |
| `explicit_zero_before_free_context_marker_01` | Explicit zero before free |
| `sensitive_data_zeroization_not_proved_marker_01` | Sensitive data zeroization not proved (not_tested) |

### Debug / test allocators

| Case ID | Description |
|---|---|
| `debug_allocator_context_marker_01` | Debug allocator context (not_tested) |
| `test_allocator_leak_detection_context_marker_01` | Test allocator leak detection (not_tested) |

### Destructor policy

| Case ID | Description |
|---|---|
| `no_destructor_policy_marker_01` | No automatic destructors in Zig |
| `defer_deinit_marker_01` | `defer deinit` pattern |
| `missing_deinit_expected_naive_fail_01` | Missing deinit – naive method fails (expected) |

### JSON / parsing context

| Case ID | Description |
|---|---|
| `json_parse_lifetime_context_marker_01` | JSON parse lifetime (not_tested) |
| `std_json_not_required_marker_01` | std.json not required (not_tested) |

### Production / external – not tested

| Case ID | Context |
|---|---|
| `actor_or_coroutine_lifetime_context_not_tested_01` | Actor/coroutine lifetimes |
| `gc_raii_rust_context_not_tested_01` | GC / RAII / Rust comparison |
| `http_server_not_tested_01` | Real HTTP server |
| `production_allocator_not_tested_01` | Production allocator |
| `safety_caveat_01` | Toy lab safety caveats |

## Methods tested

| Method | Description |
|---|---|
| `preserve_original_case_baseline` | Preserve synthetic input/expected output |
| `zig_compiler_discovery_checker` | Zig binary discovery |
| `zig_harness_compile_checker` | Compile with detected Zig version |
| `arena_allocator_observer` | ArenaAllocator, deinit/reset markers |
| `fixed_buffer_allocator_observer` | FixedBufferAllocator, OOM, reset |
| `fallback_allocator_policy_marker` | Fixed buffer → arena fallback policy |
| `clone_lifetime_policy_marker` | Clone values to long-lived allocator |
| `arraylist_allocator_marker` | `std.ArrayList` with explicit allocator + deinit |
| `zeroing_scope_marker` | Zeroing not guaranteed, stale-memory caveats |
| `debug_test_allocator_context_marker` | Debug/test allocators, leak detection context |
| `no_destructor_policy_marker` | Explicit deinit, `defer`, no RAII |
| `external_memory_model_not_tested_marker` | GC/RAII/Rust, HTTP server, async lifetimes – not tested |
| `copy_size_timing_marker` | File sizes, timing, subprocess count |
| `naive_allocator_policy_marker` | Forgets deinit, assumes arena values outlive arena, assumes fixed buffers never fail, assumes reset zeroes memory – **fails 1/48 cases (expected)** |

## Results

**Compiler:** Zig 0.14.1

### Per-method breakdown

| Method | success | fail | skip | not_tested |
|---|---|---|---|---|
| arena_allocator_observer | 4 | 0 | 0 | 0 |
| fixed_buffer_allocator_observer | 3 | 0 | 0 | 0 |
| fallback_allocator_policy_marker | 2 | 0 | 0 | 0 |
| clone_lifetime_policy_marker | 2 | 0 | 0 | 0 |
| naive_allocator_policy_marker | 29 | **1** | 6 | 10 |

Full table in [RESULTS.md](RESULTS.md).

### Naive failures

| Case ID | Fail Reason |
|---|---|
| `missing_deinit_expected_naive_fail_01` | missing_deinit_expected_naive_fail |

See [RESULTS.md](RESULTS.md) for full tables, skip matrix, and per-case artifacts (`results_rows.csv`, `results_rows.json`).

## Scope / Safety

This is a **toy local lab, not a production memory allocator.**

| Out of scope | Reason |
|---|---|
| Real HTTP server / web framework | Not a production service |
| JSON parser benchmark | No real JSON corpus |
| Production memory allocator | Toy harness only |
| Security zeroization library | Zeroing not proved |
| Real request processor | Synthetic data only |
| GC / RAII / Rust comparison impl | HN discussion context only |
| Fuzzer / sanitizer / static analyzer | Not a security tool |
| Production memory safety proof | Toy lab, not a verifier |

### Synthetic data only

Fake labels used: `fake_request`, `demo_route`, `synthetic_response`, `toy_user_name`, `example_payload`, `sample_header`, `fake_json_value`, `demo_cache_key`, `synthetic_session`, `toy_arena_case`, `fictional_request_body`, `fake_long_lived_value`, `sample_temp_buffer`, `demo_allocator_case`, `synthetic_lifetime_case`.

No real files, credentials, HTTP traffic, request headers, cookies, JSON corpora, logs, production workloads, external validators, or network access during the benchmark.

### Invalid memory – not run

| Invalid operation | Status |
|---|---|
| use-after-free | not_run |
| stale-memory reads | not_run |
| wrong-owner free | not_run |
| double free | not_run |
| intentional leaks | not_run |

No intentional UB. No huge allocations.

## Running the lab

### Generate cases + run

```bash
python3 -m py_compile generate_cases.py run_lab.py
python3 generate_cases.py   # writes cases.json (48 cases)
python3 run_lab.py          # finds zig, builds harness, runs cases, writes RESULTS.md
```

`run_lab.py` searches for `zig` in PATH and common locations. No root / package manager / network required.

### Zig harness directly

```bash
zig version
zig fmt --check allocator_lifetime_lab.zig
zig build-exe allocator_lifetime_lab.zig -O ReleaseSafe
./allocator_lifetime_lab cases.json
```

## What this lab does NOT test

| Not tested | Notes |
|---|---|
| Real HTTP servers / web frameworks | No production service |
| Real JSON parsing / secrets / zeroization | Synthetic data only |
| Async / coroutine lifetimes | HN discussion context |
| Allocator internals across Zig versions | Tested on 0.14.1 only |
| GC / RAII / Rust ownership | Language comparison context only |
| Sanitizers / fuzzers / Valgrind | Not a security tool |
| Production memory safety | Toy lab, not a verifier |
| External allocator libraries | Stdlib only |

Zig allocator ergonomics, JSON parse lifetimes, zeroing policies, GC/RAII/Rust comparisons, and async lifetimes are **HN discussion context, not locally reproduced**.

## References

| Resource | URL |
|---|---|
| HN thread | https://news.ycombinator.com/item?id=40682863 |
| Article | https://www.openmymind.net/Leveraging-Zigs-Allocators/ |
| Zig language | https://ziglang.org/documentation/master/ |
| `std.mem.Allocator` | https://ziglang.org/documentation/master/std/#std.mem.Allocator |
| `std.heap.ArenaAllocator` | https://ziglang.org/documentation/master/std/#std.heap.ArenaAllocator |
| `std.heap.FixedBufferAllocator` | https://ziglang.org/documentation/master/std/#std.heap.FixedBufferAllocator |

## License

MIT
