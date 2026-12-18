// Zero-dependency RFC 8259 JSON parser & compact serializer with insertion-order-preserving Objects.
// Preserving exact key order ensures `sha256_hex(val.to_compact_json().as_bytes())` matches
// Node.js `sha256Json(data)` (`JSON.stringify`) byte-for-byte for cross-VM `.pbc` proof verification!

use std::sync::Arc;

#[derive(Debug, Clone)]
pub enum JsonValue {
    Null,
    Bool(bool),
    Int(i64),
    Number(f64),
    String(String),
    Bytes(Arc<[u8]>),
    Array(Vec<JsonValue>),
    Object(Vec<(String, JsonValue)>),
    Struct(Box<(String, Vec<(String, JsonValue)>)>),
}

const _: () = assert!(std::mem::size_of::<JsonValue>() <= 32);

/// Exact mathematical comparison between `i64` and IEEE-754 `f64`
/// (preserves full 64-bit integer precision above 2^53; returns `None` if `f` is `NaN`).
pub fn cmp_i64_f64(i: i64, f: f64) -> Option<std::cmp::Ordering> {
    use std::cmp::Ordering;
    if f.is_nan() {
        return None;
    }
    const MIN_I64_F64: f64 = -9223372036854775808.0; // -2^63 (exact in f64)
    const MAX_I64_PLUS1_F64: f64 = 9223372036854775808.0; // +2^63 (exact in f64)
    if f < MIN_I64_F64 {
        return Some(Ordering::Greater);
    }
    if f == MIN_I64_F64 {
        return Some(i.cmp(&i64::MIN));
    }
    if f >= MAX_I64_PLUS1_F64 {
        return Some(Ordering::Less);
    }
    let trunc = f.trunc();
    let fi = trunc as i64;
    match i.cmp(&fi) {
        Ordering::Equal => {
            let frac = f - trunc;
            if frac > 0.0 {
                Some(Ordering::Less)
            } else if frac < 0.0 {
                Some(Ordering::Greater)
            } else {
                Some(Ordering::Equal)
            }
        }
        ord => Some(ord),
    }
}

/// Exact total ordering between `i64` and `f64` (consistent with `f64::total_cmp` for NaN).
pub fn cmp_i64_f64_total(i: i64, f: f64) -> std::cmp::Ordering {
    cmp_i64_f64(i, f).unwrap_or_else(|| {
        if f.is_sign_negative() {
            std::cmp::Ordering::Greater
        } else {
            std::cmp::Ordering::Less
        }
    })
}

impl PartialEq for JsonValue {
    fn eq(&self, other: &Self) -> bool {
        match (self, other) {
            (JsonValue::Null, JsonValue::Null) => true,
            (JsonValue::Bool(a), JsonValue::Bool(b)) => a == b,
            (JsonValue::Int(a), JsonValue::Int(b)) => a == b,
            (JsonValue::Number(a), JsonValue::Number(b)) => a == b,
            (JsonValue::Int(a), JsonValue::Number(b))
            | (JsonValue::Number(b), JsonValue::Int(a)) => {
                cmp_i64_f64(*a, *b) == Some(std::cmp::Ordering::Equal)
            }
            (JsonValue::String(a), JsonValue::String(b)) => a == b,
            (JsonValue::Bytes(a), JsonValue::Bytes(b)) => a == b,
            (JsonValue::Array(a), JsonValue::Array(b)) => a == b,
            (JsonValue::Object(a), JsonValue::Object(b)) => a == b,
            (JsonValue::Struct(sa), JsonValue::Struct(sb)) => sa.0 == sb.0 && sa.1 == sb.1,
            (JsonValue::Struct(sa), JsonValue::Object(b))
            | (JsonValue::Object(b), JsonValue::Struct(sa)) => &sa.1 == b,
            _ => false,
        }
    }
}

