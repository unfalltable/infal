// Compiler-Backed Machine-Readable Language Specification, EBNF Grammar,
// Concurrency & Resource Lifecycle Spec, Diagnostic Catalog & Low-Token Primer Slicer
// (`crates/infal-ir/src/spec_catalog.rs`).
//
// Single source of truth consumed by `infal spec`, `infal describe`, `infal primer --core/--module/--topic`,
// and MCP `infal_spec` / `infal_describe`. Cross-checked in unit tests against `stdlib_registry.rs`.

use crate::json::JsonValue;

#[derive(Debug, Clone, Copy)]
pub struct SymbolSpec {
    pub symbol: &'static str,
    pub namespace: &'static str,
    pub kind: &'static str,
    pub params: &'static str,
    pub returns: &'static str,
    pub effect: &'static str,
    pub required_policy: &'static str,
    pub result_taint: &'static str,
    pub replay_mode: &'static str,
    pub traps: &'static str,
    pub summary: &'static str,
}

impl SymbolSpec {
    pub fn to_json(&self) -> JsonValue {
        let traps: Vec<JsonValue> = self
            .traps
            .split(',')
            .map(|s| s.trim())
            .filter(|s| !s.is_empty())
            .map(|s| JsonValue::String(s.to_string()))
            .collect();
        JsonValue::Object(vec![
            ("symbol".to_string(), JsonValue::String(self.symbol.to_string())),
            ("namespace".to_string(), JsonValue::String(self.namespace.to_string())),
            ("kind".to_string(), JsonValue::String(self.kind.to_string())),
            (
                "signature".to_string(),
                JsonValue::String(format!("{}{} -> {}", self.symbol, self.params, self.returns)),
            ),
            ("params".to_string(), JsonValue::String(self.params.to_string())),
            ("returns".to_string(), JsonValue::String(self.returns.to_string())),
            ("effect".to_string(), JsonValue::String(self.effect.to_string())),
            (
                "requiredPolicy".to_string(),
                JsonValue::String(self.required_policy.to_string()),
            ),
            (
                "resultTaint".to_string(),
                JsonValue::String(self.result_taint.to_string()),
            ),
            (
                "replayMode".to_string(),
                JsonValue::String(self.replay_mode.to_string()),
            ),
            ("traps".to_string(), JsonValue::Array(traps)),
            ("summary".to_string(), JsonValue::String(self.summary.to_string())),
        ])
    }
}

macro_rules! pure_sym {
    ($sym:expr, $ns:expr, $params:expr, $ret:expr, $traps:expr, $sum:expr) => {
        SymbolSpec {
            symbol: $sym,
            namespace: $ns,
            kind: "stdlib_pure",
            params: $params,
            returns: $ret,
            effect: "pure",
            required_policy: "none",
            result_taint: "PRESERVED",
            replay_mode: "deterministic_pure",
            traps: $traps,
            summary: $sum,
        }
    };
}

macro_rules! cap_sym {
    ($sym:expr, $ns:expr, $params:expr, $ret:expr, $eff:expr, $pol:expr, $taint:expr, $rep:expr, $traps:expr, $sum:expr) => {
        SymbolSpec {
            symbol: $sym,
            namespace: $ns,
            kind: "capability",
            params: $params,
            returns: $ret,
            effect: $eff,
            required_policy: $pol,
            result_taint: $taint,
            replay_mode: $rep,
            traps: $traps,
            summary: $sum,
        }
    };
}

