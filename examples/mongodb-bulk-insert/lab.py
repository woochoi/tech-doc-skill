"""카드 수치 재현: pip install pymongo && python lab.py mongodb://localhost:27017
주의: bulk_lab 데이터베이스를 지우고 다시 만듭니다. 테스트용 서버에서만 실행하세요."""
import asyncio, statistics, sys, threading, time
from urllib.parse import urlparse
from pymongo import ASCENDING, MongoClient
from pymongo.errors import BulkWriteError

URI = sys.argv[1]
N = 20_000
client = MongoClient(URI)
db = client.bulk_lab

def docs(n, start=0):
    return [{"_id": start + i, "user": i % 1000, "type": "click", "ts": i, "memo": "x" * 150} for i in range(n)]

def requests(c=client):
    return c.admin.command("serverStatus")["network"]["numRequests"]

def one(col, data):
    for d in data:
        col.insert_one(d)

def many(size):
    def run(col, data):
        for i in range(0, len(data), size):
            col.insert_many(data[i:i + size])
    return run

def measure(fn, n=N, indexes=0, c=client):
    col = c.bulk_lab.t
    col.drop()
    c.bulk_lab.create_collection("t")
    for k in ["user", "type", "ts", "memo"][:indexes]:
        col.create_index([(k, ASCENDING)])
    data = docs(n)
    before = requests(c)
    t = time.perf_counter()
    fn(col, data)
    ms = (time.perf_counter() - t) * 1000
    sent = requests(c) - before - 1  # serverStatus 자신은 제외
    assert col.count_documents({}) == n
    return ms, sent

def compare(title, cases, rounds=5, **kw):
    print(f"\n[{title}]")
    got = {k: [] for k in cases}
    for r in range(rounds + 1):          # 첫 바퀴는 예열이라 버린다
        for k, (fn, extra) in cases.items():
            res = measure(fn, **{**kw, **extra})
            if r: got[k].append(res)
    for k, v in got.items():
        ms = [x[0] for x in v]
        print(f"{k:22} median={statistics.median(ms):8.1f}ms  range={min(ms):.0f}~{max(ms):.0f}  requests~{statistics.median(x[1] for x in v):.0f}")

def delayed_proxy(delay):
    """왕복마다 네트워크 지연을 더하는 TCP 프록시"""
    u = urlparse(URI); ready = threading.Event(); port = []
    async def pipe(r, w, d):
        try:
            while b := await r.read(1 << 20):
                if d: await asyncio.sleep(d)
                w.write(b); await w.drain()
        except (ConnectionError, asyncio.CancelledError): pass
        finally: w.close()
    async def conn(r, w):
        r2, w2 = await asyncio.open_connection(u.hostname, u.port or 27017)
        await asyncio.gather(pipe(r, w2, delay), pipe(r2, w, 0))
    async def main():
        s = await asyncio.start_server(conn, "127.0.0.1", 0)
        port.append(s.sockets[0].getsockname()[1]); ready.set()
        await s.serve_forever()
    threading.Thread(target=lambda: asyncio.run(main()), daemon=True).start()
    ready.wait()
    return MongoClient(f"mongodb://127.0.0.1:{port[0]}/?directConnection=true")

print("server", client.server_info()["version"])
compare(f"묶음 크기, 문서 {N}개", {"insert_one": (one, {}), **{f"insert_many {s}": (many(s), {}) for s in (10, 100, 1000, 10000)}})
compare(f"보조 인덱스, 문서 {N}개, 1000개씩", {f"index {k}": (many(1000), {"indexes": k}) for k in (0, 4)})
slow = delayed_proxy(0.001)
compare("지연 1ms 추가, 문서 2000개", {"insert_one": (one, {}), "insert_many 1000": (many(1000), {})}, rounds=3, n=2000, c=slow)

print("\n[10건 중 3번째가 중복]")
for ordered in (True, False):
    col = db.dup; col.drop(); col.insert_one({"_id": 2})
    try:
        col.insert_many([{"_id": i} for i in range(10)], ordered=ordered)
    except BulkWriteError as e:
        print(f"ordered={ordered} inserted={e.details['nInserted']} errors={len(e.details['writeErrors'])} code={e.details['writeErrors'][0]['code']}")

print("\n[같은 100건을 두 번 전송]")
for fixed in (False, True):
    col = db.retry; col.drop()
    for _ in range(2):
        try:
            col.insert_many([{**({"_id": f"evt-{i}"} if fixed else {}), "n": i} for i in range(100)], ordered=False)
        except BulkWriteError as e:
            assert all(x["code"] == 11000 for x in e.details["writeErrors"])
    print(f"고정 _id={fixed} 저장된 문서={col.count_documents({})}")
client.drop_database("bulk_lab")