impl JsonValue {
    pub fn as_str(&self) -> Option<&str> {
        match self {
            JsonValue::String(s) => Some(s.as_str()),
            _ => None,
        }
    }

    pub fn as_f64(&self) -> Option<f64> {
        match self {
            JsonValue::Int(n) => Some(*n as f64),
            JsonValue::Number(n) => Some(*n),
            _ => None,
        }
    }

    pub fn as_i64(&self) -> Option<i64> {
        match self {
            JsonValue::Int(n) => Some(*n),
            JsonValue::Number(n) if n.is_finite() && n.fract() == 0.0 => Some(*n as i64),
            _ => None,
        }
    }

    pub fn as_u64(&self) -> Option<u64> {
        match self {
            JsonValue::Int(n) if *n >= 0 => Some(*n as u64),
            JsonValue::Number(n) if n.is_finite() && *n >= 0.0 && n.fract() == 0.0 => Some(*n as u64),
            _ => None,
        }
    }

    pub fn as_bytes(&self) -> Option<&[u8]> {
        match self {
            JsonValue::Bytes(b) => Some(b.as_ref()),
            _ => None,
        }
    }

    pub fn as_bool(&self) -> Option<bool> {
        match self {
            JsonValue::Bool(b) => Some(*b),
            _ => None,
        }
    }

    pub fn as_array(&self) -> Option<&Vec<JsonValue>> {
        match self {
            JsonValue::Array(a) => Some(a),
            _ => None,
        }
    }

    #[inline]
    pub fn struct_val(name: String, fields: Vec<(String, JsonValue)>) -> Self {
        JsonValue::Struct(Box::new((name, fields)))
    }

    pub fn as_object(&self) -> Option<&Vec<(String, JsonValue)>> {
        match self {
            JsonValue::Object(o) => Some(o),
            JsonValue::Struct(s) => Some(&s.1),
            _ => None,
        }
    }

    pub fn as_object_mut(&mut self) -> Option<&mut Vec<(String, JsonValue)>> {
        match self {
            JsonValue::Object(o) => Some(o),
            JsonValue::Struct(s) => Some(&mut s.1),
            _ => None,
        }
    }

    pub fn runtime_type_name(&self) -> &str {
        match self {
            JsonValue::Struct(s) => s.0.as_str(),
            JsonValue::Object(entries) => {
                if let Some((_, JsonValue::String(adt))) =
                    entries.iter().find(|(k, _)| k == "__pons_adt")
                {
                    adt.as_str()
                } else if entries.iter().any(|(k, _)| k == "__pons_bytes") {
                    "bytes"
                } else if entries.iter().any(|(k, _)| k == "__pons_closure") {
                    "fn"
                } else {
                    "Map"
                }
            }
            JsonValue::Int(_) => "i64",
            JsonValue::Number(_) => "f64",
            JsonValue::String(_) => "str",
            JsonValue::Bool(_) => "bool",
            JsonValue::Bytes(_) => "bytes",
            JsonValue::Array(_) => "List",
            JsonValue::Null => "null",
        }
    }

    pub fn get(&self, key: &str) -> Option<&JsonValue> {
        self.as_object()
            .and_then(|entries| entries.iter().find(|(k, _)| k == key).map(|(_, v)| v))
    }

    pub fn set_field(&mut self, key: String, val: JsonValue) {
        if let Some(entries) = self.as_object_mut() {
            if let Some((_, existing)) = entries.iter_mut().find(|(k, _)| k == &key) {
                *existing = val;
            } else {
                entries.push((key, val));
            }
        }
    }

    pub fn format_for_print(&self) -> String {
        match self {
            JsonValue::Null => "空".to_string(),
            JsonValue::Bool(b) => b.to_string(),
            JsonValue::Int(n) => n.to_string(),
            JsonValue::Number(n) => format_js_number(*n),
            JsonValue::String(s) => s.clone(),
            JsonValue::Bytes(_)
            | JsonValue::Array(_)
            | JsonValue::Object(_)
            | JsonValue::Struct(_) => self.to_compact_json(),
        }
    }

