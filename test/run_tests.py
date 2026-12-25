#!/usr/bin/env python3
"""Runs the script with the CPI Groovy Tester: python3 test/run_tests.py <folder of the unpacked tester>"""
import json, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
TESTER = pathlib.Path(sys.argv[1]).resolve()
(HERE / "empty.txt").touch()
LIBRARY = (HERE.parent / "script" / "ValcobaLogging.groovy").read_text(encoding="utf8")
# Objects such as exceptions cannot be set in the configuration, so the test adds two small functions.
HELPERS = r'''
class FakeHttpException extends Exception {
    FakeHttpException(String m, Throwable c) { super(m, c) }
    int getStatusCode() { 422 }
    String getStatusText() { "Unprocessable" }
    String getResponseBody() { '{"error":"Order 4711 is locked","iban":"CH55-RESPONSE"}' }
}
def Message testHttpError(Message message) {
    def cause = new FakeHttpException("HTTP operation failed: https://host/x?token=abc123secret", null)
    message.setProperty("CamelExceptionCaught", new RuntimeException("Call failed", cause))
    return logException(message)
}
def Message testKeys(Message message) {
    def found = []
    messageLogFactory = [getMessageLog: { m -> [addCustomHeaderProperty: { String k, String v -> found << k + "=" + v }] as Expando }]
    logKeys(message)
    message.setProperty("test.keys", found.join("|"))
    return message
}
def Message testMany(Message message) { 5.times { payload_only(message) }; return message }
'''
work = pathlib.Path(tempfile.mkdtemp())
(work / "script.groovy").write_text(LIBRARY + HELPERS, encoding="utf8")
failed = 0


def run(function, properties, body="order.xml", headers=None):
    out = work / "out"
    shutil.rmtree(out, ignore_errors=True)
    config = {"script": str(work / "script.groovy"), "body": str(HERE / body), "entryMethod": function, "messageLogEnabled": True,
              "headers": headers or {}, "properties": properties, "credentials": {}}
    (work / "config.json").write_text(json.dumps(config))
    result = subprocess.run(["java", "@jvm.options", "-jar", "target/cpi-groovy-tester.jar", "run", "--config", str(work / "config.json"), "--outdir", str(out)],
                            cwd=TESTER, capture_output=True, text=True, encoding="utf8")
    folder = out / "attachments"
    files = sorted(folder.iterdir()) if folder.exists() else []
    return {"ok": result.returncode == 0, "console": result.stdout,
            "output": next((f.read_text(encoding="utf8") for f in out.glob("output.*")), None), "names": [f.name for f in files], "text": "\n".join(f.read_text(encoding="utf8") for f in files),
            "properties": json.loads((out / "properties.json").read_text(encoding="utf8")) if (out / "properties.json").exists() else {}}


def check(name, condition, detail=""):
    global failed
    print(("ok      " if condition else "FAILED  ") + name)
    if not condition:
        failed += 1
        print(str(detail)[-3000:])


ON = {"log.EnableLogging": "TRUE"}
functions = re.findall(r"^def Message (\w+)", LIBRARY, re.M)
for f in [f for f in functions if f != "select_attachment"]:
    r = run(f, ON)
    check(f"{f} runs without error", r["ok"] and "log.error" not in r["properties"], r)

for level, expected in {None: 0, "FALSE": 0, "ERROR": 0, "INFO": 0, "DEBUG": 1, "TRUE": 1, "nonsense": 0}.items():
    r = run("payload_only", {"log.EnableLogging": level} if level else {})
    check(f"DEBUG entry at level {level}: {expected}", len(r["names"]) == expected, r)

r = run("logExceptionMessage", {"log.EnableLogging": "ERROR"})
check("ERROR entry at level ERROR", len(r["names"]) == 1, r)
check("until: past day stops payloads", not run("payload_source", {**ON, "log.until": "2020-01-01"})["names"])
check("until: future day keeps payloads", run("payload_source", {**ON, "log.until": "2999-01-01"})["names"])
check("until: errors are still written", run("logException", {**ON, "log.until": "2020-01-01"})["names"])
r = run("payload_source", {**ON, "log.until": "31.01.2027"})
check("until: unreadable date stops payloads", not r["names"] and "log.until" in r["properties"].get("log.error", ""), r)

