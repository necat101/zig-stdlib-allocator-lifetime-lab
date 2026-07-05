#!/usr/bin/env python3
"""Generate deterministic Zig allocator-lifetime test cases."""
import json

cases = []

def add(cid, category, **kw):
    c = {"case_id": cid, "category": category}
    c.update(kw)
    cases.append(c)

def base(**kw):
    d = dict(
        fake_record_name="toy_allocator_case",
        synthetic_request_label="fake_request",
        allocation_size=64,
        synthetic_response_preview="synthetic_response",
        allocator_policy_label="arena_policy",
        expected_owner_label="arena",
        expected_lifetime_label="request_scoped",
        expected_deinit_reset_behavior="deinit",
        expected_fallback_source="n/a",
        expected_allocation_result="success",
        expected_oom_result="n/a",
        expected_clone_retain_policy="n/a",
        operation_label="alloc",
        zig_feature_needed="std.mem.Allocator",
        context_label="arena_policy",
        expected_status="success",
        expected_zig_harness_observation="allocation_ok",
        expected_arena_observation="arena_ok",
        expected_fixed_buffer_observation="n/a",
        expected_fallback_observation="n/a",
        expected_lifetime_observation="lifetime_ok",
        expected_clone_observation="n/a",
        expected_zeroing_truth="not_tested",
        expected_production_service_truth="not_tested",
        expected_fail_reason="",
        naive_expected_to_fail=False,
    )
    d.update(kw)
    return d

# Allocator explicit parameter
add("allocator_explicit_parameter_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="allocator_explicit_parameter",
    expected_owner_label="caller", expected_lifetime_label="explicit",
    context_label="allocator_policy"))

add("fmt_allocPrint_requires_allocator_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="demo_route", allocation_size=48,
    allocator_policy_label="fmt_allocPrint_allocator",
    operation_label="allocPrint",
    context_label="allocator_policy"))

# Arena cases
add("arena_per_request_deinit_marker_01", "arena_policy", **base(
    fake_record_name="toy_arena_case",
    synthetic_request_label="fake_request", allocation_size=128,
    allocator_policy_label="arena_per_request",
    expected_owner_label="arena", expected_lifetime_label="request_scoped",
    expected_deinit_reset_behavior="deinit",
    expected_arena_observation="arena_deinit_ok",
    context_label="arena_policy"))

add("arena_reset_scope_marker_01", "arena_policy", **base(
    fake_record_name="toy_arena_case",
    synthetic_request_label="synthetic_response", allocation_size=64,
    allocator_policy_label="arena_reset",
    expected_deinit_reset_behavior="reset",
    expected_arena_observation="arena_reset_ok",
    context_label="arena_policy"))

add("arena_reset_retain_capacity_marker_01", "arena_policy", **base(
    fake_record_name="toy_arena_case",
    synthetic_request_label="fake_request", allocation_size=256,
    allocator_policy_label="arena_reset_retain_capacity",
    expected_deinit_reset_behavior="reset_retain_capacity",
    expected_arena_observation="arena_reset_retain_ok",
    context_label="arena_policy"))

add("arena_reuse_local_observation_marker_01", "arena_policy", **base(
    fake_record_name="toy_arena_case",
    synthetic_request_label="synthetic_response", allocation_size=64,
    allocator_policy_label="arena_reuse",
    expected_arena_observation="arena_reuse_ok",
    context_label="arena_policy"))

add("arena_value_not_retained_after_deinit_not_run_01", "lifetime_policy", **base(
    fake_record_name="synthetic_lifetime_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="arena_value_not_retained",
    expected_owner_label="arena", expected_lifetime_label="invalid_after_deinit",
    expected_zig_harness_observation="not_run_invalid_lifetime",
    expected_arena_observation="not_run",
    expected_lifetime_observation="not_run",
    expected_status="skip",
    expected_fail_reason="arena_value_not_retained_after_deinit",
    context_label="lifetime_policy"))

# Clone to long-lived
add("clone_to_long_lived_allocator_marker_01", "clone_policy", **base(
    fake_record_name="fake_long_lived_value",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="clone_to_long_lived",
    expected_owner_label="long_lived_allocator",
    expected_lifetime_label="long_lived",
    expected_clone_retain_policy="clone",
    expected_clone_observation="clone_ok",
    expected_lifetime_observation="lifetime_ok",
    context_label="clone_policy"))

