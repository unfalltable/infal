// Valid pure deterministic stdlib function registry (174 built-ins) shared by `proof.rs`,
// `infal-vm`, `infal-compiler`, and `spec_catalog.rs`.

pub const PURE_STDLIB_FNS: &[&str] = &[
    // Strings (20)
    "str.len", "str.contains", "str.split", "str.join", "str.replace", "str.replace_first",
    "str.trim", "str.trim_start", "str.trim_end", "str.upper", "str.lower", "str.slice",
    "str.starts_with", "str.ends_with", "str.repeat", "str.pad_left", "str.pad_right",
    "str.index_of", "str.chars", "str.lines",
    // Pure-Rust Bounded Regex & Non-Destructive Validators (6)
    "regex.match", "regex.find_all", "regex.replace",
    "validate.chars", "sanitize.whitelist", "validate.regex",
    // Math & Deterministic PRNG (18)
    "math.abs", "math.floor", "math.ceil", "math.round", "math.min", "math.max",
    "math.pow", "math.sqrt", "math.ln", "math.log10", "math.sin", "math.cos", "math.tan",
    "math.clamp", "math.sign", "math.pi", "math.idiv", "rand.seed",
    // Lists & Collections (19)
    "list.new", "list.len", "list.is_empty", "list.contains", "list.sort", "list.unique", "list.reverse", "list.slice",
    "list.concat", "list.flatten", "list.chunk", "list.zip", "list.index_of", "list.sum",
    "list.avg", "list.min", "list.max", "list.range", "list.join",
    // Sets (8)
    "set.from_list", "set.has", "set.add", "set.remove",
    "set.union", "set.intersect", "set.diff", "set.is_subset",
    // Maps / Dicts (9)
    "map.new", "map.len", "map.keys", "map.values", "map.entries", "map.has", "map.get",
    "map.delete", "map.merge",
    // CSV (RFC-4180) & Pure Lexical Paths (9)
    "csv.parse", "csv.parse_records", "csv.stringify",
    "path.join", "path.basename", "path.dirname", "path.ext", "path.stem", "path.normalize",
    // Crypto, UUID v5, Codecs & Deterministic UTC Time (13)
    "crypto.sha256", "crypto.hmac_sha256", "uuid.v5", "base64.encode", "base64.decode",
    "hex.encode", "hex.decode", "url.encode", "url.decode",
    "time.format_utc", "time.parse_utc", "time.diff_secs", "time.add_secs",
    // Bitwise & Binary Buffer Codec (38)
    "bit.and", "bit.or", "bit.xor", "bit.not", "bit.shl", "bit.shr",
    "bytes.from_utf8", "bytes.to_utf8", "bytes.from_hex", "bytes.to_hex",
    "bytes.from_base64", "bytes.to_base64", "bytes.from_list", "bytes.to_list",
    "bytes.len", "bytes.slice", "bytes.concat", "bytes.get",
    "bytes.read_u16_be", "bytes.read_u32_be", "bytes.read_u16_le", "bytes.read_u32_le",
    "bytes.write_u16_be", "bytes.write_u16_le", "bytes.write_u32_be", "bytes.write_u32_le", "bytes.alloc",
    "bytes.read_i32_le", "bytes.read_i64_le", "bytes.read_f32_le", "bytes.read_f64_le",
    "bytes.read_f32_slice_le", "bytes.read_f64_slice_le",
    "bytes.write_i32_le", "bytes.write_i64_le", "bytes.write_f32_le", "bytes.write_f64_le",
    "bytes.write_f32_slice_le", "bytes.write_f64_slice_le", "bytes.crc32",
    // Generic Polymorphic, JSON & ADTs (18)
    "len", "is_empty", "contains", "type.of", "to.string", "to.int", "to.number", "to.bool",
    "json.parse", "json.stringify", "json.stringify_pretty", "json.get_path",
    "adt.is_ok", "adt.is_err", "adt.is_some", "adt.is_none", "adt.unwrap", "adt.unwrap_or", "adt.tag",
    // Exact 128-bit Decimal Arithmetic (13)
    "dec.new", "dec.parse", "dec.from_cents", "dec.to_cents", "dec.add", "dec.sub",
    "dec.mul", "dec.div", "dec.round", "dec.to_fixed", "dec.abs", "dec.cmp", "dec.to_string",
];

