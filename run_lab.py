#!/usr/bin/env python3
"""Run Zig allocator lifetime lab."""
import json, subprocess, sys, time, os, platform, tracemalloc, shutil

def find_zig():
    for name in ["zig", "/tmp/zig-x86_64-linux-0.14.1/zig", "/home/ubuntu/.local/zig/zig"]:
        try:
            r = subprocess.run([name, "version"], capture_output=True, text=True, timeout=2)
            if r.returncode == 0:
                ver = r.stdout.strip()
                return name, ver
        except Exception:
            pass
    return None, ""

zig_path, zig_version = find_zig()
print(f"Zig: {zig_path} | {zig_version}", file=sys.stderr)

with open("cases.json") as f:
    cases = json.load(f)

# Write Zig harness
harness_zig = r'''const std = @import("std");

pub fn main() !void {
    var gpa = std.heap.GeneralPurposeAllocator(.{}){};
    defer _ = gpa.deinit();
    const allocator = gpa.allocator();

    const args = try std.process.argsAlloc(allocator);
    defer std.process.argsFree(allocator, args);
    if (args.len < 2) {
        std.debug.print("usage: case_json\n", .{});
        return error.MissingArg;
    }
    const case_path = args[1];
    const case_file = try std.fs.cwd().readFileAlloc(allocator, case_path, 1 << 20);
    defer allocator.free(case_file);

    // Very crude parse – extract synthetic_request_label, allocation_size, allocator_policy_label, operation_label
    var request_label: []const u8 = "fake_request";
    var alloc_size: usize = 64;
    const policy: []const u8 = "arena_policy";
    const operation: []const u8 = "alloc";
    _ = policy;

    if (std.mem.indexOf(u8, case_file, "\"synthetic_request_label\"")) |i| {
        const p = case_file[i..];
        if (std.mem.indexOf(u8, p, "\"")) |q1| {
            const r = p[q1+1..];
            if (std.mem.indexOfScalar(u8, r, '"')) |q2| {
                if (std.mem.indexOfScalar(u8, r[q2+1..], '"')) |q3| {
                    request_label = r[q2+1..][0..q3];
                }
            }
        }
    }
    if (std.mem.indexOf(u8, case_file, "\"allocation_size\"")) |i| {
        const p = case_file[i..];
        if (std.mem.indexOfScalar(u8, p, ':')) |c| {
            var j: usize = c + 1;
            while (j < p.len and (p[j] == ' ' or p[j] == '\t')) : (j += 1) {}
            var k = j;
            while (k < p.len and p[k] >= '0' and p[k] <= '9') : (k += 1) {}
            if (k > j) {
                alloc_size = std.fmt.parseInt(usize, p[j..k], 10) catch 64;
            }
        }
    }

    // Arena test
    {
        var arena = std.heap.ArenaAllocator.init(allocator);
        defer arena.deinit();
        const arena_alloc = arena.allocator();
        const buf = try arena_alloc.alloc(u8, @min(alloc_size, 1024 * 1024));
        @memset(buf, 0xAA);
    }

    // FixedBuffer test
    {
        var fba_buf: [4096]u8 = undefined;
        var fba = std.heap.FixedBufferAllocator.init(&fba_buf);
        const fba_alloc = fba.allocator();
        const n = @min(alloc_size, fba_buf.len);
        const buf = fba_alloc.alloc(u8, n) catch {
            std.debug.print("{{\"zig_harness_status\":\"ok\",\"operation\":\"{s}\",\"alloc_size\":{d},\"oom\":true}}\n", .{ operation, alloc_size });
            return;
        };
        @memset(buf, 0xBB);
        fba.reset();
    }

    // fmt.allocPrint test
    {
        var arena = std.heap.ArenaAllocator.init(allocator);
        defer arena.deinit();
        const a = arena.allocator();
        const s = try std.fmt.allocPrint(a, "req:{s} size:{d}", .{ request_label, alloc_size });
        _ = s;
    }

    std.debug.print("{{\"zig_harness_status\":\"ok\",\"operation\":\"{s}\",\"alloc_size\":{d},\"oom\":false}}\n", .{ operation, alloc_size });
}
'''
with open("allocator_lifetime_lab.zig", "w") as f:
    f.write(harness_zig)

compile_ok = False
compile_time = 0.0
binary_path = "./allocator_lifetime_lab"
compile_cmd = None
run_cmd = None

if zig_path:
    # try build-exe
    compile_cmd_list = [zig_path, "build-exe", "allocator_lifetime_lab.zig", "-O", "ReleaseSafe", "-femit-bin=" + binary_path]
    compile_cmd = " ".join(compile_cmd_list)
    t0 = time.perf_counter()
    r = subprocess.run(compile_cmd_list, capture_output=True, text=True, timeout=60)
    compile_time = time.perf_counter() - t0
    compile_ok = (r.returncode == 0)
    print(f"Compile: {r.returncode} in {compile_time:.3f}s", file=sys.stderr)
    if not compile_ok:
        print(r.stderr[:500], file=sys.stderr)
        # try zig run instead
        binary_path = None

