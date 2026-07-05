const std = @import("std");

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