    fn estimate_compact_len(&self, depth: usize) -> usize {
        match self {
            JsonValue::Null => 4,
            JsonValue::Bool(b) => if *b { 4 } else { 5 },
            JsonValue::Int(_) => 8,
            JsonValue::Number(_) => 12,
            JsonValue::String(s) => s.len() + 2,
            JsonValue::Bytes(b) => b.len().saturating_mul(2) + 22,
            JsonValue::Array(arr) => {
                if arr.is_empty() {
                    2
                } else if depth >= 3 || arr.len() > 64 {
                    2 + arr.len().saturating_mul(12)
                } else {
                    let mut sum = 2 + arr.len().saturating_sub(1);
                    for item in arr {
                        sum = sum.saturating_add(item.estimate_compact_len(depth + 1));
                    }
                    sum
                }
            }
            JsonValue::Object(entries) => {
                if entries.is_empty() {
                    2
                } else if depth >= 3 || entries.len() > 64 {
                    2 + entries.len().saturating_mul(24)
                } else {
                    let mut sum = 2 + entries.len().saturating_sub(1);
                    for (k, v) in entries {
                        sum = sum
                            .saturating_add(k.len() + 3)
                            .saturating_add(v.estimate_compact_len(depth + 1));
                    }
                    sum
                }
            }
            JsonValue::Struct(s) => {
                let entries = &s.1;
                if entries.is_empty() {
                    2
                } else if depth >= 3 || entries.len() > 64 {
                    2 + entries.len().saturating_mul(24)
                } else {
                    let mut sum = 2 + entries.len().saturating_sub(1);
                    for (k, v) in entries {
                        sum = sum
                            .saturating_add(k.len() + 3)
                            .saturating_add(v.estimate_compact_len(depth + 1));
                    }
                    sum
                }
            }
        }
    }

    pub fn to_compact_json(&self) -> String {
        let mut out = String::with_capacity(self.estimate_compact_len(0).min(16 * 1024 * 1024));
        self.write_compact(&mut out);
        out
    }

    pub fn to_pretty_json(&self, indent: usize) -> String {
        let step = indent.min(8);
        if step == 0 {
            return self.to_compact_json();
        }
        let mut out = String::new();
        self.write_pretty(&mut out, 0, step);
        out
    }

    fn write_pretty(&self, out: &mut String, depth: usize, step: usize) {
        match self {
            JsonValue::Null
            | JsonValue::Bool(_)
            | JsonValue::Int(_)
            | JsonValue::Number(_)
            | JsonValue::String(_)
            | JsonValue::Bytes(_) => self.write_compact(out),
            JsonValue::Array(arr) => {
                if arr.is_empty() {
                    out.push_str("[]");
                    return;
                }
                out.push_str("[\n");
                let child_pad = " ".repeat((depth + 1) * step);
                let close_pad = " ".repeat(depth * step);
                for (i, item) in arr.iter().enumerate() {
                    if i > 0 {
                        out.push_str(",\n");
                    }
                    out.push_str(&child_pad);
                    item.write_pretty(out, depth + 1, step);
                }
                out.push('\n');
                out.push_str(&close_pad);
                out.push(']');
            }
            JsonValue::Object(entries) => {
                if entries.is_empty() {
                    out.push_str("{}");
                    return;
                }
                out.push_str("{\n");
                let child_pad = " ".repeat((depth + 1) * step);
                let close_pad = " ".repeat(depth * step);
                for (i, (k, v)) in entries.iter().enumerate() {
                    if i > 0 {
                        out.push_str(",\n");
                    }
                    out.push_str(&child_pad);
                    write_json_string(k, out);
                    out.push_str(": ");
                    v.write_pretty(out, depth + 1, step);
                }
                out.push('\n');
                out.push_str(&close_pad);
                out.push('}');
            }
            JsonValue::Struct(s) => {
                if s.1.is_empty() {
                    out.push_str("{}");
                    return;
                }
                out.push_str("{\n");
                let child_pad = " ".repeat((depth + 1) * step);
                let close_pad = " ".repeat(depth * step);
                for (i, (k, v)) in s.1.iter().enumerate() {
                    if i > 0 {
                        out.push_str(",\n");
                    }
                    out.push_str(&child_pad);
                    write_json_string(k, out);
                    out.push_str(": ");
                    v.write_pretty(out, depth + 1, step);
                }
                out.push('\n');
                out.push_str(&close_pad);
                out.push('}');
            }
        }
    }

