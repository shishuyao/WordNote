"""长文本切分合成 + WAV 拼接。

背景（2026-11-30 实测）：audiocpp 的 CPU 后端在 Supertonic 3 上合成**较长文本**时，
会在 ggml 分配阶段抛 `GGML_ASSERT(ctx->mem_buffer != NULL)` 直接崩进程。
短句（≤ ~70 字符）稳定，长句必崩。

方案（仍然是本机 Supertonic 3，不换引擎）：把长句切成若干片，逐片合成，
裁掉每片自带的尾部静音，再按固定间隔拼回一条完整 WAV。听感上只是多了几处停顿。
"""

from __future__ import annotations

import array
import io
import os
import re
import wave

SEG_MAX_CHARS = int(os.environ.get("WORDNOTE_TTS_SEG_CHARS", "60"))
GAP_MS = int(os.environ.get("WORDNOTE_TTS_GAP_MS", "120"))
SILENCE_THRESHOLD = int(os.environ.get("WORDNOTE_TTS_SILENCE", "260"))
# audiocpp 每段结尾固定带 ~850ms 静音，拼之前必须裁掉，否则停顿会叠加
TRIM_KEEP_MS = 30

_SENT_END = re.compile(r"[.!?;。！？；]\s")
_CLAUSE_END = re.compile(r"[,，:：、]\s")


def split_text(text: str, limit: int = SEG_MAX_CHARS) -> list[str]:
    """按句末标点 → 从句标点 → 空格 → 硬切的优先级，切成 <= limit 的片段。"""
    text = (text or "").strip()
    if len(text) <= limit:
        return [text] if text else []

    parts: list[str] = []
    rest = text
    while len(rest) > limit:
        window = rest[:limit]
        cut = -1
        for pattern in (_SENT_END, _CLAUSE_END):
            for m in pattern.finditer(window):
                cut = m.start() + 1
            if cut > limit // 3:
                break
        if cut <= 0:
            cut = window.rfind(" ")
        if cut <= 0:
            cut = limit
        parts.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        parts.append(rest)
    return [p for p in parts if p]


def _read_wav(data: bytes) -> tuple[array.array, int, int, int]:
    with wave.open(io.BytesIO(data)) as w:
        channels = w.getnchannels()
        width = w.getsampwidth()
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())
    samples = array.array("h")
    samples.frombytes(raw)
    return samples, channels, width, rate


def _write_wav(samples: array.array, channels: int, width: int, rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())
    return buf.getvalue()


def _trim_silence(samples: array.array, channels: int, rate: int) -> array.array:
    """裁掉首尾静音（尾部保留很短的一点，避免声音被截断）。"""
    if not samples:
        return samples
    frame = channels
    total = len(samples) // frame

    def loud(frames: list[int]) -> bool:
        for f in frames:
            base = f * frame
            for c in range(frame):
                if abs(samples[base + c]) > SILENCE_THRESHOLD:
                    return True
        return False

    head = 0
    while head < total and not loud([head]):
        head += 1
    tail = total - 1
    while tail > head and not loud([tail]):
        tail -= 1
    keep = int(rate * TRIM_KEEP_MS / 1000)
    start = max(0, head * frame)
    end = min(len(samples), (tail + keep) * frame)
    return samples[start:end] if end > start else samples


def join_wavs(parts: list[bytes], gap_ms: int = GAP_MS) -> bytes:
    """把若干个 WAV 片段拼接（同参数），段间插入 gap_ms 静音。"""
    if not parts:
        raise ValueError("没有可拼接的音频")
    if len(parts) == 1:
        return parts[0]

    samples, channels, width, rate = _read_wav(parts[0])
    pieces = [_trim_silence(samples, channels, rate)]
    for data in parts[1:]:
        s, ch, wd, rt = _read_wav(data)
        if (ch, wd, rt) != (channels, width, rate):
            # 参数不一致就放弃拼接，返回第一段（调用方会记录告警）
            raise ValueError("音频参数不一致，无法拼接")
        pieces.append(_trim_silence(s, ch, rt))

    gap = array.array("h", [0] * int(rate * gap_ms / 1000) * channels)
    out = array.array("h")
    for i, piece in enumerate(pieces):
        if i:
            out.extend(gap)
        out.extend(piece)
    return _write_wav(out, channels, width, rate)