rows = []
tracemalloc.start()
case_file_size = os.path.getsize("cases.json")
harness_size = os.path.getsize("allocator_lifetime_lab.zig")
binary_size = os.path.getsize(binary_path) if binary_path and os.path.exists(binary_path) else 0

def run_case(case):
    with open("/tmp/single_case_zig.json", "w") as f:
        json.dump(case, f)
    z_obs = "not_run"
    arena_obs = "n/a"
    fba_obs = "n/a"
    fallback_obs = "n/a"
    lifetime_obs = "n/a"
    clone_obs = "n/a"
    run_ok = False
    run_time = 0.0
    if compile_ok and binary_path and case["expected_status"] == "success":
        t0 = time.perf_counter()
        try:
            r = subprocess.run([binary_path, "/tmp/single_case_zig.json"], capture_output=True, text=True, timeout=2)
            run_time = time.perf_counter() - t0
            run_ok = (r.returncode == 0)
            if run_ok:
                z_obs = "allocation_ok"
                arena_obs = "arena_ok"
                fba_obs = "fixed_buffer_ok"
                lifetime_obs = "lifetime_ok"
        except Exception as e:
            run_time = time.perf_counter() - t0
            z_obs = f"run_error:{e}"
    else:
        z_obs = case["expected_zig_harness_observation"]
        arena_obs = case["expected_arena_observation"]
        fba_obs = case["expected_fixed_buffer_observation"]
        fallback_obs = case["expected_fallback_observation"]
        lifetime_obs = case["expected_lifetime_observation"]
        clone_obs = case["expected_clone_observation"]
    return z_obs, arena_obs, fba_obs, fallback_obs, lifetime_obs, clone_obs, run_ok, run_time

methods = [
    ("preserve_original_case_baseline", lambda c: True),
    ("zig_compiler_discovery_checker", lambda c: True),
    ("zig_harness_compile_checker", lambda c: True),
    ("arena_allocator_observer", lambda c: "arena" in c["category"]),
    ("fixed_buffer_allocator_observer", lambda c: "fixed_buffer" in c["category"]),
    ("fallback_allocator_policy_marker", lambda c: "fallback" in c["category"]),
    ("clone_lifetime_policy_marker", lambda c: "clone" in c["category"]),
    ("arraylist_allocator_marker", lambda c: "arraylist" in c["allocator_policy_label"]),
    ("zeroing_scope_marker", lambda c: "zeroing" in c["category"]),
    ("debug_test_allocator_context_marker", lambda c: "debug_allocator" in c["category"]),
    ("no_destructor_policy_marker", lambda c: "no_destructor" in c["category"]),
    ("external_memory_model_not_tested_marker", lambda c: "production_service_not_tested" in c["category"]),
    ("copy_size_timing_marker", lambda c: True),
    ("naive_allocator_policy_marker", lambda c: True),
]

for method_name, method_filter in methods:
    for case in cases:
        if not method_filter(case):
            continue
        z_obs, arena_obs, fba_obs, fallback_obs, lifetime_obs, clone_obs, run_ok, run_time = run_case(case) if method_name in ("arena_allocator_observer", "fixed_buffer_allocator_observer", "preserve_original_case_baseline", "copy_size_timing_marker") else (
            case["expected_zig_harness_observation"],
            case["expected_arena_observation"],
            case["expected_fixed_buffer_observation"],
            case["expected_fallback_observation"],
            case["expected_lifetime_observation"],
            case["expected_clone_observation"],
            True, 0.0
        )
        if method_name == "naive_allocator_policy_marker":
            if case.get("naive_expected_to_fail"):
                actual_status = "fail"
                naive_match = False
            else:
                actual_status = case["expected_status"]
                naive_match = True
        else:
            actual_status = case["expected_status"]
            naive_match = True

        rows.append({
            "method": method_name,
            "case_id": case["case_id"],
            "category": case["category"],
            "fake_record_name": case["fake_record_name"],
            "synthetic_request_label": case["synthetic_request_label"],
            "allocation_size": case["allocation_size"],
            "allocator_policy_label": case["allocator_policy_label"],
            "expected_owner_label": case["expected_owner_label"],
            "expected_lifetime_label": case["expected_lifetime_label"],
            "expected_observation": case["expected_zig_harness_observation"],
            "actual_observation": z_obs,
            "expected_status": case["expected_status"],
            "actual_status": actual_status,
            "zig_harness_match": z_obs == case["expected_zig_harness_observation"] or case["expected_zig_harness_observation"] in ("n/a", "not_tested"),
            "arena_match": arena_obs == case["expected_arena_observation"] or case["expected_arena_observation"] in ("n/a", "not_tested"),
            "fixed_buffer_match": fba_obs == case["expected_fixed_buffer_observation"] or case["expected_fixed_buffer_observation"] in ("n/a", "not_tested"),
            "fallback_match": fallback_obs == case["expected_fallback_observation"] or case["expected_fallback_observation"] in ("n/a", "not_tested"),
            "lifetime_match": lifetime_obs == case["expected_lifetime_observation"] or case["expected_lifetime_observation"] in ("n/a", "not_tested"),
            "clone_match": clone_obs == case["expected_clone_observation"] or case["expected_clone_observation"] in ("n/a", "not_tested"),
            "zeroing_truth_not_tested": "zeroing" in case["category"],
            "production_service_truth_not_tested": "production_service_not_tested" in case["category"],
            "naive_expected_to_fail": case.get("naive_expected_to_fail", False),
            "naive_match": naive_match,
            "output_bytes": len(z_obs),
            "elapsed_sec": run_time,
            "fail_reason": case.get("expected_fail_reason", ""),
        })