    /// Lossless typed JSON serialization preserving `Int(2)` (`2`) vs `Number(2.0)` (`2.0`).
    /// Used for `.ibc.json` bytecode, incremental cache, proof SHA-256 hashing, state hashes,
    /// and deterministic black-box replay traces so `parse_json` round-trips exact numeric types.
    pub fn to_typed_json(&self) -> String {
        let mut out = String::with_capacity(self.estimate_compact_len(0).min(16 * 1024 * 1024));
        self.write_typed(&mut out);
        out
    }

    fn write_typed(&self, out: &mut String) {
        match self {
            JsonValue::Null => out.push_str("null"),
            JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
            JsonValue::Int(n) => out.push_str(&n.to_string()),
            JsonValue::Number(n) => {
                if n.is_finite() {
                    out.push_str(&format_typed_f64(*n));
                } else {
                    out.push_str("null");
                }
            }
            JsonValue::String(s) => write_json_string(s, out),
            JsonValue::Bytes(raw) => {
                out.push_str("{\"__pons_bytes\":\"");
                const HEX: &[u8; 16] = b"0123456789abcdef";
                for &b in raw.iter() {
                    out.push(HEX[(b >> 4) as usize] as char);
                    out.push(HEX[(b & 0x0f) as usize] as char);
                }
                out.push_str("\"}");
            }
            JsonValue::Array(arr) => {
                out.push('[');
                for (i, item) in arr.iter().enumerate() {
                    if i > 0 {
                        out.push(',');
                    }
                    item.write_typed(out);
                }
                out.push(']');
            }
            JsonValue::Object(entries) => {
                out.push('{');
                for (i, (k, v)) in entries.iter().enumerate() {
                    if i > 0 {
                        out.push(',');
                    }
                    write_json_string(k, out);
                    out.push(':');
                    v.write_typed(out);
                }
                out.push('}');
            }
            JsonValue::Struct(s) => {
                out.push('{');
                for (i, (k, v)) in s.1.iter().enumerate() {
                    if i > 0 {
                        out.push(',');
                    }
                    write_json_string(k, out);
                    out.push(':');
                    v.write_typed(out);
                }
                out.push('}');
            }
        }
    }

    fn write_compact(&self, out: &mut String) {
        match self {
            JsonValue::Null => out.push_str("null"),
            JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
            JsonValue::Int(n) => out.push_str(&n.to_string()),
            JsonValue::Number(n) => {
                if n.is_finite() {
                    out.push_str(&format_js_number(*n));
                } else {
                    out.push_str("null");
                }
            }
            JsonValue::String(s) => write_json_string(s, out),
            JsonValue::Bytes(raw) => {
                out.push_str("{\"__pons_bytes\":\"");
                const HEX: &[u8; 16] = b"0123456789abcdef";
                for &b in raw.iter() {
                    out.push(HEX[(b >> 4) as usize] as char);
                    out.push(HEX[(b & 0x0f) as usize] as char);
                }
                out.push_str("\"}");
            }
            JsonValue::Array(arr) => {
                out.push('[');
                for (i, item) in arr.iter().enumerate() {
                    if i > 0 {
                        out.push(',');
                    }
                    item.write_compact(out);
                }
                out.push(']');
            }
            JsonValue::Object(entries) => {
                out.push('{');
                for (i, (k, v)) in entries.iter().enumerate() {
                    if i > 0 {
                        out.push(',');
                    }
                    write_json_string(k, out);
                    out.push(':');
                    v.write_compact(out);
                }
                out.push('}');
            }
            JsonValue::Struct(s) => {
                out.push('{');
                for (i, (k, v)) in s.1.iter().enumerate() {
                    if i > 0 {
                        out.push(',');
                    }
                    write_json_string(k, out);
                    out.push(':');
                    v.write_compact(out);
                }
                out.push('}');
            }
        }
    }
}