r = run("payload_source", {**ON, "dbPassword": "open-1", "url": "https://h/x?api_key=open-2&a=1", "text": "Authorization: Basic b3Blbi0zOng="}, headers={"Authorization": "Bearer open-4", "Other": "visible"})
check("secrets are hidden", not re.search(r"open-\d|b3Blbi", r["text"]) and "visible" in r["text"] and "a=1" in r["text"], r)

r = run("payload_source", {**ON, "zeta": "1", "alpha": "2", "SAP_MonitoringStateProperties": "noise"}, headers={"scriptFile": "noise"})
check("internal values are left out, the rest is sorted", "noise" not in r["text"] and 0 < r["text"].find("property.alpha") < r["text"].find("property.zeta"), r)
r = run("payload_source", ON, "empty.txt")
check("empty payload is marked", "[empty]" in r["text"], r)

MASK = {**ON, "log.maskFields": "IBAN, salary"}
r = run("payload_source", {**MASK, "copy": "<a><iban>CH66-PROPERTY</iban></a>", "iban": "CH77-NAME"})
check("mask: XML", not re.search(r"CH\d\d|9999", r["text"]) and "4711" in r["text"] and "ACME &amp; Co" in r["text"], r)
r = run("payload_only", MASK, "order.json")
check("mask: JSON", not re.search(r"CH\d\d|8888", r["text"]) and "4712" in r["text"], r)
r = run("payload_only", MASK, "order.csv")
check("mask: other formats are left out", "CH44" not in r["text"] and "not logged" in r["text"], r)
r = run("payload_only", ON, "order.csv")
check("without mask: CSV is written", "CH44" in r["text"], r)

r = run("testHttpError", {"log.EnableLogging": "ERROR", "log.maskFields": "iban"})
check("HTTP error with status and answer", all(s in r["text"] for s in ["Status: 422 Unprocessable", "Order 4711 is locked", "Caused by:", "Stack trace"]), r)
check("HTTP error without secrets", not re.search("abc123secret|CH55", r["text"]), r)

keys = {"log.keys": "OrderNo=/Order/Header/Id; Sku=/Order/Item/Sku; Customer=header.CustomerId; Type=property.docType; Missing=/Order/Nothing; IBAN=/Order/Payment/IBAN", "docType": "ORDERS", "log.maskFields": "iban"}
r = run("testKeys", keys, headers={"CustomerId": "C-9"})
check("keys: XML, header, property, while logging is off", r["properties"].get("test.keys") == "OrderNo=4711|Sku=A-1|Sku=B-2|Customer=C-9|Type=ORDERS|IBAN=***", r)
r = run("testKeys", {"log.keys": "OrderNo=order/id; Sku=order/items/sku"}, "order.json")
check("keys: JSON", r["properties"].get("test.keys") == "OrderNo=4712|Sku=A-1|Sku=B-2", r)
r = run("testKeys", {"log.keys": "Iban=/Order/Payment/@iban"})
check("keys: XML attribute", r["properties"].get("test.keys") == "Iban=CH11-ATTRIBUTE", r)
r = run("logKeys", {"log.keys": "OrderNo=/a/b"}, "order.csv")
check("keys: unreadable payload does not stop the flow", r["ok"] and "log.error" in r["properties"], r)

r = run("logStep", {**ON, "log.step": "After split/1"})
check("step: own name", "After_split_1" in "".join(r["names"]), r)
r = run("testMany", {**ON, "log.maxEntries": "3"})
check("maxEntries", len(r["names"]) == 3, r)
r = run("payload_source", ON)
check("the message itself is not changed", r["output"] == (HERE / "order.xml").read_text(encoding="utf8"), r)
r = run("payload_only", {**ON, "log.maxChars": "20"})
check("maxChars", "[truncated after 20 characters]" in r["text"], r)

(HERE / "empty.txt").unlink()
shutil.rmtree(work, ignore_errors=True)
print(f"\n{failed} failed" if failed else "\nAll tests passed")
sys.exit(1 if failed else 0)
