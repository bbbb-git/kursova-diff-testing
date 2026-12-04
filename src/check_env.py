import sys, subprocess, json, simplejson, orjson, ujson, rapidjson
from importlib.metadata import version

print("Python:", sys.version.split()[0])
for name in ["simplejson", "orjson", "ujson", "python-rapidjson"]:
    print(f"{name}: {version(name)}")
node = subprocess.run(["node", "--version"], capture_output=True, text=True)
print("Node.js:", node.stdout.strip())

test = '{"hello": "world"}'
parsers = {"json": json.loads, "simplejson": simplejson.loads, "orjson": orjson.loads,
           "ujson": ujson.loads, "rapidjson": rapidjson.loads}
for name, parse in parsers.items():
    print(f"{name:11} -> {parse(test)}")
js = subprocess.run(["node", "-e", "console.log(JSON.parse(require('fs').readFileSync(0,'utf8')))"],
                    input=test, capture_output=True, text=True)
print(f"{'node':11} -> {js.stdout.strip()}")
print("\nПрацює")
