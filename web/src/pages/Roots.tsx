import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Search, Sprout } from "lucide-react";
import { api } from "../api";
import type { RootItem } from "../types";
import { Modal, PageTitle, Skeleton, useToast } from "../components/ui";

const KIND_LABEL: Record<string, string> = { root: "词根", prefix: "前缀", suffix: "后缀" };
const KINDS = ["", "root", "prefix", "suffix"];

export default function Roots() {
  const [items, setItems] = useState<RootItem[] | null>(null);
  const [letters, setLetters] = useState<Record<string, number>>({});
  const [q, setQ] = useState("");
  const [letter, setLetter] = useState("");
  const [kind, setKind] = useState("");
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState({ root: "", kind: "root", gloss: "", explain: "" });
  const { push } = useToast();
  const navigate = useNavigate();

  const load = useCallback(async () => {
    const r = await api.roots
      .list({ q: q || undefined, letter: letter || undefined, kind: kind || undefined })
      .catch(() => ({ items: [] as RootItem[], letters: {} as Record<string, number> }));
    setItems(r.items);
    setLetters(r.letters);
  }, [q, letter, kind]);

  useEffect(() => {
    void load();
  }, [load]);

  const groups = useMemo(() => {
    const map = new Map<string, RootItem[]>();
    for (const it of items ?? []) {
      const ch = (it.letter || "?").toUpperCase();
      if (!map.has(ch)) map.set(ch, []);
      map.get(ch)!.push(it);
    }
    return [...map.entries()].sort((a, b) => a[0].localeCompare(b[0]));
  }, [items]);

  const save = async () => {
    const root = draft.root.trim();
    if (!root) return;
    setBusy(true);
    try {
      const r = await api.roots.create({ ...draft, root });
      setOpen(false);
      setDraft({ root: "", kind: "root", gloss: "", explain: "" });
      push(`已添加词根 ${root}`, "ok");
      navigate(`/roots/${r.item.id}`);
    } catch (e) {
      push(e instanceof Error ? e.message : "添加失败", "err");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageTitle
        eyebrow="ROOTS"
        title="词根"
        desc="按词根记单词：先认出词根，再把同族词串起来。数据来自公开词根表，可自行补充。"
        right={
          <button className="btn btn-primary" onClick={() => setOpen(true)}>
            <Plus size={14} /> 添加词根
          </button>
        }
      />

      <div className="panel mb-5 px-5 py-4">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative min-w-[220px] flex-1">
            <Search size={14} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-paper-600" />
            <input
              className="input pl-9"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="搜词根或中文，比如 act / 做 / 看"
            />
          </div>
          {KINDS.map((k) => (
            <button
              key={k || "all"}
              className={`chip transition ${kind === k ? "border-amber-glow/50 text-amber-glow" : "hover:border-amber-glow/40"}`}
              onClick={() => setKind(k)}
            >
              {k ? KIND_LABEL[k] : "全部"}
            </button>
          ))}
        </div>

        <div className="mt-3 flex flex-wrap gap-1">
          <button
            className={`chip px-2 text-[11px] ${letter === "" ? "border-amber-glow/50 text-amber-glow" : ""}`}
            onClick={() => setLetter("")}
          >
            全部
          </button>
          {Object.entries(letters).map(([ch, n]) => (
            <button
              key={ch}
              className={`chip px-2 text-[11px] uppercase ${
                letter === ch ? "border-amber-glow/50 text-amber-glow" : "text-paper-500 hover:border-amber-glow/40"
              }`}
              onClick={() => setLetter(ch === letter ? "" : ch)}
            >
              {ch}
              <span className="ml-1 text-paper-600">{n}</span>
            </button>
          ))}
        </div>
      </div>

      {items === null ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-32" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="panel grid place-items-center px-6 py-16 text-center">
          <Sprout size={28} className="mb-3 text-paper-600" />
          <p className="text-[14px] text-paper-300">没有匹配的词根</p>
          <p className="mt-1 text-[12px] text-paper-600">换个关键词，或点右上「添加词根」自己补一条。</p>
        </div>
      ) : (
        <div className="space-y-7">
          {groups.map(([ch, list]) => (
            <section key={ch}>
              <div className="mb-3 flex items-baseline gap-3">
                <h2 className="serif text-[22px] leading-none text-amber-glow">{ch}</h2>
                <span className="text-[11px] text-paper-600">{list.length} 个</span>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {list.map((it) => (
                  <Link key={it.id} to={`/roots/${it.id}`} className="panel group block px-4 py-3.5 transition hover:border-amber-glow/35">
                    <div className="flex items-baseline gap-2">
                      <span className="serif text-[21px] leading-none text-paper-50">{it.root}</span>
                      <span className="chip py-0 text-[10px]">{KIND_LABEL[it.kind] ?? "词根"}</span>
                      <span className="ml-auto text-[11px] text-paper-600">{it.word_count} 词</span>
                    </div>
                    <p className="mt-2 line-clamp-2 text-[12.5px] leading-relaxed text-paper-400">
                      {it.gloss || it.explain || "（还没有释义，点进去补）"}
                    </p>
                  </Link>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="添加词根" width="max-w-lg">
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <label className="block">
              <span className="label mb-1.5 block">词根 / 词缀</span>
              <input
                className="input"
                value={draft.root}
                onChange={(e) => setDraft({ ...draft, root: e.target.value })}
                placeholder="例如 act / pre / -tion"
              />
            </label>
            <label className="block">
              <span className="label mb-1.5 block">类型</span>
              <select className="input" value={draft.kind} onChange={(e) => setDraft({ ...draft, kind: e.target.value })}>
                <option value="root">词根</option>
                <option value="prefix">前缀</option>
                <option value="suffix">后缀</option>
              </select>
            </label>
          </div>
          <label className="block">
            <span className="label mb-1.5 block">中文释义</span>
            <input
              className="input"
              value={draft.gloss}
              onChange={(e) => setDraft({ ...draft, gloss: e.target.value })}
              placeholder="例如 做 / 行动"
            />
          </label>
          <label className="block">
            <span className="label mb-1.5 block">说明（可选）</span>
            <textarea
              className="input min-h-[90px]"
              value={draft.explain}
              onChange={(e) => setDraft({ ...draft, explain: e.target.value })}
              placeholder="词源、记忆提示、同源词根……"
            />
          </label>
          <div className="flex justify-end gap-2 pt-1">
            <button className="btn" onClick={() => setOpen(false)}>
              取消
            </button>
            <button className="btn btn-primary" onClick={() => void save()} disabled={busy || !draft.root.trim()}>
              保存
            </button>
          </div>
        </div>
      </Modal>
    </>
  );
}
