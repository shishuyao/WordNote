import asyncio
import sys
import time

sys.path.insert(0, r"D:\DeepSeekWorkPlace\projects\wordnote\server")

from app.services import tts  # noqa: E402


async def main():
    text = "The quick brown fox jumps over the lazy dog while the engine restarts."
    t0 = time.time()
    try:
        r = await tts.synthesize(text, "F5", 0.9)
        print(f"engine={r['engine']} audio={r['seconds']}s took={time.time()-t0:.1f}s")
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL after {time.time()-t0:.1f}s: {exc}")


asyncio.run(main())
