import asyncio
import sys
import time

sys.path.insert(0, r"D:\DeepSeekWorkPlace\projects\wordnote\server")

from app.services import tts  # noqa: E402
from app.services.tts_chunk import split_text  # noqa: E402

NEW = (
    "Yesterday I spent nearly an hour debugging a tiny edge case in the invoice exporter, "
    "and it turned out that the whole problem came from a stale cache entry that nobody remembered to clear."
)
segs = split_text(NEW)
print(f"新文本 {len(NEW)} 字 -> {len(segs)} 段: {[len(s) for s in segs]}")
t0 = time.time()
r = asyncio.run(tts.synthesize(NEW, "F5", 0.9))
print(f"首次(未缓存) engine={r['engine']} audio={r['seconds']}s took={time.time()-t0:.2f}s")

t0 = time.time()
r2 = asyncio.run(tts.synthesize(NEW, "F5", 0.9))
print(f"第二次 engine={r2['engine']} took={time.time()-t0:.2f}s")
print("cache:", tts.cache_stats())