pub fn format_js_number(n: f64) -> String {
    if n == 0.0 {
        return "0".to_string();
    }
    if n.fract() == 0.0 && n.abs() < 9_007_199_254_740_992.0 {
        return format!("{}", n as i64);
    }
    format!("{}", n)
}

/// Format an `f64` as valid RFC 8259 JSON always containing `.` or exponent (`e`/`E`),
/// guaranteeing `parse_json` round-trips it as `JsonValue::Number` (never `JsonValue::Int`).
pub fn format_typed_f64(n: f64) -> String {
    if n == 0.0 {
        return if n.is_sign_negative() {
            "-0.0".to_string()
        } else {
            "0.0".to_string()
        };
    }
    let mut s = format!("{}", n);
    if !s.contains('.') && !s.contains('e') && !s.contains('E') {
        s.push_str(".0");
    }
    s
}

fn write_json_string(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\u{08}' => out.push_str("\\b"),
            '\u{0c}' => out.push_str("\\f"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                use std::fmt::Write;
                let _ = write!(out, "\\u{:04x}", c as u32);
            }
            c => out.push(c),
        }
    }
    out.push('"');
}

const MAX_JSON_DEPTH: usize = 128;

struct JsonParser<'a> {
    src: &'a str,
    bytes: &'a [u8],
    pos: usize,
    depth: usize,
}

impl<'a> JsonParser<'a> {
    fn new(src: &'a str) -> Self {
        Self {
            src,
            bytes: src.as_bytes(),
            pos: 0,
            depth: 0,
        }
    }

    fn skip_ws(&mut self) {
        while self.pos < self.bytes.len() {
            match self.bytes[self.pos] {
                b' ' | b'\t' | b'\r' | b'\n' => self.pos += 1,
                _ => break,
            }
        }
    }

    fn peek(&self) -> Option<u8> {
        self.bytes.get(self.pos).copied()
    }

    fn parse_value(&mut self) -> Result<JsonValue, String> {
        self.skip_ws();
        let b = self
            .peek()
            .ok_or_else(|| "Unexpected end of JSON".to_string())?;
        match b {
            b'n' => self.parse_literal(b"null", JsonValue::Null),
            b't' => self.parse_literal(b"true", JsonValue::Bool(true)),
            b'f' => self.parse_literal(b"false", JsonValue::Bool(false)),
            b'"' => self.parse_string().map(JsonValue::String),
            b'[' => self.parse_array(),
            b'{' => self.parse_object(),
            b'-' | b'0'..=b'9' => self.parse_number(),
            _ => Err(format!(
                "Unexpected JSON byte '{}' at pos {}",
                b as char, self.pos
            )),
        }
    }

    fn parse_literal(&mut self, expected: &[u8], val: JsonValue) -> Result<JsonValue, String> {
        if self.bytes[self.pos..].starts_with(expected) {
            self.pos += expected.len();
            Ok(val)
        } else {
            Err(format!("Invalid JSON literal at pos {}", self.pos))
        }
    }

