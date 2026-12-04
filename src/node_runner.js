const fs = require("fs");

const MAX_DEPTH = 500;

function encode(v, depth = 0) {
  if (depth > MAX_DEPTH) return "<DEEP>";
  if (typeof v === "number") return { $n: String(v) };
  if (Array.isArray(v)) return v.map((x) => encode(x, depth + 1));
  if (v !== null && typeof v === "object") {
    const out = {};
    for (const k of Object.keys(v)) out[k] = encode(v[k], depth + 1);
    return out;
  }
  return v;
}

const paths = fs.readFileSync(0, "utf8").split("\n").filter(Boolean);
for (const p of paths) {
  let res;
  try {
    const text = fs.readFileSync(p).toString("utf8");
    const value = JSON.parse(text);
    res = { status: "ACCEPT", value: encode(value) };
  } catch (e) {
    res = { status: "REJECT", error: e.name };
  }
  console.log(JSON.stringify(res));
}