add("retain_entire_arena_scope_marker_01", "lifetime_policy", **base(
    fake_record_name="synthetic_lifetime_case",
    synthetic_request_label="demo_route", allocation_size=128,
    allocator_policy_label="retain_entire_arena",
    expected_owner_label="arena", expected_lifetime_label="arena_scoped",
    expected_clone_retain_policy="retain_arena",
    context_label="lifetime_policy"))

# FixedBufferAllocator
add("fixed_buffer_exact_fit_marker_01", "fixed_buffer_policy", **base(
    fake_record_name="sample_temp_buffer",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="fixed_buffer_exact_fit",
    expected_owner_label="fixed_buffer",
    expected_fixed_buffer_observation="exact_fit_ok",
    context_label="fixed_buffer_policy"))

add("fixed_buffer_out_of_memory_marker_01", "fixed_buffer_policy", **base(
    fake_record_name="sample_temp_buffer",
    synthetic_request_label="fake_request", allocation_size=8192,
    allocator_policy_label="fixed_buffer_oom",
    expected_allocation_result="oom",
    expected_oom_result="out_of_memory",
    expected_fixed_buffer_observation="oom_handled",
    expected_status="error",
    expected_fail_reason="fixed_buffer_out_of_memory",
    context_label="fixed_buffer_policy"))

add("fixed_buffer_reset_marker_01", "fixed_buffer_policy", **base(
    fake_record_name="sample_temp_buffer",
    synthetic_request_label="synthetic_response", allocation_size=32,
    allocator_policy_label="fixed_buffer_reset",
    expected_deinit_reset_behavior="reset",
    expected_fixed_buffer_observation="reset_ok",
    context_label="fixed_buffer_policy"))

add("fixed_buffer_no_heap_policy_marker_01", "fixed_buffer_policy", **base(
    fake_record_name="sample_temp_buffer",
    synthetic_request_label="demo_route", allocation_size=16,
    allocator_policy_label="fixed_buffer_no_heap",
    expected_fixed_buffer_observation="no_heap_ok",
    context_label="fixed_buffer_policy"))

# Fallback allocator
add("fallback_fixed_then_arena_marker_01", "fallback_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=128,
    allocator_policy_label="fallback_fixed_then_arena",
    expected_fallback_source="arena",
    expected_fallback_observation="fallback_ok",
    context_label="fallback_policy"))

add("fallback_records_primary_or_fallback_marker_01", "fallback_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="synthetic_response", allocation_size=64,
    allocator_policy_label="fallback_records_source",
    expected_fallback_source="fixed_buffer",
    expected_fallback_observation="primary_ok",
    context_label="fallback_policy"))

add("fallback_oversized_allocation_marker_01", "fallback_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=4096,
    allocator_policy_label="fallback_oversized",
    expected_allocation_result="oom",
    expected_oom_result="out_of_memory",
    expected_fallback_observation="oom_handled",
    expected_status="error",
    expected_fail_reason="fallback_oversized_allocation",
    context_label="fallback_policy"))

# Free / ownership
add("allocator_free_owned_slice_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="free_owned_slice",
    operation_label="free",
    context_label="allocator_policy"))

add("allocator_free_wrong_owner_not_run_01", "lifetime_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="free_wrong_owner",
    expected_zig_harness_observation="not_run_invalid_free",
    expected_status="skip",
    expected_fail_reason="free_wrong_owner_not_run",
    context_label="lifetime_policy"))

add("double_free_not_run_01", "lifetime_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="double_free",
    expected_zig_harness_observation="not_run_invalid_free",
    expected_status="skip",
    expected_fail_reason="double_free_not_run",
    context_label="lifetime_policy"))

add("use_after_arena_deinit_not_run_01", "lifetime_policy", **base(
    fake_record_name="synthetic_lifetime_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="use_after_deinit",
    expected_zig_harness_observation="not_run_invalid_lifetime",
    expected_lifetime_observation="not_run",
    expected_status="skip",
    expected_fail_reason="use_after_arena_deinit_not_run",
    context_label="lifetime_policy"))

# Zeroing / stale memory
add("stale_memory_read_not_run_01", "zeroing_caveat", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="stale_memory_read",
    expected_zig_harness_observation="not_run_invalid_memory",
    expected_zeroing_truth="not_tested",
    expected_status="skip",
    expected_fail_reason="stale_memory_read_not_run",
    context_label="zeroing_caveat"))