    fn parse_string(&mut self) -> Result<String, String> {
        if self.peek() != Some(b'"') {
            return Err(format!("Expected '\"' at pos {}", self.pos));
        }
        self.pos += 1;
        // Fast path for unescaped JSON strings (99%+ of real inputs): single scan + single exact allocation!
        let start = self.pos;
        while self.pos < self.bytes.len() {
            let b = self.bytes[self.pos];
            if b == b'"' {
                let s = self.src[start..self.pos].to_string();
                self.pos += 1;
                return Ok(s);
            }
            if b == b'\\' {
                break;
            }
            self.pos += 1;
        }
        if self.pos >= self.bytes.len() {
            return Err("Unterminated JSON string".to_string());
        }
        let mut out = String::with_capacity((self.pos - start) + 16);
        out.push_str(&self.src[start..self.pos]);
        while self.pos < self.bytes.len() {
            let b = self.bytes[self.pos];
            if b == b'"' {
                self.pos += 1;
                return Ok(out);
            }
            if b == b'\\' {
                self.pos += 1;
                let esc = *self
                    .bytes
                    .get(self.pos)
                    .ok_or_else(|| "Unterminated escape".to_string())?;
                self.pos += 1;
                match esc {
                    b'"' => out.push('"'),
                    b'\\' => out.push('\\'),
                    b'/' => out.push('/'),
                    b'b' => out.push('\u{08}'),
                    b'f' => out.push('\u{0c}'),
                    b'n' => out.push('\n'),
                    b'r' => out.push('\r'),
                    b't' => out.push('\t'),
                    b'u' => {
                        let code = self.parse_hex4()?;
                        if (0xD800..=0xDBFF).contains(&code)
                            && self.bytes[self.pos..].starts_with(b"\\u")
                        {
                            self.pos += 2;
                            let low = self.parse_hex4()?;
                            if !(0xDC00..=0xDFFF).contains(&low) {
                                return Err(format!(
                                    "Invalid UTF-16 low surrogate \\u{:04X} after \\u{:04X}",
                                    low, code
                                ));
                            }
                            let combined = 0x10000
                                + (((code as u32 - 0xD800) << 10) | (low as u32 - 0xDC00));
                            if let Some(ch) = char::from_u32(combined) {
                                out.push(ch);
                            }
                        } else if let Some(ch) = char::from_u32(code as u32) {
                            out.push(ch);
                        } else {
                            return Err(format!("Invalid unpaired UTF-16 surrogate \\u{:04X}", code));
                        }
                    }
                    _ => return Err(format!("Invalid escape \\{}", esc as char)),
                }
            } else {
                // O(N) single-pass slice: `self.src` is already valid UTF-8 and both `"` and `\` are ASCII.
                let chunk_start = self.pos;
                while self.pos < self.bytes.len() {
                    let c = self.bytes[self.pos];
                    if c == b'"' || c == b'\\' {
                        break;
                    }
                    if c < 0x20 {
                        return Err(format!("Unescaped control byte 0x{:02X} in JSON string", c));
                    }
                    self.pos += 1;
                }
                out.push_str(&self.src[chunk_start..self.pos]);
            }
        }
        Err("Unterminated JSON string".to_string())
    }

