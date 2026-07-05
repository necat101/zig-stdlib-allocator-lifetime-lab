# VERIFY.md — zig-stdlib-allocator-lifetime-lab

Fresh-clone verification transcript.

```
$ python3 -m py_compile generate_cases.py run_lab.py
$ python3 generate_cases.py
Wrote 48 cases to cases.json
$ python3 run_lab.py
Zig: zig | 0.14.1
Compile: 0 in 19.258s

Total rows: 271, Cases: 48, Methods: 14
Wrote RESULTS.md, results_rows.csv/json
```

**Environment:**
- Python: 3.12.3
- Platform: Linux-6.17.0-1009-aws-x86_64-with-glibc2.39
- Zig: 0.14.1
- Compile ok: True
- Binary size: 2739840 bytes

**Artifacts present:**
- cases.json (48 cases)
- allocator_lifetime_lab.zig (generated deterministically by run_lab.py)
- RESULTS.md
- results_rows.csv (271 rows)
- results_rows.json
- hn_thread_evidence.md
- hn_nodes_sanitized.json (120 nodes, ~57 KB)

**HN thread access:** Yes – Hacker News Firebase API CLI, thread 40682863, before README was written.

**No network / no package manager / no root** during benchmark run (except HN pre-read).

**Invalid memory not run:** use-after-free, stale-memory reads, wrong-owner free, double free, intentional leaks marked `not_run`, never executed.

**Production service not tested:** HTTP server, GC/RAII/Rust, async/coroutine lifetimes – HN discussion context only.

All 48 cases observed. Naive allocator failed 1 expected case (missing_deinit).