add("zeroing_not_guaranteed_marker_01", "zeroing_caveat", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="zeroing_not_guaranteed",
    expected_zeroing_truth="not_guaranteed",
    context_label="zeroing_caveat"))

add("explicit_zero_before_free_context_marker_01", "zeroing_caveat", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="synthetic_response", allocation_size=32,
    allocator_policy_label="explicit_zero_before_free",
    expected_zeroing_truth="explicit_zero_policy",
    context_label="zeroing_caveat"))

add("sensitive_data_zeroization_not_proved_marker_01", "zeroing_caveat", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="sensitive_data_zeroization",
    expected_zeroing_truth="not_proved",
    expected_production_service_truth="not_tested",
    expected_status="not_tested",
    expected_zig_harness_observation="not_tested",
    expected_arena_observation="not_tested",
    expected_fixed_buffer_observation="not_tested",
    expected_fallback_observation="not_tested",
    expected_lifetime_observation="not_tested",
    expected_clone_observation="not_tested",
    context_label="zeroing_caveat",
    expected_fail_reason="sensitive_data_zeroization_not_proved"))

# Debug / test allocators
add("debug_allocator_context_marker_01", "debug_allocator_context", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="debug_allocator",
    expected_production_service_truth="not_tested",
    expected_status="not_tested",
    expected_zig_harness_observation="not_tested",
    expected_arena_observation="not_tested",
    expected_fixed_buffer_observation="not_tested",
    expected_fallback_observation="not_tested",
    expected_lifetime_observation="not_tested",
    expected_clone_observation="not_tested",
    context_label="debug_allocator_context",
    expected_fail_reason="debug_allocator_context_not_tested"))

add("test_allocator_leak_detection_context_marker_01", "debug_allocator_context", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="test_allocator_leak_detection",
    expected_production_service_truth="not_tested",
    expected_status="not_tested",
    expected_zig_harness_observation="not_tested",
    expected_arena_observation="not_tested",
    expected_fixed_buffer_observation="not_tested",
    expected_fallback_observation="not_tested",
    expected_lifetime_observation="not_tested",
    expected_clone_observation="not_tested",
    context_label="debug_allocator_context",
    expected_fail_reason="test_allocator_leak_detection_context"))

add("leak_intentionally_not_run_01", "debug_allocator_context", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="leak_intentionally",
    expected_zig_harness_observation="not_run_invalid_memory",
    expected_status="skip",
    expected_fail_reason="leak_intentionally_not_run",
    context_label="debug_allocator_context"))

# No destructor policy
add("no_destructor_policy_marker_01", "no_destructor_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="no_destructor",
    context_label="no_destructor_policy"))

add("defer_deinit_marker_01", "no_destructor_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="demo_route", allocation_size=32,
    allocator_policy_label="defer_deinit",
    expected_deinit_reset_behavior="defer_deinit",
    context_label="no_destructor_policy"))

add("missing_deinit_expected_naive_fail_01", "no_destructor_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="missing_deinit",
    expected_status="error",
    expected_fail_reason="missing_deinit_expected_naive_fail",
    naive_expected_to_fail=True,
    context_label="no_destructor_policy"))

# Request scoped / cache
add("request_scoped_temp_value_marker_01", "lifetime_policy", **base(
    fake_record_name="fake_request",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="request_scoped_temp",
    expected_owner_label="arena",
    expected_lifetime_label="request_scoped",
    context_label="lifetime_policy"))

add("long_lived_cache_value_marker_01", "lifetime_policy", **base(
    fake_record_name="demo_cache_key",
    synthetic_request_label="synthetic_response", allocation_size=128,
    allocator_policy_label="long_lived_cache",
    expected_owner_label="cache_allocator",
    expected_lifetime_label="long_lived",
    context_label="lifetime_policy"))

add("cache_value_must_clone_marker_01", "clone_policy", **base(
    fake_record_name="demo_cache_key",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="cache_value_must_clone",
    expected_owner_label="cache_allocator",
    expected_lifetime_label="long_lived",
    expected_clone_retain_policy="clone",
    expected_clone_observation="clone_ok",
    context_label="clone_policy"))

