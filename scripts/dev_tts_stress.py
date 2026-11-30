"""稳定性验证：经 wordnote 的 tts 服务层连续合成 10 条（0.9× 语速）。"""
import asyncio
import io
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\DeepSeekWorkPlace\projects\wordnote\server")

from app.services import tts  # noqa: E402


async def main():
    ok = 0
    times = []
    for i in range(1, 11):
        text = f"Stability check line {i}: the speech service should stay alive while we keep asking."
        t0 = time.time()
        try:
            r = await tts.synthesize(text, "F5", 0.9)
            dt = time.time() - t0
            times.append(dt)
            ok += 1
            print(f"  {i:>2}: engine={r['engine']:<16} audio={r['seconds']:>5}s  took={dt:.2f}s")
        except Exception as exc:  # noqa: BLE001
            print(f"  {i:>2}: FAIL {exc}")
        await asyncio.sleep(0.2)
    if times:
        print(f"\n成功 {ok}/10，平均 {sum(times)/len(times):.2f}s，最大 {max(times):.2f}s")
    print("cache:", tts.cache_stats())


asyncio.run(main())