    fn parse_hex4(&mut self) -> Result<u16, String> {
        if self.pos + 4 > self.bytes.len() {
            return Err("Incomplete \\u escape".to_string());
        }
        let hex_str = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4])
            .map_err(|_| "Invalid hex escape".to_string())?;
        self.pos += 4;
        u16::from_str_radix(hex_str, 16).map_err(|_| format!("Invalid hex '{}'", hex_str))
    }

    fn parse_number(&mut self) -> Result<JsonValue, String> {
        let start = self.pos;
        let mut neg = false;
        if self.peek() == Some(b'-') {
            neg = true;
            self.pos += 1;
        }
        let digits_start = self.pos;
        let mut acc: u64 = 0;
        while let Some(b @ b'0'..=b'9') = self.peek() {
            if self.pos - digits_start < 18 {
                acc = acc * 10 + (b - b'0') as u64;
            }
            self.pos += 1;
        }
        let digits_len = self.pos - digits_start;
        let mut is_float = false;
        if self.peek() == Some(b'.') {
            is_float = true;
            self.pos += 1;
            while matches!(self.peek(), Some(b'0'..=b'9')) {
                self.pos += 1;
            }
        }
        if matches!(self.peek(), Some(b'e' | b'E')) {
            is_float = true;
            self.pos += 1;
            if matches!(self.peek(), Some(b'+' | b'-')) {
                self.pos += 1;
            }
            while matches!(self.peek(), Some(b'0'..=b'9')) {
                self.pos += 1;
            }
        }
        if !is_float && digits_len >= 1 && digits_len <= 18 {
            let iv = if neg { -(acc as i64) } else { acc as i64 };
            return Ok(JsonValue::Int(iv));
        }
        let s = &self.src[start..self.pos];
        if !is_float {
            if let Ok(iv) = s.parse::<i64>() {
                return Ok(JsonValue::Int(iv));
            }
        }
        let n: f64 = s
            .parse()
            .map_err(|_| format!("Invalid JSON number '{}'", s))?;
        Ok(JsonValue::Number(n))
    }

    fn parse_array(&mut self) -> Result<JsonValue, String> {
        if self.depth >= MAX_JSON_DEPTH {
            return Err(format!("JSON nesting depth exceeded maximum ({})", MAX_JSON_DEPTH));
        }
        self.depth += 1;
        self.pos += 1; // '['
        self.skip_ws();
        if self.peek() == Some(b']') {
            self.pos += 1;
            self.depth -= 1;
            return Ok(JsonValue::Array(Vec::new()));
        }
        let mut items = Vec::with_capacity(4);
        loop {
            let val = match self.parse_value() {
                Ok(v) => v,
                Err(e) => {
                    self.depth -= 1;
                    return Err(e);
                }
            };
            items.push(val);
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b']') => {
                    self.pos += 1;
                    self.depth -= 1;
                    return Ok(JsonValue::Array(items));
                }
                _ => {
                    self.depth -= 1;
                    return Err(format!("Expected ',' or ']' at pos {}", self.pos));
                }
            }
        }
    }

    fn parse_object(&mut self) -> Result<JsonValue, String> {
        if self.depth >= MAX_JSON_DEPTH {
            return Err(format!("JSON nesting depth exceeded maximum ({})", MAX_JSON_DEPTH));
        }
        self.depth += 1;
        self.pos += 1; // '{'
        self.skip_ws();
        if self.peek() == Some(b'}') {
            self.pos += 1;
            self.depth -= 1;
            return Ok(JsonValue::Object(Vec::new()));
        }
        let mut entries = Vec::with_capacity(4);
        loop {
            self.skip_ws();
            let key = match self.parse_string() {
                Ok(k) => k,
                Err(e) => {
                    self.depth -= 1;
                    return Err(e);
                }
            };
            self.skip_ws();
            if self.peek() != Some(b':') {
                self.depth -= 1;
                return Err(format!("Expected ':' at pos {}", self.pos));
            }
            self.pos += 1;
            let val = match self.parse_value() {
                Ok(v) => v,
                Err(e) => {
                    self.depth -= 1;
                    return Err(e);
                }
            };
            entries.push((key, val));
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b'}') => {
                    self.pos += 1;
                    self.depth -= 1;
                    return Ok(JsonValue::Object(entries));
                }
                _ => {
                    self.depth -= 1;
                    return Err(format!("Expected ',' or '}}' at pos {}", self.pos));
                }
            }
        }
    }
}

pub fn parse_json(src: &str) -> Result<JsonValue, String> {
    let clean = src.strip_prefix('\u{feff}').unwrap_or(src);
    let mut p = JsonParser::new(clean);
    let val = p.parse_value()?;
    p.skip_ws();
    if p.pos != p.bytes.len() {
        return Err(format!("Trailing characters at pos {}", p.pos));
    }
    Ok(val)
}