# JSON / ArrayList
add("json_parse_lifetime_context_marker_01", "std_json_context", **base(
    fake_record_name="fake_json_value",
    synthetic_request_label="fictional_request_body", allocation_size=128,
    allocator_policy_label="json_parse_lifetime",
    expected_owner_label="arena",
    expected_lifetime_label="parse_scoped",
    expected_production_service_truth="not_tested",
    expected_status="not_tested",
    expected_zig_harness_observation="not_tested",
    expected_arena_observation="not_tested",
    expected_fixed_buffer_observation="not_tested",
    expected_fallback_observation="not_tested",
    expected_lifetime_observation="not_tested",
    expected_clone_observation="not_tested",
    context_label="std_json_context",
    expected_fail_reason="json_parse_lifetime_context_not_tested"))

add("std_json_not_required_marker_01", "std_json_context", **base(
    fake_record_name="fake_json_value",
    synthetic_request_label="example_payload", allocation_size=64,
    allocator_policy_label="std_json_not_required",
    expected_production_service_truth="not_tested",
    expected_status="not_tested",
    expected_zig_harness_observation="not_tested",
    expected_arena_observation="not_tested",
    expected_fixed_buffer_observation="not_tested",
    expected_fallback_observation="not_tested",
    expected_lifetime_observation="not_tested",
    expected_clone_observation="not_tested",
    context_label="std_json_context",
    expected_fail_reason="std_json_not_required"))

add("arraylist_with_allocator_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="arraylist_with_allocator",
    operation_label="arraylist",
    context_label="allocator_policy"))

add("arraylist_deinit_marker_01", "no_destructor_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="synthetic_response", allocation_size=64,
    allocator_policy_label="arraylist_deinit",
    expected_deinit_reset_behavior="deinit",
    operation_label="arraylist",
    context_label="no_destructor_policy"))

add("arraylist_items_lifetime_marker_01", "lifetime_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="arraylist_items_lifetime",
    expected_owner_label="arraylist_allocator",
    expected_lifetime_label="arraylist_scoped",
    operation_label="arraylist",
    context_label="lifetime_policy"))

# Allocator sources
add("page_allocator_context_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=32,
    allocator_policy_label="page_allocator",
    expected_owner_label="page_allocator",
    context_label="allocator_policy"))

add("root_allocator_context_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="demo_route", allocation_size=32,
    allocator_policy_label="root_allocator",
    expected_owner_label="root_allocator",
    context_label="allocator_policy"))

# Allocation failure
add("allocation_failure_handled_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=64,
    allocator_policy_label="allocation_failure_handled",
    expected_allocation_result="checked",
    context_label="allocator_policy"))

add("oom_not_panic_policy_marker_01", "allocator_policy", **base(
    fake_record_name="demo_allocator_case",
    synthetic_request_label="fake_request", allocation_size=1024,
    allocator_policy_label="oom_not_panic",
    expected_allocation_result="error_union",
    context_label="allocator_policy"))

add("per_request_arena_vs_global_allocator_marker_01", "lifetime_policy", **base(
    fake_record_name="synthetic_session",
    synthetic_request_label="fake_request", allocation_size=128,
    allocator_policy_label="per_request_arena_vs_global",
    expected_owner_label="arena",
    expected_lifetime_label="request_scoped",
    context_label="lifetime_policy"))

# Not tested markers
for cid, cat, label, reason in [
    ("actor_or_coroutine_lifetime_context_not_tested_01", "production_service_not_tested", "actor_coroutine_lifetime", "actor_or_coroutine_lifetime_context_not_tested"),
    ("gc_raii_rust_context_not_tested_01", "production_service_not_tested", "gc_raii_rust", "gc_raii_rust_context_not_tested"),
    ("http_server_not_tested_01", "production_service_not_tested", "http_server", "http_server_not_tested"),
    ("production_allocator_not_tested_01", "production_service_not_tested", "production_allocator", "production_allocator_not_tested"),
    ("safety_caveat_01", "safety_scope", "safety_caveat", "toy_lab_safety_caveats"),
]:
    add(cid, cat, **base(
        fake_record_name="synthetic_session",
        synthetic_request_label="fake_request", allocation_size=32,
        allocator_policy_label=label,
        expected_production_service_truth="not_tested",
        expected_status="not_tested",
        expected_zig_harness_observation="not_tested",
        expected_arena_observation="not_tested",
        expected_fixed_buffer_observation="not_tested",
        expected_fallback_observation="not_tested",
        expected_lifetime_observation="not_tested",
        expected_clone_observation="not_tested",
        context_label=cat,
        expected_fail_reason=reason))

with open("cases.json", "w") as f:
    json.dump(cases, f, indent=2)
print(f"Wrote {len(cases)} cases to cases.json")