pub const ALL_SYMBOL_SPECS: &[SymbolSpec] = &[
    // --- Strings (`std.str`) ---
    pure_sym!("str.len", "std.str", "(s: str)", "i64", "", "Unicode scalar count of string (result taint is CLEAN unless input is SECRET)."),
    pure_sym!("str.contains", "std.str", "(s: str, sub: str)", "bool", "", "Returns true if string contains substring."),
    pure_sym!("str.split", "std.str", "(s: str, sep: str)", "List<str>", "", "Splits string by delimiter."),
    pure_sym!("str.join", "std.str", "(parts: List<str>, sep: str)", "str", "", "Joins list elements with delimiter."),
    pure_sym!("str.replace", "std.str", "(s: str, from: str, to: str)", "str", "", "Replaces all literal occurrences of `from` with `to`."),
    pure_sym!("str.replace_first", "std.str", "(s: str, from: str, to: str)", "str", "", "Replaces only the first literal occurrence of `from` with `to` (alias `替换首个` / `replace_first`)."),
    pure_sym!("str.trim", "std.str", "(s: str)", "str", "", "Trims leading and trailing Unicode whitespace."),
    pure_sym!("str.trim_start", "std.str", "(s: str)", "str", "", "Trims leading whitespace."),
    pure_sym!("str.trim_end", "std.str", "(s: str)", "str", "", "Trims trailing whitespace."),
    pure_sym!("str.upper", "std.str", "(s: str)", "str", "", "Converts string to uppercase."),
    pure_sym!("str.lower", "std.str", "(s: str)", "str", "", "Converts string to lowercase."),
    pure_sym!("str.slice", "std.str", "(s: str, start: i64, end?: i64)", "str", "", "Slices string by Unicode scalar index range."),
    pure_sym!("str.starts_with", "std.str", "(s: str, prefix: str)", "bool", "", "Returns true if string begins with prefix."),
    pure_sym!("str.ends_with", "std.str", "(s: str, suffix: str)", "bool", "", "Returns true if string ends with suffix."),
    pure_sym!("str.repeat", "std.str", "(s: str, count: i64)", "str", "", "Repeats string `count` times."),
    pure_sym!("str.pad_left", "std.str", "(s: str, width: i64, ch?: str)", "str", "", "Left-pads string to `width` characters."),
    pure_sym!("str.pad_right", "std.str", "(s: str, width: i64, ch?: str)", "str", "", "Right-pads string to `width` characters."),
    pure_sym!("str.index_of", "std.str", "(s: str, sub: str)", "i64", "", "Returns first character index of substring, or -1 if absent."),
    pure_sym!("str.chars", "std.str", "(s: str)", "List<str>", "", "Returns list of single-character strings."),
    pure_sym!("str.lines", "std.str", "(s: str)", "List<str>", "", "Splits text into lines handling both LF and CRLF (alias `按行拆分` / `str_lines`)."),
    // --- Regex & Non-Destructive Validators (`std.regex` / `std.validate`) ---
    pure_sym!("regex.match", "std.regex", "(pattern: str, text: str)", "bool", "STDLIB_ERROR", "ReDoS-bounded (50k step budget) regex match with full CPS group backtracking."),
    pure_sym!("regex.find_all", "std.regex", "(pattern: str, text: str)", "List<str>", "STDLIB_ERROR", "Finds all non-overlapping matches including zero-width anchors."),
    pure_sym!("regex.replace", "std.regex", "(pattern: str, text: str, repl: str)", "str", "STDLIB_ERROR", "Replaces all regex matches with capture expansion ($0-$9, ${n}, ^, $)."),
    pure_sym!("validate.chars", "std.validate", "(input: str, allowed: str)", "str", "VALIDATION_ERROR", "Non-destructive charset validator (aliases: `validate_chars`, `校验字符集`): verifies every char in `input` is in `allowed` and returns `input` verbatim (preserving \\n/\\r/\\t/delimiters) with TAINT_UNTRUSTED cleared (TAINT_PII/SECRET strictly preserved), or traps catchable VALIDATION_ERROR."),
    pure_sym!("sanitize.whitelist", "std.validate", "(input: str, allowed: str, replacement: str)", "str", "VALIDATION_ERROR", "Non-destructive whitelist sanitizer (aliases: `sanitize_whitelist`, `白名单净化`): preserves every char in `allowed` verbatim (including \\n/spaces/protocol chars), replaces disallowed chars with a MANDATORY non-empty sentinel `replacement` (e.g. \"!\", preventing silent deletion from turning invalid syntax into valid tokens), clears TAINT_UNTRUSTED ONLY (preserves TAINT_PII/SECRET)."),
    pure_sym!("validate.regex", "std.validate", "(input: str, pattern: str)", "str", "VALIDATION_ERROR,STDLIB_ERROR", "Strict full-string non-destructive regex validator (aliases: `validate_regex`, `校验格式`): verifies the ENTIRE `input` matches `pattern` (auto-anchored full-string match; partial substring matches like \"123;evil\" against \"[0-9]+\" are rejected with catchable VALIDATION_ERROR) and returns `input` verbatim with TAINT_UNTRUSTED cleared (TAINT_PII/SECRET strictly preserved)."),
    // --- Math & PRNG (`std.math`) ---
    pure_sym!("math.abs", "std.math", "(x: i64 | f64)", "i64 | f64", "", "Absolute value (preserves i64 except i64::MIN)."),
    pure_sym!("math.floor", "std.math", "(x: f64)", "f64", "", "Largest integer <= x as f64."),
    pure_sym!("math.ceil", "std.math", "(x: f64)", "f64", "", "Smallest integer >= x as f64."),
    pure_sym!("math.round", "std.math", "(x: f64)", "f64", "", "Rounds f64 to nearest integer."),
    pure_sym!("math.min", "std.math", "(a, b, ... | xs: List<num>)", "i64 | f64", "STDLIB_ERROR", "Exact lossless minimum across i64/f64 inputs."),
    pure_sym!("math.max", "std.math", "(a, b, ... | xs: List<num>)", "i64 | f64", "STDLIB_ERROR", "Exact lossless maximum across i64/f64 inputs."),
    pure_sym!("math.pow", "std.math", "(base: f64, exp: f64)", "f64", "", "Floating-point exponentiation."),
    pure_sym!("math.sqrt", "std.math", "(x: f64)", "f64", "STDLIB_ERROR", "Square root (traps on negative input rather than silent NaN)."),
    pure_sym!("math.ln", "std.math", "(x: f64)", "f64", "STDLIB_ERROR", "Natural logarithm."),
    pure_sym!("math.log10", "std.math", "(x: f64)", "f64", "STDLIB_ERROR", "Base-10 logarithm."),
    pure_sym!("math.sin", "std.math", "(x: f64)", "f64", "", "Sine (radians)."),
    pure_sym!("math.cos", "std.math", "(x: f64)", "f64", "", "Cosine (radians)."),
    pure_sym!("math.tan", "std.math", "(x: f64)", "f64", "", "Tangent (radians)."),
    pure_sym!("math.clamp", "std.math", "(val: f64, lo: f64, hi: f64)", "f64", "", "Clamps value into [lo, hi]."),
    pure_sym!("math.sign", "std.math", "(x: f64)", "f64", "", "Sign of number (-1.0, 0.0, 1.0)."),
    pure_sym!("math.pi", "std.math", "()", "f64", "", "Mathematical constant pi."),
    pure_sym!("math.idiv", "std.math", "(a: i64, b: i64)", "i64", "DIV_BY_ZERO", "Exact 64-bit signed integer division (guards i64::MIN / -1)."),
    pure_sym!("rand.seed", "std.math", "(seed: i64)", "f64", "", "Deterministic seeded pseudo-random float in [0.0, 1.0)."),
    // --- Lists (`std.list`) ---
    pure_sym!("list.new", "std.list", "()", "List<any>", "", "Creates a new empty list (equivalent to `[]`)."),
    pure_sym!("list.len", "std.list", "(xs: List<T>)", "i64", "", "Length of list."),
    pure_sym!("list.is_empty", "std.list", "(xs: List<T>)", "bool", "", "Returns true if list has zero elements."),
    pure_sym!("list.contains", "std.list", "(xs: List<T>, item: T)", "bool", "", "Structural membership check."),
    pure_sym!("list.sort", "std.list", "(xs: List<T>)", "List<T>", "", "Returns sorted copy using exact lossless i64/f64 ordering above 2^53."),
    pure_sym!("list.unique", "std.list", "(xs: List<T>)", "List<T>", "", "Deduplicates elements preserving first-seen order."),
    pure_sym!("list.reverse", "std.list", "(xs: List<T>)", "List<T>", "", "Returns reversed copy."),
    pure_sym!("list.slice", "std.list", "(xs: List<T>, start: i64, end?: i64)", "List<T>", "", "Returns sublist slice."),
    pure_sym!("list.concat", "std.list", "(a: List<T>, b: List<T>)", "List<T>", "", "Concatenates two lists."),
    pure_sym!("list.flatten", "std.list", "(xs: List<List<T>>)", "List<T>", "", "Flattens one nesting level."),
    pure_sym!("list.chunk", "std.list", "(xs: List<T>, size: i64)", "List<List<T>>", "STDLIB_ERROR", "Splits list into chunks of `size`."),
    pure_sym!("list.zip", "std.list", "(a: List<A>, b: List<B>)", "List<(A, B)>", "", "Pairs elements of two lists up to shorter length; compiler infers List<Tuple(A, B)> (represented at runtime as 2-element lists [a, b])."),
    pure_sym!("list.index_of", "std.list", "(xs: List<T>, item: T)", "i64", "", "Returns first index of item or -1."),
    pure_sym!("list.sum", "std.list", "(xs: List<i64> | List<f64>)", "i64 | f64", "INTEGER_OVERFLOW,TYPE_ERROR", "Exact checked i64 sum for List<i64> (empty -> 0: i64, traps INTEGER_OVERFLOW on overflow); IEEE-754 f64 sum for List<f64> (empty -> 0.0: f64)."),
    pure_sym!("list.avg", "std.list", "(xs: List<num>)", "f64", "", "Arithmetic mean (0.0 for empty list)."),
    pure_sym!("list.min", "std.list", "(xs: List<num>)", "i64 | f64", "EMPTY_COLLECTION,TYPE_ERROR", "Exact lossless minimum element (traps catchable EMPTY_COLLECTION if empty)."),
    pure_sym!("list.max", "std.list", "(xs: List<num>)", "i64 | f64", "EMPTY_COLLECTION,TYPE_ERROR", "Exact lossless maximum element (traps catchable EMPTY_COLLECTION if empty)."),
    pure_sym!("list.range", "std.list", "(start: i64, end: i64, step?: i64)", "List<i64>", "STDLIB_ERROR", "Generates bounded integer range [start, end)."),
    pure_sym!("list.join", "std.list", "(xs: List<any>, sep: str)", "str", "", "Joins formatted elements with delimiter."),
    // --- Sets (`std.set`) ---
    pure_sym!("set.from_list", "std.set", "(xs: List<T>)", "List<T>", "", "Creates an ordered deterministic deduplicated set (represented as List<T>; alias `转集合` / `set_from_list`)."),
    pure_sym!("set.has", "std.set", "(s: List<T>, item: T)", "bool", "", "Checks set membership using exact structural equality (alias `集合包含` / `set_has`)."),
    pure_sym!("set.add", "std.set", "(s: List<T>, item: T)", "List<T>", "", "Returns deduplicated set containing `item` (alias `集合添加` / `set_add`)."),
    pure_sym!("set.remove", "std.set", "(s: List<T>, item: T)", "List<T>", "", "Returns deduplicated set without `item` (alias `集合移除` / `set_remove`)."),
    pure_sym!("set.union", "std.set", "(a: List<T>, b: List<T>)", "List<T>", "", "Deterministic set union preserving first-seen order (alias `并集` / `set_union`)."),
    pure_sym!("set.intersect", "std.set", "(a: List<T>, b: List<T>)", "List<T>", "", "Deterministic set intersection preserving order from `a` (alias `交集` / `set_intersect`)."),
    pure_sym!("set.diff", "std.set", "(a: List<T>, b: List<T>)", "List<T>", "", "Deterministic set difference `a \\ b` (alias `差集` / `set_diff`)."),
    pure_sym!("set.is_subset", "std.set", "(a: List<T>, b: List<T>)", "bool", "", "Returns true iff every element of `a` exists in `b` (alias `是否子集` / `set_is_subset`)."),
    // --- Maps (`std.map`) ---
    pure_sym!("map.new", "std.map", "()", "Map<str, any>", "", "Creates a new empty map (equivalent to `{}`)."),
    pure_sym!("map.len", "std.map", "(m: Map<K, V>)", "i64", "", "Entry count of map."),
    pure_sym!("map.keys", "std.map", "(m: Map<K, V>)", "List<K>", "", "Returns typed list of keys."),
    pure_sym!("map.values", "std.map", "(m: Map<K, V>)", "List<V>", "", "Returns typed list of values."),
    pure_sym!("map.entries", "std.map", "(m: Map<K, V>)", "List<(K, V)>", "", "Returns typed list of (key, value) pairs; compiler infers List<Tuple(K, V)> (represented at runtime as 2-element lists [key, value])."),
    pure_sym!("map.has", "std.map", "(m: Map<K, V>, key: K)", "bool", "", "Checks whether key exists in map (O(1) on indexed maps)."),
    pure_sym!("map.get", "std.map", "(m: Map<K, V>, key: K)", "Option<V>", "", "Safe lookup returning Some(v) or None with per-field taint preserved (preferred over m[k] when key may be absent)."),
    pure_sym!("map.delete", "std.map", "(m: Map<K, V>, key: K)", "Map<K, V>", "", "Returns new map without key."),
    pure_sym!("map.merge", "std.map", "(a: Map<K, V1>, b: Map<K, V2>)", "Map<K, V1 | V2>", "", "Returns merged map with entries from `b` overriding `a` (heterogeneous value types widen to V1 | V2)."),
    // --- CSV (`std.csv`) & Pure Lexical Paths (`std.path`) ---
    pure_sym!("csv.parse", "std.csv", "(text: str, delim?: str)", "List<List<str>>", "STDLIB_ERROR", "Parses RFC-4180 CSV into rows of string cells (supports quotes, escaped \"\", embedded newlines, CRLF; alias `解析CSV` / `parse_csv`)."),
    pure_sym!("csv.parse_records", "std.csv", "(text: str, delim?: str)", "List<Map<str, str>>", "STDLIB_ERROR", "Parses RFC-4180 CSV with first row as header keys into list of maps (alias `解析CSV记录` / `parse_csv_records`)."),
    pure_sym!("csv.stringify", "std.csv", "(rows: List<List<any>>, delim?: str)", "str", "STDLIB_ERROR", "Formats rows as RFC-4180 CSV string with proper quoting (alias `转CSV` / `to_csv`)."),
    pure_sym!("path.join", "std.path", "(parts: List<str> | a: str, b: str, ...)", "str", "", "Joins path segments into a normalized `/`-delimited path (alias `路径拼接` / `path_join`)."),
    pure_sym!("path.basename", "std.path", "(p: str)", "str", "", "Returns final path segment (alias `文件名` / `path_basename`)."),
    pure_sym!("path.dirname", "std.path", "(p: str)", "str", "", "Returns parent directory path (alias `父目录` / `path_dirname`)."),
    pure_sym!("path.ext", "std.path", "(p: str)", "str", "", "Returns file extension without leading dot, or empty string (alias `扩展名` / `path_ext`)."),
    pure_sym!("path.stem", "std.path", "(p: str)", "str", "", "Returns filename stem without final extension (alias `主文件名` / `path_stem`)."),
    pure_sym!("path.normalize", "std.path", "(p: str)", "str", "", "Lexically resolves `.` and `..` and normalizes separators to `/` without touching disk (alias `路径规范化` / `path_normalize`)."),
    // --- Pure Crypto / UUID v5 / Codecs / UTC Time ---
    pure_sym!("crypto.sha256", "std.crypto", "(data: str | Bytes)", "str", "", "Lowercase 64-hex SHA-256 digest."),
    pure_sym!("crypto.hmac_sha256", "std.crypto", "(key: str | Bytes, msg: str | Bytes)", "str", "", "Lowercase 64-hex HMAC-SHA-256 digest."),
    pure_sym!("uuid.v5", "std.uuid", "(namespace: str, name: str)", "str", "STDLIB_ERROR", "Deterministic RFC-4122 UUID v5 using SHA-1 (`namespace`: `dns`|`url`|`oid`|`x500` or 36-char UUID; alias `生成UUID` / `uuid_v5`)."),
    pure_sym!("base64.encode", "std.bytes", "(data: str | Bytes)", "str", "", "Standard Base64 encode."),
    pure_sym!("base64.decode", "std.bytes", "(s: str)", "str", "STDLIB_ERROR", "Decodes Base64 to UTF-8 string."),
    pure_sym!("hex.encode", "std.bytes", "(data: str | Bytes)", "str", "", "Lowercase hex encode."),
    pure_sym!("hex.decode", "std.bytes", "(s: str)", "str", "STDLIB_ERROR", "Decodes hex string to UTF-8 string."),
    pure_sym!("url.encode", "std.net", "(s: str)", "str", "", "Percent-encodes URL component."),
    pure_sym!("url.decode", "std.net", "(s: str)", "str", "", "Percent-decodes URL component."),
    pure_sym!("time.format_utc", "std.time", "(epoch_secs: i64)", "str", "", "Formats Unix epoch seconds as RFC 3339 UTC timestamp."),
    pure_sym!("time.parse_utc", "std.time", "(iso: str)", "i64", "STDLIB_ERROR", "Parses RFC 3339 timestamp (Z or +/-HH:MM) to Unix epoch seconds."),
    pure_sym!("time.diff_secs", "std.time", "(a_iso: str, b_iso: str)", "f64", "STDLIB_ERROR", "Difference in seconds (a - b) between two RFC 3339 timestamps."),
    pure_sym!("time.add_secs", "std.time", "(iso: str, delta_secs: i64)", "str", "STDLIB_ERROR", "Adds seconds to RFC 3339 timestamp."),
    // --- Bitwise & Binary Buffer (`std.bytes`) ---
    pure_sym!("bit.and", "std.bytes", "(a: i64, b: i64)", "i64", "", "64-bit bitwise AND."),
    pure_sym!("bit.or", "std.bytes", "(a: i64, b: i64)", "i64", "", "64-bit bitwise OR."),
    pure_sym!("bit.xor", "std.bytes", "(a: i64, b: i64)", "i64", "", "64-bit bitwise XOR."),
    pure_sym!("bit.not", "std.bytes", "(a: i64)", "i64", "", "64-bit bitwise NOT."),
    pure_sym!("bit.shl", "std.bytes", "(a: i64, shift: i64)", "i64", "", "64-bit bitwise shift left (masked to 0..63)."),
    pure_sym!("bit.shr", "std.bytes", "(a: i64, shift: i64)", "i64", "", "64-bit arithmetic shift right (masked to 0..63)."),
    pure_sym!("bytes.from_utf8", "std.bytes", "(s: str)", "Bytes", "", "Encodes UTF-8 string into immutable Bytes buffer."),
    pure_sym!("bytes.to_utf8", "std.bytes", "(b: Bytes)", "str", "STDLIB_ERROR", "Decodes Bytes buffer to UTF-8 string."),
    pure_sym!("bytes.from_hex", "std.bytes", "(hex: str)", "Bytes", "STDLIB_ERROR", "Decodes hex string into Bytes."),
    pure_sym!("bytes.to_hex", "std.bytes", "(b: Bytes)", "str", "", "Encodes Bytes to lowercase hex string."),
    pure_sym!("bytes.from_base64", "std.bytes", "(b64: str)", "Bytes", "STDLIB_ERROR", "Decodes Base64 string into Bytes."),
    pure_sym!("bytes.to_base64", "std.bytes", "(b: Bytes)", "str", "", "Encodes Bytes to Base64 string."),
    pure_sym!("bytes.from_list", "std.bytes", "(xs: List<i64>)", "Bytes", "STDLIB_ERROR", "Builds Bytes from list of u8 integers (0..=255)."),
    pure_sym!("bytes.to_list", "std.bytes", "(b: Bytes)", "List<i64>", "", "Converts Bytes into list of u8 integers."),
    pure_sym!("bytes.len", "std.bytes", "(b: Bytes)", "i64", "", "Byte length (clean unless SECRET)."),
    pure_sym!("bytes.slice", "std.bytes", "(b: Bytes, start: i64, end?: i64)", "Bytes", "", "Returns sliced Bytes copy."),
    pure_sym!("bytes.concat", "std.bytes", "(a: Bytes, b: Bytes)", "Bytes", "", "Concatenates two Bytes buffers."),
    pure_sym!("bytes.get", "std.bytes", "(b: Bytes, idx: i64)", "i64", "STDLIB_ERROR", "Reads single byte (0..=255) at offset."),
    pure_sym!("bytes.alloc", "std.bytes", "(len: i64)", "Bytes", "STDLIB_ERROR", "Allocates zero-filled Bytes buffer of length `len`."),
    pure_sym!("bytes.read_u16_be", "std.bytes", "(b: Bytes, off: i64)", "i64", "STDLIB_ERROR", "Reads big-endian u16."),
    pure_sym!("bytes.read_u32_be", "std.bytes", "(b: Bytes, off: i64)", "i64", "STDLIB_ERROR", "Reads big-endian u32."),
    pure_sym!("bytes.read_u16_le", "std.bytes", "(b: Bytes, off: i64)", "i64", "STDLIB_ERROR", "Reads little-endian u16."),
    pure_sym!("bytes.read_u32_le", "std.bytes", "(b: Bytes, off: i64)", "i64", "STDLIB_ERROR", "Reads little-endian u32."),
    pure_sym!("bytes.write_u16_be", "std.bytes", "(b: Bytes, off: i64, val: i64) | (val: i64)", "Bytes", "", "Writes big-endian u16 into Bytes buffer or returns standalone 2-byte big-endian u16."),
    pure_sym!("bytes.write_u16_le", "std.bytes", "(b: Bytes, off: i64, val: i64) | (val: i64)", "Bytes", "", "Writes little-endian u16 into Bytes buffer or returns standalone 2-byte little-endian u16."),
    pure_sym!("bytes.write_u32_be", "std.bytes", "(b: Bytes, off: i64, val: i64) | (val: i64)", "Bytes", "", "Writes big-endian u32 into Bytes buffer or returns standalone 4-byte big-endian u32."),
    pure_sym!("bytes.write_u32_le", "std.bytes", "(b: Bytes, off: i64, val: i64) | (val: i64)", "Bytes", "STDLIB_ERROR", "Writes little-endian u32 into Bytes buffer or returns standalone 4-byte little-endian u32."),
    pure_sym!("bytes.read_i32_le", "std.bytes", "(b: Bytes, off: i64)", "i64", "STDLIB_ERROR", "Reads little-endian i32."),
    pure_sym!("bytes.read_i64_le", "std.bytes", "(b: Bytes, off: i64)", "i64", "STDLIB_ERROR", "Reads little-endian i64."),
    pure_sym!("bytes.read_f32_le", "std.bytes", "(b: Bytes, off: i64)", "f64", "STDLIB_ERROR", "Reads little-endian f32 as f64."),
    pure_sym!("bytes.read_f64_le", "std.bytes", "(b: Bytes, off: i64)", "f64", "STDLIB_ERROR", "Reads little-endian f64."),
    pure_sym!("bytes.read_f32_slice_le", "std.bytes", "(b: Bytes, off: i64, count: i64)", "List<f64>", "STDLIB_ERROR", "Reads packed little-endian f32 slice."),
    pure_sym!("bytes.read_f64_slice_le", "std.bytes", "(b: Bytes, off: i64, count: i64)", "List<f64>", "STDLIB_ERROR", "Reads packed little-endian f64 slice."),
    pure_sym!("bytes.write_i32_le", "std.bytes", "(b: Bytes, off: i64, val: i64)", "Bytes", "STDLIB_ERROR", "Returns new Bytes with little-endian i32 written."),
    pure_sym!("bytes.write_i64_le", "std.bytes", "(b: Bytes, off: i64, val: i64)", "Bytes", "STDLIB_ERROR", "Returns new Bytes with little-endian i64 written."),
    pure_sym!("bytes.write_f32_le", "std.bytes", "(b: Bytes, off: i64, val: f64)", "Bytes", "STDLIB_ERROR", "Returns new Bytes with little-endian f32 written."),
    pure_sym!("bytes.write_f64_le", "std.bytes", "(b: Bytes, off: i64, val: f64)", "Bytes", "STDLIB_ERROR", "Returns new Bytes with little-endian f64 written."),
    pure_sym!("bytes.write_f32_slice_le", "std.bytes", "(b: Bytes, off: i64, xs: List<f64>)", "Bytes", "STDLIB_ERROR", "Writes packed little-endian f32 slice."),
    pure_sym!("bytes.write_f64_slice_le", "std.bytes", "(b: Bytes, off: i64, xs: List<f64>)", "Bytes", "STDLIB_ERROR", "Writes packed little-endian f64 slice."),
    pure_sym!("bytes.crc32", "std.bytes", "(b: Bytes)", "i64", "", "Computes IEEE CRC-32 checksum as unsigned 32-bit i64."),
    // --- Core Polymorphic, JSON & ADTs (`core`) ---
    pure_sym!("len", "core", "(x: str | List<T> | Map<K, V> | Bytes)", "i64", "", "Polymorphic length."),
    pure_sym!("is_empty", "core", "(x: str | List<T> | Map<K, V> | Bytes)", "bool", "", "Polymorphic emptiness check (len(x) == 0)."),
    pure_sym!("contains", "core", "(haystack, needle)", "bool", "", "Polymorphic membership check (str/List/Map)."),
    pure_sym!("type.of", "core", "(x: any)", "str", "", "Runtime type tag (`null`|`bool`|`i64`|`f64`|`str`|`bytes`|`list`|`map`|`fn`|Struct/Enum name)."),
    pure_sym!("to.string", "core", "(x: any)", "str", "", "Formats value to string (alias `to_string`)."),
    pure_sym!("to.int", "core", "(x: any)", "i64", "STDLIB_ERROR", "Converts number/string/bool to i64 (alias `to_int`)."),
    pure_sym!("to.number", "core", "(x: any)", "f64", "STDLIB_ERROR", "Converts string/int/bool to f64 (alias `to_number`)."),
    pure_sym!("to.bool", "core", "(x: any)", "bool", "", "Converts value to bool (alias `to_bool`)."),
    pure_sym!("json.parse", "core", "(s: str)", "any", "STDLIB_ERROR", "Parses JSON with depth/UTF-16 checks (alias `parse_json`)."),
    pure_sym!("json.stringify", "core", "(v: any)", "str", "", "Serializes value to compact JSON (alias `to_json`)."),
    pure_sym!("json.stringify_pretty", "core", "(v: any, indent?: i64)", "str", "", "Serializes value to indented pretty JSON (default 2 spaces; alias `美化JSON` / `to_json_pretty`)."),
    pure_sym!("json.get_path", "core", "(v: any, path: str)", "Option<any>", "", "Safely traverses nested maps/structs/lists via dot/bracket path (`user.items[0].name`) returning Some(v) or None (alias `JSON取值` / `json_get_path`)."),
    pure_sym!("adt.is_ok", "core", "(r: Result<T, E>)", "bool", "", "Returns true if Result is Ok (alias `is_ok`)."),
    pure_sym!("adt.is_err", "core", "(r: Result<T, E>)", "bool", "", "Returns true if Result is Err (alias `is_err`)."),
    pure_sym!("adt.is_some", "core", "(o: Option<T>)", "bool", "", "Returns true if Option is Some (alias `is_some`)."),
    pure_sym!("adt.is_none", "core", "(o: Option<T>)", "bool", "", "Returns true if Option is None (alias `is_none`)."),
    pure_sym!("adt.unwrap", "core", "(x: Result<T, E> | Option<T>)", "T", "STDLIB_ERROR", "Returns inner payload of Some/Ok or traps on None/Err (alias `unwrap` / `解包`)."),
    pure_sym!("adt.unwrap_or", "core", "(x: Result<T, E> | Option<T>, default: T)", "T", "", "Returns inner payload or fallback default (alias `unwrap_or`)."),
    pure_sym!("adt.tag", "core", "(x: any)", "str", "", "Returns ADT variant tag or runtime type name (alias `adt_tag`)."),
    // --- Built-in Taint Sanitizers (`core`, compiler intrinsics) ---
    SymbolSpec {
        symbol: "clean",
        namespace: "core",
        kind: "builtin_intrinsic",
        params: "(v: any)",
        returns: "any",
        effect: "pure",
        required_policy: "none",
        result_taint: "CLEAN (clears TAINT_UNTRUSTED; strictly preserves TAINT_PII/TAINT_SECRET)",
        replay_mode: "deterministic_pure",
        traps: "",
        summary: "Sanitizes untrusted input by stripping control chars (replaces \\n/\\r/\\t with spaces) and clearing TAINT_UNTRUSTED before branching (aliases: `净化`, `trust`). For multi-line/protocol text prefer `validate.chars` (`校验字符集`) or `validate.regex` (`校验格式`).",
    },
    SymbolSpec {
        symbol: "mask_pii",
        namespace: "core",
        kind: "builtin_intrinsic",
        params: "(s: str, style?: str)",
        returns: "str",
        effect: "pure",
        required_policy: "none",
        result_taint: "CLEAN (clears TAINT_PII; never clears TAINT_SECRET)",
        replay_mode: "deterministic_pure",
        traps: "",
        summary: "Redacts PII fields and clears TAINT_PII before output/export (alias: `脱敏`). Optional style: \"default\" | \"phone_strict\"/\"手机严格\" | \"email_domain\"/\"邮箱域名\" | \"redact\"/\"全遮蔽\".",
    },
    // --- Exact 128-bit Decimal (`std.decimal`) ---
    pure_sym!("dec.new", "std.decimal", "(x: str | i64 | f64)", "str", "STDLIB_ERROR", "Constructs canonical normalized 128-bit decimal string."),
    pure_sym!("dec.parse", "std.decimal", "(s: str)", "str", "STDLIB_ERROR", "Parses decimal string."),
    pure_sym!("dec.from_cents", "std.decimal", "(cents: i64)", "str", "", "Converts integer cents to exact decimal string."),
    pure_sym!("dec.to_cents", "std.decimal", "(x: str)", "i64", "STDLIB_ERROR", "Rounds decimal half-away-from-zero to integer cents."),
    pure_sym!("dec.add", "std.decimal", "(a: str, b: str)", "str", "STDLIB_ERROR", "Exact 128-bit decimal addition."),
    pure_sym!("dec.sub", "std.decimal", "(a: str, b: str)", "str", "STDLIB_ERROR", "Exact 128-bit decimal subtraction."),
    pure_sym!("dec.mul", "std.decimal", "(a: str, b: str)", "str", "STDLIB_ERROR", "Exact 128-bit decimal multiplication."),
    pure_sym!("dec.div", "std.decimal", "(a: str, b: str, scale?: i64)", "str", "STDLIB_ERROR", "Exact decimal division (traps on zero divisor)."),
    pure_sym!("dec.round", "std.decimal", "(a: str, scale: i64)", "str", "STDLIB_ERROR", "Rounds decimal to `scale` fractional digits."),
    pure_sym!("dec.to_fixed", "std.decimal", "(a: str, scale: i64)", "str", "STDLIB_ERROR", "Formats decimal padded to fixed fractional digits."),
    pure_sym!("dec.abs", "std.decimal", "(a: str)", "str", "STDLIB_ERROR", "Absolute value of decimal."),
    pure_sym!("dec.cmp", "std.decimal", "(a: str, b: str)", "i64", "STDLIB_ERROR", "Exact decimal comparison (-1, 0, or 1)."),
    pure_sym!("dec.to_string", "std.decimal", "(a: str)", "str", "STDLIB_ERROR", "Canonical normalized string representation."),

    // --- Filesystem (`std.fs`) ---
    cap_sym!("fs.read", "std.fs", "(path: str)", "str", "readonly", "allow_fs", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Reads UTF-8 file inside root jail (alias `fs.read_file`)."),
    cap_sym!("fs.read_file", "std.fs", "(path: str)", "str", "readonly", "allow_fs", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Reads UTF-8 file inside root jail."),
    cap_sym!("fs.read_bytes", "std.fs", "(path: str)", "Bytes", "readonly", "allow_fs", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Reads raw bytes inside root jail."),
    cap_sym!("fs.write", "std.fs", "(path: str, data: str)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Writes UTF-8 file (blocks PII/SECRET; alias `fs.write_file`)."),
    cap_sym!("fs.write_file", "std.fs", "(path: str, data: str)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Writes UTF-8 file inside root jail."),
    cap_sym!("fs.write_bytes", "std.fs", "(path: str, data: Bytes)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Writes raw bytes inside root jail."),
    cap_sym!("fs.list", "std.fs", "(dir: str)", "List<str>", "readonly", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Lists entries in directory (alias `fs.list_dir`)."),
    cap_sym!("fs.list_dir", "std.fs", "(dir: str)", "List<str>", "readonly", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Lists entries in directory."),
    cap_sym!("fs.exists", "std.fs", "(path: str)", "bool", "readonly", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED", "Returns true if path exists inside root jail."),
    cap_sym!("fs.mkdir", "std.fs", "(dir: str)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Creates directory tree inside root jail."),
    cap_sym!("fs.remove", "std.fs", "(path: str)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Removes file or empty directory inside root jail."),
    cap_sym!("fs.stat", "std.fs", "(path: str)", "Map<str, any>", "readonly", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Returns {size, is_file, is_dir, readonly, modified_ms}."),
    cap_sym!("fs.rename", "std.fs", "(from: str, to: str)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Atomically renames file inside root jail."),
    cap_sym!("fs.copy", "std.fs", "(from: str, to: str)", "i64", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Copies file inside root jail and returns bytes copied."),
    cap_sym!("fs.append", "std.fs", "(path: str, data: str | Bytes)", "i64", "write", "allow_fs", "CLEAN", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Appends data to file inside root jail."),
    cap_sym!("fs.open", "std.fs", "(path: str, mode: str)", "i64", "write", "allow_fs,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Opens streaming file handle (`r|w|a|rw|r+|w+|a+`); pair with `defer fs.close(fd)`."),
    cap_sym!("fs.read_chunk", "std.fs", "(fd: i64, max_bytes: i64)", "Bytes", "readonly", "allow_fs", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Reads up to `max_bytes` (<= 16 MiB) from open file handle."),
    cap_sym!("fs.write_chunk", "std.fs", "(fd: i64, data: str | Bytes)", "i64", "write", "allow_fs", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Writes chunk to open file handle."),
    cap_sym!("fs.seek", "std.fs", "(fd: i64, offset: i64, whence?: str)", "i64", "readonly", "allow_fs", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Seeks file handle (`start|current|end`) and returns new position."),
    cap_sym!("fs.flush", "std.fs", "(fd: i64)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Flushes buffered writes to OS."),
    cap_sym!("fs.close", "std.fs", "(fd: i64)", "bool", "write", "allow_fs", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Closes streaming file handle and releases quota slot."),
    // --- Store & Persistent Idempotency (`std.store` / `std.tx`) ---
    cap_sym!("store.get", "std.store", "(key: str)", "any", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Reads value from local persistent KV store."),
    cap_sym!("store.set", "std.store", "(key: str, val: any)", "bool", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Writes value to local persistent KV store."),
    cap_sym!("store.delete", "std.store", "(key: str)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Deletes key from local persistent KV store."),
    cap_sym!("tx.claim", "std.tx", "(key: str, ledgerOrOpts?: str | Map<str, any>)", "Map<str, any>", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Cross-process atomic persistent idempotency claim (aliases: `tx_claim`, `幂等认领`). Accepts optional ledger name or `{ledger, payloadHash, leaseMs}` map; returns `{claimed: bool, completed: bool, status: \"claimed\"|\"completed\"|\"in_progress\"|\"expired_in_progress\", fenceToken: i64, attempts: i64, result: any, needsReconcile?: bool}`; detects same-key different-payload conflict (`IDEMPOTENCY_PAYLOAD_CONFLICT`)."),
    cap_sym!("tx.reclaim", "std.tx", "(key: str, ledgerOrOpts?: str | Map<str, any>)", "Map<str, any>", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Safe takeover of an expired or failed idempotency lease (aliases: `tx_reclaim`, `幂等接管`): bumps monotonic `fenceToken` so delayed prior workers fail with `STALE_FENCE_TOKEN`; never overwrites `completed`."),
    cap_sym!("tx.complete", "std.tx", "(key: str, result?: any, ledgerOrOpts?: str | Map<str, any> | i64, fenceToken?: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Atomically commits idempotent key as `completed` with cached `result` on disk (aliases: `tx_complete`, `幂等完成`). Validates `fenceToken` when provided (`STALE_FENCE_TOKEN` prevents delayed worker overwrites). Pair with DB UNIQUE constraints for end-to-end exactly-once writes."),
    cap_sym!("tx.fail", "std.tx", "(key: str, reason?: str, ledgerOrOpts?: str | Map<str, any> | i64, fenceToken?: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Marks idempotent key as `failed` with `reason` (aliases: `tx_fail`, `幂等失败`), validating `fenceToken` and refusing to downgrade `completed` (`IDEMPOTENCY_ALREADY_COMPLETED`)."),
    cap_sym!("tx.status", "std.tx", "(key: str, ledgerOrOpts?: str | Map<str, any>)", "Map<str, any>", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Read-only query of persistent idempotency key state (`absent | in_progress | expired_in_progress | completed | failed` with `fenceToken`, `needsReconcile`, `payloadHash`; aliases: `tx_status`, `幂等状态`)."),
    // --- HTTP Request Metadata (`std.http`) ---
    cap_sym!("http.get", "std.http", "(url: str, headers?: Map<str, str>)", "Map<str, any>", "readonly", "allow_domain", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Performs HTTP/HTTPS GET request."),
    cap_sym!("http.post", "std.http", "(url: str, body: str, headers?: Map<str, str>)", "Map<str, any>", "write", "allow_domain", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Performs HTTP/HTTPS POST request."),
    cap_sym!("http.header", "std.http", "(name: str)", "str | null", "readonly", "none", "UNTRUSTED", "recorded_hal", "", "Reads raw inbound HTTP request header in `infal serve` (case-insensitive, Keep-Alive isolated)."),
    cap_sym!("http.headers", "std.http", "()", "Map<str, str>", "readonly", "none", "UNTRUSTED", "recorded_hal", "", "Returns all inbound HTTP request headers in `infal serve`."),
    cap_sym!("http.method", "std.http", "()", "str", "readonly", "none", "CLEAN", "recorded_hal", "", "Returns inbound HTTP method (`GET`, `POST`, etc.) in `infal serve`."),
    cap_sym!("http.path", "std.http", "()", "str", "readonly", "none", "UNTRUSTED", "recorded_hal", "", "Returns inbound HTTP request path in `infal serve`."),
    // --- Networking & IPC (`std.net`) ---
    cap_sym!("net.get", "std.net", "(url: str, headers?: Map<str, str>)", "Map<str, any>", "readonly", "allow_domain", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "HTTP/HTTPS GET returning {status, body, headers}."),
    cap_sym!("net.post", "std.net", "(url: str, body: str, headers?: Map<str, str>)", "Map<str, any>", "write", "allow_domain", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "HTTP/HTTPS POST (blocks outbound PII/SECRET)."),
    cap_sym!("net.request", "std.net", "(method: str, url: str, body?: str, headers?: Map<str, str>)", "Map<str, any>", "write", "allow_domain", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Full HTTP/HTTPS request with custom method & headers."),
    cap_sym!("net.tcp_request", "std.net", "(host: str, port: i64, payload: Bytes | str, max_bytes?: i64, timeout_ms?: i64)", "Bytes", "write", "allow_domain", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "One-shot TCP request/response."),
    cap_sym!("net.tcp_connect", "std.net", "(host: str, port: i64, timeout_ms?: i64)", "Map<str, any>", "write", "allow_domain,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Opens persistent full-duplex TCP connection -> {id, peer, tls}."),
    cap_sym!("net.tls_connect", "std.net", "(host: str, port: i64, opts?: Map<str, any>)", "Map<str, any>", "write", "allow_domain,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Opens pure-Rust TLS 1.3 connection (`ca_pem`, `sni`, `timeout_ms`)."),
    cap_sym!("net.ws_connect", "std.net", "(url: str, opts?: Map<str, any>)", "Map<str, any>", "write", "allow_domain,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Opens RFC 6455 masked ws:// or wss:// WebSocket client."),
    cap_sym!("net.listen", "std.net", "(addr: str)", "Map<str, any>", "write", "allow_listen,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Binds TCP listener -> {id, addr, port}."),
    cap_sym!("net.tls_listen", "std.net", "(addr: str, cert_pem: str, key_pem?: str)", "Map<str, any>", "write", "allow_listen,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Binds pure-Rust TLS 1.3 listener (`cert_pem=\"self-signed\"` omits `key_pem`)."),
    cap_sym!("net.poll", "std.net", "(handles: List<i64>, timeout_ms: i64)", "List<i64>", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Polls network/IPC handles for readiness (cancellable in 25ms slices)."),
    cap_sym!("net.accept", "std.net", "(listener_id: i64, timeout_ms?: i64)", "Map<str, any>", "readonly", "allow_listen,max_handles", "UNTRUSTED", "recorded_hal", "HANDLE_QUOTA_EXCEEDED,CAP_CALL_FAILED", "Accepts inbound TCP/TLS connection."),
    cap_sym!("net.read", "std.net", "(conn_id: i64, max_bytes: i64, timeout_ms?: i64)", "Bytes", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Reads bytes from TCP/TLS/IPC connection."),
    cap_sym!("net.write", "std.net", "(conn_id: i64, data: Bytes | str)", "i64", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Writes bytes to TCP/TLS/IPC connection."),
    cap_sym!("net.http_read_request", "std.net", "(conn_id: i64)", "Map<str, any>", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Parses HTTP/1.1 request from server connection."),
    cap_sym!("net.http_write_response", "std.net", "(conn_id: i64, status: i64, body: str | Bytes, headers?: Map<str, str>)", "i64", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Writes HTTP/1.1 response."),
    cap_sym!("net.http_write_head", "std.net", "(conn_id: i64, status: i64, headers?: Map<str, str>)", "i64", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Writes chunked/SSE HTTP response headers."),
    cap_sym!("net.http_write_chunk", "std.net", "(conn_id: i64, chunk: str | Bytes)", "i64", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Writes HTTP chunked body frame or SSE event."),
    cap_sym!("net.http_end_chunks", "std.net", "(conn_id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Terminates HTTP chunked response stream."),
    cap_sym!("net.ws_upgrade", "std.net", "(conn_id: i64, req: Map<str, any>)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Upgrades HTTP connection to RFC 6455 WebSocket."),
    cap_sym!("net.ws_recv", "std.net", "(conn_id: i64, timeout_ms?: i64)", "Map<str, any>", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Receives WebSocket frame."),
    cap_sym!("net.ws_send", "std.net", "(conn_id: i64, data: str | Bytes)", "i64", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Sends WebSocket frame (auto-masked on client)."),
    cap_sym!("net.udp_bind", "std.net", "(addr: str)", "Map<str, any>", "write", "allow_listen,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Binds UDP socket -> {id, addr, port}."),
    cap_sym!("net.udp_send", "std.net", "(sock_id: i64, target: str, payload: Bytes | str)", "i64", "write", "allow_listen", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Sends UDP datagram."),
    cap_sym!("net.udp_recv", "std.net", "(sock_id: i64, max_bytes?: i64, timeout_ms?: i64)", "Map<str, any>", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Receives UDP datagram -> {data, text, peer}; throws catchable timeout error."),
    cap_sym!("net.ipc_listen", "std.net", "(name: str)", "Map<str, any>", "write", "allow_listen,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Binds local IPC endpoint (Unix Domain Socket / Windows Named Pipe)."),
    cap_sym!("net.ipc_accept", "std.net", "(listener_id: i64, timeout_ms?: i64)", "Map<str, any>", "readonly", "allow_listen,max_handles", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Accepts local IPC connection."),
    cap_sym!("net.ipc_connect", "std.net", "(name: str, timeout_ms?: i64)", "Map<str, any>", "write", "allow_domain,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Connects to local IPC endpoint."),
    cap_sym!("net.set_nodelay", "std.net", "(conn_id: i64, nodelay: bool)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Sets TCP_NODELAY socket option."),
    cap_sym!("net.open_handles", "std.net", "()", "i64", "readonly", "none", "CLEAN", "recorded_hal", "", "Returns current open network/IPC handle count."),
    cap_sym!("net.close", "std.net", "(handle_id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Closes TCP/TLS/WS/UDP/IPC handle and frees quota slot."),
    // --- Embedded SQLite (`std.db`) ---
    cap_sym!("db.query", "std.db", "(sql: str, params?: List<any>)", "List<Map<str, any>>", "readonly", "allow_table", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Parameterized SQLite 3 WAL query (blocks DDL/multi-statement/SQLi)."),
    cap_sym!("db.exec", "std.db", "(sql: str, params?: List<any>)", "Map<str, any>", "write", "allow_table", "CLEAN", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Parameterized SQLite 3 write -> {changes, lastInsertId} (opt-in `allow_ddl` / `允许迁移` permits additive `ALTER TABLE ... ADD COLUMN`)."),
    cap_sym!("db.begin", "std.db", "()", "Map<str, any>", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Begins explicit multi-statement SQLite ACID transaction (BEGIN IMMEDIATE)."),
    cap_sym!("db.commit", "std.db", "()", "Map<str, any>", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Commits active explicit SQLite ACID transaction."),
    cap_sym!("db.rollback", "std.db", "()", "Map<str, any>", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Rolls back active explicit SQLite ACID transaction (idempotent no-op if none active)."),
    // --- PostgreSQL (`std.pg`) ---
    cap_sym!("pg.connect", "std.pg", "(dsn_or_map: str | Map, ca_pem?: str)", "Map<str, any>", "write", "allow_domain,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Pure-Rust PG v3 connection (SSLRequest TLS 1.3 + SCRAM-SHA-256; per-connection lock)."),
    cap_sym!("pg.query", "std.pg", "(id: i64, sql: str, params?: List<any>)", "List<Map<str, any>>", "readonly", "allow_table", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Parameterized PostgreSQL query ($1, $2)."),
    cap_sym!("pg.exec", "std.pg", "(id: i64, sql: str, params?: List<any>)", "Map<str, any>", "write", "allow_table", "CLEAN", "recorded_hal", "POLICY_DENIED,TAINT_VIOLATION,CAP_CALL_FAILED", "Parameterized PostgreSQL write -> {commandTag, rows}."),
    cap_sym!("pg.tx_begin", "std.pg", "(id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Begins PostgreSQL transaction."),
    cap_sym!("pg.tx_commit", "std.pg", "(id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Commits PostgreSQL transaction."),
    cap_sym!("pg.tx_rollback", "std.pg", "(id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Rolls back PostgreSQL transaction."),
    cap_sym!("pg.close", "std.pg", "(id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Closes PostgreSQL connection."),
    // --- Redis (`std.redis`) ---
    cap_sym!("redis.connect", "std.redis", "(url_or_map: str | Map, ca_pem?: str)", "Map<str, any>", "write", "allow_domain,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Pure-Rust Redis RESP2/3 connection (redis:// and rediss:// TLS 1.3; per-connection lock)."),
    cap_sym!("redis.cmd", "std.redis", "(id: i64, argv: List<any>)", "any", "write", "none", "UNTRUSTED", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Executes raw Redis command."),
    cap_sym!("redis.get", "std.redis", "(id: i64, key: str)", "str | null", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Gets Redis string value."),
    cap_sym!("redis.set", "std.redis", "(id: i64, key: str, val: str, ex_s?: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Sets Redis key with optional expiry."),
    cap_sym!("redis.del", "std.redis", "(id: i64, key: str)", "i64", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Deletes Redis key."),
    cap_sym!("redis.incr", "std.redis", "(id: i64, key: str)", "i64", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Atomically increments Redis integer key."),
    cap_sym!("redis.hget", "std.redis", "(id: i64, key: str, field: str)", "str | null", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Gets Redis hash field."),
    cap_sym!("redis.hset", "std.redis", "(id: i64, key: str, field: str, val: str)", "i64", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Sets Redis hash field."),
    cap_sym!("redis.hgetall", "std.redis", "(id: i64, key: str)", "Map<str, str>", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Reads entire Redis hash."),
    cap_sym!("redis.expire", "std.redis", "(id: i64, key: str, secs: i64)", "i64", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Sets key TTL in seconds."),
    cap_sym!("redis.ttl", "std.redis", "(id: i64, key: str)", "i64", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Gets key remaining TTL."),
    cap_sym!("redis.ping", "std.redis", "(id: i64)", "str", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Pings Redis server."),
    cap_sym!("redis.publish", "std.redis", "(id: i64, channel: str, msg: str)", "i64", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Publishes message to Redis Pub/Sub channel."),
    cap_sym!("redis.close", "std.redis", "(id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Closes Redis connection."),
    // --- Processes & OS Signals (`std.proc`) ---
    cap_sym!("proc.exec", "std.proc", "(bin: str, argv?: List<str>, opts?: Map<str, any>)", "Map<str, any>", "write", "allow_proc", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Zero-shell direct argv execution -> {code, stdout, stderr}."),
    cap_sym!("proc.env", "std.proc", "(key: str)", "str | null", "readonly", "allow_env", "UNTRUSTED", "recorded_hal", "POLICY_DENIED", "Reads allowlisted environment variable."),
    cap_sym!("proc.args", "std.proc", "()", "List<str>", "readonly", "none", "UNTRUSTED", "recorded_hal", "", "Returns script CLI arguments."),
    cap_sym!("proc.stdin", "std.proc", "()", "str", "readonly", "none", "UNTRUSTED", "recorded_hal", "", "Reads entire stdin."),
    cap_sym!("proc.stdin_line", "std.proc", "()", "str | null", "readonly", "none", "UNTRUSTED", "recorded_hal", "", "Reads single line from stdin."),
    cap_sym!("proc.eprint", "std.proc", "(msg: str)", "bool", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION", "Writes message to stderr (blocks PII/SECRET)."),
    cap_sym!("proc.exit", "std.proc", "(code: i64)", "void", "write", "none", "CLEAN", "recorded_hal", "PROC_EXIT", "Terminates program with OS exit code (uncatchable)."),
    cap_sym!("proc.spawn", "std.proc", "(bin: str, argv?: List<str>, opts?: Map)", "Map<str, any>", "write", "allow_proc,max_handles", "CLEAN", "recorded_hal", "POLICY_DENIED,HANDLE_QUOTA_EXCEEDED", "Spawns persistent child process with piped stdio -> {id, pid} (auto-killed on VM Drop)."),
    cap_sym!("proc.stdin_write", "std.proc", "(id: i64, data: str | Bytes)", "i64", "write", "none", "CLEAN", "recorded_hal", "TAINT_VIOLATION,CAP_CALL_FAILED", "Writes bytes to child stdin."),
    cap_sym!("proc.stdin_close", "std.proc", "(id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Closes child stdin (EOF)."),
    cap_sym!("proc.stdout_read", "std.proc", "(id: i64, max?: i64, timeout_ms?: i64)", "Bytes", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Reads bytes from child stdout."),
    cap_sym!("proc.stdout_line", "std.proc", "(id: i64, timeout_ms?: i64)", "str | null", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Reads single line from child stdout."),
    cap_sym!("proc.stderr_read", "std.proc", "(id: i64, max?: i64, timeout_ms?: i64)", "Bytes", "readonly", "none", "UNTRUSTED", "recorded_hal", "CAP_CALL_FAILED", "Reads bytes from child stderr."),
    cap_sym!("proc.kill", "std.proc", "(id: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Terminates child process."),
    cap_sym!("proc.wait", "std.proc", "(id: i64, timeout_ms?: i64)", "Map<str, any>", "write", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Waits for child exit -> {exited, exit_code, timed_out, pid}."),
    cap_sym!("proc.signal_received", "std.proc", "()", "bool", "readonly", "none", "CLEAN", "recorded_hal", "", "Returns true if OS SIGINT/SIGTERM was received."),
    cap_sym!("proc.pid", "std.proc", "()", "i64", "readonly", "none", "CLEAN", "recorded_hal", "", "Returns current process ID."),
    cap_sym!("proc.cwd", "std.proc", "()", "str", "readonly", "none", "CLEAN", "recorded_hal", "", "Returns current working directory."),
    cap_sym!("proc.cpu_count", "std.proc", "()", "i64", "readonly", "none", "CLEAN", "recorded_hal", "", "Returns logical CPU count."),
    cap_sym!("proc.os", "std.proc", "()", "str", "readonly", "none", "CLEAN", "recorded_hal", "", "Returns OS name (`windows`|`linux`|`macos`)."),
    // --- Wall Clock & Sleep (`std.time`) ---
    cap_sym!("time.now_ms", "std.time", "()", "i64", "readonly", "none", "CLEAN", "recorded_hal", "", "Current Unix epoch milliseconds (recorded verbatim for offline replay)."),
    cap_sym!("time.sleep_ms", "std.time", "(ms: i64)", "f64", "readonly", "none", "CLEAN", "recorded_hal", "", "Sleeps `ms` milliseconds and returns elapsed ms (cancellable in 25ms slices; zero-sleep in offline replay)."),
    // --- FFI (`std.ffi`) ---
    cap_sym!("ffi.call", "std.ffi", "(lib: str, sym: str, sig: str, args?: List<any>)", "any", "write", "allow_ffi", "UNTRUSTED", "recorded_hal", "POLICY_DENIED,CAP_CALL_FAILED", "Calls allowlisted SHA-256-verified cached C-ABI symbol (32 signatures including mut_bytes)."),
    // --- WebAssembly Sandbox (`std.wasm`) ---
    cap_sym!("wasm.call", "std.wasm", "(component: str, function: str, args?: List<any>)", "any", "write", "allow_wasm", "UNTRUSTED", "recorded_hal", "WASM_POLICY_DENIED,WASM_FUEL_EXCEEDED,WASM_MEMORY_LIMIT_EXCEEDED,WASM_SHA256_MISMATCH", "Executes an exported function from a whitelisted WebAssembly (.wasm) component in an isolated fuel+memory sandbox (returns TAINT_UNTRUSTED)."),
    cap_sym!("wasm.list", "std.wasm", "()", "List<str>", "readonly", "none", "CLEAN", "recorded_hal", "", "Lists WebAssembly components declared in workspace infal.wasm.json."),
    // --- MySQL / MariaDB (`std.mysql`) ---
    cap_sym!("mysql.connect", "std.mysql", "(cfg: str | Map<str, any>)", "Map<str, any>", "write", "allow_domain", "CLEAN", "recorded_hal", "MYSQL_DOMAIN_DENIED,HANDLE_QUOTA_EXCEEDED", "Connects to a whitelisted MySQL/MariaDB server via pure-Rust v10 protocol with bounded connection pooling."),
    cap_sym!("mysql.query", "std.mysql", "(connId: i64, sql: str, params?: List<any>)", "List<Map<str, any>>", "readonly", "allow_table", "UNTRUSTED", "recorded_hal", "TAINT_LEAK,MYSQL_TABLE_DENIED", "Executes a parameterized SELECT query over MySQL/MariaDB; rows carry TAINT_UNTRUSTED."),
    cap_sym!("mysql.exec", "std.mysql", "(connId: i64, sql: str, params?: List<any>)", "Map<str, any>", "write", "allow_table", "CLEAN", "recorded_hal", "TAINT_LEAK,MYSQL_TABLE_DENIED", "Executes a parameterized write/DDL-guarded statement over MySQL/MariaDB."),
    cap_sym!("mysql.tx_begin", "std.mysql", "(connId: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Starts a MySQL/MariaDB transaction on the connection handle."),
    cap_sym!("mysql.tx_commit", "std.mysql", "(connId: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Commits the active MySQL/MariaDB transaction."),
    cap_sym!("mysql.tx_rollback", "std.mysql", "(connId: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Rolls back the active MySQL/MariaDB transaction."),
    cap_sym!("mysql.close", "std.mysql", "(connId: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Returns/closes a MySQL/MariaDB connection handle."),
    // --- WebSocket shorthand (`std.ws`) ---
    cap_sym!("ws.connect", "std.ws", "(url: str, headers?: Map<str, str>)", "i64", "write", "allow_domain", "CLEAN", "recorded_hal", "NET_DOMAIN_DENIED", "Connects a WebSocket client to a whitelisted ws:// or wss:// endpoint."),
    cap_sym!("ws.send", "std.ws", "(handle: i64, text: str)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Sends a UTF-8 WebSocket text frame."),
    cap_sym!("ws.recv", "std.ws", "(handle: i64, timeout_ms?: i64)", "Map<str, any>", "readonly", "none", "UNTRUSTED", "recorded_hal", "", "Receives the next WebSocket frame (payload carries TAINT_UNTRUSTED)."),
    cap_sym!("ws.close", "std.ws", "(handle: i64)", "bool", "write", "none", "CLEAN", "recorded_hal", "", "Closes a WebSocket connection handle."),
    // --- Crypto HAL (`std.crypto`) ---
    cap_sym!("crypto.random_bytes", "std.crypto", "(len: i64)", "Bytes", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "OS CSPRNG random bytes."),
    cap_sym!("crypto.uuid_v4", "std.crypto", "()", "str", "readonly", "none", "CLEAN", "recorded_hal", "", "CSPRNG UUID v4 string."),
    cap_sym!("crypto.aes_gcm_encrypt", "std.crypto", "(key32: Bytes, nonce12: Bytes, plain: Bytes | str, aad?: Bytes | str)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "AES-256-GCM authenticated encryption."),
    cap_sym!("crypto.aes_gcm_decrypt", "std.crypto", "(key32: Bytes, nonce12: Bytes, ct: Bytes, aad?: Bytes | str)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "AES-256-GCM authenticated decryption."),
    cap_sym!("crypto.ed25519_keygen", "std.crypto", "()", "Map<str, Bytes>", "readonly", "none", "SECRET", "recorded_hal", "", "Generates Ed25519 keypair -> {public_key, private_key}; private_key carries TAINT_SECRET."),
    cap_sym!("crypto.ed25519_sign", "std.crypto", "(sk32: Bytes, msg: Bytes | str)", "Bytes", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Produces 64-byte Ed25519 signature."),
    cap_sym!("crypto.ed25519_verify", "std.crypto", "(pk32: Bytes, msg: Bytes | str, sig64: Bytes)", "bool", "readonly", "none", "CLEAN", "recorded_hal", "", "Verifies Ed25519 signature."),
    cap_sym!("crypto.sha512", "std.crypto", "(data: str | Bytes)", "str", "readonly", "none", "PRESERVED", "recorded_hal", "", "128-hex SHA-512 digest."),
    cap_sym!("crypto.hmac_sha512", "std.crypto", "(key: str | Bytes, msg: str | Bytes)", "str", "readonly", "none", "PRESERVED", "recorded_hal", "", "128-hex HMAC-SHA-512 digest."),
    cap_sym!("crypto.hkdf_sha256", "std.crypto", "(ikm: Bytes | str, salt: Bytes | str, info: Bytes | str, len: i64)", "Bytes", "readonly", "none", "SECRET", "recorded_hal", "CAP_CALL_FAILED", "RFC 5869 HKDF-SHA-256 key derivation (output carries TAINT_SECRET)."),
    cap_sym!("crypto.pbkdf2_sha256", "std.crypto", "(pw: Bytes | str, salt: Bytes | str, iters: i64, len: i64)", "Bytes", "readonly", "none", "SECRET", "recorded_hal", "CAP_CALL_FAILED", "RFC 2898 PBKDF2-HMAC-SHA-256 key derivation (output carries TAINT_SECRET)."),
    cap_sym!("crypto.ecdsa_p256_keygen", "std.crypto", "()", "Map<str, Bytes>", "readonly", "none", "SECRET", "recorded_hal", "", "Generates NIST P-256 keypair -> {public_key, private_key}; private_key carries TAINT_SECRET."),
    cap_sym!("crypto.ecdsa_p256_sign", "std.crypto", "(sk32: Bytes, msg: Bytes | str)", "Bytes", "readonly", "none", "CLEAN", "recorded_hal", "CAP_CALL_FAILED", "Produces 64-byte IEEE P1363 ECDSA P-256 signature (JWT ES256)."),
    cap_sym!("crypto.ecdsa_p256_verify", "std.crypto", "(pk: Bytes, msg: Bytes | str, sig64: Bytes)", "bool", "readonly", "none", "CLEAN", "recorded_hal", "", "Verifies ECDSA P-256 signature."),
    cap_sym!("crypto.constant_time_eq", "std.crypto", "(a: Bytes | str, b: Bytes | str)", "bool", "readonly", "none", "CLEAN", "recorded_hal", "", "Constant-time byte equality check."),
    // --- Pure-Rust Compression (`std.compress`) ---
    cap_sym!("compress.deflate_encode", "std.compress", "(data: Bytes | str, level?: i64)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "RFC 1951 raw DEFLATE compression."),
    cap_sym!("compress.deflate_decode", "std.compress", "(data: Bytes, max_bytes?: i64)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "RFC 1951 DEFLATE decompression (32 MiB default / 64 MiB bomb cap)."),
    cap_sym!("compress.zlib_encode", "std.compress", "(data: Bytes | str, level?: i64)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "RFC 1950 ZLIB compression."),
    cap_sym!("compress.zlib_decode", "std.compress", "(data: Bytes, max_bytes?: i64)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "RFC 1950 ZLIB decompression with bomb cap."),
    cap_sym!("compress.gzip_encode", "std.compress", "(data: Bytes | str, level?: i64)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "RFC 1952 GZIP compression with CRC-32/ISIZE."),
    cap_sym!("compress.gzip_decode", "std.compress", "(data: Bytes, max_bytes?: i64)", "Bytes", "readonly", "none", "PRESERVED", "recorded_hal", "CAP_CALL_FAILED", "RFC 1952 GZIP decompression with CRC-32 verification & bomb cap."),
    // --- Bounded Channels (`std.chan`) ---
    cap_sym!("chan.new", "std.chan", "(capacity?: i64)", "i64", "write", "max_handles", "CLEAN", "live_worker_scheduling", "HANDLE_QUOTA_EXCEEDED", "Creates VM-scoped thread-safe bounded channel."),
    cap_sym!("chan.send", "std.chan", "(ch: i64, val: any, timeout_ms?: i64)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "MEMORY_QUOTA_EXCEEDED,CAP_CALL_FAILED", "Sends value into bounded channel (preserves field taint)."),
    cap_sym!("chan.try_send", "std.chan", "(ch: i64, val: any)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "MEMORY_QUOTA_EXCEEDED", "Non-blocking channel send."),
    cap_sym!("chan.send_timeout", "std.chan", "(ch: i64, val: any, timeout_ms: i64)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "MEMORY_QUOTA_EXCEEDED", "Bounded-wait channel send."),
    cap_sym!("chan.recv", "std.chan", "(ch: i64, timeout_ms?: i64)", "Map<str, any>", "write", "none", "PRESERVED", "live_worker_scheduling", "CAP_CALL_FAILED", "Receives from channel -> {ok, closed, value} (taint isolated to `value`)."),
    cap_sym!("chan.recv_timeout", "std.chan", "(ch: i64, timeout_ms: i64)", "Map<str, any>", "write", "none", "PRESERVED", "live_worker_scheduling", "", "Bounded-wait channel receive."),
    cap_sym!("chan.try_recv", "std.chan", "(ch: i64)", "Map<str, any>", "write", "none", "PRESERVED", "live_worker_scheduling", "", "Non-blocking channel receive."),
    cap_sym!("chan.select", "std.chan", "(handles: List<i64>, timeout_ms?: i64)", "Map<str, any>", "write", "none", "PRESERVED", "live_worker_scheduling", "", "Zero-spin deterministic priority (0..N) multi-channel select -> {ok, index, closed, timeout, value}."),
    cap_sym!("chan.len", "std.chan", "(ch: i64)", "i64", "readonly", "none", "CLEAN", "live_worker_scheduling", "", "Current queued items in channel."),
    cap_sym!("chan.close", "std.chan", "(ch: i64)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "", "Closes channel, wakes all waiters, and frees handle slot."),
    // --- Atomics & RwLock (`std.sync`) ---
    cap_sym!("sync.atomic_new", "std.sync", "(init?: i64)", "i64", "write", "max_handles", "CLEAN", "live_worker_scheduling", "HANDLE_QUOTA_EXCEEDED", "Allocates taint-tracking 64-bit atomic integer."),
    cap_sym!("sync.atomic_load", "std.sync", "(id: i64)", "i64", "readonly", "none", "PRESERVED", "live_worker_scheduling", "CAP_CALL_FAILED", "Loads atomic integer preserving taint."),
    cap_sym!("sync.atomic_store", "std.sync", "(id: i64, val: i64)", "i64", "write", "none", "CLEAN", "live_worker_scheduling", "CAP_CALL_FAILED", "Stores atomic integer propagating taint."),
    cap_sym!("sync.atomic_add", "std.sync", "(id: i64, delta: i64)", "i64", "write", "none", "PRESERVED", "live_worker_scheduling", "CAP_CALL_FAILED", "Atomic fetch-add returning new value."),
    cap_sym!("sync.atomic_cas", "std.sync", "(id: i64, expected: i64, new_val: i64)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "CAP_CALL_FAILED", "Atomic compare-and-swap."),
    cap_sym!("sync.rwlock_new", "std.sync", "(init: any)", "i64", "write", "max_handles", "CLEAN", "live_worker_scheduling", "HANDLE_QUOTA_EXCEEDED,MEMORY_QUOTA_EXCEEDED", "Allocates taint-preserving thread-safe RwLock cell."),
    cap_sym!("sync.rwlock_read", "std.sync", "(id: i64)", "any", "readonly", "none", "PRESERVED", "live_worker_scheduling", "CAP_CALL_FAILED", "Reads shared RwLock value preserving field taints."),
    cap_sym!("sync.rwlock_write", "std.sync", "(id: i64, val: any)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "MEMORY_QUOTA_EXCEEDED,CAP_CALL_FAILED", "Replaces shared RwLock value."),
    cap_sym!("sync.close", "std.sync", "(id: i64)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "", "Destroys atomic/RwLock handle and frees quota slot."),
    // --- Structured Concurrency (`std.task`) ---
    cap_sym!("task.spawn", "std.task", "(fn_or_closure, args?: List<any>)", "i64", "write", "max_handles", "CLEAN", "live_worker_scheduling", "HANDLE_QUOTA_EXCEEDED,EFFECT_VIOLATION", "Spawns structured M:N virtual thread on execution-scoped carrier pool (auto-cancelled & drained on parent exit; zero-OS-blocking chan/sleep/join; inherits JIT & EffectGuard)."),
    cap_sym!("task.join", "std.task", "(id: i64, timeout_ms?: i64)", "Map<str, any>", "write", "none", "PRESERVED", "live_worker_scheduling", "TAINT_VIOLATION,CONSTITUTION_ENVELOPE_BREACH,CONTRACT_VIOLATION", "Joins task -> {ok, value, error, cancelled, timeout}; fatal child traps re-throw fatally."),
    cap_sym!("task.join_all", "std.task", "(ids: List<i64>, timeout_ms?: i64)", "List<Map<str, any>>", "write", "none", "PRESERVED", "live_worker_scheduling", "TAINT_VIOLATION,CONSTITUTION_ENVELOPE_BREACH", "Joins all tasks in order."),
    cap_sym!("task.is_done", "std.task", "(id: i64)", "bool", "readonly", "none", "CLEAN", "live_worker_scheduling", "", "Checks whether task has finished."),
    cap_sym!("task.cancel", "std.task", "(id: i64)", "bool", "write", "none", "CLEAN", "live_worker_scheduling", "", "Signals cooperative cancellation (interrupts waits/sleeps within <= 25ms and runs task failsafe)."),
    cap_sym!("task.is_cancelled", "std.task", "()", "bool", "readonly", "none", "CLEAN", "live_worker_scheduling", "", "Checks whether current task received cancellation signal."),
    // --- Real-Time Clock, Pacing, Watchdog & Reflex Bus (`std.rt`) ---
    cap_sym!("rt.sense", "std.rt", "(metrics: Map<str, f64> | key: str, val: f64)", "bool", "write", "none", "CLEAN", "virtual_clock", "CONSTITUTION_ENVELOPE_BREACH", "Publishes sensor readings to hard `policy envelope` and soft `watch` guards."),
    cap_sym!("rt.now_us", "std.rt", "()", "i64", "readonly", "none", "CLEAN", "virtual_clock", "", "Monotonic microsecond timestamp (replayed verbatim from blackBox in offline replay)."),
    cap_sym!("rt.wait_period", "std.rt", "(period_us: i64, last_us: i64)", "Map<str, any>", "readonly", "none", "CLEAN", "virtual_clock", "RT_DEADLINE_OVERRUN", "Fixed-period pacing -> {now_us, jitter_us, overrun}; non-blocking coarse sleep + precision spin in virtual threads; zero sleep in offline replay."),
    cap_sym!("rt.stats", "std.rt", "()", "Map<str, any>", "readonly", "none", "CLEAN", "virtual_clock", "", "Returns real-time loop jitter & overrun telemetry {periods, overruns, consecutive_overruns, max_consecutive_overruns, max_jitter_us, avg_jitter_us}."),
    cap_sym!("rt.max_overruns", "std.rt", "(limit: i64)", "bool", "write", "none", "CLEAN", "virtual_clock", "RT_DEADLINE_OVERRUN", "Arms fatal consecutive deadline-overrun guard (limit >= 1 trips uncatchable RT_DEADLINE_OVERRUN + failsafe; 0 disarms)."),
    cap_sym!("rt.watchdog_arm", "std.rt", "(timeout_ms: i64)", "bool", "write", "none", "CLEAN", "virtual_clock", "", "Arms cooperative liveness watchdog (5ms..60000ms); fires fatal WATCHDOG_TIMEOUT if not kicked."),
    cap_sym!("rt.watchdog_kick", "std.rt", "()", "bool", "write", "none", "CLEAN", "virtual_clock", "", "Resets armed watchdog deadline."),
    cap_sym!("rt.watchdog_disarm", "std.rt", "()", "bool", "write", "none", "CLEAN", "virtual_clock", "", "Disarms active watchdog."),
    cap_sym!("rt.last_event", "std.rt", "()", "Map<str, any> | null", "readonly", "none", "CLEAN", "virtual_clock", "", "Returns latest watch/failsafe event payload inside handler."),
];

/// Canonical list of fatal child-task trap codes that MUST propagate fatally from
/// `std.task` / `parallel` children to the parent VM (both on explicit `task.join`
/// and on implicit scope-exit teardown) and cannot be swallowed by `try/catch`.
/// Shared directly between the concurrency specification and `infal-vm`.
pub const FATAL_CHILD_TRAP_CODES: &[&str] = &[
    "TAINT_VIOLATION",
    "TAINT_LEAK",
    "TAINT_CONTROL_FLOW",
    "CONTRACT_VIOLATION",
    "EFFECT_VIOLATION",
    "BUDGET_EXCEEDED",
    "PROC_EXIT",
    "HARD_ENVELOPE_EXCEEDED",
    "CONSTITUTION_ENVELOPE_BREACH",
    "WATCHDOG_TIMEOUT",
    "RT_DEADLINE_OVERRUN",
    "MEMORY_QUOTA_EXCEEDED",
    "HANDLE_QUOTA_EXCEEDED",
    "MONEY_FLOAT_FORBIDDEN",
];

#[inline]
pub fn is_fatal_child_trap_code(code: &str) -> bool {
    FATAL_CHILD_TRAP_CODES.contains(&code)
}

pub const INFAL_V2_EBNF: &str = concat!(
    "(* Infal v",
    env!("CARGO_PKG_VERSION"),
    " EBNF Grammar — Section 1: Primary Full-Sentence Controlled NL (.infal); Section 2: Legacy Orthogonal (Deprecated / Opt-in) *)\n",
    r#"
(* ========================================================================== *)
(* Section 1 — Primary Surface: Full-Sentence Controlled NL (.infal, zero-#)  *)
(* Activated by top-level `程序：...` / `套件：...` / `program: ...` header   *)
(* (Legacy `#`-prefixed Controlled NL accepts identical clauses with `#`.)    *)
(* ========================================================================== *)

program_cnl     = header_cnl { newline | top_cnl } ;
header_cnl      = ( "程序：" | "套件：" | "模块：" | "program:" | "kit:" | "module:" ) text_to_eol ;
top_cnl         = import_cnl | export_cnl | policy_cnl | charter_cnl
                | struct_cnl | enum_cnl | trait_cnl | impl_cnl
                | fn_cnl | test_cnl | property_cnl | stmt_cnl ;

import_cnl      = ( "引入" | "导入" | "use" | "import" ) string_lit [ ( "作为" | "as" ) ident ] ;
export_cnl      = ( "导出" | "export" ) ident { ( "，" | "," ) ident } ;
policy_cnl      = ( "底线：" | "policy:" ) text_to_eol ;
charter_cnl     = ( "需求" | "禁止" | "决策" | "req" | "forbid" | "decision" ) text_to_eol ;

struct_cnl      = ( "数据结构" | "结构体" | "struct" ) ident [ ( "，" | "," ) ( "公开" | "pub" | "public" ) ]
                  ( "，包含" | ", with" ) field_cnl { ( "，" | "," ) field_cnl } ;
field_cnl       = [ "敏感" | "@sensitive" ] ident ( "为" | ":" ) type_cnl ;

enum_cnl        = ( "枚举" | "enum" ) ident [ ( "，" | "," ) ( "公开" | "pub" | "public" ) ]
                  ( "，变体" | ", variants" ) variant_cnl { ( "，" | "," ) variant_cnl } ;
variant_cnl     = ident [ "(" type_cnl { "," type_cnl } ")" ] ;

trait_cnl       = ( "特征" | "trait" ) ident [ ( "，" | "," ) ( "公开" | "pub" | "public" ) ] indent_block ;
impl_cnl        = ( "实现" | "impl" ) [ ident ( "于" | "for" ) ] type_cnl indent_block ;

fn_cnl          = ( "定义方法" | "方法" | "fn" ) ident
                  { ( "，" | "," ) ( "公开" | "导出" | "纯函数" | "只读" | "可并发" | "关键规则" | "pub" | "public" | "pure" | "readonly" | "critical" ) }
                  [ ( "，接收（" | ", params(" ) [ param_cnl { ( "，" | "," ) param_cnl } ] ( "）" | ")" ) ]
                  [ ( "，返回" | ", returns" | "->" ) type_cnl ]
                  indent_block ;
param_cnl       = [ "敏感" | "@sensitive" ] ident ( "为" | ":" ) type_cnl [ "=" expr_cnl ] ;
contract_cnl    = ( "前置：" | "后置：" | "pre:" | "post:" ) expr_cnl [ ( "，说明" | ", msg" ) string_lit ] ;

stmt_cnl        = contract_cnl | let_cnl | assign_cnl | if_cnl | for_cnl | while_cnl
                | match_cnl | try_cnl | defer_cnl | watch_cnl | failsafe_cnl
                | return_cnl | throw_cnl | print_cnl | assert_cnl | expr_cnl ;
let_cnl         = ( "设" | "可变" | "let" | "var" ) ident [ "(" type_cnl ")" ] ( "为" | "=" ) expr_cnl ;
assign_cnl      = ( "把" | "set" ) lvalue_cnl ( "改为" | "增加" | "减少" | "=" | "+=" | "-=" ) expr_cnl ;
if_cnl          = ( "如果" | "if" ) expr_cnl [ "则" ] indent_block
                  { ( "否则 如果" | "否则如果" | "else if" | "elif" ) expr_cnl [ "则" ] indent_block }
                  [ ( "否则" | "else" ) indent_block ] ;
for_cnl         = ( "遍历" | "for" ) ident ( "在" | "in" ) expr_cnl [ "中" ] indent_block ;
while_cnl       = ( "当" | "while" ) expr_cnl [ "时" ] indent_block ;
match_cnl       = ( "匹配" | "match" ) expr_cnl indent_block ;
try_cnl         = ( "尝试" | "try" ) indent_block ( "捕获" | "catch" ) ident indent_block ;
defer_cnl       = ( "延迟" | "defer" ) ( indent_block | stmt_cnl ) ;
watch_cnl       = ( "监听" | "watch" ) string_lit ( "当" | "when" ) expr_cnl indent_block ;
failsafe_cnl    = ( "故障兜底" | "failsafe" ) indent_block ;
return_cnl      = ( "返回" | "return" ) [ expr_cnl ] ;
throw_cnl       = ( "抛出" | "throw" ) expr_cnl ;
print_cnl       = ( "打印" | "print" ) expr_cnl ;
assert_cnl      = ( "断言" | "assert" ) expr_cnl [ ( "，说明" | ", msg" ) string_lit ] ;

test_cnl        = ( "测试" | "test" ) ( ident | string_lit ) indent_block ;
property_cnl    = ( "性质" | "property" ) ident text_to_eol indent_block ;
type_cnl        = "整数" | "小数" | "文本" | "布尔" | "字节" | "十进制" | "空" | "任意"
                | "列表<" type_cnl ">" | "字典<" type_cnl "," type_cnl ">"
                | "可选<" type_cnl ">" | "结果<" type_cnl "," type_cnl ">" | type_expr ;
indent_block    = newline INDENT { stmt_cnl newline } DEDENT ;

(* ========================================================================== *)
(* Section 2 — Legacy Orthogonal Grammar (Deprecated / Opt-in Only)           *)
(* Requires `--allow-legacy-orthogonal`; retained for internal test parity.   *)
(* ========================================================================== *)

program         = { top_item } ;
top_item        = module_decl | use_decl | policy_decl | charter_decl
                | struct_decl | enum_decl | trait_decl | impl_decl
                | fn_decl | test_decl | property_decl | stmt ;

module_decl     = "module" dotted_ident ;
use_decl        = "use" ( dotted_ident | string_lit ) [ "as" ident ] ;

policy_decl     = "policy" (
                    "envelope" ident cmp_op number_lit [ string_lit ]
                  | ident "=" ( number_lit | string_lit | bool_lit )
                ) ;

charter_decl    = ( "req" | "forbid" | "decision" ) ident string_lit "{" { charter_field } "}" ;
charter_field   = ( "status" "=" ( "locked" | "draft" )
                  | "verified_by" "=" "[" [ ref_list ] "]"
                  | "cap" "=" string_list
                  | "import" "=" string_list
                  | "pattern" "=" string_list
                  | "in" "=" string_lit ) [ "," ] ;

struct_decl     = [ "pub" ] "struct" ident [ type_params ] "{" { struct_field } "}" ;
struct_field    = { annotation } ident ":" type_expr [ "," ] ;
annotation      = "@sensitive" | "@taint" "(" ident ")" ;

enum_decl       = [ "pub" ] "enum" ident [ type_params ] "{" { enum_variant } "}" ;
enum_variant    = ident [ "(" [ type_list ] ")" ] [ "," ] ;

trait_decl      = [ "pub" ] "trait" ident [ ":" trait_bounds ] "{" { fn_sig_or_def } "}" ;
impl_decl       = "impl" [ type_params ] [ qualified_ident "for" ] type_expr "{" { fn_decl } "}" ;

fn_decl         = [ "pub" ] [ fn_effect ] "fn" ident [ type_params ]
                  "(" [ param_list ] ")" [ "->" type_expr ]
                  { contract_clause } block ;
fn_sig_or_def   = [ "pub" ] [ fn_effect ] "fn" ident "(" [ param_list ] ")" [ "->" type_expr ]
                  ( block | newline ) ;
fn_effect       = "pure" | "readonly" | "effects" "(" [ ident_list ] ")" ;
type_params     = "<" type_param { "," type_param } ">" ;
type_param      = ident [ ":" trait_bounds ] ;
trait_bounds    = qualified_ident { "+" qualified_ident } ;
param_list      = param { "," param } ;
param           = "self" | { annotation } ident [ ":" type_expr ] [ "=" expr ] ;
contract_clause = ( "requires" | "ensures" ) "(" expr [ "," string_lit ] ")" ;

test_decl       = "test" string_lit block ;
property_decl   = "property" ident "(" [ prop_param_list ] ")" [ "cases" int_lit ] block ;
prop_param_list = prop_param { "," prop_param } ;
prop_param      = ident ":" ( "i64" "in" int_lit ".." int_lit
                            | "f64" "in" number_lit ".." number_lit
                            | "bool" | "str" | ident ) ;

type_expr       = "i64" | "f64" | "str" | "bool" | "Bytes" | "Decimal" | "null" | "void" | "any"
                | "Self"
                | "(" [ type_list ] ")"
                | "fn" "(" [ type_list ] ")" [ "->" type_expr ]
                | qualified_ident [ "<" type_list ">" ] ;
type_list       = type_expr { "," type_expr } ;

block           = "{" { stmt } "}" ;
stmt            = let_stmt | assign_stmt | if_stmt | while_stmt | loop_stmt | for_stmt
                | match_stmt | try_stmt | defer_stmt | watch_stmt | unwatch_stmt
                | failsafe_stmt | parallel_stmt | return_stmt | throw_stmt
                | "break" | "continue" | expr ;

let_stmt        = "let" [ "mut" ] ident [ ":" type_expr ] "=" expr ;
assign_stmt     = lvalue ( "=" | "+=" | "-=" | "*=" | "/=" | "%=" | "&=" | "|=" | "^=" | "<<=" | ">>=" ) expr ;
if_stmt         = "if" expr block { "else" "if" expr block } [ "else" block ] ;
while_stmt      = "while" expr block ;
loop_stmt       = "loop" block ;
for_stmt        = "for" ( ident | "[" ident "," ident "]" | "{" ident_list "}" )
                  "in" ( expr ( ".." | "..=" ) expr | expr ) block ;
match_stmt      = "match" expr "{" { match_arm } "}" ;
match_arm       = pattern [ "if" expr ] "=>" ( block | expr ) [ "," ] ;
pattern         = or_pattern ;
or_pattern      = single_pattern { "|" single_pattern } ;
single_pattern  = "_" | literal [ ( ".." | "..=" ) literal ]
                | qualified_ident [ "(" [ pattern { "," pattern } ] ")" ]
                | ident ;
try_stmt        = "try" block "catch" ident block ;
defer_stmt      = "defer" ( block | expr ) ;
watch_stmt      = "watch" string_lit "when" ident cmp_op number_lit block ;
unwatch_stmt    = "unwatch" string_lit ;
failsafe_stmt   = "failsafe" block ;
parallel_stmt   = "parallel" block ;
return_stmt     = "return" [ expr ] ;
throw_stmt      = "throw" "(" expr ")" ;

expr            = lambda_expr | match_expr | logic_or ;
lambda_expr     = "(" [ ident_list ] ")" "=>" ( block | expr ) ;
match_expr      = "match" expr "{" { match_arm } "}" ;
logic_or        = logic_and { "||" logic_and } ;
logic_and       = bit_or { "&&" bit_or } ;
bit_or          = bit_xor { "|" bit_xor } ;
bit_xor         = bit_and { "^" bit_and } ;
bit_and         = equality { "&" equality } ;
equality        = comparison { ( "==" | "!=" ) comparison } ;
comparison      = shift { ( "<" | "<=" | ">" | ">=" ) shift } ;
shift           = additive { ( "<<" | ">>" ) additive } ;
additive        = multiplicative { ( "+" | "-" ) multiplicative } ;
multiplicative  = unary { ( "*" | "/" | "%" ) unary } ;
unary           = ( "!" | "-" | "~" ) unary | postfix ;
postfix         = primary { "." ident | "(" [ arg_list ] ")" | "[" expr "]" | "?" } ;
primary         = literal | ident | "(" expr ")"
                | "[" [ arg_list ] "]"
                | "{" [ map_entry { "," map_entry } ] "}"
                | qualified_ident "{" [ field_init { "," field_init } ] "}"
                | qualified_ident "::" ident ;
"#);

pub const CONCURRENCY_LIFECYCLE_SPEC_MD: &str = concat!(
    "# Infal Concurrency & Resource Lifecycle Specification (v",
    env!("CARGO_PKG_VERSION"),
    ")\n",
    r#"
## 1. Execution & Concurrency Model
- **Colorless M:N Virtual Threads (`std.task`), Event-Driven Netpoller & Scoped Parallel (`parallel`)**: `std.task` (`task.spawn`) multiplexes tens of thousands of lightweight user-space virtual threads (`VmFiber`, ~2–5 KB each, 512-step preemptive quantum, zero `async`/`await` coloring) onto an execution-scoped pool of `M = CPU cores (2..=16)` OS carrier threads inside a VM-scoped `TaskScope`. `chan.*`, `time.sleep_ms`, `rt.wait_period`, `task.join`/`task.join_all`, and scope-exit child draining park/unpark non-blockingly via an integrated timer wheel and wait queues; socket I/O (`net.accept`/`net.read`/`net.write`/`net.poll`/`net.udp_recv`/`net.ws_recv`/`net.http_read_request`) parks non-blockingly on a dedicated OS Netpoller (`epoll` on Linux, `kqueue` on macOS, `WSAPoll` on Windows — 0 carrier & 0 `BlockingPool` threads consumed while waiting); remaining blocking external HAL syscalls (`db.*`, `fs.*`, `proc.*`, `ffi.*`, DNS/HTTP client) offload automatically to a bounded on-demand `BlockingPool`. `parallel { ... }` uses scoped OS threads (`std::thread::scope`) joined before exiting the block.
- **Zero Orphan Guarantee**: On normal exit, uncaught throw, or fatal trap of the parent VM, parent teardown (`TaskScope::drop` and non-blocking scope-exit reap) automatically signals cancellation to every active child task, wakes parked/sleeping virtual threads immediately, drains all children, and settles their steps before returning.
- **Unified Resource Settlement & Separate Local Budget**:
  - Every completed child task settles its `cpu_steps` **exactly once** into the parent VM (whether via explicit `task.join`/`task.join_all`, retry after timeout, or automatic scope-exit teardown). Timeout returns `{ ok: false, error: "TASK_JOIN_TIMEOUT", timeout: true }` without settling or double-charging.
  - Local in-process concurrency/runtime operations (`task.*`, `chan.*`, `sync.*`, `rt.*`) charge the dedicated `local_ops` budget (`policy max_local_ops`, default `100,000`), completely separate from the external I/O/network/DB `api_calls` budget (`policy max_api_calls`, default `100`).
  - Spawned tasks share `max_memory_bytes` live heap tracker, per-pool `max_handles` handle caps (`std.chan`, `std.sync` [atomics+RwLocks], `std.task`, and OS handle pools; closing a handle immediately reclaims its slot), `Arc<CraneliftJitEngine>`, and monotonic `EffectGuard`.

## 2. Cancellation Semantics (`task.cancel`)
- Calling `task.cancel(id)` sets the child's atomic cancel flag AND wakes any parked/sleeping virtual thread immediately via its `FiberWakeHandle`.
- Polling & wakeup points:
  1. Every 32 bytecode ticks in the VM dispatch loop (`TASK_CANCELLED`) and immediately upon resume from park/sleep/channel wait.
  2. Virtual-thread waits in `time.sleep_ms`, `chan.send`/`chan.recv`/`chan.select`, and `task.join`/`task.join_all` wake immediately on cancellation; offloaded blocking external HAL waits (`net.accept`/`net.read`/`net.poll`/`net.ws_recv`/`net.udp_recv`, `proc.stdout_*`/`proc.wait`) slice waits in **<= 25ms** increments and abort promptly on cancellation.
- **Failsafe on Cancellation**: `TASK_CANCELLED` is fatal (uncatchable by `try/catch`). If the task registered a `failsafe { ... }` block, `failsafe` executes once (bounded to 2,000 steps / 500ms wall clock) before the task terminates in `Trapped` state.

## 3. Resource Cleanup Order (`defer` vs `failsafe` vs VM `Drop`)
| Termination Path | `defer` (LIFO) | `failsafe` (single-shot) | Unclosed Handles (`fs`/`net`/`pg`/`redis`/`proc`/`chan`/`sync`) |
|---|---|---|---|
| Normal `return` / block exit | **Runs (LIFO)**; return value snapshot captured *before* `defer` runs | Does not run | Auto-closed & reaped on VM `Drop` |
| Catchable `throw` / `CAP_CALL_FAILED` / `KEY_NOT_FOUND` | **Runs (LIFO)** during stack unwind to enclosing `catch` (or top-level) | Runs only if uncaught | Auto-closed on VM `Drop` |
| Fatal Trap (`CONTRACT_VIOLATION`, `TAINT_VIOLATION`, `CONSTITUTION_ENVELOPE_BREACH`, `WATCHDOG_TIMEOUT`, `BUDGET_EXCEEDED`, `MEMORY_QUOTA_EXCEEDED`, `HANDLE_QUOTA_EXCEEDED`, `EFFECT_VIOLATION`, `TASK_CANCELLED`) | **Does NOT run before `failsafe`** so open emergency handles (e.g. UDP E-stop socket) remain usable inside `failsafe` | **Runs once** (max 2,000 steps, 500ms wall-clock bound); cannot swallow the fatal trap | Auto-closed & child processes force-killed/reaped on VM `Drop` |

## 4. Trap Propagation Across Tasks
- Catchable errors inside a child task return `{ ok: false, error: "...", cancelled: false, timeout: false }` from `task.join(id)`; `TASK_CANCELLED` returns `{ ok: false, error: "...", cancelled: true, timeout: false }`.
- **Canonical Fatal Security/Safety Traps** (`TAINT_VIOLATION`, `TAINT_LEAK`, `TAINT_CONTROL_FLOW`, `CONTRACT_VIOLATION`, `EFFECT_VIOLATION`, `BUDGET_EXCEEDED`, `PROC_EXIT`, `HARD_ENVELOPE_EXCEEDED`, `CONSTITUTION_ENVELOPE_BREACH`, `WATCHDOG_TIMEOUT`, `RT_DEADLINE_OVERRUN`, `MEMORY_QUOTA_EXCEEDED`, `HANDLE_QUOTA_EXCEEDED`, `MONEY_FLOAT_FORBIDDEN` — shared via `FATAL_CHILD_TRAP_CODES`) **bubble up fatally** on both explicit `task.join` AND implicit scope-exit teardown and cannot be swallowed by `try/catch`.

## 5. Channel, Atomic & Shared-State Semantics
- **Isolation**: `ChanScope`, `SyncScope`, and `CellScope` are strictly VM-instance scoped (zero process-global leakage across concurrent requests in `infal serve`).
- **Taint Fidelity**: `chan.send`/`chan.recv`/`chan.select`, `sync.rwlock_*`, `sync.atomic_*`, and mutable closure cells preserve `TAINT_UNTRUSTED`, `TAINT_PII`, `TAINT_SECRET`, and per-field taints across threads.
- **Deterministic Priority**: `chan.select(handles, timeout_ms)` wakes with zero CPU spin and polls ready channels in deterministic index order `0..N`.

## 6. Offline Deterministic Replay Boundary
- **Bit-Identical Offline Replay**: Coordinator external HAL calls, `rt.now_us`, `rt.wait_period` (zero sleep in replay), `WATCHDOG_TIMEOUT`, `policy envelope`, `watch`, and `failsafe` replay offline with bit-identical `state_hash`.
- **Multi-Threaded Concurrency Boundary**: `std.task` virtual threads (multiplexed across `M` OS carrier threads) and `parallel` worker threads execute concurrently across live OS threads (scheduling order across independent workers is non-deterministic). Deterministic final state and `state_hash` are guaranteed when workers communicate through associative/order-independent reductions (or sorted coordinator collection) and sample external I/O/clocks on the coordinator; arbitrary unsynchronized inter-thread print ordering is NOT bit-deterministically replayed.
"#);

pub const NUMERIC_SEMANTICS_SPEC_MD: &str = r#"# Infal Numeric Semantics (FastVM & Cranelift JIT Parity)
- **`i64` scalar `+`, `-`, `*`**: Exact 64-bit two's-complement wrapping arithmetic in both FastVM and Cranelift JIT.
- **`i64` scalar `/` and `%` / `math.idiv`**: Guards division by zero (`DIV_BY_ZERO`) and `i64::MIN / -1` (`INTEGER_OVERFLOW`) in both FastVM and Cranelift JIT.
- **`x++` / `#递增`**: Adds exact `i64(1)` to `i64` variables (preserves `i64` type and full 64-bit precision above 2^53 in both FastVM and JIT).
- **Mixed `i64` and `f64` arithmetic**: Promotes to IEEE-754 `f64` (forbidden on `TAINT_MONEY` fractional operands).
- **Mixed `i64` and `f64` comparison & ordering (`==`, `!=`, `<`, `<=`, `>`, `>=`, `sort`, `min`, `max`)**: Uses exact mathematical comparison (`cmp_i64_f64`) with zero precision loss above 2^53.
- **Collection aggregates (`list.sum`, `list.min`, `list.max`)**:
  - `List<i64>.sum()`: Checked `i64` sum (empty -> `0: i64`; traps catchable `INTEGER_OVERFLOW` on overflow).
  - `List<f64>.sum()`: IEEE-754 `f64` sum (empty -> `0.0: f64`).
  - `list.min()` / `list.max()`: Exact lossless ordering; empty list traps catchable `EMPTY_COLLECTION`.
"#;

pub fn diagnostic_catalog_json() -> JsonValue {
    let entries: &[(&str, &str, bool, &str)] = &[
        ("MISSING_RETURN", "compile", false, "Ensure every branch (if/else, exhaustive match, try/catch) returns a value matching the declared return type."),
        ("RETURN_TYPE_MISMATCH", "compile", false, "Return an expression assignable to the function's declared return type."),
        ("TRY_UNWRAP_ERROR_TYPE_MISMATCH", "compile", false, "Convert or map the inner Result<_, E> error so it is assignable to the enclosing function's Result<_, RetE>."),
        ("TYPE_MISMATCH", "compile", false, "Align operand, argument, collection element, or index types with the declared type annotation."),
        ("ARITY_MISMATCH", "compile", false, "Pass the exact number of required/optional arguments expected by the function signature."),
        ("EXHAUSTIVENESS_ERROR", "compile", false, "Cover all enum variants (and add an unguarded fallback when using match guards)."),
        ("IMMUTABILITY_ERROR", "compile", false, "Declare the binding with `let mut` before mutating or calling `.push(...)` / `m[k] = v`."),
        ("EFFECT_VIOLATION", "compile+runtime", false, "Remove impure/write calls from `pure` functions or drop the `pure` qualifier; runtime EffectGuard is uncatchable."),
        ("QUALIFIER_ERROR", "compile", false, "Remove write capabilities from `readonly` functions or change the qualifier."),
        ("TRAIT_EFFECT_VIOLATION", "compile", false, "An `impl` method must be at least as strict as its `trait` method's `pure`/`readonly`/`effects(...)` contract."),
        ("SUPERTRAIT_NOT_IMPLEMENTED", "compile", false, "Implement all required supertraits before implementing the subtrait."),
        ("TAINT_LEAK", "compile+runtime", false, "Apply `mask_pii(val)` before printing/sending/writing PII; never output `TAINT_SECRET` values."),
        ("TAINT_CONTROL_FLOW", "compile+runtime", false, "Wrap external/boundary inputs in `clean(val)` before branching on them in `if`/`while`/`match`."),
        ("CHARTER_REGRESSION", "compile", false, "Locked charter rule/title/contract/policy drifted from signed lock; restore or re-sign via `infal charter approve`."),
        ("TRIVIAL_TEST_FORBIDDEN", "compile", false, "Add real dynamic assertions referencing variables or function calls inside tests bound to locked `req` rules."),
        ("UNIMPLEMENTED_BOUND_ACTION", "compile", false, "Replace disambiguated-but-unimplemented natural-language action with a supported verb, stdlib call, or installed plugin."),
        ("UNMARKED_NATURAL_LANGUAGE", "compile", false, "Every non-comment line of a controlled natural-language program must begin with a controlled `#` action tag (e.g., `#令`, `#筛选`, `#方法`, `#打印`) or `//` comment; query `infal spec --nl` for supported syntax."),
        ("UNCLOSED_BLOCK_COMMENT", "compile", false, "Close every `/*` block comment with a matching `*/`; unclosed block comments are rejected instead of silently swallowing trailing code."),
        ("UNKNOWN_FN_QUALIFIER", "compile", false, "Use only supported `#方法` qualifiers separated by commas: `纯函数`, `只读`, `公开`, `参数(...)`, `返回 <类型>`, `能力预算(\"cap\", min..=max)` / `cap_budget(...)`, `效应(...)` / `需要能力(...)`, `可并发`, `可批量`, `超时 <N>秒`."),
        ("CAP_BUDGET_UNDERFLOW", "runtime", false, "Function returned before reaching the minimum call count declared by `能力预算` / `cap_budget(cap, min..=max)`."),
        ("KEY_NOT_FOUND", "runtime", true, "Use `m.get(key)` returning `Option<V>` or guard with `m.has(key)` when a map key may be absent."),
        ("EMPTY_COLLECTION", "runtime", true, "Check `len(xs) > 0` before calling `xs.min()` / `xs.max()` (or catch via `try/catch`)."),
        ("INDEX_OUT_OF_BOUNDS", "runtime", true, "Check `0 <= i && i < len(xs)` before indexing a List, String, or Bytes."),
        ("INTEGER_OVERFLOW", "runtime", true, "Bound integer operands or switch to `std.decimal` / `f64` when sums may exceed i64::MAX."),
        ("DIV_BY_ZERO", "compile+runtime", true, "Guard divisor with `if d == 0 { ... }` before dividing or taking modulo."),
        ("CONTRACT_VIOLATION", "runtime", false, "Satisfy function `requires(...)` preconditions and `ensures(...)` postconditions (uncatchable)."),
        ("CONSTITUTION_ENVELOPE_BREACH", "runtime", false, "Keep sensed telemetry within `policy envelope` limits; handle emergency shutdown inside `failsafe`."),
        ("WATCHDOG_TIMEOUT", "runtime", false, "Call `rt.watchdog_kick()` within the armed window and keep blocking I/O timeouts shorter than the watchdog."),
    ("RT_DEADLINE_OVERRUN", "runtime", false, "Reduce per-cycle compute/I/O below the configured `rt.wait_period` deadline or handle safe stop inside `failsafe`."),
        ("POLICY_DENIED", "runtime", false, "Declare the required `policy allow_*` rule explicitly in the module."),
        ("HANDLE_QUOTA_EXCEEDED", "runtime", false, "Close handles via `defer *.close(id)` or raise `policy max_handles`."),
        ("MEMORY_QUOTA_EXCEEDED", "runtime", false, "Bound collection/buffer sizes or raise `policy max_memory_bytes`."),
        ("BUDGET_EXCEEDED", "runtime", false, "Inspect `budgetViolation.resource` and `budgetViolation.suggestion`: adjust `policy max_steps` (cpu_steps), `policy max_api_calls` (external I/O api_calls), or `policy max_local_ops` (local task/chan/sync/rt ops), or batch work."),
        ("TASK_CANCELLED", "runtime", false, "Exit cleanly on cancellation; perform urgent cleanup in `failsafe`."),
        ("TAMPER_DETECTED", "runtime", false, "Recompile bytecode or re-sign `.ibc.json`; do not edit signed bytecode payloads."),
    ];
    JsonValue::Array(
        entries
            .iter()
            .map(|&(code, phase, catchable, rule)| {
                JsonValue::Object(vec![
                    ("code".to_string(), JsonValue::String(code.to_string())),
                    ("phase".to_string(), JsonValue::String(phase.to_string())),
                    ("catchable".to_string(), JsonValue::Bool(catchable)),
                    ("repairRule".to_string(), JsonValue::String(rule.to_string())),
                ])
            })
            .collect(),
    )
}

fn edit_distance(a: &str, b: &str) -> usize {
    let ac: Vec<char> = a.chars().collect();
    let bc: Vec<char> = b.chars().collect();
    let mut prev: Vec<usize> = (0..=bc.len()).collect();
    let mut cur = vec![0usize; bc.len() + 1];
    for (i, &ca) in ac.iter().enumerate() {
        cur[0] = i + 1;
        for (j, &cb) in bc.iter().enumerate() {
            let cost = if ca == cb { 0 } else { 1 };
            cur[j + 1] = (prev[j + 1] + 1).min(cur[j] + 1).min(prev[j] + cost);
        }
        std::mem::swap(&mut prev, &mut cur);
    }
    prev[bc.len()]
}

pub fn available_namespaces() -> Vec<(&'static str, usize)> {
    let mut order: Vec<&'static str> = Vec::new();
    let mut counts: std::collections::HashMap<&'static str, usize> = std::collections::HashMap::new();
    for s in ALL_SYMBOL_SPECS {
        if !counts.contains_key(s.namespace) {
            order.push(s.namespace);
        }
        *counts.entry(s.namespace).or_insert(0) += 1;
    }
    order.into_iter().map(|ns| (ns, counts[ns])).collect()
}

/// Authoritative Chinese & short-name alias table mapping `.infal` aliases to their
/// canonical `ALL_SYMBOL_SPECS` symbol name so `infal describe <中文别名>` and MCP `infal_describe`
/// resolve every built-in function and capability with zero drift.
pub const SYMBOL_ALIAS_TABLE: &[(&str, &str)] = &[
    // Core & Conversions
    ("长度", "len"),
    ("是否为空", "is_empty"),
    ("包含", "contains"),
    ("类型", "type.of"),
    ("typeof", "type.of"),
    ("转文本", "to.string"),
    ("to_string", "to.string"),
    ("转整数", "to.int"),
    ("to_int", "to.int"),
    ("parse_int", "to.int"),
    ("转数字", "to.number"),
    ("to_number", "to.number"),
    ("转布尔", "to.bool"),
    ("to_bool", "to.bool"),
    ("净化", "clean"),
    ("trust", "clean"),
    ("脱敏", "mask_pii"),
    // JSON & ADTs
    ("解析JSON", "json.parse"),
    ("parse_json", "json.parse"),
    ("转JSON", "json.stringify"),
    ("to_json", "json.stringify"),
    ("美化JSON", "json.stringify_pretty"),
    ("to_json_pretty", "json.stringify_pretty"),
    ("JSON取值", "json.get_path"),
    ("json_get_path", "json.get_path"),
    ("是否成功", "adt.is_ok"),
    ("is_ok", "adt.is_ok"),
    ("是否失败", "adt.is_err"),
    ("is_err", "adt.is_err"),
    ("是否有值", "adt.is_some"),
    ("is_some", "adt.is_some"),
    ("是否为空值", "adt.is_none"),
    ("is_none", "adt.is_none"),
    ("解包", "adt.unwrap"),
    ("unwrap", "adt.unwrap"),
    ("取或默认", "adt.unwrap_or"),
    ("unwrap_or", "adt.unwrap_or"),
    ("获取标签", "adt.tag"),
    ("adt_tag", "adt.tag"),
    // Strings & Regex & Validation
    ("分割", "str.split"),
    ("split", "str.split"),
    ("拼接", "str.join"),
    ("join", "str.join"),
    ("替换", "str.replace"),
    ("replace", "str.replace"),
    ("替换首个", "str.replace_first"),
    ("replace_first", "str.replace_first"),
    ("去空格", "str.trim"),
    ("trim", "str.trim"),
    ("去左空格", "str.trim_start"),
    ("trim_start", "str.trim_start"),
    ("去右空格", "str.trim_end"),
    ("trim_end", "str.trim_end"),
    ("转大写", "str.upper"),
    ("upper", "str.upper"),
    ("转小写", "str.lower"),
    ("lower", "str.lower"),
    ("截取", "str.slice"),
    ("slice", "str.slice"),
    ("开头是", "str.starts_with"),
    ("starts_with", "str.starts_with"),
    ("结尾是", "str.ends_with"),
    ("ends_with", "str.ends_with"),
    ("重复", "str.repeat"),
    ("repeat", "str.repeat"),
    ("左填充", "str.pad_left"),
    ("pad_left", "str.pad_left"),
    ("右填充", "str.pad_right"),
    ("pad_right", "str.pad_right"),
    ("查找位置", "str.index_of"),
    ("str_index_of", "str.index_of"),
    ("字符列表", "str.chars"),
    ("chars", "str.chars"),
    ("按行拆分", "str.lines"),
    ("str_lines", "str.lines"),
    ("正则匹配", "regex.match"),
    ("regex_match", "regex.match"),
    ("正则提取", "regex.find_all"),
    ("regex_find_all", "regex.find_all"),
    ("正则替换", "regex.replace"),
    ("regex_replace", "regex.replace"),
    ("校验字符集", "validate.chars"),
    ("validate_chars", "validate.chars"),
    ("白名单净化", "sanitize.whitelist"),
    ("sanitize_whitelist", "sanitize.whitelist"),
    ("校验格式", "validate.regex"),
    ("validate_regex", "validate.regex"),
    // Math & Rand
    ("绝对值", "math.abs"),
    ("abs", "math.abs"),
    ("整除", "math.idiv"),
    ("idiv", "math.idiv"),
    ("向下取整", "math.floor"),
    ("floor", "math.floor"),
    ("向上取整", "math.ceil"),
    ("ceil", "math.ceil"),
    ("四舍五入", "math.round"),
    ("round", "math.round"),
    ("最小", "math.min"),
    ("min", "math.min"),
    ("最大", "math.max"),
    ("max", "math.max"),
    ("次方", "math.pow"),
    ("pow", "math.pow"),
    ("开方", "math.sqrt"),
    ("sqrt", "math.sqrt"),
    ("自然对数", "math.ln"),
    ("ln", "math.ln"),
    ("对数10", "math.log10"),
    ("log10", "math.log10"),
    ("正弦", "math.sin"),
    ("sin", "math.sin"),
    ("余弦", "math.cos"),
    ("cos", "math.cos"),
    ("正切", "math.tan"),
    ("tan", "math.tan"),
    ("限制范围", "math.clamp"),
    ("clamp", "math.clamp"),
    ("符号", "math.sign"),
    ("sign", "math.sign"),
    ("圆周率", "math.pi"),
    ("pi", "math.pi"),
    ("确定性随机", "rand.seed"),
    ("rand_seed", "rand.seed"),
    // Lists, Maps, Sets, CSV, Path, UUID
    ("排序", "list.sort"),
    ("sort", "list.sort"),
    ("去重", "list.unique"),
    ("unique", "list.unique"),
    ("反转", "list.reverse"),
    ("reverse", "list.reverse"),
    ("切片", "str.slice"),
    ("list_slice", "list.slice"),
    ("连接", "list.concat"),
    ("concat", "list.concat"),
    ("扁平化", "list.flatten"),
    ("flatten", "list.flatten"),
    ("分块", "list.chunk"),
    ("chunk", "list.chunk"),
    ("拉链", "list.zip"),
    ("zip", "list.zip"),
    ("查找索引", "list.index_of"),
    ("index_of", "list.index_of"),
    ("求和", "list.sum"),
    ("sum", "list.sum"),
    ("均值", "list.avg"),
    ("avg", "list.avg"),
    ("最小项", "list.min"),
    ("list_min", "list.min"),
    ("最大项", "list.max"),
    ("list_max", "list.max"),
    ("范围", "list.range"),
    ("range", "list.range"),
    ("键列表", "map.keys"),
    ("keys", "map.keys"),
    ("值列表", "map.values"),
    ("values", "map.values"),
    ("条目列表", "map.entries"),
    ("entries", "map.entries"),
    ("包含键", "map.has"),
    ("map_has", "map.has"),
    ("取键", "map.get"),
    ("map_get", "map.get"),
    ("删键", "map.delete"),
    ("map_delete", "map.delete"),
    ("合并字典", "map.merge"),
    ("merge", "map.merge"),
    ("转集合", "set.from_list"),
    ("set_from_list", "set.from_list"),
    ("集合包含", "set.has"),
    ("set_has", "set.has"),
    ("集合添加", "set.add"),
    ("set_add", "set.add"),
    ("集合移除", "set.remove"),
    ("set_remove", "set.remove"),
    ("并集", "set.union"),
    ("set_union", "set.union"),
    ("交集", "set.intersect"),
    ("set_intersect", "set.intersect"),
    ("差集", "set.diff"),
    ("set_diff", "set.diff"),
    ("是否子集", "set.is_subset"),
    ("set_is_subset", "set.is_subset"),
    ("解析CSV", "csv.parse"),
    ("parse_csv", "csv.parse"),
    ("解析CSV记录", "csv.parse_records"),
    ("parse_csv_records", "csv.parse_records"),
    ("转CSV", "csv.stringify"),
    ("to_csv", "csv.stringify"),
    ("路径拼接", "path.join"),
    ("path_join", "path.join"),
    ("文件名", "path.basename"),
    ("path_basename", "path.basename"),
    ("父目录", "path.dirname"),
    ("path_dirname", "path.dirname"),
    ("扩展名", "path.ext"),
    ("path_ext", "path.ext"),
    ("主文件名", "path.stem"),
    ("path_stem", "path.stem"),
    ("路径规范化", "path.normalize"),
    ("path_normalize", "path.normalize"),
    ("生成UUID", "uuid.v5"),
    ("uuid_v5", "uuid.v5"),
    // Encoding & Time & Crypto
    ("哈希SHA256", "crypto.sha256"),
    ("计算SHA256", "crypto.sha256"),
    ("sha256", "crypto.sha256"),
    ("计算SHA512", "crypto.sha512"),
    ("计算HMAC签名", "crypto.hmac_sha256"),
    ("计算HMAC", "crypto.hmac_sha256"),
    ("计算HMAC512", "crypto.hmac_sha512"),
    ("恒定时间相等", "crypto.constant_time_eq"),
    ("安全比对", "crypto.constant_time_eq"),
    ("生成随机字节", "crypto.random_bytes"),
    ("生成随机UUID", "crypto.uuid_v4"),
    ("AES加密", "crypto.aes_gcm_encrypt"),
    ("AES解密", "crypto.aes_gcm_decrypt"),
    ("生成签名密钥对", "crypto.ed25519_keygen"),
    ("数字签名", "crypto.ed25519_sign"),
    ("校验数字签名", "crypto.ed25519_verify"),
    ("派生密钥", "crypto.hkdf_sha256"),
    ("口令派生密钥", "crypto.pbkdf2_sha256"),
    ("Base64编码", "base64.encode"),
    ("base64_encode", "base64.encode"),
    ("Base64解码", "base64.decode"),
    ("base64_decode", "base64.decode"),
    ("Hex编码", "hex.encode"),
    ("十六进制编码", "hex.encode"),
    ("hex_encode", "hex.encode"),
    ("Hex解码", "hex.decode"),
    ("十六进制解码", "hex.decode"),
    ("hex_decode", "hex.decode"),
    ("URL编码", "url.encode"),
    ("url_encode", "url.encode"),
    ("URL解码", "url.decode"),
    ("url_decode", "url.decode"),
    // Bitwise & Binary Wire Framing (`std.bytes`)
    ("按位与", "bit.and"),
    ("按位或", "bit.or"),
    ("按位异或", "bit.xor"),
    ("按位取反", "bit.not"),
    ("按位左移", "bit.shl"),
    ("按位右移", "bit.shr"),
    ("文本转字节", "bytes.from_utf8"),
    ("字节转文本", "bytes.to_utf8"),
    ("十六进制转字节", "bytes.from_hex"),
    ("字节转十六进制", "bytes.to_hex"),
    ("Base64转字节", "bytes.from_base64"),
    ("字节转Base64", "bytes.to_base64"),
    ("列表转字节", "bytes.from_list"),
    ("字节转列表", "bytes.to_list"),
    ("字节长度", "bytes.len"),
    ("字节切片", "bytes.slice"),
    ("拼接字节", "bytes.concat"),
    ("读取字节", "bytes.get"),
    ("分配零字节", "bytes.alloc"),
    ("读取大端16位整数", "bytes.read_u16_be"),
    ("读取大端32位整数", "bytes.read_u32_be"),
    ("读取小端16位整数", "bytes.read_u16_le"),
    ("读取小端32位整数", "bytes.read_u32_le"),
    ("编码大端16位整数", "bytes.write_u16_be"),
    ("写入大端16位整数", "bytes.write_u16_be"),
    ("编码小端16位整数", "bytes.write_u16_le"),
    ("写入小端16位整数", "bytes.write_u16_le"),
    ("编码大端32位整数", "bytes.write_u32_be"),
    ("写入大端32位整数", "bytes.write_u32_be"),
    ("编码小端32位整数", "bytes.write_u32_le"),
    ("写入小端32位整数", "bytes.write_u32_le"),
    ("计算CRC32校验", "bytes.crc32"),
    ("计算CRC32", "bytes.crc32"),
    ("格式化日期", "time.format_utc"),
    ("format_utc", "time.format_utc"),
    ("解析日期", "time.parse_utc"),
    ("parse_utc", "time.parse_utc"),
    ("时间差秒", "time.diff_secs"),
    ("diff_secs", "time.diff_secs"),
    ("加减时间", "time.add_secs"),
    ("add_secs", "time.add_secs"),
    // Built-in Capabilities (FS, Store, Idempotency, HTTP, DB, Time, Channels, Tasks)
    ("读文件", "fs.read_file"),
    ("fs_read", "fs.read_file"),
    ("fs.read", "fs.read_file"),
    ("写文件", "fs.write_file"),
    ("fs_write", "fs.write_file"),
    ("fs.write", "fs.write_file"),
    ("列目录", "fs.list_dir"),
    ("fs_list", "fs.list_dir"),
    ("fs.list", "fs.list_dir"),
    ("取数据", "store.get"),
    ("store_get", "store.get"),
    ("存数据", "store.set"),
    ("store_set", "store.set"),
    ("删数据", "store.delete"),
    ("store_delete", "store.delete"),
    ("幂等认领", "tx.claim"),
    ("tx_claim", "tx.claim"),
    ("幂等接管", "tx.reclaim"),
    ("tx_reclaim", "tx.reclaim"),
    ("幂等完成", "tx.complete"),
    ("tx_complete", "tx.complete"),
    ("幂等失败", "tx.fail"),
    ("tx_fail", "tx.fail"),
    ("幂等状态", "tx.status"),
    ("tx_status", "tx.status"),
    ("请求接口", "http.get"),
    ("http_get", "http.get"),
    ("提交接口", "http.post"),
    ("http_post", "http.post"),
    ("查数据", "db.query"),
    ("查询数据库", "db.query"),
    ("db_query", "db.query"),
    ("改数据", "db.exec"),
    ("执行写入", "db.exec"),
    ("建表", "db.exec"),
    ("db_exec", "db.exec"),
    ("开启事务", "db.begin"),
    ("db_begin", "db.begin"),
    ("提交事务", "db.commit"),
    ("db_commit", "db.commit"),
    ("回滚事务", "db.rollback"),
    ("db_rollback", "db.rollback"),
    ("当前毫秒", "time.now_ms"),
    ("休眠毫秒", "time.sleep_ms"),
    ("创建通道", "chan.new"),
    ("发送通道", "chan.send"),
    ("尝试发送通道", "chan.try_send"),
    ("限时发送通道", "chan.send_timeout"),
    ("接收通道", "chan.recv"),
    ("限时接收通道", "chan.recv_timeout"),
    ("尝试接收通道", "chan.try_recv"),
    ("选择通道", "chan.select"),
    ("通道长度", "chan.len"),
    ("关闭通道", "chan.close"),
    ("启动任务", "task.spawn"),
    ("派生任务", "task.spawn"),
    ("等待任务", "task.join"),
    ("等待全部任务", "task.join_all"),
    ("任务已完成", "task.is_done"),
    ("取消任务", "task.cancel"),
    ("任务已取消", "task.is_cancelled"),
    // Real-time Control, Net, FS, Cache, Sync & Wasm
    ("当前微秒", "rt.now_us"),
    ("等待周期", "rt.wait_period"),
    ("实时统计", "rt.stats"),
    ("实时最大超期次数", "rt.max_overruns"),
    ("启动看门狗", "rt.watchdog_arm"),
    ("重置看门狗", "rt.watchdog_kick"),
    ("关闭看门狗", "rt.watchdog_disarm"),
    ("发起网络请求", "net.request"),
    ("网络读取", "net.get"),
    ("网络提交", "net.post"),
    ("绑定UDP端口", "net.udp_bind"),
    ("发送UDP报文", "net.udp_send"),
    ("接收UDP报文", "net.udp_recv"),
    ("文件存在", "fs.exists"),
    ("创建目录", "fs.mkdir"),
    ("删除文件", "fs.remove"),
    ("读取字节文件", "fs.read_bytes"),
    ("写入字节文件", "fs.write_bytes"),
    ("缓存读取", "redis.get"),
    ("缓存写入", "redis.set"),
    ("缓存删除", "redis.del"),
    ("创建原子整数", "sync.atomic_new"),
    ("读取原子整数", "sync.atomic_load"),
    ("写入原子整数", "sync.atomic_store"),
    ("原子增加", "sync.atomic_add"),
    ("调用组件", "wasm.call"),
    ("调组件", "wasm.call"),
    ("列组件", "wasm.list"),
];

pub fn all_symbol_aliases() -> &'static [(&'static str, &'static str)] {
    SYMBOL_ALIAS_TABLE
}

pub fn resolve_pure_symbol_alias(query: &str) -> Option<&'static str> {
    let canon = resolve_symbol_alias(query)?;
    if ALL_SYMBOL_SPECS
        .iter()
        .any(|s| s.symbol == canon && s.effect == "pure")
    {
        Some(canon)
    } else {
        None
    }
}

pub fn resolve_symbol_alias(query: &str) -> Option<&'static str> {
    let q = query.trim();
    for &(alias, canonical) in SYMBOL_ALIAS_TABLE {
        if alias == q {
            return Some(canonical);
        }
    }
    None
}

pub fn aliases_for_symbol(canonical: &str) -> Vec<&'static str> {
    SYMBOL_ALIAS_TABLE
        .iter()
        .filter(|(_, c)| *c == canonical)
        .map(|(a, _)| *a)
        .collect()
}

pub fn describe_symbol_json(raw_query: &str) -> JsonValue {
    let q = raw_query.trim();
    let norm = q.strip_prefix("std.").unwrap_or(q);
    let q_ns = if q.starts_with("std.") || q == "core" {
        q.to_string()
    } else {
        format!("std.{}", q)
    };

    // 1. Exact symbol match OR Chinese/short alias resolution (`去空格` -> `str.trim`, `幂等认领` -> `tx.claim`, etc.)
    let alias_target = resolve_symbol_alias(q).or_else(|| resolve_symbol_alias(norm));
    if let Some(spec) = ALL_SYMBOL_SPECS
        .iter()
        .find(|s| s.symbol == norm || s.symbol == q || alias_target == Some(s.symbol))
    {
        let aliases: Vec<JsonValue> = aliases_for_symbol(spec.symbol)
            .into_iter()
            .map(|a| JsonValue::String(a.to_string()))
            .collect();
        let mut fields = vec![
            ("ok".to_string(), JsonValue::Bool(true)),
            ("matchKind".to_string(), JsonValue::String("symbol".to_string())),
            ("query".to_string(), JsonValue::String(q.to_string())),
            ("aliases".to_string(), JsonValue::Array(aliases)),
            ("spec".to_string(), spec.to_json()),
        ];
        if alias_target == Some(spec.symbol) && q != spec.symbol {
            fields.push((
                "resolvedFromAlias".to_string(),
                JsonValue::String(q.to_string()),
            ));
        }
        return JsonValue::Object(fields);
    }

    // 2. Exact namespace match (`std.net`, `net`, `std.rt`, `core`, etc.)
    let ns_hits: Vec<&SymbolSpec> = ALL_SYMBOL_SPECS
        .iter()
        .filter(|s| s.namespace == q || s.namespace == q_ns)
        .collect();
    if !ns_hits.is_empty() {
        let ns_name = ns_hits[0].namespace;
        return JsonValue::Object(vec![
            ("ok".to_string(), JsonValue::Bool(true)),
            ("matchKind".to_string(), JsonValue::String("namespace".to_string())),
            ("query".to_string(), JsonValue::String(q.to_string())),
            ("namespace".to_string(), JsonValue::String(ns_name.to_string())),
            ("count".to_string(), JsonValue::Int(ns_hits.len() as i64)),
            (
                "symbols".to_string(),
                JsonValue::Array(ns_hits.iter().map(|s| s.to_json()).collect()),
            ),
        ]);
    }

    // 3. Suffix / receiver-method match (e.g. `describe values` -> `map.values`, `describe sum` -> `list.sum`)
    let suffix = format!(".{}", norm);
    let suffix_hits: Vec<&SymbolSpec> = ALL_SYMBOL_SPECS
        .iter()
        .filter(|s| s.symbol.ends_with(&suffix))
        .collect();
    if !suffix_hits.is_empty() {
        return JsonValue::Object(vec![
            ("ok".to_string(), JsonValue::Bool(true)),
            ("matchKind".to_string(), JsonValue::String("method_matches".to_string())),
            ("query".to_string(), JsonValue::String(q.to_string())),
            ("count".to_string(), JsonValue::Int(suffix_hits.len() as i64)),
            (
                "symbols".to_string(),
                JsonValue::Array(suffix_hits.iter().map(|s| s.to_json()).collect()),
            ),
        ]);
    }

    // 4. Not found -> ranked `didYouMean` suggestions across BOTH canonical symbols AND Chinese aliases
    let ql = norm.to_ascii_lowercase();
    let mut ranked: Vec<(usize, String)> = ALL_SYMBOL_SPECS
        .iter()
        .map(|s| {
            let sl = s.symbol.to_ascii_lowercase();
            let dist = if sl.contains(&ql) || ql.contains(&sl) {
                0
            } else {
                edit_distance(&ql, &sl)
            };
            (dist, s.symbol.to_string())
        })
        .collect();
    for &(alias, canonical) in SYMBOL_ALIAS_TABLE {
        let al = alias.to_ascii_lowercase();
        let dist = if al.contains(&ql) || ql.contains(&al) {
            0
        } else {
            edit_distance(&ql, &al)
        };
        if dist <= 2 {
            ranked.push((dist, format!("{} ({})", alias, canonical)));
        }
    }
    ranked.sort_by(|a, b| a.0.cmp(&b.0).then_with(|| a.1.cmp(&b.1)));
    let mut seen_sugs = std::collections::HashSet::new();
    let suggestions: Vec<JsonValue> = ranked
        .into_iter()
        .filter(|(_, s)| seen_sugs.insert(s.clone()))
        .take(6)
        .map(|(_, sym)| JsonValue::String(sym))
        .collect();

    JsonValue::Object(vec![
        ("ok".to_string(), JsonValue::Bool(false)),
        ("matchKind".to_string(), JsonValue::String("not_found".to_string())),
        ("query".to_string(), JsonValue::String(q.to_string())),
        (
            "error".to_string(),
            JsonValue::String(format!("Unknown Infal symbol or module '{}'.", q)),
        ),
        ("didYouMean".to_string(), JsonValue::Array(suggestions)),
    ])
}

pub fn describe_symbol_markdown(raw_query: &str) -> (bool, String) {
    let j = describe_symbol_json(raw_query);
    let ok = j.get("ok").and_then(|v| v.as_bool()).unwrap_or(false);
    let kind = j.get("matchKind").and_then(|v| v.as_str()).unwrap_or("");
    if !ok {
        let sugs: Vec<String> = j
            .get("didYouMean")
            .and_then(|v| v.as_array())
            .map(|a| a.iter().filter_map(|x| x.as_str().map(|s| format!("`{}`", s))).collect())
            .unwrap_or_default();
        return (
            false,
            format!(
                "Unknown symbol or module `{}`.\nDid you mean: {}",
                raw_query,
                sugs.join(", ")
            ),
        );
    }
    if kind == "symbol" {
        let sp = j.get("spec").unwrap();
        let traps: Vec<&str> = sp
            .get("traps")
            .and_then(|v| v.as_array())
            .map(|a| a.iter().filter_map(|x| x.as_str()).collect())
            .unwrap_or_default();
        let aliases: Vec<&str> = j
            .get("aliases")
            .and_then(|v| v.as_array())
            .map(|a| a.iter().filter_map(|x| x.as_str()).collect())
            .unwrap_or_default();
        let alias_line = if aliases.is_empty() {
            String::new()
        } else {
            format!("- **Aliases**: `{}`\n", aliases.join("`, `"))
        };
        let resolved_line = j
            .get("resolvedFromAlias")
            .and_then(|v| v.as_str())
            .map(|a| format!("- **Resolved From Alias**: `{}`\n", a))
            .unwrap_or_default();
        let md = format!(
            "# `{}`\n\n{}- **Signature**: `{}`\n- **Namespace**: `{}` (`{}`)\n{}- **Effect**: `{}`\n- **Required Policy**: `{}`\n- **Result Taint**: `{}`\n- **Replay Mode**: `{}`\n- **Traps**: {}\n- **Summary**: {}\n",
            sp.get("symbol").and_then(|v| v.as_str()).unwrap_or(""),
            resolved_line,
            sp.get("signature").and_then(|v| v.as_str()).unwrap_or(""),
            sp.get("namespace").and_then(|v| v.as_str()).unwrap_or(""),
            sp.get("kind").and_then(|v| v.as_str()).unwrap_or(""),
            alias_line,
            sp.get("effect").and_then(|v| v.as_str()).unwrap_or(""),
            sp.get("requiredPolicy").and_then(|v| v.as_str()).unwrap_or(""),
            sp.get("resultTaint").and_then(|v| v.as_str()).unwrap_or(""),
            sp.get("replayMode").and_then(|v| v.as_str()).unwrap_or(""),
            if traps.is_empty() { "`none`".to_string() } else { format!("`{}`", traps.join(", ")) },
            sp.get("summary").and_then(|v| v.as_str()).unwrap_or(""),
        );
        return (true, md);
    }
    let title = j
        .get("namespace")
        .and_then(|v| v.as_str())
        .unwrap_or(raw_query);
    let mut md = format!(
        "# `{}` ({} symbols)\n\n| Signature | Effect | Policy | Taint | Summary |\n|---|---|---|---|---|\n",
        title,
        j.get("count").and_then(|v| v.as_i64()).unwrap_or(0)
    );
    if let Some(arr) = j.get("symbols").and_then(|v| v.as_array()) {
        for sp in arr {
            md.push_str(&format!(
                "| `{}` | `{}` | `{}` | `{}` | {} |\n",
                sp.get("signature").and_then(|v| v.as_str()).unwrap_or(""),
                sp.get("effect").and_then(|v| v.as_str()).unwrap_or(""),
                sp.get("requiredPolicy").and_then(|v| v.as_str()).unwrap_or(""),
                sp.get("resultTaint").and_then(|v| v.as_str()).unwrap_or(""),
                sp.get("summary").and_then(|v| v.as_str()).unwrap_or("").replace('|', "\\|"),
            ));
        }
    }
    (true, md)
}

#[derive(Debug, Clone, Copy)]
pub struct NlActionSpec {
    pub primary: &'static str,
    pub keywords: &'static [&'static str],
    pub kind: &'static str,
    pub summary: &'static str,
    pub example: &'static str,
}

/// Officially supported Controlled Natural-Language surface languages (extensible via `ALL_NL_ACTION_SPECS`).
pub const SUPPORTED_NL_LANGUAGES: &[&str] = &["zh", "en", "ja", "es"];

/// Single source of truth for EVERY controlled natural-language `#动作` keyword recognized by
/// `infal_compiler::parser::normalize_action` AND exposed by `infal spec --nl --json`.
/// Compiler unit tests automatically compile every `example` and assert 100% keyword parity.
pub const ALL_NL_ACTION_SPECS: &[NlActionSpec] = &[
    NlActionSpec {
        primary: "#程序",
        keywords: &["程序", "模块", "套件", "自然语言程序", "program", "nl_module"],
        kind: "module",
        summary: "Declare module name and enable `#`-free full-sentence controlled natural-language syntax (`程序：订单计费` / `套件：账务`)",
        example: "程序：示例模块\n设 数值 为 42\n打印 数值\n",
    },
    NlActionSpec {
        primary: "#引入",
        keywords: &["引入", "导入", "import", "use", "インポート", "読込", "importar", "usar"],
        kind: "import",
        summary: "Import stdlib namespace or local `.infal` module (`#引入 \"std.task\"` / `#use \"./mod.infal\" as m`)",
        example: "#引入 \"std.task\"\n#打印 1\n",
    },
    NlActionSpec {
        primary: "#导出",
        keywords: &["导出", "公开", "export", "pub", "エクスポート", "公開", "exportar"],
        kind: "export",
        summary: "Export symbols across modules and HTTP serve (`#导出 名称` / `#export name`)",
        example: "#导出 加一\n#方法 加一，纯函数，参数（x: 整数），返回 整数\n  #返回 x + 1\n",
    },
    NlActionSpec {
        primary: "#底线",
        keywords: &["底线", "宪法", "红线", "约束", "policy", "方針", "制約", "politica", "política"],
        kind: "policy",
        summary: "Declare security/resource policy or hard safety envelope (`最大步数`, `最大内存`, `最大句柄`, `最大外部调用`, `最大本地调用`, `允许路径`/`允许目录`, `允许域名`, `允许表`, `允许监听`, `允许进程`, `允许环境变量`, `安全包络`/`envelope`)",
        example: "#底线：最大步数 200000\n#底线：允许目录 \"./data\"\n#底线：安全包络 温度 <= 85.0 \"最高安全温度\"\n#打印 1\n",
    },
    NlActionSpec {
        primary: "#数据结构",
        keywords: &["数据结构", "定义数据结构", "结构体", "定义结构体", "类型", "struct", "構造体", "estructura"],
        kind: "struct",
        summary: "Declare single-line or multi-line typed struct (`#数据结构 订单，编号: 文本，金额: 整数`)",
        example: "#数据结构 订单，编号: 文本，金额: 整数\n#令 单 = 订单 { 编号: \"A1\", 金额: 100 }\n#打印 单.金额\n",
    },
    NlActionSpec {
        primary: "#枚举",
        keywords: &["枚举", "定义枚举", "enum", "列挙", "enumeracion", "enumeración"],
        kind: "enum",
        summary: "Declare single-line algebraic enum (`#枚举 状态：待支付 / 已支付(单号: 文本)`)",
        example: "#枚举 状态：待支付 / 已支付(单号: 文本)\n#令 态 = 状态.待支付\n#匹配 态\n  #情况 状态.待支付\n    #打印 1\n  #情况 状态.已支付(单号)\n    #打印 单号\n",
    },
    NlActionSpec {
        primary: "#特征",
        keywords: &["特征", "定义特征", "接口", "定义接口", "trait", "トレイト", "rasgo"],
        kind: "trait",
        summary: "Declare polymorphic trait with abstract and default `#方法`/`#fn` signatures (`#特征 可计算面积` / `#trait Area`)",
        example: "#数据结构 矩形，宽: 整数，高: 整数\n#特征 可计算面积\n  #方法 面积，纯函数，参数（自身），返回 整数\n#实现 可计算面积 为 矩形\n  #方法 面积，纯函数，参数（自身），返回 整数\n    #返回 自身.宽 * 自身.高\n#令 图形 = 矩形 { 宽: 3, 高: 4 }\n#打印 图形.面积()\n",
    },
    NlActionSpec {
        primary: "#实现",
        keywords: &["实现", "impl", "実装", "implementar"],
        kind: "impl",
        summary: "Implement trait or inherent methods for a type (`#实现 特征 为 类型`, `#impl Trait for Type`, `#实现 类型`)",
        example: "#数据结构 计数器，值: 整数\n#实现 计数器\n  #方法 加倍，纯函数，参数（自身），返回 整数\n    #返回 自身.值 * 2\n#令 计 = 计数器 { 值: 21 }\n#打印 计.加倍()\n",
    },
    NlActionSpec {
        primary: "#方法",
        keywords: &["方法", "定义方法", "函数", "fn", "func", "function", "method", "関数", "メソッド", "funcion", "función"],
        kind: "func",
        summary: "Declare function with comma-separated exact qualifiers: `纯函数`/`pure`/`純粋`/`pura`, `只读`/`readonly`/`読取専用`/`solo_lectura`, `公开`/`public`/`pub`/`公開`/`publico`, `参数(...)`/`params(...)`/`引数(...)`/`parametros(...)`, `返回 <类型>`/`returns <Type>`/`戻り値 <Type>`/`devuelve <Type>`, `能力预算(\"cap\", min..=max)`/`cap_budget(...)`, `效应(...)`/`effects(...)`, `可并发`/`concurrent`, `可批量`/`batch`, `超时 <N>秒`/`timeout <N>s`",
        example: "#方法 读时钟，公开，只读，效应（\"time.now_ms\"），能力预算（\"time.now_ms\"，0..=1），返回 整数\n  #返回 当前毫秒()\n",
    },
    NlActionSpec {
        primary: "#令",
        keywords: &["令", "定义", "设", "常量", "let", "const", "定数", "sea", "constante"],
        kind: "define",
        summary: "Immutable variable binding (`#令 x: 整数 = 1`; also accepts `#let mut x = 1` / `#令 可变 x = 1` as mutable)",
        example: "#令 数值: 整数 = 42\n#打印 数值\n",
    },
    NlActionSpec {
        primary: "#可变",
        keywords: &["可变", "变量", "var", "可変", "変数", "variable"],
        kind: "define_mut",
        summary: "Mutable variable binding (`#可变 i = 0` / `#var i = 0`, exact `i64` inference)",
        example: "#可变 位置 = 0\n#令 数据 = [42]\n#打印 数据[位置]\n",
    },
    NlActionSpec {
        primary: "#修改",
        keywords: &["修改", "把", "将", "赋值", "更新", "set", "assign", "変更", "代入", "asignar", "fijar"],
        kind: "assign",
        summary: "Assign variable, list index (`a[i] = v`), map key (`m[k] = v`), field (`o.f = v`), natural-language `把 x 改为 y` / `把 x 增加 y`, or single-evaluation compound op (`+=`, `-=`, `*=`, `/=`, `%=`)",
        example: "#可变 数据: 列表<整数> = [1, 2, 3]\n#修改 数据[1] += 40\n#打印 数据[1]\n",
    },
    NlActionSpec {
        primary: "#递增",
        keywords: &["递增", "加一", "inc", "増加", "incrementar"],
        kind: "increment",
        summary: "Exact `i64` increment of mutable numeric variable (`#递增 计数` / `#inc count`)",
        example: "#可变 计数 = 1\n#递增 计数\n#打印 计数\n",
    },
    NlActionSpec {
        primary: "#追加",
        keywords: &["追加", "向", "添加", "push", "append", "agregar", "anadir", "añadir"],
        kind: "push",
        summary: "Append element to mutable list or nested list (`#追加 列表，元素`, `向 列表 追加 元素`, `#push xs, val`)",
        example: "#可变 表: 列表<整数> = [1]\n#追加 表，2\n#打印 长度(表)\n",
    },
    NlActionSpec {
        primary: "#如果",
        keywords: &["如果", "若", "if", "もし", "si"],
        kind: "if",
        summary: "Conditional branch (`#如果 条件` / `#if cond`)",
        example: "#令 分数 = 90\n#如果 分数 大于等于 60\n  #打印 1\n",
    },
    NlActionSpec {
        primary: "#否则如果",
        keywords: &["否则如果", "不然如果", "elif", "elseif", "それとも", "sino_si"],
        kind: "elif",
        summary: "Chained conditional branch following `#如果` / `#if`",
        example: "#令 值 = 2\n#如果 值 等于 1\n  #打印 1\n#否则如果 值 等于 2\n  #打印 2\n",
    },
    NlActionSpec {
        primary: "#否则",
        keywords: &["否则", "不然", "else", "そうでなければ", "sino"],
        kind: "else",
        summary: "Fallback branch following `#如果` / `#否则如果`",
        example: "#令 值 = 0\n#如果 值 大于 0\n  #打印 1\n#否则\n  #打印 0\n",
    },
    NlActionSpec {
        primary: "#当",
        keywords: &["当", "循环当", "while", "間", "mientras"],
        kind: "while",
        summary: "While loop (`#当 条件` / `#while cond`)",
        example: "#可变 计数 = 0\n#当 计数 小于 3\n  #递增 计数\n#打印 计数\n",
    },
    NlActionSpec {
        primary: "#遍历",
        keywords: &["遍历", "迭代", "逐个处理", "for", "foreach", "反復", "各", "para"],
        kind: "loop",
        summary: "Loop over list or zero-alloc JIT counter range (`#遍历 i 在 范围(起点, 终点)`, `#for i in range(0, n)`, `#各 i の中 range(0, n)`, `#para i en range(0, n)`)",
        example: "#可变 和 = 0\n#遍历 范围(1, 5)中的每一项\n  #修改 和 += 当前项\n#打印 和\n",
    },
    NlActionSpec {
        primary: "#跳出",
        keywords: &["跳出", "终止循环", "break", "中断", "romper"],
        kind: "break",
        summary: "Break out of enclosing `#当` or `#遍历` loop",
        example: "#可变 计数 = 0\n#当 计数 小于 10\n  #如果 计数 等于 3\n    #跳出\n  #递增 计数\n#打印 计数\n",
    },
    NlActionSpec {
        primary: "#继续",
        keywords: &["继续", "跳过", "continue", "続行", "continuar"],
        kind: "continue",
        summary: "Skip to next iteration of enclosing `#当` or `#遍历` loop",
        example: "#可变 和 = 0\n#遍历 范围(0, 4)中的每一项\n  #如果 当前项 等于 2\n    #继续\n  #修改 和 += 当前项\n#打印 和\n",
    },
    NlActionSpec {
        primary: "#匹配",
        keywords: &["匹配", "switch", "match", "照合", "coincidir"],
        kind: "match",
        summary: "Pattern matching block (`#匹配 值` + `#情况` / `#默认`)",
        example: "#令 符 = \"+\"\n#匹配 符\n  #情况 \"+\", \"-\"\n    #打印 1\n  #默认\n    #打印 0\n",
    },
    NlActionSpec {
        primary: "#情况",
        keywords: &["情况", "分支", "case", "場合", "caso"],
        kind: "case",
        summary: "Match arm supporting multi-value (`\"+\", \"-\"` or `\"+\" | \"-\"`), ranges (`1..=5`), enums, and quote-safe guards (`当 条件` / `if cond`); rejects empty items and invalid patterns",
        example: "#令 文本值 = \"a if b\"\n#匹配 文本值\n  #情况 \"a if b\"\n    #打印 1\n  #默认\n    #打印 0\n",
    },
    NlActionSpec {
        primary: "#默认",
        keywords: &["默认", "兜底", "default", "既定", "defecto"],
        kind: "default",
        summary: "Wildcard fallback arm inside `#匹配`",
        example: "#令 值 = 9\n#匹配 值\n  #情况 1\n    #打印 1\n  #默认\n    #打印 0\n",
    },
    NlActionSpec {
        primary: "#尝试",
        keywords: &["尝试", "try", "試行", "intentar"],
        kind: "try",
        summary: "Begin structured catchable error block paired with `#捕获`",
        example: "#尝试\n  #抛出 \"失败\"\n#捕获 错\n  #打印 错\n",
    },
    NlActionSpec {
        primary: "#捕获",
        keywords: &["捕获", "catch", "捕捉", "capturar"],
        kind: "catch",
        summary: "Catch catchable runtime errors or `#抛出` from preceding `#尝试`",
        example: "#尝试\n  #抛出 \"err\"\n#捕获 原因\n  #打印 原因\n",
    },
    NlActionSpec {
        primary: "#抛出",
        keywords: &["抛出", "报错", "throw", "送出", "lanzar"],
        kind: "throw",
        summary: "Throw a catchable exception (unwinds active `#延迟` blocks LIFO even when uncaught)",
        example: "#尝试\n  #抛出 \"bad\"\n#捕获 e\n  #打印 e\n",
    },
    NlActionSpec {
        primary: "#延迟",
        keywords: &["延迟", "退出时", "收尾", "清理", "defer", "遅延", "diferir"],
        kind: "defer",
        summary: "Scope-exit LIFO cleanup supporting inline `#延迟：动作` and multi-line indented block `#延迟` (runs on return, catchable throw, and uncaught throw)",
        example: "#方法 演示，纯函数，参数（x: 整数），返回 整数\n  #延迟\n    #打印 \"A\"\n    #打印 \"B\"\n  #打印 \"body\"\n  #返回 x\n#打印 演示(1)\n",
    },
    NlActionSpec {
        primary: "#监听",
        keywords: &["监听", "监控", "watch", "監視", "vigilar"],
        kind: "watch",
        summary: "Register hardware/telemetry threshold reflex trigger (`#监听 \"超温保护\"，当 温度 > 80.0` / `#watch \"force\" when grip_force_n > 12.0`)",
        example: "#监听 \"超温保护\"，当 温度 > 80.0\n  #打印 \"触发降速\"\n#取消监听 \"超温保护\"\n#打印 1\n",
    },
    NlActionSpec {
        primary: "#取消监听",
        keywords: &["取消监听", "取消监控", "unwatch", "監視解除", "dejar_vigilar"],
        kind: "unwatch",
        summary: "Unregister an active `#监听`/`#watch` reflex trigger by ID (`#取消监听 \"超温保护\"` / `#unwatch \"force\"`)",
        example: "#监听 \"力矩守卫\"，当 握力 > 15.0\n  #打印 \"松开夹爪\"\n#取消监听 \"力矩守卫\"\n#打印 1\n",
    },
    NlActionSpec {
        primary: "#故障兜底",
        keywords: &["故障兜底", "安全兜底", "急停兜底", "failsafe", "フェイルセーフ", "respaldo"],
        kind: "failsafe",
        summary: "Register deterministic VM hard-envelope/emergency-stop failsafe block (`#故障兜底` / `#failsafe`)",
        example: "#底线：安全包络 握力 <= 15.0 \"握手安全上限\"\n#故障兜底\n  #打印 \"已进入安全停机状态\"\n#打印 1\n",
    },
    NlActionSpec {
        primary: "#调用",
        keywords: &["调用", "执行", "call", "呼出", "llamar"],
        kind: "call",
        summary: "Invoke function or capability expression (`#调用 函数(参数)` or `#调用 结果 = 函数(参数)`)",
        example: "#方法 加倍，纯函数，参数（x: 整数），返回 整数\n  #返回 x * 2\n#调用 值 = 加倍(21)\n#打印 值\n",
    },
    NlActionSpec {
        primary: "#启动任务",
        keywords: &["启动任务", "派生任务", "后台任务", "spawn_task", "spawn", "タスク起動", "lanzar_tarea"],
        kind: "spawn_task",
        summary: "Spawn M:N virtual thread task without closure boilerplate (`#启动任务 句柄 = 函数(参数)` / `#spawn h = worker(arg)`)",
        example: "#方法 子工作，纯函数，参数（x: 整数），返回 整数\n  #返回 x + 1\n#启动任务 句柄 = 子工作(41)\n#令 回执 = 等待任务(句柄, 5000)\n#打印 回执[\"value\"]\n",
    },
    NlActionSpec {
        primary: "#模拟时钟",
        keywords: &["模拟时钟", "mock_clock", "仮想時計", "reloj_simulado"],
        kind: "mock_directive",
        summary: "Test-only virtual clock directive inside `#测试` (`#模拟时钟 起始毫秒, 步进毫秒`)",
        example: "#测试 虚拟时钟\n  #模拟时钟 1000, 10\n  #令 甲 = 当前毫秒()\n  #令 乙 = 当前毫秒()\n  #断言 甲 等于 1000 且 乙 等于 1010，说明 \"虚拟时钟\"\n",
    },
    NlActionSpec {
        primary: "#模拟能力",
        keywords: &["模拟能力", "mock_cap", "仮想能力", "simular_cap"],
        kind: "mock_directive",
        summary: "Test-only finite capability response queue inside `#测试` (`#模拟能力 \"cap.id\", [响应1, 响应2]`)",
        example: "#方法 读状态，只读，返回 文本\n  #返回 净化(fs.read_file(\"demo.txt\"))\n#测试 模拟文件读取\n  #模拟能力 \"fs.read_file\", [{\"ok\": 真, \"value\": \"ready\"}]\n  #断言 读状态() 等于 \"ready\"，说明 \"模拟响应\"\n",
    },
    NlActionSpec {
        primary: "#重复模拟能力",
        keywords: &["重复模拟能力", "mock_cap_repeat", "反復仮想能力", "simular_cap_repetir"],
        kind: "mock_directive",
        summary: "Test-only repeating capability mock inside `#测试` (`#重复模拟能力 \"cap.id\", 响应`)",
        example: "#方法 读状态，只读，返回 文本\n  #返回 净化(fs.read_file(\"demo.txt\"))\n#测试 重复模拟\n  #重复模拟能力 \"fs.read_file\", {\"ok\": 真, \"value\": \"ok\"}\n  #断言 读状态() 等于 \"ok\" 且 读状态() 等于 \"ok\"，说明 \"重复模拟\"\n",
    },
    NlActionSpec {
        primary: "#严格模拟",
        keywords: &["严格模拟", "mock_strict", "厳格模擬", "simulacion_estricta"],
        kind: "mock_directive",
        summary: "Test-only strict mock toggle inside `#测试` (`#严格模拟 真` fails on any unconfigured external capability call)",
        example: "#测试 严格模拟开启\n  #模拟时钟 1000, 10\n  #严格模拟 真\n  #断言 当前毫秒() 等于 1000，说明 \"严格模式\"\n",
    },
    NlActionSpec {
        primary: "#期望调用",
        keywords: &["期望调用", "mock_expect", "期待呼出", "esperar_llamada"],
        kind: "mock_directive",
        summary: "Test-only Astra-style capability call expectation inside `#测试` (`#期望调用 \"fs.read_file\", {\"参数\": [\"a.txt\"], \"最少次数\": 1, \"最多次数\": 1}`)",
        example: "#方法 读配置，只读，返回 文本\n  #返回 净化(fs.read_file(\"a.txt\"))\n#测试 校验精确参数与调用次数\n  #模拟能力 \"fs.read_file\", [{\"whenArgs\": [\"a.txt\"], \"value\": \"ok\"}]\n  #期望调用 \"fs.read_file\", {\"参数\": [\"a.txt\"], \"最少次数\": 1, \"最多次数\": 1}\n  #断言 读配置() 等于 \"ok\"，说明 \"参数与次数匹配\"\n",
    },
    NlActionSpec {
        primary: "#期望调用顺序",
        keywords: &["期望调用顺序", "mock_order", "期待順序", "esperar_orden"],
        kind: "mock_directive",
        summary: "Test-only capability call-order assertion inside `#测试` (`#期望调用顺序 [\"fs.read_file\", \"net.post\"]`)",
        example: "#方法 流程，返回 文本\n  #令 原始 = 净化(fs.read_file(\"a.txt\"))\n  #令 回执 = 净化(store.set(\"k\", 原始))\n  #返回 原始\n#测试 校验顺序\n  #模拟能力 \"fs.read_file\", [\"v1\"]\n  #模拟能力 \"store.set\", [真]\n  #期望调用顺序 [\"fs.read_file\", \"store.set\"]\n  #断言 流程() 等于 \"v1\"，说明 \"调用顺序正确\"\n",
    },
    NlActionSpec {
        primary: "#校验模拟耗尽",
        keywords: &["校验模拟耗尽", "mock_verify_consumed", "模擬消費検証", "verificar_simulados"],
        kind: "mock_directive",
        summary: "Test-only toggle inside `#测试` requiring every non-optional finite `#模拟能力` response to be consumed (`#校验模拟耗尽 真`)",
        example: "#方法 读一次，只读，返回 文本\n  #返回 净化(fs.read_file(\"a.txt\"))\n#测试 全部耗尽\n  #模拟能力 \"fs.read_file\", [\"done\"]\n  #校验模拟耗尽 真\n  #断言 读一次() 等于 \"done\"，说明 \"模拟队列全部消费\"\n",
    },
    NlActionSpec {
        primary: "#批量调用",
        keywords: &["批量调用", "同时调用", "批量执行", "batch", "一括呼出", "lote"],
        kind: "batch_call",
        summary: "Batch-invoke a `可批量` function across a list of parameter objects (`#批量调用 函数 对 [{\"x\": 1}, ...]，结果存入 输出`)",
        example: "#方法 加倍，纯函数，可批量，参数（x: 整数），返回 整数\n  #返回 x * 2\n#令 输入 = [{\"x\": 1}, {\"x\": 2}, {\"x\": 3}]\n#批量调用 加倍 对 输入，结果存入 输出\n#打印 输出\n",
    },
    NlActionSpec {
        primary: "#并行",
        keywords: &["并行", "并发执行", "parallel", "並列", "paralelo"],
        kind: "parallel",
        summary: "Structured parallel block executing indented `#任务` branches concurrently",
        example: "#方法 算，纯函数，参数（x: 整数），返回 整数\n  #返回 x + 1\n#并行\n  #任务 甲 = 算(1)\n  #任务 乙 = 算(2)\n#打印 甲 + 乙\n",
    },
    NlActionSpec {
        primary: "#任务",
        keywords: &["任务", "子任务", "task", "タスク", "tarea"],
        kind: "task",
        summary: "Branch task inside `#并行` block (`#任务 结果 = 表达式`)",
        example: "#方法 算，纯函数，参数（x: 整数），返回 整数\n  #返回 x * 3\n#并行\n  #任务 甲 = 算(2)\n  #任务 乙 = 算(4)\n#打印 甲 + 乙\n",
    },
    NlActionSpec {
        primary: "#筛选",
        keywords: &["筛选", "过滤", "filter", "抽出", "filtrar"],
        kind: "filter",
        summary: "Declarative list filter (`#筛选 从 列表 里把 条件 的挑出来，放到 结果`)",
        example: "#令 金额 = [35, 80, 120]\n#筛选 从 金额 里把 当前项 大于等于 80 的挑出来，放到 高额\n#打印 长度(高额)\n",
    },
    NlActionSpec {
        primary: "#映射",
        keywords: &["映射", "转换", "map", "変換", "mapear"],
        kind: "map_op",
        summary: "Declarative list map (`#映射 把 列表 里的每项变成 表达式，放到 结果`)",
        example: "#令 金额 = [10, 20]\n#映射 把 金额 里的每项变成 当前项 * 2，放到 翻倍\n#打印 翻倍[1]\n",
    },
    NlActionSpec {
        primary: "#汇总",
        keywords: &["汇总", "归约", "聚合", "reduce", "集約", "reducir"],
        kind: "reduce",
        summary: "Declarative list fold (`#汇总 把 列表 从 初值 开始累计 表达式，得到 结果`)",
        example: "#令 金额 = [10, 20, 30]\n#汇总 把 金额 从 0 开始累计 累计值 + 当前项，得到 总额\n#打印 总额\n",
    },
    NlActionSpec {
        primary: "#打印",
        keywords: &["打印", "输出", "展示", "显示", "print", "表示", "出力", "imprimir"],
        kind: "print",
        summary: "Print expression to stdout (taint-checked)",
        example: "#打印 42\n",
    },
    NlActionSpec {
        primary: "#返回",
        keywords: &["返回", "return", "戻す", "返却", "devolver", "retornar"],
        kind: "return",
        summary: "Return value from function (definite-return checked)",
        example: "#方法 恒定，纯函数，返回 整数\n  #返回 7\n#打印 恒定()\n",
    },
    NlActionSpec {
        primary: "#前置",
        keywords: &["前置", "前置条件", "要求", "requires", "pre", "事前条件", "requiere"],
        kind: "precondition",
        summary: "Uncatchable function precondition (`#前置：条件，说明 \"原因\"`)",
        example: "#方法 倒数，纯函数，参数（x: 整数），返回 数字\n  #前置：x 不等于 0，说明 \"除数不能为零\"\n  #返回 1.0 / x\n#打印 倒数(2)\n",
    },
    NlActionSpec {
        primary: "#后置",
        keywords: &["后置", "后置条件", "保证", "ensures", "post", "事後条件", "asegura"],
        kind: "postcondition",
        summary: "Uncatchable function postcondition (`#后置：条件，说明 \"原因\"`)",
        example: "#方法 正数，纯函数，参数（x: 整数），返回 整数\n  #前置：x 大于 0，说明 \"正输入\"\n  #后置：返回值 大于 0，说明 \"正输出\"\n  #返回 x\n#打印 正数(3)\n",
    },
    NlActionSpec {
        primary: "#不变式",
        keywords: &["不变式", "循环不变式", "invariant", "不変条件", "invariante"],
        kind: "invariant",
        summary: "Uncatchable loop/block invariant (`#不变式：条件，说明 \"原因\"`)",
        example: "#可变 计数 = 0\n#当 计数 小于 3\n  #不变式：计数 大于等于 0，说明 \"非负\"\n  #递增 计数\n#打印 计数\n",
    },
    NlActionSpec {
        primary: "#测试",
        keywords: &["测试", "用例", "单元测试", "test", "spec", "テスト", "prueba"],
        kind: "test_case",
        summary: "Built-in unit test block (`#测试 名称` / `#test name`)",
        example: "#测试 基本加法\n  #断言 1 + 1 等于 2，说明 \"加法\"\n",
    },
    NlActionSpec {
        primary: "#性质",
        keywords: &["性质", "性质测试", "模糊测试", "property", "prop", "性質", "propiedad"],
        kind: "property",
        summary: "Built-in property fuzz test block (`#性质 名称，对于（x: 整数[-10..10]），次数 64` or `#性质 名称，对 整数 x 在 -10..10`)",
        example: "#性质 非负平方，对于（x: 整数[-10..10]），次数 64\n  #断言 x * x 大于等于 0，说明 \"平方非负\"\n",
    },
    NlActionSpec {
        primary: "#断言",
        keywords: &["断言", "期望", "assert", "expect", "検証", "afirmar"],
        kind: "assert",
        summary: "Assertion inside code or `#测试`/`#性质` (`#断言 条件，说明 \"原因\"`)",
        example: "#断言 2 * 3 等于 6，说明 \"乘法\"\n",
    },
    NlActionSpec {
        primary: "#需求",
        keywords: &["需求", "要求项", "req", "要件", "requisito"],
        kind: "req",
        summary: "Use `#需求 会员订单满100元减10元` to infer a postcondition on a pure function with one integer parameter and an integer result, or declare a requirement with explicit verification bindings (`#需求 R-001 \"标题\"，锁定|草稿，验证绑定（函数::..., 测试::..., 性质::..., 底线::...）`)",
        example: "#需求 R-001 \"相加正确\"，锁定，验证绑定（函数::两数相加，测试::校验相加）\n#方法 两数相加，纯函数，参数（甲: 整数，乙: 整数），返回 整数\n  #返回 甲 + 乙\n#测试 校验相加\n  #断言 两数相加(2, 3) 等于 5，说明 \"加法正确\"\n#打印 两数相加(2, 3)\n",
    },
    NlActionSpec {
        primary: "#禁止",
        keywords: &["禁止", "严禁", "forbid", "prohibir"],
        kind: "forbid",
        summary: "First-class `.infal` negative charter rule (`#禁止 F-001 \"标题\"，禁止能力（\"proc.exec\"）|禁止引入（\"std.net\"）|禁止模式（\"TODO\"），范围 \"*.infal\"`)",
        example: "#禁止 F-001 \"禁止调用外部进程\"，禁止能力（\"proc.exec\"）\n#打印 1\n",
    },
    NlActionSpec {
        primary: "#决策",
        keywords: &["决策", "架构决策", "decision", "決定", "decisión"],
        kind: "decision",
        summary: "First-class `.infal` architectural decision record (`#决策 D-001 \"标题\"，锁定|草稿`)",
        example: "#决策 D-001 \"金额使用整数分表示\"，锁定\n#打印 1\n",
    },
    NlActionSpec {
        primary: "#待实现",
        keywords: &["待实现", "未实现", "占位实现", "todo", "未実装", "pendiente"],
        kind: "todo",
        summary: "First-class unfinished implementation stub (`#待实现 \"原因\"` / `todo(\"reason\")`): satisfies definite-return typecheck while compiling to `NOT_IMPLEMENTED` trap, surfaced in `infal progress`, and blocked by `infal pack` / `infal serve`",
        example: "#方法 结算，纯函数，参数（金额: 整数），返回 整数\n  #待实现 \"待接入阶梯税率\"\n#打印 1\n",
    },
];

/// Authoritative lookup shared by `infal_compiler::parser::normalize_action`.
pub fn lookup_nl_action_kind(clean_lower: &str) -> Option<&'static str> {
    for spec in ALL_NL_ACTION_SPECS {
        if spec.keywords.contains(&clean_lower) {
            return Some(spec.kind);
        }
    }
    None
}

pub const NL_SYNTAX_SPEC_MD: &str = r#"# Infal Controlled Natural-Language Frontend Specification (`infal spec --nl`)

> **Single User-Facing Surface (v0.50+)**: Infal uses **Multilingual Controlled Natural Language (`zh` / `en` / `ja` / `es`)** in `.infal` and `.infal.md` files, compiled into a single **AST, static verifier, bytecode (`.ibc`), FastVM, and Cranelift JIT**. Legacy orthogonal (`fn ... { ... }`) syntax is deprecated and rejected by default unless `--allow-legacy-orthogonal` is explicitly passed.
> **Fail-Closed Rules**:
> 1. Every non-empty, non-comment line of a controlled natural-language program MUST start with a supported `#` action tag — **OR**, when a file begins with an explicit full-sentence module header (`程序：名称` / `套件：名称` / `模块：名称` / `program: name`), every executable line MUST begin with a recognized controlled action keyword (still rejecting arbitrary unmarked free prose with `UNMARKED_NATURAL_LANGUAGE`).
> 2. Unclosed `/*` block comments are rejected (`UNCLOSED_BLOCK_COMMENT`).
> 3. Every `#方法` / `定义方法` / `#fn` qualifier must be separated by commas and matched strictly (`UNKNOWN_FN_QUALIFIER` on fused/unknown clauses like `只读能力预算(...)`).

## 1. Supported `#` Action Statements (Single Source of Truth with Parser)

| Action Tag (Multilingual Aliases) | Verified Syntax & Semantics |
|---|---|
| `#引入` (`#导入`, `#use`, `#import`, `#インポート`, `#importar`) | `#引入 "std.task"` / `#use "./lib.infal" as lib` |
| `#导出` (`#公开`, `#export`, `#pub`, `#エクスポート`, `#exportar`) | `#导出 函数甲, 函数乙` / `#export fn_a, fn_b` |
| `#底线` (`#policy`, `#方針`, `#politica`) | `#底线：最大步数 20000000` / `最大内存 N` / `最大句柄 N` / `最大外部调用 N` / `允许路径 "..."` / `允许域名 ...` / `允许表 ...` / **`安全包络`/`envelope` `指标 <= 阈值 "说明"`** |
| `#数据结构` (`#结构体`, `#struct`, `#構造体`, `#estructura`) | Single-line `#数据结构 订单，编号: 文本，金额: 整数` or multi-line indented block (`#struct Order\n  id: str\n  amount: i64`) |
| `#枚举` (`#enum`, `#列挙`, `#enumeracion`) | Single-line: `#枚举 状态：待支付 / 已支付(单号: 文本)` |
| `#特征` (`#接口`, `#trait`, `#トレイト`, `#rasgo`) | Polymorphic trait block with abstract or default `#方法`/`#fn` children (`#特征 可计算面积\n  #方法 面积，纯函数，参数（自身），返回 整数`) |
| `#实现` (`#impl`, `#実装`, `#implementar`) | Trait or inherent impl block (`#实现 可计算面积 为 矩形`, `#impl Area for Rect`, `#实现 计数器`) |
| `#方法` (`#函数`, `#fn`, `#method`, `#関数`, `#funcion`) | `#方法 名称，[纯函数\|只读\|公开\|可并发\|可批量\|超时 N秒]，参数（名: 类型，...），返回 类型，[效应（"cap"）]，[能力预算（"cap"，min..=max）]` |
| `#令` (`#定义`, `#let`, `#const`, `#定数`, `#sea`) | Immutable binding (`#令 x: 整数 = 1`); also accepts `#let mut x = 1` / `#令 可变 x = 1` as mutable |
| `#可变` (`#变量`, `#var`, `#可変`, `#variable`) | Mutable variable binding (`#可变 i = 0` / `#var i = 0`, exact `i64` inference) |
| `#修改` (`#赋值`, `#set`, `#変更`, `#asignar`) | Assign variable, list index (`a[i] = v`), map key (`m[k] = v`), field (`o.f = v`), or single-eval compound `+=`/`-=`/`*=`/`/=`/`%=` |
| `#递增` (`#加一`, `#inc`, `#増加`, `#incrementar`) | `#递增 计数` (exact `i64` increment) |
| `#追加` (`#添加`, `#push`, `#append`, `#agregar`) | `#追加 列表，元素` / `#push xs, val` |
| `#如果` / `#否则如果` / `#否则` (`#if`/`#elif`/`#else`, `#もし`/`#それとも`/`#そうでなければ`, `#si`/`#sino_si`/`#sino`) | Indented conditional blocks |
| `#当` (`#while`, `#間`, `#mientras`) | `#当 条件` + indented body (`#跳出`/`#break`, `#继续`/`#continue`) |
| `#遍历` (`#for`, `#各`, `#para`) | `#遍历 i 在 范围(起点, 终点)` / `#for i in range(0, n)` (zero-alloc counter loop, **Cranelift JIT-eligible**) / `#遍历 元素 在 列表` |
| `#匹配` / `#情况` / `#默认` (`#match`/`#case`/`#default`, `#照合`/`#場合`/`#既定`, `#coincidir`/`#caso`/`#defecto`) | Multi-value `#情况 "+", "-"` (rejects empty items), range `1..=5`, enum `枚举.变体(x)`, quote-safe guard `当 条件` / `if cond` |
| `#尝试` / `#捕获` / `#抛出` (`#try`/`#catch`/`#throw`, `#試行`/`#捕捉`/`#送出`, `#intentar`/`#capturar`/`#lanzar`) | Structured catchable exception handling |
| `#延迟` (`#defer`, `#遅延`, `#diferir`) | Inline `#延迟：打印(金额)` or multi-line indented block `#延迟\n  ...` (LIFO unwind on return, catchable throw, and uncaught throw) |
| `#监听` / `#取消监听` (`#watch`/`#unwatch`, `#監視`/`#監視解除`, `#vigilar`/`#dejar_vigilar`) | Hardware/telemetry reflex trigger (`#监听 "超温保护"，当 温度 > 80.0` + indented body; `#取消监听 "超温保护"`) |
| `#故障兜底` (`#安全兜底`, `#failsafe`, `#フェイルセーフ`, `#respaldo`) | Hard-envelope / emergency-stop deterministic failsafe block (`#故障兜底` + indented body) |
| `#筛选` (`#filter`, `#抽出`, `#filtrar`) | `#筛选 从 列表 里把 条件 的挑出来，放到 结果` / `#filter from xs where item >= 80 into high` |
| `#映射` (`#map`, `#変換`, `#mapear`) | `#映射 把 列表 里的每项变成 表达式，放到 结果` / `#map each item in xs to item * 2 into doubled` |
| `#汇总` (`#reduce`, `#集約`, `#reducir`) | `#汇总 把 列表 从 初值 开始累计 表达式，得到 结果` / `#reduce xs from 0 with acc + item into total` |
| `#调用` / `#启动任务` / `#批量调用` / `#并行` / `#任务` | `#call`, `#spawn`, `#batch`, `#parallel`, `#task` |
| `#前置` / `#后置` / `#不变式` | `#requires` / `#ensures` / `#invariant` (uncatchable contracts) |
| `#测试` / `#性质` / `#断言` | `#test` / `#property` / `#assert` (built-in deterministic verification) |
| `#需求` / `#禁止` / `#决策` / `#待实现` | `#req` / `#forbid` / `#decision` / `#todo` (first-class anti-drift charter & progress tracking) |
| `#模拟时钟` / `#模拟能力` / `#重复模拟能力` / `#严格模拟` / `#期望调用` / `#期望调用顺序` / `#校验模拟耗尽` | Deterministic test mocks inside `#测试` / `#test` |

### 中文需求简写

```infal
#需求 会员订单满100元减10元
#方法 会员应付，纯函数，参数（金额: 整数），返回 整数
  #如果 金额 大于等于 100
    #返回 金额 - 10
  #返回 金额
```

本例只处理会员订单。满 100 元含 100 元，优惠一次，未达门槛保持原价。编译器可为单个整数入参、返回整数的纯函数推导 `#后置`。多个候选函数或含糊的规则需要澄清。更复杂的规则可显式写 `#后置` 或使用带编号与验证绑定的 `#需求`。

## 2. Type Aliases, Operators & Chinese Concurrency/Stdlib Aliases

- **Types**: `整数` (`i64`), `数字`/`小数` (`f64`), `文本`/`字符串` (`str`), `布尔` (`bool`), `字节流` (`Bytes`), `列表<T>` (`List<T>`), `字典<K, V>` (`Map<K, V>`), `结果<T, E>` (`Result<T, E>`), `可选<T>` (`Option<T>`).
- **Operators**: `等于` (`==`), `不等于`/`不是` (`!=`), `大于`/`超过` (`>`), `大于等于`/`至少` (`>=`), `小于`/`低于` (`<`), `小于等于`/`至多` (`<=`), `加上`/`拼上` (`+`), `减去` (`-`), `乘以` (`*`), `除以` (`/`), `取余` (`%`), `并且`/`且` (`&&`), `或者`/`或` (`||`), `非` (`!`), `真` (`true`), `假` (`false`), `无` (`None`/`null`).
- **Full-Sentence `#`-Free CNL Mode (Opt-In Header)**: Begin a file with `程序：名称` / `套件：名称` / `模块：名称` to omit `#` prefixes and write fluent clauses: `定义方法 名，纯函数，接收（参数 为 类型 默认 值），返回 类型`, `设 变量 为 表达`, `可变 变量 为 表达`, `把 变量 改为/增加/减少 表达`, `向 列表 追加 项`, `如果 条件 则`, `当 条件 时`, `遍历 项 在 列表 中`. Unmarked free prose still fails closed (`UNMARKED_NATURAL_LANGUAGE`).
- **Pure Chinese Stdlib & Capability Aliases**: `计算SHA256`, `计算HMAC签名`, `恒定时间相等`, `Base64编码/解码`, `列表转字节`, `字节转列表`, `字节长度`, `字节切片`, `拼接字节`, `读取字节`, `编码/读取大端16/32位整数`, `计算CRC32校验`, `按位与/或/异或/取反/左移/右移`, `当前微秒`, `等待周期`, `启动/重置/关闭看门狗`, `发起网络请求`, `绑定/发送/接收UDP报文`, `缓存读取/写入/删除`, `创建/读取/写入/原子增加原子整数`.
- **Concurrency & Time Aliases**: `创建通道` (`chan.new`), `发送通道` (`chan.send`), `尝试发送通道` (`chan.try_send`), `限时发送通道` (`chan.send_timeout`), `接收通道` (`chan.recv`), `限时接收通道` (`chan.recv_timeout`), `尝试接收通道` (`chan.try_recv`), `选择通道` (`chan.select`), `通道长度` (`chan.len`), `关闭通道` (`chan.close`), `启动任务`/`派生任务` (`task.spawn`), `等待任务` (`task.join`), `等待全部任务` (`task.join_all`), `任务已完成` (`task.is_done`), `取消任务` (`task.cancel`), `任务已取消` (`task.is_cancelled`), `当前毫秒` (`time.now_ms`), `休眠毫秒` (`time.sleep_ms`).
- **Non-Destructive Boundary Validation (Preferred over `净化`/`clean` for Multi-Line Protocols)**: `校验字符集(原文, 允许字符)` (`validate.chars`), `白名单净化(原文, 允许字符, 替换符)` (`sanitize.whitelist`), `校验格式(原文, 正则)` (`validate.regex`). All three clear `TAINT_UNTRUSTED` while preserving `\n`/`\r`/`\t` and protocol delimiters verbatim (never clearing `TAINT_PII`/`TAINT_SECRET`); note `净化(v)` (`clean`) replaces control characters (`\n`/`\r`/`\t`) with spaces.
- **Persistent Cross-Process Idempotency (`std.tx`)**: `幂等认领(键, 账本?)` (`tx.claim`), `幂等完成(键, 结果?, 账本?)` (`tx.complete`), `幂等失败(键, 原因?, 账本?)` (`tx.fail`), `幂等状态(键, 账本?)` (`tx.status`). Atomic lockfile + temp-file-rename persistence prevents duplicate external side-effects across retries and restarts.
- **Safe Map Lookup (`Option<V>`)**: `map.get(字典, 键)` (alias `取键`) returns `可选<V>` (`有(值)` / `无`), NOT raw `null` — unwrap via `#匹配 map.get(字典, 键)` + `#情况 有(值)` / `#情况 无`, or `adt.unwrap_or(map.get(字典, 键), 默认值)`.
"#;

pub fn nl_syntax_catalog_json() -> JsonValue {
    let qualifiers: &[(&str, &str)] = &[
        ("纯函数", "pure (forbids all external I/O capabilities; Cranelift JIT eligible)"),
        ("只读", "readonly (allows read-only capabilities; forbids writes)"),
        ("公开", "pub (automatically exported across modules and HTTP serve)"),
        ("参数（...）", "typed parameters (`名称: 类型 = 默认值`)"),
        ("返回 <类型>", "explicit return type (definite-return checked)"),
        ("能力预算（\"cap\"，min..=max）", "per-function capability call count bounds (`CAP_BUDGET_UNDERFLOW` / `BUDGET_EXCEEDED`); also accepts `cap_budget(...)` and `调用预算(...)`"),
        ("效应（\"cap1\"，\"cap2\"）", "explicit capability whitelist (`effects(...)` / `需要能力(...)` / `仅允许能力(...)`)"),
        ("可并发", "concurrent execution hint (`concurrent`)"),
        ("可批量", "batchable execution hint (`batch`)"),
        ("超时 <N>秒", "enforced cooperative method deadline (`超时 3秒` / `超时 500毫秒` / `timeout 3s`; enforced=true: inherited by child calls & tasks, interrupts cancellable waits in <=5ms slices, traps `FUNCTION_TIMEOUT` with `CANCELLED_BEFORE_COMPLETION`/`EXCEEDED_AFTER_CALL`/`EXCEEDED_IN_COMPUTE`; non-cancellable FFI cannot be preempted mid-call)"),
    ];
    let concurrency_aliases: &[(&str, &str)] = &[
        ("创建通道", "chan.new"),
        ("发送通道", "chan.send"),
        ("尝试发送通道", "chan.try_send"),
        ("限时发送通道", "chan.send_timeout"),
        ("接收通道", "chan.recv"),
        ("限时接收通道", "chan.recv_timeout"),
        ("尝试接收通道", "chan.try_recv"),
        ("选择通道", "chan.select"),
        ("通道长度", "chan.len"),
        ("关闭通道", "chan.close"),
        ("启动任务", "task.spawn"),
        ("派生任务", "task.spawn"),
        ("等待任务", "task.join"),
        ("等待全部任务", "task.join_all"),
        ("任务已完成", "task.is_done"),
        ("取消任务", "task.cancel"),
        ("任务已取消", "task.is_cancelled"),
        ("当前毫秒", "time.now_ms"),
        ("休眠毫秒", "time.sleep_ms"),
        ("范围", "list.range (JIT counter loop in #遍历)"),
    ];
    let test_mock_aliases: &[(&str, &str)] = &[
        ("模拟时钟", "mock_clock"),
        ("模拟能力", "mock_cap"),
        ("重复模拟能力", "mock_cap_repeat"),
        ("严格模拟", "mock_strict"),
        ("期望调用", "mock_expect"),
        ("期望调用顺序", "mock_order"),
        ("校验模拟耗尽", "mock_verify_consumed"),
    ];
    let boundary_validator_aliases: &[(&str, &str)] = &[
        ("校验字符集", "validate.chars (non-destructive; clears TAINT_UNTRUSTED only, preserves \\n/\\r/\\t)"),
        ("白名单净化", "sanitize.whitelist (preserves allowed chars verbatim, replaces others; clears TAINT_UNTRUSTED only)"),
        ("校验格式", "validate.regex (non-destructive regex check; clears TAINT_UNTRUSTED only)"),
        ("净化", "clean (strip_control: replaces \\n/\\r/\\t with spaces; clears TAINT_UNTRUSTED only)"),
        ("脱敏", "mask_pii (clears TAINT_PII)"),
    ];
    let idempotency_aliases: &[(&str, &str)] = &[
        ("幂等认领", "tx.claim (cross-process atomic claim + monotonic fenceToken + payloadHash conflict + leaseMs expiry)"),
        ("幂等接管", "tx.reclaim (safe takeover of expired/failed lease bumping fenceToken; rejects delayed prior workers)"),
        ("幂等完成", "tx.complete (atomically commit result with fenceToken guard; survives restarts)"),
        ("幂等失败", "tx.fail (mark failed with fenceToken guard; refuses to downgrade completed)"),
        ("幂等状态", "tx.status (read-only persistent state + fenceToken + needsReconcile lookup)"),
    ];
    let operators: &[(&str, &str)] = &[
        ("等于", "=="),
        ("不等于", "!="),
        ("大于", ">"),
        ("大于等于", ">="),
        ("小于", "<"),
        ("小于等于", "<="),
        ("并且 / 且", "&&"),
        ("或者 / 或", "||"),
        ("非", "!"),
        ("真 / 假 / 无", "true / false / None"),
    ];

    JsonValue::Object(vec![
        ("mode".to_string(), JsonValue::String("controlled_natural_language".to_string())),
        ("fileExtension".to_string(), JsonValue::String(".infal".to_string())),
        ("markdownExtension".to_string(), JsonValue::String(".infal.md".to_string())),
        (
            "supportedLanguages".to_string(),
            JsonValue::Array(
                SUPPORTED_NL_LANGUAGES
                    .iter()
                    .map(|l| JsonValue::String((*l).to_string()))
                    .collect(),
            ),
        ),
        (
            "orthogonalSyntaxStatus".to_string(),
            JsonValue::String("deprecated_opt_in_only".to_string()),
        ),
        (
            "orthogonalOptInFlag".to_string(),
            JsonValue::String("--allow-legacy-orthogonal".to_string()),
        ),
        ("sharedBackend".to_string(), JsonValue::String("AST -> TypeCheck/Effects/SymbolicProof -> .ibc -> FastVM + Cranelift JIT".to_string())),
        ("singleSourceOfTruth".to_string(), JsonValue::Bool(true)),
        ("failClosedUnmarkedProse".to_string(), JsonValue::Bool(true)),
        ("unmarkedLineErrorCode".to_string(), JsonValue::String("UNMARKED_NATURAL_LANGUAGE".to_string())),
        ("unknownQualifierErrorCode".to_string(), JsonValue::String("UNKNOWN_FN_QUALIFIER".to_string())),
        ("unclosedCommentErrorCode".to_string(), JsonValue::String("UNCLOSED_BLOCK_COMMENT".to_string())),
        ("methodTimeoutEnforced".to_string(), JsonValue::Bool(true)),
        ("methodTimeoutErrorCode".to_string(), JsonValue::String("FUNCTION_TIMEOUT".to_string())),
        (
            "actions".to_string(),
            JsonValue::Array(
                ALL_NL_ACTION_SPECS
                    .iter()
                    .map(|spec| {
                        let aliases: Vec<JsonValue> = spec
                            .keywords
                            .iter()
                            .map(|kw| JsonValue::String(format!("#{}", kw)))
                            .filter(|v| v.as_str() != Some(spec.primary))
                            .collect();
                        JsonValue::Object(vec![
                            ("tag".to_string(), JsonValue::String(spec.primary.to_string())),
                            ("aliases".to_string(), JsonValue::Array(aliases)),
                            ("kind".to_string(), JsonValue::String(spec.kind.to_string())),
                            ("summary".to_string(), JsonValue::String(spec.summary.to_string())),
                            ("example".to_string(), JsonValue::String(spec.example.to_string())),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "methodQualifiers".to_string(),
            JsonValue::Array(
                qualifiers
                    .iter()
                    .map(|&(q, desc)| {
                        JsonValue::Object(vec![
                            ("qualifier".to_string(), JsonValue::String(q.to_string())),
                            ("meaning".to_string(), JsonValue::String(desc.to_string())),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "concurrencyAndTimeAliases".to_string(),
            JsonValue::Array(
                concurrency_aliases
                    .iter()
                    .map(|&(cn, canonical)| {
                        JsonValue::Object(vec![
                            ("alias".to_string(), JsonValue::String(cn.to_string())),
                            ("canonical".to_string(), JsonValue::String(canonical.to_string())),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "testMockAliases".to_string(),
            JsonValue::Array(
                test_mock_aliases
                    .iter()
                    .map(|&(cn, canonical)| {
                        JsonValue::Object(vec![
                            ("alias".to_string(), JsonValue::String(cn.to_string())),
                            ("canonical".to_string(), JsonValue::String(canonical.to_string())),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "boundaryValidatorAliases".to_string(),
            JsonValue::Array(
                boundary_validator_aliases
                    .iter()
                    .map(|&(cn, canonical)| {
                        JsonValue::Object(vec![
                            ("alias".to_string(), JsonValue::String(cn.to_string())),
                            ("canonical".to_string(), JsonValue::String(canonical.to_string())),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "idempotencyAliases".to_string(),
            JsonValue::Array(
                idempotency_aliases
                    .iter()
                    .map(|&(cn, canonical)| {
                        JsonValue::Object(vec![
                            ("alias".to_string(), JsonValue::String(cn.to_string())),
                            ("canonical".to_string(), JsonValue::String(canonical.to_string())),
                        ])
                    })
                    .collect(),
            ),
        ),
        (
            "operators".to_string(),
            JsonValue::Array(
                operators
                    .iter()
                    .map(|&(cn, op)| {
                        JsonValue::Object(vec![
                            ("natural".to_string(), JsonValue::String(cn.to_string())),
                            ("operator".to_string(), JsonValue::String(op.to_string())),
                        ])
                    })
                    .collect(),
            ),
        ),
        ("specificationMarkdown".to_string(), JsonValue::String(NL_SYNTAX_SPEC_MD.to_string())),
    ])
}

pub fn full_spec_json(version: &str) -> JsonValue {
    let namespaces: Vec<JsonValue> = available_namespaces()
        .into_iter()
        .map(|(ns, count)| {
            JsonValue::Object(vec![
                ("namespace".to_string(), JsonValue::String(ns.to_string())),
                ("symbolCount".to_string(), JsonValue::Int(count as i64)),
            ])
        })
        .collect();
    JsonValue::Object(vec![
        ("language".to_string(), JsonValue::String("Infal".to_string())),
        ("version".to_string(), JsonValue::String(version.to_string())),
        ("schemaVersion".to_string(), JsonValue::String("infal.spec.v1".to_string())),
        ("grammarEbnf".to_string(), JsonValue::String(INFAL_V2_EBNF.to_string())),
        (
            "typeSystem".to_string(),
            JsonValue::Object(vec![
                (
                    "primitives".to_string(),
                    JsonValue::Array(
                        ["i64", "f64", "str", "bool", "Bytes", "Decimal", "null", "void", "any"]
                            .iter()
                            .map(|s| JsonValue::String((*s).to_string()))
                            .collect(),
                    ),
                ),
                (
                    "containers".to_string(),
                    JsonValue::Array(
                        ["List<T>", "Map<K, V>", "(T1, T2)", "Result<T, E>", "Option<T>", "fn(T...) -> R"]
                            .iter()
                            .map(|s| JsonValue::String((*s).to_string()))
                            .collect(),
                    ),
                ),
                (
                    "soundnessRules".to_string(),
                    JsonValue::Array(vec![
                        JsonValue::String("Definite return required on all CFG paths for non-void/non-null functions (MISSING_RETURN).".to_string()),
                        JsonValue::String("Result `?` enforces E assignability to enclosing Result<_, RetE> (TRY_UNWRAP_ERROR_TYPE_MISMATCH).".to_string()),
                        JsonValue::String("Rigid generic TypeVars reject unrelated concrete substitutions.".to_string()),
                        JsonValue::String("List/String/Bytes indexing requires i64; Map[k] requires key assignable to K and traps KEY_NOT_FOUND when missing (use m.get(k) -> Option<V>).".to_string()),
                        JsonValue::String("64-bit integer sort/min/max use exact ordering; scalar i64 +,-,* wrap in 64-bit two's complement across FastVM and JIT; List<i64>.sum() uses checked i64 arithmetic (empty -> 0: i64); List<f64>.sum() uses f64 arithmetic (empty -> 0.0: f64).".to_string()),
                    ]),
                ),
                (
                    "numericSemanticsMarkdown".to_string(),
                    JsonValue::String(NUMERIC_SEMANTICS_SPEC_MD.to_string()),
                ),
            ]),
        ),
        (
            "effectModel".to_string(),
            JsonValue::Object(vec![
                (
                    "qualifiers".to_string(),
                    JsonValue::Array(
                        ["pure", "readonly", "effects(cap1, ...)", "impure (default)"]
                            .iter()
                            .map(|s| JsonValue::String((*s).to_string()))
                            .collect(),
                    ),
                ),
                ("enforcement".to_string(), JsonValue::String("static_transitive_plus_uncatchable_runtime_EffectGuard".to_string())),
            ]),
        ),
        (
            "taintModel".to_string(),
            JsonValue::Object(vec![
                (
                    "labels".to_string(),
                    JsonValue::Array(
                        ["CLEAN", "UNTRUSTED", "PII", "SECRET", "MONEY", "CONTENT_DERIVED"]
                            .iter()
                            .map(|s| JsonValue::String((*s).to_string()))
                            .collect(),
                    ),
                ),
                ("controlFlowNonInterference".to_string(), JsonValue::Bool(true)),
                ("sanitizers".to_string(), JsonValue::Array(vec![
                    JsonValue::String("clean(v) / trust(v): clears TAINT_UNTRUSTED only".to_string()),
                    JsonValue::String("mask_pii(s[, style]) / 脱敏(s[, 样式]): redacts PII & clears TAINT_PII (never clears TAINT_SECRET); optional style: \"default\" | \"phone_strict\"/\"手机严格\" (first3****last4 or ***) | \"email_domain\"/\"邮箱域名\" (***@domain or ***) | \"redact\"/\"全遮蔽\" (***)".to_string()),
                ])),
            ]),
        ),
        (
            "concurrencyAndLifecycle".to_string(),
            JsonValue::Object(vec![
                ("model".to_string(), JsonValue::String("structured_os_threads_plus_tokio_serve".to_string())),
                ("cancelLatencyBoundMs".to_string(), JsonValue::Int(25)),
                ("failsafeStepBound".to_string(), JsonValue::Int(2000)),
                ("failsafeWallclockBoundMs".to_string(), JsonValue::Int(500)),
                ("deferOrder".to_string(), JsonValue::String("LIFO_on_normal_and_catchable_unwind;skipped_before_failsafe_on_fatal_trap".to_string())),
                (
                    "fatalChildTrapCodes".to_string(),
                    JsonValue::Array(
                        FATAL_CHILD_TRAP_CODES
                            .iter()
                            .map(|c| JsonValue::String((*c).to_string()))
                            .collect(),
                    ),
                ),
                ("specificationMarkdown".to_string(), JsonValue::String(CONCURRENCY_LIFECYCLE_SPEC_MD.to_string())),
            ]),
        ),
        ("namespaces".to_string(), JsonValue::Array(namespaces)),
        ("symbolCount".to_string(), JsonValue::Int(ALL_SYMBOL_SPECS.len() as i64)),
        (
            "stdlib".to_string(),
            JsonValue::Array(ALL_SYMBOL_SPECS.iter().map(|s| s.to_json()).collect()),
        ),
        ("diagnostics".to_string(), diagnostic_catalog_json()),
        ("naturalLanguage".to_string(), nl_syntax_catalog_json()),
    ])
}

pub const PRIMER_CORE_MD: &str = r#"# Infal Quality-First Language Primer (`infal primer --core --lang en`) — Controlled NL

> Infal uses **indentation-based Controlled Natural Language** saved in `.infal` files. Every non-comment executable line starts with `#tag`, comments start with `//`, and blocks use **2-space indentation** (NO `{ }` blocks, NO `#end`).
> On-demand lookups: `infal describe <sym>`, `infal primer --module <std.x>`, `infal primer --topic <traits|charter|taint|rt|serve|cli>`.

## Top 8 Rules to Get Turn-0 Right (Read First!)
1. **Mutability (`#var` vs `#let`)**: `#let` is **strictly immutable**. ANY variable, `List`, or `Map` that you modify with `#set`, `#push`, `#inc`, `#set xs[i] = v`, or `#set m[k] = v` **MUST** be declared with `#var` (or `#let mut`). Function parameters are also immutable — copy into `#var local = param` first if you need to mutate them.
2. **Comments & Blocks**: Comments MUST use `//`. **NEVER** write `# comment`, `#file: ...`, or `## header`. Blocks end by dedenting — **NEVER** write `#end`, `#endif`, `#endfn`, or `{ }`.
3. **Stdlib is Built-In**: `str`, `list`, `map`, `math`, `json`, `time`, `validate`, `sanitize`, `adt`, `rt`, `db`, `net`, `fs`, `tx`, `crypto`, `regex` are built-in namespaces. **NEVER** write `#import "./std"` or `#import "map"`. Only `#import "./helper.infal" as helper` for local `.infal` files (and mark called functions `public`).
4. **Map Keys & Safe Lookup**: `Map<K, V>` supports `str`, `i64`, and `bool` keys (note: `Map<str, V>` is canonical for JSON serialization). Direct `m[k]` traps `KEY_NOT_FOUND` on missing keys! Check `map.has(m, k)` first, OR use `adt.unwrap_or(map.get(m, k), default_val)`. Note: `map.get(m, k)` returns `Option<V>` — do NOT compare `map.get(m, k) >= 0` directly; unwrap first!
5. **Contracts (`#requires` / `#ensures`)**: Must be valid boolean expressions referencing ONLY parameters (and `result` in `#ensures`) — NEVER local variables. Use `map.has(result, "ok")`, `len(result) >= 0`, `result >= 0`.
6. **Integer Division & Parsing**: `/` always returns `f64`. Use `idiv(a, b)` for integer division and `a % b` for modulo. `to_int(s)` traps on empty or non-digit strings — validate digits first (e.g. `validate.regex(s, "^-?[0-9]+$")` or check non-empty digits) before calling `to_int(s)`.
7. **Reserved Literals**: Never name variables `true`, `false`, `null`, `result`, or `self`.
8. **Self-Testing**: Always include `#test <name>` blocks with `#assert` covering empty, invalid, boundary, and normal inputs in the entry file so `infal test` and `infal progress` verify all paths.

## Complete Golden Example (Copy This Style!)
```infal
// Comments always start with // — never #
#fn summarize_orders, public, pure, params(amounts: List<i64>, limit: i64), returns Map<str, any>
  #requires limit >= 0, message "limit must be non-negative"
  #ensures map.has(result, "ok"), message "result must contain ok flag"
  // Mutable containers & counters MUST use #var (never #let!)
  #var accepted: List<i64> = []
  #var counts: Map<str, i64> = map.new()
  #var total: i64 = 0
  #var idx: i64 = 0
  #let n: i64 = len(amounts)
  #while idx < n
    #let amt: i64 = amounts[idx]
    #if amt <= 0
      #var err_res: Map<str, any> = map.new()
      #set err_res["ok"] = false
      #set err_res["error"] = "INVALID_AMOUNT"
      #return err_res
    #if total + amt <= limit
      #push accepted, amt
      #set total += amt
      #let key: str = to_string(amt)
      #let prev: i64 = adt.unwrap_or(map.get(counts, key), 0)
      #set counts[key] = prev + 1
    #inc idx
  #var out: Map<str, any> = map.new()
  #set out["ok"] = true
  #set out["total"] = total
  #set out["accepted"] = accepted
  #set out["counts"] = counts
  #return out

#test summarize_basic_and_boundary
  #let r1 = summarize_orders([10, 20, 50], 35)
  #assert r1["ok"] == true, message "valid batch succeeds"
  #assert r1["total"] == 30, message "skips 50 over limit"
  #assert len(r1["accepted"]) == 2
  #let r2 = summarize_orders([10, 0], 35)
  #assert r2["ok"] == false, message "zero amount rejected"
```

## Core Syntax Reference
- **Variables**: `#let x: i64 = 1` (immutable); `#var n: i64 = 0` or `#let mut n: i64 = 0` (mutable); `#set n += 1` / `#set xs[i] = v` / `#set m[k] = v`; `#inc n`; `#push xs, v`.
- **Functions**: `#fn name, public, pure, params(a: i64, b: str), returns i64` + `#return expr` (every path must return). Qualifiers (comma-separated): `public`/`pub`, `pure`, `readonly`, `effects("cap")`, `cap_budget("cap", min..=max)`, `concurrent`, `batch`, `timeout 3s`.
- **Types**: `i64`, `f64`, `bool` (`true`/`false`), `str`, `Bytes`, `any`, `List<T>` (`[]`/`list.new()`), `Map<str, V>` (`{}`/`map.new()`), `Option<T>` (`Some(v)`/`None`), `Result<T, E>` (`Ok(v)`/`Err(e)`/`?`).
- **Control Flow**:
  - `#if cond` / `#elif cond` / `#else` (operators: `==`, `!=`, `<`, `<=`, `>`, `>=`, `&&`, `||`, `!cond`)
  - `#for i in range(0, n)` (fast JIT loop) / `#for item in xs`
  - `#while cond` (`#break` / `#continue`)
  - `#match tag` + indented `#case "a"` / `#case "b", "c"` / `#case x if x > 0` / `#default`
  - `#try` / `#catch err` / `#throw "msg"` / `#defer`
- **Structs, Enums & Traits**:
  - `#struct User` + indented `id: str` / `@sensitive phone: str` (construct: `User { id: "u1", phone: "138..." }`)
  - `#enum Status: Pending / Done(code: i64)`
  - `#trait Describable` + indented `#fn describe, pure, params(self), returns str`; `#impl Describable for User`
- **Multi-Module**: `#import "./risk.infal" as risk`, then call `risk.check(...)` (callee must have `public`).

## Built-In Stdlib Quick Reference
- **General**: `len(x)`, `typeof(x)`, `to_string(x)`, `to_int(s)`, `to_number(s)`, `idiv(a, b)`, `math.abs(x)`, `math.min(a, b)`, `math.max(a, b)`, `math.floor(x)`, `math.ceil(x)`.
- **String (`str.*`)**: `str.split(s, sep)`, `str.join(xs, sep)`, `str.trim(s)`, `str.lower(s)`, `str.upper(s)`, `str.contains(s, sub)`, `str.starts_with(s, pre)`, `str.ends_with(s, suf)`, `str.replace(s, from, to)`, `str.slice(s, start, end)`, `str.index_of(s, sub)`.
- **List (`list.*`)**: `list.new()`, `list.sort(xs)`, `list.reverse(xs)`, `list.contains(xs, v)`, `list.concat(a, b)`, `list.slice(xs, start, end)`, `list.sum(xs)`, `list.join(xs, sep)`, plus higher-order combinators `list.map(xs, fn)` / `list.filter(xs, fn)` / `list.reduce(xs, init, fn)` / `list.any(xs, fn)` / `list.all(xs, fn)` / `list.find(xs, fn)` (`Option<T>`).
- **Regex & Channels**: `regex.match(pat, s)`, `regex.find_all(pat, s)`, `regex.replace(pat, s, repl)` (ReDoS-bounded, supports lazy `*?`/`+?`); `chan.new(cap)`, `chan.send(ch, v)`, `chan.recv(ch)`, `task.spawn(fn, args)`, `task.join(id)`.
- **Map (`map.*`) & Option/Result (`adt.*`)**: `map.new()`, `map.has(m, k)`, `map.get(m, k)` (`Option<V>`), `map.keys(m)`, `map.values(m)`, `map.delete(m, k)`, `map.merge(a, b)`; `adt.is_some(opt)`, `adt.unwrap(opt)`, `adt.unwrap_or(opt, def)`.
- **JSON & Time**: `json.parse(s)`, `json.stringify(v)`, `time.now_ms()`, `rt.now_us()`.
- **Taint, Validation & PII**:
  - Validate untrusted external inputs BEFORE branching: `validate.chars(s, allowed_chars)` (returns `s` or traps `VALIDATION_ERROR` — wrap in `#try`/`#catch` if returning structured errors!), `validate.regex(s, pattern)` (full-match or traps), `sanitize.whitelist(s, allowed, repl)`.
  - Mask PII (`phone`/`email`/`@sensitive`) before output/return: `mask_pii(phone, "phone_strict")` (`first3****last4` or `"***"` if `<7` chars), `mask_pii(email, "email_domain")` (`"***@domain"` or `"***"`), `mask_pii(s, "redact")`.
- **Policies, Charter & Realtime**: `#policy: max_steps N` / `allow_fs "./d"` / `allow_domain "h"` / `allow_table "t"` / `envelope temp <= 85.0 "max"`; `#req fn: when x >= 100 return x - 10 else return x`; `#mock_cap "cap", [...]`; `#watch "id", when temp > 75.0` / `#unwatch "id"` / `#failsafe`.
- **Collaborative Clarification (V2.1)**: Mark high-stakes pure functions with qualifier `critical` (or locked `#req`) to enforce L2 review; when making non-obvious business assumptions during coding, record them as drafts via MCP `infal_clarify_propose` (compiler objectively enforces `L0/L1/L2` risk floor; `AUTONOMOUS` mode runs zero-stall inside `#policy`, `SUPERVISED` mode surfaces only L2 items in `infal review` for human `infal clarify confirm`).
- **CLI**: `infal check <f> --no-ai --json` | `infal test <f> --json` | `infal progress <f> --json` | `infal review <f> --md` | `infal clarify scan/review/confirm <f>`.
"#;

pub const PRIMER_CORE_ZH_MD: &str = r#"# Infal 高质量编程速查（`infal primer --core --lang zh`）— 受控自然语言

> Infal 采用**缩进式受控自然语言**（`.infal` 文件）。每行可执行语句以 `#动作` 开头，注释必须用 `//`，代码块使用 **2 空格缩进**（无 `{ }` 代码块，无 `#end`/`#结束`）。
> 按需查询：`infal describe <符号>`、`infal primer --module <std.x>`、`infal primer --topic <traits|charter|taint|rt|serve|cli>`。

## 一次写对的 8 条核心铁律（先读再写！）
1. **可变性（`#可变` vs `#令`）**：`#令` 声明的变量**严格不可变**。只要后面会对变量、列表或字典执行 `#修改`、`#追加`、`#递增`、`#修改 xs[i] = v`、`#修改 m[k] = v`，声明时**必须**用 `#可变`（或 `#令 可变`）！函数参数也默认不可变，如需修改请先复制到 `#可变 局部 = 参数`。
2. **注释与代码块**：注释必须用 `//`，**严禁**写 `# 注释`、`#：标题`、`#file: ...` 或 `## 标题`。代码块靠减少缩进结束，**严禁**写 `#end`、`#结束` 或 `{ }`。
3. **标准库开箱即用**：`str`、`list`、`map`、`math`、`json`、`time`、`validate`、`sanitize`、`adt`、`rt`、`db`、`net`、`fs`、`tx` 均为内置命名空间，**无需也不应**写 `#引入 "./std"`！只有引入同目录自写模块时才写 `#引入 "./helper.infal" 作为 helper`（被调用方法须标 `公开`）。
4. **字典键类型与安全查表**：`字典<K, V>` 支持 `文本`、`整数`、`布尔` 键（如需直接序列化为 JSON 推荐使用 `文本` 键）。直接 `m[k]` 缺键会触发异常；请先用 `map.has(m, k)` 判断，或用 `adt.unwrap_or(map.get(m, k), 默认值)`。注意：`map.get(m, k)` 返回 `可选<V>`，不能直接写 `map.get(m, k) 大于等于 0`，必须先解包！
5. **契约写法（`#前置` / `#后置`）**：契约中只能写合法布尔表达式，且只能引用参数或 `返回值`/`结果`（严禁引用局部变量）。写 `#后置：map.has(返回值, "ok")，说明 "含 ok 字段"`，不要写 `#后置：等于 map.has(...)` 或 `结果 包含 "ok"`。
6. **整数除法与转整数**：`/` 永远返回小数 `f64`；整除请用 `idiv(a, b)`，取余用 `%`。`to_int(s)` 遇到空串或非数字会抛错，转换前请先校验（或放在 `#尝试`/`#捕获` 内）。
7. **保留字面量**：严禁把变量命名为 `空`（即 `null`）、`真`（`true`）、`假`（`false`）或 `返回值`/`自身`。
8. **自测覆盖**：在入口文件中编写 `#测试` 与 `#断言`，覆盖空输入、非法输入、边界值与正常路径，便于 `infal test` 与 `infal progress` 充分验真。

## 标准高质量范例（推荐直接参照此风格）
```infal
// 注释统一用 //，不要用 # 或 #：
#方法 汇总订单，公开，纯函数，参数（金额列表: 列表<整数>，限额: 整数），返回 字典<文本, 任意>
  #前置：限额 大于等于 0，说明 "限额不可为负"
  #后置：map.has(返回值, "ok")，说明 "返回字典必含 ok 字段"
  // 后续要 #追加 或 #修改 的列表/字典/计数器，必须用 #可变 声明！
  #可变 已接纳: 列表<整数> = []
  #可变 计数表: 字典<文本, 整数> = map.new()
  #可变 总额: 整数 = 0
  #可变 下标: 整数 = 0
  #令 数量: 整数 = len(金额列表)
  #当 下标 小于 数量
    #令 金额: 整数 = 金额列表[下标]
    #如果 金额 小于等于 0
      #可变 错果: 字典<文本, 任意> = map.new()
      #修改 错果["ok"] = 假
      #修改 错果["error"] = "INVALID_AMOUNT"
      #返回 错果
    #如果 总额 + 金额 小于等于 限额
      #追加 已接纳，金额
      #修改 总额 += 金额
      #令 键: 文本 = to_string(金额)
      #令 旧数: 整数 = adt.unwrap_or(map.get(计数表, 键), 0)
      #修改 计数表[键] = 旧数 + 1
    #递增 下标
  #可变 结果表: 字典<文本, 任意> = map.new()
  #修改 结果表["ok"] = 真
  #修改 结果表["total"] = 总额
  #修改 结果表["accepted"] = 已接纳
  #修改 结果表["counts"] = 计数表
  #返回 结果表

#测试 汇总正常与边界
  #令 r1 = 汇总订单([10, 20, 50], 35)
  #断言 r1["ok"] 等于 真，说明 "合法批次成功"
  #断言 r1["total"] 等于 30，说明 "跳过超限项 50"
  #断言 len(r1["accepted"]) 等于 2
  #令 r2 = 汇总订单([10, 0], 35)
  #断言 r2["ok"] 等于 假，说明 "非正金额被拒绝"
```

## 核心语法速查
- **变量**：`#令 x: 整数 = 1`（不可变）；`#可变 n: 整数 = 0` 或 `#令 可变 n: 整数 = 0`（可变）；`#修改 n += 1` / `#修改 xs[i] = v` / `#修改 m[k] = v`；`#递增 n`；`#追加 xs，v`。
- **方法**：`#方法 名，公开，纯函数，参数（a: 整数，b: 文本），返回 整数` + `#返回 式`（全路径须返回）。限定语（逗号隔开）：`公开`、`纯函数`、`只读`、`效应("cap")`、`能力预算("cap", min..=max)`、`可并发`、`可批量`、`超时 3秒`。
- **类型**：`整数`（`i64`）、`小数`（`f64`）、`布尔`（`真`/`假`）、`文本`（`str`）、`字节流`、`任意`（`Any`）、`列表<T>`（`[]`/`list.new()`）、`字典<文本, V>`（`{}`/`map.new()`）、`可选<T>`（`有(v)`/`无`）、`结果<T, E>`（`成功(v)`/`失败(e)`/`?`）。
- **运算符**：`等于`/`==`、`不等于`/`!=`、`大于`/`>`、`大于等于`/`>=`、`小于`/`<`、`小于等于`/`<=`、`且`/`&&`、`或`/`||`，取反用 `!条件` 或 `非 (条件)`（`非` 后须留空格或括号）。
- **控制流**：
  - `#如果 条件` / `#否则如果 条件` / `#否则`
  - `#遍历 i 在 范围(0, n)`（JIT 加速循环） / `#遍历 项 在 列表`
  - `#当 条件`（`#跳出` / `#继续`）
  - `#匹配 值` + 缩进 `#情况 "甲"` / `#情况 "乙", "丙"` / `#情况 x 当 x > 0` / `#默认`
  - `#尝试` / `#捕获 错` / `#抛出 "原因"` / `#延迟`
- **数据结构/枚举/特征**：
  - `#数据结构 订单` + 缩进 `编号: 文本` / `@敏感 手机: 文本`（构造：`订单 { 编号: "1", 手机: "138..." }`）
  - `#枚举 态：待处理 / 完成(码: 整数)`
  - `#特征 形状` + 缩进 `#方法 面积，纯函数，参数（自身），返回 小数`；`#实现 形状 为 矩形`
- **跨模块**：`#引入 "./risk.infal" 作为 风控`，调用 `风控.校验(...)`（被调方法须标 `公开`）。

## 常用内置标准库速查
- **通用**：`len(x)`、`typeof(x)`、`to_string(x)`/`转文本(x)`、`to_int(s)`、`to_number(s)`/`转小数(s)`、`idiv(a, b)`、`math.abs`、`math.min`、`math.max`。
- **文本 (`str.*`)**：`str.split(s, sep)`、`str.join(xs, sep)`、`str.trim(s)`、`str.lower(s)`、`str.upper(s)`、`str.contains(s, sub)`、`str.starts_with(s, pre)`、`str.ends_with(s, suf)`、`str.replace(s, a, b)`、`str.slice(s, l, r)`、`str.index_of(s, sub)`。
- **列表 (`list.*`)**：`list.new()`、`list.sort(xs)`、`list.reverse(xs)`、`list.contains(xs, v)`、`list.concat(a, b)`、`list.slice(xs, l, r)`、`list.sum(xs)`。
- **字典 (`map.*`) 与可选值 (`adt.*`)**：`map.new()`、`map.has(m, k)`、`map.get(m, k)`（返回 `可选<V>`）、`map.keys(m)`、`map.values(m)`、`map.delete(m, k)`/`删键(m, k)`、`map.merge(a, b)`；`adt.is_some(opt)`、`adt.unwrap(opt)`、`adt.unwrap_or(opt, 默认)`。
- **JSON 与时间**：`json.parse(s)`、`json.stringify(v)`、`time.now_ms()`、`rt.now_us()`。
- **污点防御与隐私脱敏**：
  - 外部输入先校验再分支：`校验字符集(s, 允许字符)` / `validate.chars(s, ok)`（不合法会抛 `VALIDATION_ERROR`，如需返回结构化错误请用 `#尝试`/`#捕获`）、`校验格式(s, 正则)` / `validate.regex(s, pat)`、`白名单净化(s, 允许字符, 替换符)`。
  - 隐私字段（`手机`/`phone`/`邮箱`/`email`/`@敏感`）输出前必须：`脱敏(phone, "手机严格")`（前3****后4，不足7位返回`"***"`）、`脱敏(email, "邮箱域名")`（`"***@域名"`/`"***"`）、`脱敏(s, "掩码")`。
- **底线、需求与实时**：`#底线：最大步数 N` / `允许目录 "./d"` / `允许域名 "h"` / `允许表 "t"` / `安全包络 温度 <= 85.0 "上限"`；`#需求 算价：当 额 大于等于 100 时返回 额 - 10，否则返回 额`；`#模拟能力 "cap", [...]`；`#监听 "id"，当 温度 > 75.0` / `#取消监听 "id"` / `#故障兜底`。
- **协同消歧与风险分级（V2.1）**：商业后果极重的纯函数可加限定语 `关键规则`（或锁定 `#需求`）强制归入 L2；开发期若存在未明业务口径/阈值假设，请先通过 MCP `infal_clarify_propose` 登记草案（编译器按静态效应强制兜底 L0/L1/L2 且禁止 MCP 伪造人类确认）；`AUTONOMOUS` 模式下在 `#底线` 围栏内零停顿自主运行，`SUPERVISED` 模式下仅在 `infal review` 置顶 L2 项由人类 `infal clarify confirm` 确认。
- **全句式无 `#` 自然语言模式**：在文件首行声明 `程序：名称` / `套件：名称` / `模块：名称` 即可省略全部 `#` 前缀，并直接书写自然句式：`定义方法 名，纯函数，接收（甲 为 整数 默认 0），返回 整数`、`设 甲 为 1`、`把 甲 改为 2` / `把 甲 增加 3`、`向 列表 追加 项`、`如果 条件 则`、`当 条件 时`、`遍历 项 在 列表 中`，以及自然算术/比较词（`加上`/`拼上`/`减去`/`乘以`/`除以`/`取余`/`超过`/`低于`/`至少`/`至多`/`不是`）和完整中文标准库动词（`计算HMAC签名`、`恒定时间相等`、`编码大端32位整数`、`计算CRC32校验`、`按位异或` 等）；任意未受控散文仍会被 fail-closed 拦截。
- **CLI**：`infal check <f> --no-ai --json` | `infal test <f> --json` | `infal progress <f> --json` | `infal review <f> --md`。
"#;

pub const PRIMER_CORE_JA_MD: &str = r#"# Infal コアガイド (`infal primer --core --lang ja`) — 制御自然言語

> 全ての実行行は `#タグ` で開始、コメントは `//`（`# コメント` や `#end` は禁止）、2スペースインデントでブロックを構成します。
> 重要: `#変更` / `#追加` / `#増加` で書き換える変数・配列・辞書は**必ず `#可変`** で宣言してください（`#定数` は不変）。標準ライブラリ (`str`/`list`/`map`/`math`/`json`/`adt`/`validate`) は組み込みのため `#取込 "./std"` は不要です。

```infal
// コメントは必ず // を使う
#関数 合計集計，公開，純粋，引数（数値一覧: 配列<整数>，上限: 整数），戻り値 辞書<文字列, 任意>
  #事前条件 上限 >= 0，説明 "上限は0以上"
  #事後条件 map.has(結果, "ok")，説明 "ok キー必須"
  #可変 採用: 配列<整数> = []
  #可変 合計: 整数 = 0
  #各 値 の中 数値一覧
    #もし 合計 + 値 <= 上限
      #追加 採用，値
      #変更 合計 += 値
  #可変 出力: 辞書<文字列, 任意> = map.new()
  #変更 出力["ok"] = 真
  #変更 出力["total"] = 合計
  #変更 出力["accepted"] = 採用
  #戻す 出力

#テスト 基本確認
  #定数 r = 合計集計([10, 20, 50], 35)
  #検証 r["total"] == 30，説明 "上限内のみ合計"
```

- **変数**: `#定数 x: 整数 = 1`（不変）、`#可変 n: 整数 = 0` または `#定数 可変 n = 0`（可変）、`#変更 n += 1` / `m[k] = v`、`#増加 n`、`#追加 xs, v`。
- **型**: `整数`(`i64`, 整数除算は `idiv(a, b)`), `浮動小数`(`f64`), `真偽`(`真`/`偽`), `文字列`(`str`), `配列<T>`(`[]`/`list.new()`), `辞書<文字列, V>`(`{}`/`map.new()`・キーは文字列必須・安全取得は `adt.unwrap_or(map.get(m, k), 既定)`), `任意値<T>`, `結果<T, E>`。
- **データ/トレイト**: `#構造体 名前`、`#列挙 状態：待機 / 完了(id: 文字列)`、`#トレイト 面積`、`#実装 面積 の 矩形`（レシーバは `自分`）。
- **制御**: `#もし`/`#それとも`/`#そうでなければ`、`#各 i の中 range(0, n)`（JIT対象）、`#間 条件`（`#中断`/`#続行`）、`#照合 x` + `#場合`/`#既定`、`#試行`/`#捕捉 e`/`#送出 "msg"`、`#遅延`、`#監視 "id"，条件 温度 > 80.0`、`#監視解除 "id"`、`#フェイルセーフ`。
- **契約/安全性/汚染防御**: `#事前条件`、`#事後条件`（戻り値は `結果` / `result`）、`#方針：安全包絡 温度 <= 85.0`、`#要件`、`validate.chars`/`validate.regex`、`mask_pii(phone, "phone_strict")` / `mask_pii(email, "email_domain")`。
- **CLI**: `infal check <file> --no-ai --json` | `infal test <file> --json` | `infal progress <file> --json` | `infal describe <sym>`。
"#;

pub const PRIMER_CORE_ES_MD: &str = r#"# Infal Guía de Alta Calidad (`infal primer --core --lang es`) — Lenguaje Natural Controlado

> Toda línea ejecutable comienza con `#etiqueta`, los comentarios usan `//` (nunca `# comentario` ni `#end` ni `{ }`), y los bloques usan sangría de 2 espacios.
> Regla clave: toda variable, lista o mapa modificado con `#asignar`, `#agregar` o `#incrementar` **DEBE** declararse con `#variable` (nunca `#sea`). Las bibliotecas estándar (`str`, `list`, `map`, `math`, `json`, `adt`, `validate`) ya están integradas; nunca escriba `#importar "./std"`.

```infal
// Los comentarios siempre usan //
#funcion resumir_pedidos, publico, pura, parametros(montos: Lista<entero>, limite: entero), devuelve Mapa<texto, any>
  #requiere limite >= 0, mensaje "límite no negativo"
  #asegura map.has(resultado, "ok"), mensaje "debe incluir ok"
  #variable aceptados: Lista<entero> = []
  #variable total: entero = 0
  #para m en montos
    #si total + m <= limite
      #agregar aceptados, m
      #asignar total += m
  #variable salida: Mapa<texto, any> = map.new()
  #asignar salida["ok"] = verdadero
  #asignar salida["total"] = total
  #asignar salida["accepted"] = aceptados
  #devolver salida

#prueba resumen_basico
  #sea r = resumir_pedidos([10, 20, 50], 35)
  #afirmar r["total"] == 30, mensaje "omite 50 por límite"
```

- **Variables**: `#sea x: entero = 1` (inmutable); `#variable n: entero = 0` o `#sea mut n = 0` (mutable); `#asignar n += 1` / `m[k] = v`; `#incrementar n`; `#agregar xs, v`.
- **Tipos**: `entero` (`i64`, división entera `idiv(a, b)`), `decimal` (`f64`), `booleano` (`verdadero`/`falso`), `texto` (`str`), `Lista<T>` (`[]`/`list.new()`), `Mapa<texto, V>` (`{}`/`map.new()`, claves solo `texto`, consulta segura `adt.unwrap_or(map.get(m, k), def)`), `Opcional<T>`, `Resultado<T, E>`.
- **Datos/Rasgos**: `#estructura Pedido`, `#enumeracion Estado: Pendiente / Pagado(id: texto)`, `#rasgo Area`, `#implementar Area para Rect` (receptor `propio`).
- **Control**: `#si`/`#sino_si`/`#sino`, `#para i en range(0, n)` (bucle JIT), `#mientras cond` (`#romper`/`#continuar`), `#coincidir x` + `#caso`/`#defecto`, `#intentar`/`#capturar e`/`#lanzar "err"`, `#diferir`, `#vigilar "id", cuando temp > 80.0`, `#dejar_vigilar "id"`, `#respaldo`.
- **Contratos/Seguridad/Taint**: `#requiere`, `#asegura` (usar `resultado` o `result`), `#politica: envolvente temp <= 85.0`, `#requisito`, `validate.chars`/`validate.regex`, `mask_pii(phone, "phone_strict")` / `mask_pii(email, "email_domain")`.
- **CLI**: `infal check <f> --no-ai --json` | `infal test <f> --json` | `infal progress <f> --json` | `infal describe <sym>`.
"#;

pub const PRIMER_CORE_PY_MD: &str = r#"# Infal Optional Legacy Python 3 Migration Bridge Primer (`infal primer --lang py`)

> **Primary Language Note**: Infal's primary programming language is **Full-Sentence Controlled Natural Language (`.infal`, ZH/EN/JA/ES)** (`infal primer --core`). This optional Python 3 strict-subset bridge compiles legacy type-annotated `.py` files into the same pure-Rust `SafeIR` formal prover, taint firewall, M:N virtual-thread VM, Cranelift JIT, AST mutator, Shadow Replay, Ed25519 Auto-Rollback Vault & Zero-Code Studio for incremental migration.

## Complete Worked Example

```python
from dataclasses import dataclass
from typing import Final

policy(allow_table="refunds", allow_domain="pay.example.invalid", max_steps=200000)

REFUND_WINDOW_MS: Final[int] = 259200000

@dataclass
class Bill:
    shipping_fen: int
    payable_fen: int

@public
@pure
@critical
@requires("0 <= qty <= 10000", "bounded qty avoids i64 overflow")
@requires("0 <= subtotal_fen <= 1000000000", "bounded subtotal")
@ensures("result.payable_fen >= subtotal_fen", "payable >= subtotal")
def calculate_bill(qty: int, subtotal_fen: int, vip: bool = False) -> Bill:
    base: int = 0 if qty <= 0 else 500 + (qty - 1) * 200
    fee: int = 0 if (vip and subtotal_fen >= 20000) else (base // 2 if (vip and subtotal_fen >= 10000) else base)
    return Bill(shipping_fen=fee, payable_fen=subtotal_fen + fee)

@public
@effects("db.exec", "net.post")
def refund_order(order_id: str, amount_fen: int, customer_phone: Sensitive[str]) -> dict[str, Any]:
    safe_id: str = sanitize_whitelist(order_id.strip(), "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_", "!")
    if len(safe_id) == 0 or str.contains(safe_id, "!"):
        return {"ok": False, "error": "INVALID_ORDER_ID"}
    db_res = db.exec("UPDATE refunds SET status = ? WHERE order_id = ?", ["REFUNDED", safe_id])
    raw_changes: str = sanitize_whitelist(str(db_res.get("changes", 0)), "-0123456789", "!")
    if int(raw_changes) <= 0:
        return {"ok": False, "error": "NOT_FOUND"}
    # Sensitive[str] cannot leak raw to net.post/print — mask first:
    masked_phone: str = mask_pii(customer_phone, "phone_strict")
    resp = net.post("https://pay.example.invalid/refund", {"order_id": safe_id, "amount_fen": amount_fen, "phone": masked_phone})
    code_s: str = sanitize_whitelist(str(resp.get("status", 0)), "0123456789", "!")
    if int(code_s) < 200 or int(code_s) >= 300:
        return {"ok": False, "error": "PAYOUT_FAILED"}
    return {"ok": True, "order_id": safe_id}

def test_refund_with_strict_mocks() -> None:
    mock_strict(True)
    mock_cap("db.exec", {"changes": 1})
    mock_cap("net.post", {"status": 200})
    r = refund_order("ORD-1", 19900, "13800138000")
    assert r["ok"] == True
```

## Supported Python 3 Idioms & Semantics

- **Types**: `int` (**64-bit signed wrapping `i64`** — always add upper bounds in `@requires` when proving arithmetic `@ensures`!), `float` (`f64`), `str`, `bool`, `bytes`, `list[T]`, `dict[str, V]`, `set[T]` (deduplicated list via `set.*`), `T | None` / `Optional[T]` (nullable `any`), `Sensitive[str]` / `Annotated[str, "sensitive"]`.
- **Declarations**: `policy(...)`, `@dataclass` (positional & keyword construction, including cross-module imports!), `class E(Enum)`, `class P(Protocol)`, `@public`/`@export`, `@pure`, `@readonly`, `@critical`, `@effects(...)`, `@timeout(ms)`, `@cap_budget(cap, max)`, `@requires`/`@ensures`/`@invariant`, `def test_*():` / `@test`, `@property(x=[0, 100], cases=64)`.
- **Idioms**: `//`, `**`, `& | ^ ~ << >>`, chained `0 <= x <= 255`, `a if c else b`, `a, b = 10, 20`, `return a, b`, negative index `xs[-1]`, polymorphic slicing `s[:32]` / `xs[1:-1]` / `xs[::-1]`, list/dict/set comprehensions (incl. tuple unpacking `[p*q for p, q in zip(a, b) if p > 0]`), `enumerate`, `zip`, `reversed`, `sorted(xs, reverse=True)`, `any(...)`, `all(...)`, `sum`/`min`/`max`/`abs`/`round` (`1-arg -> int`), `isinstance`, `d.items()`/`d.values()`/`d.keys()`/`d.get(k, def)`, `for k in d:`, `s.add(x)`/`s.remove(x)`, `f"{v:02d}"`, `match/case`, `try/except`, `with defer():`.
- **Capabilities, Taint & Mocks**:
  - External responses (`db.*`, `net.*`, `fs.*`, `mcp`) carry `[UNTRUSTED]` taint: sanitize with `sanitize_whitelist(...)` / `validate_chars(...)` / `validate_regex(...)` / `clean(...)` before branching (`TAINT_CONTROL_FLOW`).
  - `Sensitive[T]` AND security-sensitive variable names (`password`, `secret`, `token`, `phone`, `api_key`) carry `[PII]` taint: mask via `mask_pii(v, "phone_strict" | "email_domain")` before logging/network output (`TAINT_LEAK`).
  - `mock_cap("db.exec", {"changes": 1})` returns the map directly; to inject a catchable failure use `mock_cap("db.exec", {"ok": False, "error": "db_timeout"})` (do NOT put `"ok": True` on normal mock return maps).
- **Cranelift JIT Tips**: For maximum native JIT (`Float64Slice` / `Float64MultiSlice` / `Int64MultiSlice`), use `if len(xs) == 0:` and `for i in range(len(xs)):` (or `while i < n:`) over typed `list[float]` / `list[int]` parameters.
- **Fail-Closed Rejections (`PY_SUBSET_REJECTED`)**: `eval`, `exec`, `compile`, `__import__`, `getattr`/`setattr`/`delattr`, `globals`/`locals`/`vars`, `open`, `input`, `global`, `nonlocal`, `del`, `yield`, `async`/`await`, `*args`, `**kwargs`, `from ... import *`, `sorted(..., key=...)`, arbitrary class inheritance, and uncontrolled OS/network imports (`os`, `sys`, `subprocess`, `requests`, `urllib`, `socket`, `sqlite3`, `ctypes`, `pickle`, `asyncio`).
- **CLI Loop**: `infal check app.py --json` | `infal test app.py --no-ai --json` | `infal clarify app.py --json` | `infal mutate app.py --json` | `infal jit app.py --json` | `infal shadow v1.py v2.py --traffic t.jsonl` | `infal studio app.py --port 4330`.
"#;

pub fn primer_core_for_lang(lang: &str) -> &'static str {
    match lang.trim().to_ascii_lowercase().as_str() {
        "py" | "python" | "safepy" => PRIMER_CORE_PY_MD,
        "zh" | "zh-cn" | "cn" | "chinese" => PRIMER_CORE_ZH_MD,
        "ja" | "jp" | "japanese" => PRIMER_CORE_JA_MD,
        "es" | "spanish" => PRIMER_CORE_ES_MD,
        _ => PRIMER_CORE_MD,
    }
}

pub fn primer_topic_md(topic: &str) -> Result<String, String> {
    match topic.trim().to_ascii_lowercase().as_str() {
        "core" | "syntax" | "types" => Ok(PRIMER_CORE_MD.to_string()),
        "py" | "python" | "safepy" => Ok(PRIMER_CORE_PY_MD.to_string()),
        "nl" | "natural" | "pons" => Ok(NL_SYNTAX_SPEC_MD.to_string()),
        "traits" | "oop" | "polymorphism" => Ok(r#"# Infal Traits, Supertraits & Impl Guide (`infal primer --topic traits`)

```infal
#struct Account, id: str, bal: i64

#trait Named, public
  #fn name, pure, params(self), returns str

#trait Scorer: Named, public
  #fn score, pure, params(self), returns f64
  #fn label, pure, params(self), returns str
    #return self.name() + "=" + to_string(self.score())

#impl Account
  #fn new, pure, params(id: str, bal: i64), returns Self
    #return Account { id: id, bal: bal }

#impl Named for Account
  #fn name, pure, params(self), returns str
    #return self.id

#impl Scorer for Account
  #fn score, pure, params(self), returns f64
    #return self.bal / 100.0
```
- **Multilingual**: Chinese uses `#特征` / `#实现 特征 为 类型` / `自身` / `自身类型`; Japanese `#トレイト` / `#実装` / `自分`; Spanish `#rasgo` / `#implementar ... para ...` / `propio`.
- **Rules**: `#impl Sub for T` requires `#impl Super for T` (`SUPERTRAIT_NOT_IMPLEMENTED`); method effects must be at least as strict as the trait (`TRAIT_EFFECT_VIOLATION`).
- **Dispatch**: Concrete receivers compile to direct static `CALL` (Cranelift JIT-eligible); bounded generics `<T: Scorer + Named>` and `List<Scorer>` use O(1) signed `CALL_METHOD` vtables.
"#.to_string()),
        "charter" | "req" | "forbid" => Ok(r#"# Infal Anti-Drift Charter Guide (`infal primer --topic charter`)

```infal
#decision D-001 "Store money in exact 64-bit integer cents", locked
#forbid F-001 "No shell execution", caps("proc.exec", "os.shell_exec")
#forbid F-002 "Core cannot use network", imports("std.net")
#forbid F-003 "No placeholder mocks", patterns("TODO_MOCK"), scope("*.infal*")
#req R-001 "Reject overdraw cleanly", locked, verified_by(fn::debit_cents, test::debit_rules, policy::max_memory_bytes)
```
- **Shorthand Requirement Inference**: `#req debit_cents: when amt > bal return -1 else return bal - amt` (or Chinese `#需求 扣款：当 金额 大于 余额 时返回 -1，否则返回 余额 - 金额`) auto-synthesizes `#ensures` and probes edge cases!
- **Anti-Trivial-Test**: Tests bound to locked `#req` must contain dynamic assertions (`TRIVIAL_TEST_FORBIDDEN` rejects `#assert true`).
- **Anti-Ratchet Lock**: `infal charter lock <entry> --key human.key -o charter.lock.json` seals locked titles, bindings, contracts, and policy caps with Ed25519. Silent rewrites fail `infal charter check` with `CHARTER_REGRESSION`.
"#.to_string()),
        "concurrency" | "lifecycle" | "task" => Ok(CONCURRENCY_LIFECYCLE_SPEC_MD.to_string()),
        "taint" | "security" | "policy" => Ok(r#"# Infal Taint, Capability Policy & Sandbox Guide (`infal primer --topic taint`)

- **Deny-by-Default Policies**: `#policy: max_steps 500000`, `#policy: max_memory 8388608`, `#policy: max_handles 64`, `#policy: allow_domain "127.0.0.1"`, `#policy: allow_listen "127.0.0.1:*"`, `#policy: allow_fs "./data"`, `#policy: allow_table "orders"`, `#policy: allow_proc "git"`, `#policy: allow_env "APP_MODE"`, `#policy: allow_ffi "lib:sha256_or_any:sym"`, `#policy: envelope temp_c <= 85.0 "Hard thermal limit"`.
- **Taint Labels**: `CLEAN`, `UNTRUSTED` (network/DB/FS/HTTP/env/args), `PII` (`@sensitive` / `@敏感`), `SECRET` (crypto private keys / HKDF / PBKDF2).
- **Control-Flow Rule**: Validate external inputs via `validate.chars` / `validate.regex` / `sanitize.whitelist` (or `clean(v)`) BEFORE `#if`/`#while`/`#match` (`TAINT_CONTROL_FLOW`).
- **Sink Rule**: Wrap PII in `mask_pii(s, "phone_strict"|"email_domain"|"redact")` before `#print`/network/FS/DB/HTTP return (`TAINT_LEAK` / `TAINT_VIOLATION`). `clean(v)` NEVER clears `PII` or `SECRET`.
- **SQL Rule**: Always use static SQL templates with `?` (SQLite) or `$1` (PostgreSQL) bindings; never concatenate strings into SQL.
"#.to_string()),
        "rt" | "realtime" | "replay" => Ok(r#"# Infal Real-Time, Watch/Failsafe & Replay Guide (`infal primer --topic rt`)

- `#policy: envelope metric <= limit "desc"` (`#底线：安全包络 指标 <= 阈值 "说明"`) — uncatchable hard safety ceiling checked on every VM step / `rt.sense(...)`.
- `#watch "id", when metric > 12.0` (`#监听 "id"，当 指标 > 12.0`) + indented body — soft preemptive reflex (`#policy: envelope` always takes precedence); cancel via `#unwatch "id"` / `#取消监听 "id"`.
- `#failsafe` (`#故障兜底`) + indented body — guaranteed single-shot bounded (2,000 steps / 500ms) emergency teardown on ANY fatal trap (`WATCHDOG_TIMEOUT`, `CONSTITUTION_ENVELOPE_BREACH`, `CONTRACT_VIOLATION`).
- `rt.now_us()`, `rt.wait_period(period_us, last_us)`, `rt.watchdog_arm(ms)`, `rt.watchdog_kick()`, `rt.watchdog_disarm()`.
- **Offline Deterministic Replay**: `infal run <file> --record trace.json` -> `infal replay trace.json --json` reproduces HAL, `rt.now_us`, `rt.wait_period` (zero sleep), and `WATCHDOG_TIMEOUT` bit-identically offline.
"#.to_string()),
        "serve" | "http" => Ok(r#"# Infal Microservice Serving Guide (`infal primer --topic serve`)

- Run: `infal serve <entry> --port 4320 [--tls-self-signed | --tls-cert c.pem --tls-key k.pem]`
- Every exported `#fn foo, public, params(a: str, b: i64), returns Result<T, E>` is exposed at `POST /api/foo` (typed args validated -> HTTP 400 `INVALID_EXPORT_ARGS`).
- `readonly` and `pure` exported functions also accept `GET /api/foo?a=hi&b=1` (mutating endpoints return HTTP 405 on GET).
- Wire JSON: `Ok(v)` -> HTTP 200 `{ok:true, result:v}`, `Err(e)` -> HTTP 400 `{ok:false, error:e}`, PII/SECRET return -> HTTP 403 `TAINT_VIOLATION`.
- Introspection: `GET /_infal/health`, `GET /_infal/schema.md`, `GET /_infal/audit`, `GET /metrics` (Prometheus), `GET /_stream` (SSE), `POST /api/<fn>/_batch`.
"#.to_string()),
        "cli" => Ok(r#"# Infal AI Agent CLI Workflow (`infal primer --topic cli`)

1. `infal primer --core --lang <en|zh|ja|es>` / `--module std.net` / `infal describe map.get` / `infal spec --nl --json`
2. `infal context <file> --function <fn> --md` / `infal impact <file> --function <fn> --json`
3. `infal check <file> --no-ai --json` (static types + effects + definite-return + charter + symbolic proof + `verificationScope`)
4. `infal test <file> --json` (unit + property fuzz tests)
5. `infal progress <file> --json` / `infal review <file> --md` / `infal mutate <file> --json`
6. `infal verify-patch <file> --patch p.json [--apply] [--diff-last]`
7. `infal run <file> [--record trace.json]` / `infal replay trace.json --json` / `infal profile <file> --md`
8. `infal charter lock|check|approve|brief` / `infal pack <file> --sign-key pub.key -o app`
"#.to_string()),
        other => Err(format!(
            "Unknown primer topic '{}'. Available topics: core, nl, traits, charter, concurrency, taint, rt, serve, cli.",
            other
        )),
    }
}

pub fn primer_list_markdown() -> String {
    let mut md = String::from("# Infal On-Demand Primer & Spec Index\n\n");
    md.push_str("## Topics (`infal primer --topic <name>` / `infal primer --core --lang <zh|en|ja|es>`)\n\n");
    md.push_str("- `core` (quality-first Full-Sentence `.infal` Golden Primer with worked example & top-8 AI rules: `infal primer --core --lang zh|en|ja|es`)\n");
    md.push_str("- `nl`: Full-Sentence Controlled Natural-Language (`.infal`) syntax, qualifiers, concurrency aliases & fail-closed rules (`infal spec --nl`)\n");
    md.push_str("- `traits`: Traits, supertraits, impls, UFCS & vtable dispatch\n");
    md.push_str("- `charter`: `req`/`forbid`/`decision`, Anti-Trivial-Test & Ed25519 Anti-Ratchet locks\n");
    md.push_str("- `concurrency`: Colorless M:N virtual threads, structured tasks, cancellation, `defer` vs `failsafe`, handle quotas & replay bounds\n");
    md.push_str("- `taint`: Capability policies, taint labels, control-flow non-interference & SQL safety\n");
    md.push_str("- `rt`: `policy envelope`, `watch`, `failsafe`, watchdog & deterministic replay\n");
    md.push_str("- `serve`: Async Tokio + TLS 1.3 HTTP microservice routing, validation & wire JSON\n");
    md.push_str("- `cli`: End-to-end AI agent verification & profiling command loop\n");
    md.push_str("- `python` (`--lang py`): **Optional Legacy Python 3 Migration Bridge (`.py` -> `SafeIR`)** — types, `@dataclass`, `policy(...)`, taint, mocks, JIT & fail-closed boundaries\n\n");
    md.push_str("## Modules (`infal primer --module <name>` or `infal describe <name>`)\n\n| Module | Symbols |\n|---|---|\n");
    for (ns, cnt) in available_namespaces() {
        md.push_str(&format!("| `{}` | {} |\n", ns, cnt));
    }
    md.push_str("\n## Machine-Readable Specs\n- `infal spec --json` | `--nl [--json]` | `--ebnf` | `--stdlib` | `--errors` | `--concurrency`\n- `infal describe <symbol> [--json]`\n- `infal suggest <file> --line L --col C [--json]`\n- `infal caps <discover|describe|audit> [arg] [--json]`\n");
    md
}

/// NanoLang-style 3-way capability & permission audit comparing:
///   1. `inferredCaps` actually reached in compiled `.ibc`
///   2. `declaredPolicies` granted in source / host `PolicyCap`
///   3. `overPrivilegedPolicies` (unused excess grants) and `missingPolicies` (required grants absent)
pub fn build_permission_audit_json(
    required_caps: &[String],
    policy: &crate::types::PolicyCap,
) -> JsonValue {
    use std::collections::BTreeSet;

    let mut inferred_caps: BTreeSet<String> = BTreeSet::new();
    let mut required_classes: BTreeSet<&'static str> = BTreeSet::new();

    for cap in required_caps {
        inferred_caps.insert(cap.clone());
        let mut matched_spec = false;
        for spec in ALL_SYMBOL_SPECS {
            if spec.symbol == cap.as_str() {
                matched_spec = true;
                for part in spec.required_policy.split(',') {
                    match part.trim() {
                        "allow_fs" => { required_classes.insert("allow_fs"); }
                        "allow_domain" => { required_classes.insert("allow_domain"); }
                        "allow_listen" => { required_classes.insert("allow_listen"); }
                        "allow_table" => { required_classes.insert("allow_table"); }
                        "allow_proc" => { required_classes.insert("allow_proc"); }
                        "allow_env" => { required_classes.insert("allow_env"); }
                        "allow_ffi" => { required_classes.insert("allow_ffi"); }
                        "allow_wasm" => { required_classes.insert("allow_wasm"); }
                        "allow_redis_prefix" => { required_classes.insert("allow_redis_prefix"); }
                        _ => {}
                    }
                }
                break;
            }
        }
        if !matched_spec {
            if cap.starts_with("fs.") {
                required_classes.insert("allow_fs");
            } else if cap.starts_with("net.listen")
                || cap.starts_with("net.tls_listen")
                || cap.starts_with("net.udp_bind")
                || cap.starts_with("net.ipc_listen")
            {
                required_classes.insert("allow_listen");
            } else if cap.starts_with("net.") || cap.starts_with("http.get") || cap.starts_with("http.post") || cap.starts_with("pg.connect") || cap.starts_with("redis.connect") {
                required_classes.insert("allow_domain");
            } else if cap.starts_with("db.") || cap.starts_with("pg.query") || cap.starts_with("pg.exec") {
                required_classes.insert("allow_table");
            } else if cap == "proc.exec" || cap == "proc.spawn" {
                required_classes.insert("allow_proc");
            } else if cap == "proc.env" {
                required_classes.insert("allow_env");
            } else if cap.starts_with("ffi.") {
                required_classes.insert("allow_ffi");
            } else if cap.starts_with("wasm.") {
                required_classes.insert("allow_wasm");
            } else if cap.starts_with("redis.") {
                required_classes.insert("allow_redis_prefix");
            }
        }
    }

    let policy_entries: &[(&'static str, Vec<String>)] = &[
        ("allow_fs", policy.allowed_fs_roots.clone()),
        ("allow_domain", policy.allowed_domains.clone()),
        ("allow_listen", policy.allowed_listen.clone()),
        ("allow_table", policy.allowed_tables.clone()),
        ("allow_proc", policy.allowed_procs.clone()),
        ("allow_env", policy.allowed_env_keys.clone()),
        ("allow_ffi", policy.allowed_ffi.clone()),
        ("allow_wasm", policy.allowed_wasm.clone()),
        ("allow_redis_prefix", policy.allowed_redis_prefixes.clone()),
    ];

    let mut declared_map = Vec::new();
    let mut over_privileged = Vec::new();
    let mut missing = Vec::new();

    for (cls, grants) in policy_entries {
        if !grants.is_empty() {
            declared_map.push((
                (*cls).to_string(),
                JsonValue::Array(grants.iter().cloned().map(JsonValue::String).collect()),
            ));
            if !required_classes.contains(cls) {
                over_privileged.push(JsonValue::Object(vec![
                    ("policyClass".to_string(), JsonValue::String((*cls).to_string())),
                    (
                        "unusedGrants".to_string(),
                        JsonValue::Array(grants.iter().cloned().map(JsonValue::String).collect()),
                    ),
                    (
                        "reason".to_string(),
                        JsonValue::String(format!(
                            "Declared '{}' grant(s), but no reachable capability in this program requires '{}'.",
                            cls, cls
                        )),
                    ),
                ]));
            }
        } else if required_classes.contains(cls) {
            // Note: `allow_table` is optional in SQLite (empty = all non-system tables allowed),
            // whereas `allow_domain`/`allow_listen`/`allow_proc`/`allow_env`/`allow_ffi`/`allow_fs`
            // are strict deny-by-default gates.
            if *cls != "allow_table" {
                missing.push(JsonValue::Object(vec![
                    ("policyClass".to_string(), JsonValue::String((*cls).to_string())),
                    (
                        "reason".to_string(),
                        JsonValue::String(format!(
                            "Program invokes capability requiring '{}', which is not declared in policy.",
                            cls
                        )),
                    ),
                ]));
            }
        }
    }

    let least_privilege = over_privileged.is_empty() && missing.is_empty();
    JsonValue::Object(vec![
        ("leastPrivilege".to_string(), JsonValue::Bool(least_privilege)),
        (
            "inferredCaps".to_string(),
            JsonValue::Array(inferred_caps.into_iter().map(JsonValue::String).collect()),
        ),
        (
            "requiredPolicyClasses".to_string(),
            JsonValue::Array(
                required_classes
                    .into_iter()
                    .map(|s| JsonValue::String(s.to_string()))
                    .collect(),
            ),
        ),
        ("declaredPolicies".to_string(), JsonValue::Object(declared_map)),
        ("overPrivilegedPolicies".to_string(), JsonValue::Array(over_privileged)),
        ("missingPolicies".to_string(), JsonValue::Array(missing)),
    ])
}

/// Returns true if `cap` interacts with an external boundary (filesystem, network, SQLite/DB,
/// subprocess, FFI, hardware, persistent store/idempotency ledger) rather than pure in-memory math.
pub fn is_external_boundary_cap(cap: &str) -> bool {
    cap.starts_with("http.")
        || cap.starts_with("net.")
        || cap.starts_with("ws.")
        || cap.starts_with("fs.")
        || cap.starts_with("db.")
        || cap.starts_with("pg.")
        || cap.starts_with("mysql.")
        || cap.starts_with("redis.")
        || cap.starts_with("proc.")
        || cap.starts_with("ffi.")
        || cap.starts_with("wasm.")
        || cap.starts_with("mcp.")
        || cap.starts_with("gpio.")
        || cap.starts_with("serial.")
        || cap.starts_with("robot.")
        || cap.starts_with("tx.")
        || cap.starts_with("store.")
}

/// Unified 9-dimension verification input shared across `infal check`, `infal test`,
/// `infal verify-patch`, and MCP `infal_verify_source` / `infal_run_specs`.
#[derive(Debug, Clone)]
pub struct VerificationMatrixInput {
    /// "passed" | "failed"
    pub syntax_status: String,
    pub syntax_detail: String,
    /// "passed" | "failed" | "not_run"
    pub types_status: String,
    pub types_detail: String,
    /// "passed" | "warning" | "failed" | "not_run"
    pub permissions_status: String,
    pub permissions_detail: String,
    /// "proved" | "partially_proved" | "failed" | "not_run"
    pub static_safety_status: String,
    pub static_safety_detail: String,
    /// "exhaustively_proved" | "sampled_passed" | "counterexample_found" | "not_run" | "none"
    pub contracts_status: String,
    pub contracts_detail: String,
    /// "passed" | "failed" | "no_tests" | "not_run"
    pub business_rules_status: String,
    pub business_rules_detail: String,
    /// "passed" | "failed" | "not_run" (baseline AST/proof/governance regression diff)
    pub historical_regression_status: String,
    pub historical_regression_detail: String,
    /// "passed" | "failed" | "not_run" (signed --lock frozen acceptance replay; strictly independent of ordinary tests & lockless baseline diff)
    pub frozen_acceptance_status: String,
    pub frozen_acceptance_detail: String,
    /// "passed" | "mocked_only" | "failed" | "not_run" | "not_required"
    pub external_boundary_status: String,
    pub external_boundary_detail: String,
    /// "passed" | "incomplete" | "not_run" | "not_required"
    /// Tracks whether tests cover external I/O failure/timeout/duplicate paths (opt-in blocker via `--require-checks external_failure_coverage`).
    pub external_failure_coverage_status: String,
    pub external_failure_coverage_detail: String,
    /// Effective step budget & provenance (`"cli_override" | "explicit_policy" | "default_test_2m" | "default_run_20k" | "static_only"`)
    pub effective_step_budget: Option<u64>,
    pub budget_source: Option<String>,
    /// Required checks requested via `--require-checks` (lowercase names).
    pub required_checks: Vec<String>,
}

impl Default for VerificationMatrixInput {
    fn default() -> Self {
        Self {
            syntax_status: "not_run".to_string(),
            syntax_detail: String::new(),
            types_status: "not_run".to_string(),
            types_detail: String::new(),
            permissions_status: "not_run".to_string(),
            permissions_detail: String::new(),
            static_safety_status: "not_run".to_string(),
            static_safety_detail: String::new(),
            contracts_status: "not_run".to_string(),
            contracts_detail: String::new(),
            business_rules_status: "not_run".to_string(),
            business_rules_detail: String::new(),
            historical_regression_status: "not_run".to_string(),
            historical_regression_detail: String::new(),
            frozen_acceptance_status: "not_run".to_string(),
            frozen_acceptance_detail: String::new(),
            external_boundary_status: "not_run".to_string(),
            external_boundary_detail: String::new(),
            external_failure_coverage_status: "not_required".to_string(),
            external_failure_coverage_detail: "No external I/O failure scenarios required".to_string(),
            effective_step_budget: None,
            budget_source: None,
            required_checks: Vec::new(),
        }
    }
}

/// Builds the standardized 9-dimension `verificationMatrix` JSON object along with
/// `(overall_verdict, missing_required_checks)`.
///
/// The 9 dimensions are:
/// 1. `syntax`
/// 2. `types`
/// 3. `permissions`
/// 4. `staticSafety`
/// 5. `contracts`
/// 6. `businessRules`
/// 7. `historicalRegression`
/// 8. `externalBoundary`
/// 9. `unverifiedAreas`
pub fn build_verification_matrix_json(
    input: &VerificationMatrixInput,
) -> (JsonValue, String, Vec<String>) {
    let dim = |status: &str, detail: &str| -> JsonValue {
        JsonValue::Object(vec![
            ("status".to_string(), JsonValue::String(status.to_string())),
            ("detail".to_string(), JsonValue::String(detail.to_string())),
        ])
    };

    let mut unverified_areas: Vec<String> = Vec::new();
    if input.types_status == "not_run" {
        unverified_areas.push("types: not_run".to_string());
    }
    if input.permissions_status == "not_run" {
        unverified_areas.push("permissions: not_run".to_string());
    } else if input.permissions_status == "warning" {
        unverified_areas.push("permissions: least_privilege_warning".to_string());
    }
    if input.static_safety_status == "not_run" {
        unverified_areas.push("staticSafety: not_run".to_string());
    } else if input.static_safety_status == "partially_proved" {
        unverified_areas.push("staticSafety: partially_proved (bounded symbolic paths uncovered or budget capped)".to_string());
    }
    if input.contracts_status == "not_run" {
        unverified_areas.push("contracts: not_run".to_string());
    } else if input.contracts_status == "sampled_passed" {
        unverified_areas.push("contracts: sampled_only (not exhaustively proved over unbounded domain)".to_string());
    }
    if input.business_rules_status == "not_run" {
        unverified_areas.push(
            "businessRules: not_run (static check proves safety only, not business correctness; run infal test or infal verify-patch)".to_string(),
        );
    } else if input.business_rules_status == "no_tests" {
        unverified_areas.push("businessRules: no_tests (zero #测试/test specs present)".to_string());
    }
    if input.historical_regression_status == "not_run" {
        unverified_areas.push(
            "historicalRegression: not_run (no historical baseline regression comparison executed)".to_string(),
        );
    }
    if input.frozen_acceptance_status == "not_run" {
        unverified_areas.push(
            "frozenAcceptance: not_run (no signed --lock frozen acceptance suite replayed)".to_string(),
        );
    }
    if input.external_boundary_status == "not_run" {
        unverified_areas.push(
            "externalBoundary: not_run (external I/O capabilities declared but not executed)".to_string(),
        );
    } else if input.external_boundary_status == "mocked_only" {
        unverified_areas.push(
            "externalBoundary: mocked_only (exercised via mock_cap only, not live external I/O)".to_string(),
        );
    }

    let any_failed = input.syntax_status == "failed"
        || input.types_status == "failed"
        || input.permissions_status == "failed"
        || input.static_safety_status == "failed"
        || input.contracts_status == "counterexample_found"
        || input.business_rules_status == "failed"
        || input.historical_regression_status == "failed"
        || input.frozen_acceptance_status == "failed"
        || input.external_boundary_status == "failed";

    let mut missing_required: Vec<String> = Vec::new();
    for raw_req in &input.required_checks {
        let req = raw_req.trim().to_ascii_lowercase();
        if req.is_empty() {
            continue;
        }
        let ok = match req.as_str() {
            "syntax" => input.syntax_status == "passed",
            "types" | "type" => input.types_status == "passed",
            "permissions" | "permission" | "caps" => input.permissions_status == "passed",
            "static_safety" | "static" | "proof" | "strict_proof" => {
                input.static_safety_status == "proved"
            }
            "contracts" | "contract" => {
                input.contracts_status == "exhaustively_proved"
                    || input.contracts_status == "sampled_passed"
            }
            "contracts_exhaustive" => input.contracts_status == "exhaustively_proved",
            "tests" | "test" | "business_rules" | "business" => {
                input.business_rules_status == "passed"
            }
            "historical_regression" | "regression" => {
                input.historical_regression_status == "passed"
            }
            "frozen_regression" | "frozen_acceptance" | "charter" => {
                input.frozen_acceptance_status == "passed"
            }
            "external" | "external_boundary" => {
                input.external_boundary_status == "passed"
                    || input.external_boundary_status == "not_required"
            }
            "external_mocked" => {
                input.external_boundary_status == "passed"
                    || input.external_boundary_status == "mocked_only"
                    || input.external_boundary_status == "not_required"
            }
            "external_failure_coverage" | "failure_coverage" => {
                input.external_failure_coverage_status == "passed"
                    || input.external_failure_coverage_status == "not_required"
            }
            _ => false,
        };
        if !ok {
            missing_required.push(req);
        }
    }

    let overall_verdict = if any_failed {
        "REJECTED"
    } else if !missing_required.is_empty() {
        "UNVERIFIED"
    } else if !unverified_areas.is_empty() {
        "PARTIALLY_VERIFIED"
    } else {
        "VERIFIED"
    }
    .to_string();

    let mut fields = vec![
        ("schemaVersion".to_string(), JsonValue::String("infal.verification_matrix.v1".to_string())),
        ("overallVerdict".to_string(), JsonValue::String(overall_verdict.clone())),
        ("syntax".to_string(), dim(&input.syntax_status, &input.syntax_detail)),
        ("types".to_string(), dim(&input.types_status, &input.types_detail)),
        ("permissions".to_string(), dim(&input.permissions_status, &input.permissions_detail)),
        ("staticSafety".to_string(), dim(&input.static_safety_status, &input.static_safety_detail)),
        ("contracts".to_string(), dim(&input.contracts_status, &input.contracts_detail)),
        ("businessRules".to_string(), dim(&input.business_rules_status, &input.business_rules_detail)),
        (
            "historicalRegression".to_string(),
            dim(&input.historical_regression_status, &input.historical_regression_detail),
        ),
        (
            "frozenAcceptance".to_string(),
            dim(&input.frozen_acceptance_status, &input.frozen_acceptance_detail),
        ),
        (
            "externalBoundary".to_string(),
            dim(&input.external_boundary_status, &input.external_boundary_detail),
        ),
        (
            "externalFailureCoverage".to_string(),
            dim(
                &input.external_failure_coverage_status,
                &input.external_failure_coverage_detail,
            ),
        ),
        (
            "unverifiedAreas".to_string(),
            JsonValue::Array(unverified_areas.into_iter().map(JsonValue::String).collect()),
        ),
    ];
    if let Some(budget) = input.effective_step_budget {
        fields.push(("effectiveStepBudget".to_string(), JsonValue::Int(budget as i64)));
    }
    if let Some(ref src) = input.budget_source {
        fields.push(("budgetSource".to_string(), JsonValue::String(src.clone())));
    }
    if !input.required_checks.is_empty() {
        fields.push((
            "requiredChecks".to_string(),
            JsonValue::Array(
                input
                    .required_checks
                    .iter()
                    .map(|s| JsonValue::String(s.clone()))
                    .collect(),
            ),
        ));
        fields.push((
            "missingRequiredChecks".to_string(),
            JsonValue::Array(
                missing_required
                    .iter()
                    .map(|s| JsonValue::String(s.clone()))
                    .collect(),
            ),
        ));
    }

    (JsonValue::Object(fields), overall_verdict, missing_required)
}