pub fn is_valid_stdlib_fn(name: &str) -> bool {
    matches!(
        name,
        // Strings (20)
        "str.len"
            | "str.contains"
            | "str.split"
            | "str.join"
            | "str.replace"
            | "str.replace_first"
            | "str.trim"
            | "str.trim_start"
            | "str.trim_end"
            | "str.upper"
            | "str.lower"
            | "str.slice"
            | "str.starts_with"
            | "str.ends_with"
            | "str.repeat"
            | "str.pad_left"
            | "str.pad_right"
            | "str.index_of"
            | "str.chars"
            | "str.lines"
            // Pure-Rust Bounded Regex & Non-Destructive Validators (6)
            | "regex.match"
            | "regex.find_all"
            | "regex.replace"
            | "validate.chars"
            | "sanitize.whitelist"
            | "validate.regex"
            // Math & Deterministic PRNG (18)
            | "math.abs"
            | "math.floor"
            | "math.ceil"
            | "math.round"
            | "math.min"
            | "math.max"
            | "math.pow"
            | "math.sqrt"
            | "math.ln"
            | "math.log10"
            | "math.sin"
            | "math.cos"
            | "math.tan"
            | "math.clamp"
            | "math.sign"
            | "math.pi"
            | "math.idiv"
            | "rand.seed"
            // Lists & Collections (19)
            | "list.new"
            | "list.len"
            | "list.is_empty"
            | "list.contains"
            | "list.sort"
            | "list.unique"
            | "list.reverse"
            | "list.slice"
            | "list.concat"
            | "list.flatten"
            | "list.chunk"
            | "list.zip"
            | "list.index_of"
            | "list.sum"
            | "list.avg"
            | "list.min"
            | "list.max"
            | "list.range"
            | "list.join"
            // Sets (8)
            | "set.from_list"
            | "set.has"
            | "set.add"
            | "set.remove"
            | "set.union"
            | "set.intersect"
            | "set.diff"
            | "set.is_subset"
            // Maps / Dicts (9)
            | "map.new"
            | "map.len"
            | "map.keys"
            | "map.values"
            | "map.entries"
            | "map.has"
            | "map.get"
            | "map.delete"
            | "map.merge"
            // CSV (RFC-4180) & Pure Lexical Paths (9)
            | "csv.parse"
            | "csv.parse_records"
            | "csv.stringify"
            | "path.join"
            | "path.basename"
            | "path.dirname"
            | "path.ext"
            | "path.stem"
            | "path.normalize"
            // Crypto, UUID v5, Codecs & Deterministic UTC Time (13)
            | "crypto.sha256"
            | "crypto.hmac_sha256"
            | "uuid.v5"
            | "base64.encode"
            | "base64.decode"
            | "hex.encode"
            | "hex.decode"
            | "url.encode"
            | "url.decode"
            | "time.format_utc"
            | "time.parse_utc"
            | "time.diff_secs"
            | "time.add_secs"
            // Bitwise & Binary Buffer Codec (`std.bytes` & `bit.*`) (38)
            | "bit.and"
            | "bit.or"
            | "bit.xor"
            | "bit.not"
            | "bit.shl"
            | "bit.shr"
            | "bytes.from_utf8"
            | "bytes.to_utf8"
            | "bytes.from_hex"
            | "bytes.to_hex"
            | "bytes.from_base64"
            | "bytes.to_base64"
            | "bytes.from_list"
            | "bytes.to_list"
            | "bytes.len"
            | "bytes.slice"
            | "bytes.concat"
            | "bytes.get"
            | "bytes.read_u16_be"
            | "bytes.read_u32_be"
            | "bytes.read_u16_le"
            | "bytes.read_u32_le"
            | "bytes.write_u16_be"
            | "bytes.write_u16_le"
            | "bytes.write_u32_be"
            | "bytes.write_u32_le"
            | "bytes.alloc"
            | "bytes.read_i32_le"
            | "bytes.read_i64_le"
            | "bytes.read_f32_le"
            | "bytes.read_f64_le"
            | "bytes.read_f32_slice_le"
            | "bytes.read_f64_slice_le"
            | "bytes.write_i32_le"
            | "bytes.write_i64_le"
            | "bytes.write_f32_le"
            | "bytes.write_f64_le"
            | "bytes.write_f32_slice_le"
            | "bytes.write_f64_slice_le"
            | "bytes.crc32"
            // Generic Polymorphic, JSON & ADTs (18)
            | "len"
            | "is_empty"
            | "contains"
            | "type.of"
            | "to.string"
            | "to.int"
            | "to.number"
            | "to.bool"
            | "json.parse"
            | "json.stringify"
            | "json.stringify_pretty"
            | "json.get_path"
            | "adt.is_ok"
            | "adt.is_err"
            | "adt.is_some"
            | "adt.is_none"
            | "adt.unwrap"
            | "adt.unwrap_or"
            | "adt.tag"
            // Exact 128-bit Decimal Arithmetic (`std.decimal`) (13)
            | "dec.new"
            | "dec.parse"
            | "dec.from_cents"
            | "dec.to_cents"
            | "dec.add"
            | "dec.sub"
            | "dec.mul"
            | "dec.div"
            | "dec.round"
            | "dec.to_fixed"
            | "dec.abs"
            | "dec.cmp"
            | "dec.to_string"
    )
}