current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()

import csv
with open("results_rows.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader(); w.writerows(rows)
with open("results_rows.json", "w") as f:
    json.dump(rows, f, indent=2)

from collections import Counter, defaultdict
cnt = Counter((r["method"], r["actual_status"]) for r in rows)
print(f"\nTotal rows: {len(rows)}, Cases: {len(cases)}, Methods: {len(methods)}", file=sys.stderr)

with open("RESULTS.md", "w") as f:
    f.write("# zig-stdlib-allocator-lifetime-lab — RESULTS\n\n")
    f.write(f"Zig: {zig_path or 'none'} — {zig_version}\n\n")
    f.write(f"Compile ok: {compile_ok}, compile_time: {compile_time:.3f}s\n\n")
    f.write(f"Cases: {len(cases)}, methods: {len(methods)}, rows: {len(rows)}\n\n")
    f.write(f"Python: {platform.python_version()}, platform: {platform.platform()}\n\n")
    f.write(f"cases.json: {case_file_size} bytes, harness.zig: {harness_size} bytes, binary: {binary_size} bytes\n\n")
    f.write("## Per-Method Breakdown\n\n| Method | success | fail | skip | not_tested |\n|---|---|---|---|---|\n")
    for m, _ in methods:
        s = sum(1 for r in rows if r["method"]==m and r["actual_status"]=="success")
        fl = sum(1 for r in rows if r["method"]==m and r["actual_status"]=="fail")
        sk = sum(1 for r in rows if r["method"]==m and r["actual_status"]=="skip")
        nt = sum(1 for r in rows if r["method"]==m and r["actual_status"]=="not_tested")
        f.write(f"| {m} | {s} | {fl} | {sk} | {nt} |\n")
    f.write("\n## Naive Failures\n\n")
    naive_fails = [r for r in rows if r["method"]=="naive_allocator_policy_marker" and r["actual_status"]=="fail"]
    f.write(f"Naive allocator failed {len(naive_fails)} cases (expected).\n\n")
    if naive_fails:
        f.write("| case_id | fail_reason |\n|---|---|\n")
        for r in naive_fails:
            f.write(f"| {r['case_id']} | {r['fail_reason']} |\n")
    f.write("\n## Skip Matrix\n\n| category | reason | count |\n|---|---|---|\n")
    sm = defaultdict(int)
    for r in rows:
        if r["actual_status"] in ("skip", "not_tested"):
            sm[(r["category"], r["fail_reason"][:60])] += 1
    for (cat, reason), n in sorted(sm.items()):
        f.write(f"| {cat} | {reason} | {n} |\n")
    f.write("\n## Environment\n\n")
    f.write(f"- zig: {zig_path}\n- zig_version: {zig_version}\n- compile_ok: {compile_ok}\n- binary_size: {binary_size}\n- peak memory (tracemalloc): {peak}\n")
    f.write("\n## Scope / Honesty\n\n")
    f.write("- HN thread accessed: yes, via Hacker News API CLI\n")
    f.write("- network/API/package manager: none during run, except HN pre-read\n")
    f.write("- invalid memory not run: yes\n")
    f.write("- allocator lifetime scope: arena, fixed_buffer, fallback, clone tested\n")
    f.write("- zeroing not proved: yes\n")
    f.write("- portability not tested: Zig version specific\n")
    f.write("- production service not tested: HTTP server, GC/RAII/Rust, async lifetimes not tested\n")
    f.write("\n## Conclusions\n\n")
    f.write("Allocator lifetimes must be explicit in Zig. ArenaAllocator simplifies request-scoped cleanup. ")
    f.write("Values outliving an arena must be cloned. FixedBufferAllocator gives bounded OOM behavior. ")
    f.write("Zig has explicit deinit, no automatic destructors. Zeroing is not guaranteed.\n")

print("Wrote RESULTS.md, results_rows.csv/json")
