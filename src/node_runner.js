const fs = require("fs");

function encode(v) {
  if (typeof v === "number") return { $n: String(v) };
  if (Array.isArray(v)) return v.map(encode);
  if (v !== null && typeof v === "object") {
    const out = {};
    for (const k of Object.keys(v)) out[k] = encode(v[k]);
    return out;
  }
  return v;
}

const paths = fs.readFileSync(0, "utf8").split("\n").filter(Boolean);
for (const p of paths) {
  let res;
  try {
    const text = fs.readFileSync(p).toString("utf8");
    res = { status: "ACCEPT", value: encode(JSON.parse(text)) };
  } catch (e) {
    res = { status: "REJECT", error: e.name };
  }
  console.log(JSON.stringify(res));
}