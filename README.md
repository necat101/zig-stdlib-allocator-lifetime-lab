# zig-stdlib-allocator-lifetime-lab

Toy local correctness and safety lab about **Zig `std.mem.Allocator` lifetimes** – driven by [HN thread 40682863: "Leveraging Zig's Allocators"](https://news.ycombinator.com/item?id=40682863).

The linked article is about using Zig allocators in a small HTTP-server-style example. The HN discussion broadens into allocator lifetimes, request-scoped arenas, retaining values after parse/request scope, clone-versus-retain decisions, arena reset, fixed-buffer fallback, allocator wrappers, zeroing, stale memory, sensitive data, explicit deinit, lack of destructors, O(1) freeing, debug/test allocators, GC tradeoffs, RAII tradeoffs, Rust ownership comparisons, real web-server complexity, async/coroutine/request lifetime concerns, and whether the real problem is Zig, manual memory management, or unclear ownership policy.

## What Hacker News users were actually debating

> **Hacker News thread access:** the HN Firebase API CLI (`python3 ./hackernews get-item --id 40682863`) was used to read the linked HN thread before writing this sentiment summary. See [`hn_thread_evidence.md`](hn_thread_evidence.md) and `hn_nodes_sanitized.json` (~57 KB, 120 nodes) for auditable evidence.

HN commenters discussed Zig allocator design far beyond the article's HTTP-server example. Paraphrased themes (not direct quotes):

- **Explicit allocator passing / `std.mem.Allocator`** – Allocator composition came up repeatedly. Commenters liked that allocation policy is explicit in function signatures.

- **ArenaAllocator / per-request lifetimes** – Arenas are attractive for request-scoped data. `arena.deinit()` vs `arena.reset()` / `retain_with_limit` came up. O(1) arena teardown vs walking data structures / calling destructors.

- **FixedBufferAllocator / fallback allocation** – Bounded allocations, deterministic OOM behavior, fallback allocation preferring a fixed buffer then arena/root allocator.

- **JSON parse lifetimes / retaining values** – "When I read json I always end up holding onto values from some of the keys." Receiver must know it has to clone values if they need to outlive the parse arena. "You can pass the json deserializer an allocator that is appropriate for the lifetime of the object you want to get out of it, so often no copying is required." But: "Need varies. Some memory needs to be still alive after the parse process."

- **No automatically-invoked destructors in Zig** – Explicitly stated: "There are no automatically-invoked destructors in Zig." `defer deinit` helps but programmer still chooses lifetime boundaries. RAII / value semantics debate: HashMap.put is "sort of terrifying" because ownership/lifetimes are separate from the container.

- **Zeroing memory / stale data** – Extended debate: zero on allocation vs zero on free, sensitive data leakage, allocator reuse can leak stale data. Performance numbers: 8KB zeroing ~70 nanoseconds on Xeon. "Zeroing memory is very cheap, but not zeroing it is even cheaper." "Generally, you 0 on free in secure environments to avoid leaking secrets." vs "I think it is not the responsibility of memory allocators to do the zero work."

- **Test allocators / leak detection** – Debug/test allocators came up. "Unit tests are trivial because you can probably use a single arena that is only reset once at the end of the test."

- **GC / RAII / Rust / C malloc comparisons** – "Zig really leaves open ONE door, which is temporal memory safety." "Dangling references is about the only C problem that Zig doesn't fix." Rust stdlib aborts on allocation failure.

- **Per-request state vs long-lived caches** – "It's probably normal in Zig to use one allocator for your caches, and another allocator for your per-request state."

- **Cache value cloning** – Values that outlive request scope need to be cloned to a longer-lived allocator. "You're going to have to keep the allocator alive for the entire lifetime you use any data whatsoever from the JSON. Or clone it manually."

- **O(1) arena teardown** – "You can have an arbitrary number of object that can all be freed in O(1), instead of traversing a tree and calling individual destructors."

- **Async / coroutine / request lifetime** – Arena per request/connection, actor-style memory.

The README reflects the actual HN discussion themes, not just the article title.

## What this lab does

A tiny reproducible Zig stdlib harness testing allocator lifetimes:

- **Allocator is an explicit parameter** – `std.mem.Allocator` makes allocation policy visible
- **ArenaAllocator simplifies request-scoped cleanup** – many allocations freed in O(1) via `arena.deinit()`
- **Arena reset vs deinit** – `reset()` with `retain_capacity` reduces repeated upstream allocation
- **Values outliving an arena must be cloned** – into a longer-lived allocator
- **FixedBufferAllocator bounds allocations** – deterministic OOM behavior, no heap
- **Fallback allocation** – fixed buffer first, then arena/root allocator
- **Zig has explicit deinit, no automatic destructors** – `defer` helps but programmer chooses boundaries
- **Zeroing is NOT guaranteed** – allocator reuse / stale memory caveats
- **Test/debug allocators** – leak detection context, not production safety proof

**48 deterministic synthetic cases:**

allocator_explicit_parameter, fmt_allocPrint_requires_allocator, arena_per_request_deinit, arena_reset_scope, arena_reset_retain_capacity, arena_reuse_local_observation, arena_value_not_retained_after_deinit_not_run, clone_to_long_lived_allocator, retain_entire_arena_scope, fixed_buffer_exact_fit, fixed_buffer_out_of_memory, fixed_buffer_reset, fixed_buffer_no_heap_policy, fallback_fixed_then_arena, fallback_records_primary_or_fallback, fallback_oversized_allocation, allocator_free_owned_slice, allocator_free_wrong_owner_not_run, double_free_not_run, use_after_arena_deinit_not_run, stale_memory_read_not_run, zeroing_not_guaranteed, explicit_zero_before_free_context, sensitive_data_zeroization_not_proved, debug_allocator_context, test_allocator_leak_detection_context, leak_intentionally_not_run, no_destructor_policy, defer_deinit, missing_deinit_expected_naive_fail, request_scoped_temp_value, long_lived_cache_value, cache_value_must_clone, json_parse_lifetime_context, std_json_not_required, arraylist_with_allocator, arraylist_deinit, arraylist_items_lifetime, page_allocator_context, root_allocator_context, allocation_failure_handled, oom_not_panic_policy, per_request_arena_vs_global_allocator, actor_or_coroutine_lifetime_context_not_tested, gc_raii_rust_context_not_tested, http_server_not_tested, production_allocator_not_tested, safety_caveat.

## Methods tested

- `preserve_original_case_baseline` – preserve synthetic input/expected output
- `zig_compiler_discovery_checker` – Zig binary discovery
- `zig_harness_compile_checker` – compile with detected Zig version
- `arena_allocator_observer` – ArenaAllocator, deinit/reset markers
- `fixed_buffer_allocator_observer` – FixedBufferAllocator, OOM, reset
- `fallback_allocator_policy_marker` – fixed buffer → arena fallback policy
- `clone_lifetime_policy_marker` – clone values to long-lived allocator
- `arraylist_allocator_marker` – `std.ArrayList` with explicit allocator + deinit
- `zeroing_scope_marker` – zeroing not guaranteed, stale-memory caveats
- `debug_test_allocator_context_marker` – debug/test allocators, leak detection context
- `no_destructor_policy_marker` – explicit deinit, `defer`, no RAII
- `external_memory_model_not_tested_marker` – GC/RAII/Rust, HTTP server, async lifetimes – not tested
- `copy_size_timing_marker` – file sizes, timing, subprocess count
- `naive_allocator_policy_marker` – forgets deinit, assumes arena values outlive arena, assumes fixed buffers never fail, assumes reset zeroes memory, assumes fallback has no ownership consequences – **fails 1/48 cases (expected)**
- `external_sort_truth_not_tested_marker` – production allocators, GC/RAII/Rust – intentionally not tested

## Results

**Compiler:** Zig 0.14.1

| Method | success | fail | skip | not_tested |
|---|---|---|---|---|
| arena_allocator_observer | 4 | 0 | 0 | 0 |
| fixed_buffer_allocator_observer | 3 | 0 | 0 | 0 |
| fallback_allocator_policy_marker | 2 | 0 | 0 | 0 |
| clone_lifetime_policy_marker | 2 | 0 | 0 | 0 |
| naive_allocator_policy_marker | 29 | **1** | 6 | 10 |

Naive allocator fails on: missing_deinit_expected_naive_fail.

See [RESULTS.md](RESULTS.md) for full tables, skip matrix, and per-case artifacts (`results_rows.csv`, `results_rows.json`).

## Scope / Safety

This is a **toy local lab, not a production memory allocator.** Specifically NOT:

- a real HTTP server / web framework
- a JSON parser benchmark
- a production memory allocator
- a security zeroization library
- a real request processor
- a GC / RAII / Rust comparison implementation
- a fuzzer / sanitizer / static analyzer
- a proof of production memory safety

Uses only **deterministic synthetic request labels and response strings** generated by the repo itself. Fake labels: `fake_request`, `demo_route`, `synthetic_response`, `toy_user_name`, `example_payload`, `sample_header`, `fake_json_value`, `demo_cache_key`, `synthetic_session`, `toy_arena_case`, `fictional_request_body`, `fake_long_lived_value`, `sample_temp_buffer`, `demo_allocator_case`, `synthetic_lifetime_case`.

No real files, credentials, HTTP traffic, request headers, cookies, JSON corpora, logs, production workloads, external validators, or network access during the benchmark.

Invalid memory operations (use-after-free, stale-memory reads, wrong-owner free, double free, intentional leaks) are **marked `not_run` and never executed**. No intentional UB. No huge allocations.

## Running the lab

```bash
python3 -m py_compile generate_cases.py run_lab.py
python3 generate_cases.py   # writes cases.json (48 cases)
python3 run_lab.py          # finds zig, builds harness, runs cases, writes RESULTS.md
```

`run_lab.py` searches for `zig` in PATH and common locations. No root / package manager / network required. If no Zig compiler is available, the run honestly records that and does not claim Zig harness validation.

Zig harness compile+run:
```bash
zig version
zig fmt --check allocator_lifetime_lab.zig
zig build-exe allocator_lifetime_lab.zig -O ReleaseSafe
./allocator_lifetime_lab cases.json
```

## What this lab does NOT test

- Real HTTP servers / web frameworks
- Real JSON parsing / real secrets / production zeroization
- Async / coroutine lifetimes
- Allocator internals across Zig versions
- GC / RAII / Rust ownership implementations
- Sanitizers, fuzzers, static analyzers, Valgrind
- Production memory safety
- External allocator libraries / benchmark suites

Zig allocator ergonomics, JSON parse lifetimes, zeroing policies, GC/RAII/Rust comparisons, and async lifetimes are **HN discussion context, not locally reproduced**.

## References

- HN thread: https://news.ycombinator.com/item?id=40682863
- Article: https://www.openmymind.net/Leveraging-Zigs-Allocators/
- Zig language: https://ziglang.org/documentation/master/
- `std.mem.Allocator`: https://ziglang.org/documentation/master/std/#std.mem.Allocator
- `std.heap.ArenaAllocator`: https://ziglang.org/documentation/master/std/#std.heap.ArenaAllocator
- `std.heap.FixedBufferAllocator`: https://ziglang.org/documentation/master/std/#std.heap.FixedBufferAllocator

## License

MIT
