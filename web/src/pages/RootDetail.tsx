import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, BookPlus, Pencil, Plus, Trash2, X } from "lucide-react";
import { api } from "../api";
import type { RootItem } from "../types";
import { Modal, PageTitle, PlayButton, Skeleton, useToast } from "../components/ui";

const KIND_LABEL: Record<string, string> = { root: "词根", prefix: "前缀", suffix: "后缀" };

export default function RootDetail() {
  const { id } = useParams();
  const rid = Number(id);
  const [item, setItem] = useState<RootItem | null>(null);
  const [editing, setEditing] = useState<"gloss" | "explain" | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [newWord, setNewWord] = useState("");
  const [newMeaning, setNewMeaning] = useState("");
  const [confirmDel, setConfirmDel] = useState(false);
  const { push } = useToast();
  const navigate = useNavigate();

  const load = useCallback(async () => {
    try {
      const r = await api.roots.get(rid);
      setItem(r.item);
    } catch (e) {
      push(e instanceof Error ? e.message : "加载失败", "err");
      setItem(null);
    }
  }, [rid, push]);

  useEffect(() => {
    void load();
  }, [load]);

  const saveField = async () => {
    if (!item || !editing) return;
    setBusy(true);
    try {
      await api.roots.patch(item.id, { [editing]: draft });
      setEditing(null);
      await load();
      push("已保存", "ok");
    } catch (e) {
      push(e instanceof Error ? e.message : "保存失败", "err");
    } finally {
      setBusy(false);
    }
  };

  const addWord = async () => {
    if (!item || !newWord.trim()) return;
    setBusy(true);
    try {
      await api.roots.addWord(item.id, {
        word: newWord.trim(),
        meaning_zh: newMeaning.trim(),
        decomposition: `${item.root} + …`,
      });
      setNewWord("");
      setNewMeaning("");
      await load();
      push("已加入例词", "ok");
    } catch (e) {
      push(e instanceof Error ? e.message : "添加失败", "err");
    } finally {
      setBusy(false);
    }
  };

  const removeWord = async (wid: number) => {
    if (!item) return;
    await api.roots.removeWord(item.id, wid).catch(() => {});
    await load();
  };

  const toWordbook = async (word: string) => {
    try {
      const r = await api.words.create(word);
      push(`已加入单词本：${r.item.headword}`, "ok");
    } catch (e) {
      push(e instanceof Error ? e.message : "加入失败", "err");
    }
  };

  if (!item) {
    return (
      <>
        <PageTitle eyebrow="ROOTS" title="词根" />
        <Skeleton className="h-64" />
      </>
    );
  }

  return (
    <>
      <button className="mb-4 flex items-center gap-1.5 text-[12px] text-paper-500 transition hover:text-paper-200" onClick={() => navigate("/roots")}>
        <ArrowLeft size={13} /> 词根
      </button>

      <div className="panel px-6 py-6">
        <div className="flex flex-wrap items-start gap-x-4 gap-y-3">
          <div className="flex items-baseline gap-3">
            <h1 className="serif text-[40px] leading-none text-paper-50">{item.root}</h1>
            <span className="chip py-0 text-[11px]">{KIND_LABEL[item.kind] ?? "词根"}</span>
            <span className="text-[11px] text-paper-600">{item.word_count} 条例词</span>
          </div>
          <div className="ml-auto flex items-center gap-2">
            <button className="btn py-1.5 text-[12px]" onClick={() => setConfirmDel(true)}>
              <Trash2 size={12} /> 删除
            </button>
          </div>
        </div>

        <div className="mt-5 border-t hairline pt-5">
          <div className="flex items-start gap-3">
            <div className="min-w-0 flex-1">
              <span className="label mb-1.5 block">释义</span>
              {editing === "gloss" ? (
                <div className="flex items-center gap-2">
                  <input className="input" value={draft} autoFocus onChange={(e) => setDraft(e.target.value)} onKeyDown={(e) => e.key === "Enter" && void saveField()} />
                  <button className="btn btn-primary py-1.5 text-[12px]" onClick={() => void saveField()} disabled={busy}>
                    保存
                  </button>
                  <button className="btn py-1.5 text-[12px]" onClick={() => setEditing(null)}>
                    取消
                  </button>
                </div>
              ) : (
                <p className="text-[15px] leading-relaxed text-paper-200">{item.gloss || "（还没有释义）"}</p>
              )}
            </div>
            {editing !== "gloss" && (
              <button
                className="mt-5 text-paper-600 transition hover:text-amber-glow"
                title="编辑释义"
                onClick={() => {
                  setDraft(item.gloss);
                  setEditing("gloss");
                }}
              >
                <Pencil size={14} />
              </button>
            )}
          </div>

          <div className="mt-4 flex items-start gap-3">
            <div className="min-w-0 flex-1">
              <span className="label mb-1.5 block">说明</span>
              {editing === "explain" ? (
                <textarea
                  className="input min-h-[90px]"
                  value={draft}
                  autoFocus
                  onChange={(e) => setDraft(e.target.value)}
                />
              ) : (
                <p className="whitespace-pre-wrap text-[13px] leading-[1.9] text-paper-400">
                  {item.explain || "（可补充词源、记忆提示、同源词根……）"}
                </p>
              )}
            </div>
            {editing === "explain" ? (
              <div className="mt-5 flex gap-2">
                <button className="btn btn-primary py-1.5 text-[12px]" onClick={() => void saveField()} disabled={busy}>
                  保存
                </button>
                <button className="btn py-1.5 text-[12px]" onClick={() => setEditing(null)}>
                  取消
                </button>
              </div>
            ) : (
              <button
                className="mt-5 text-paper-600 transition hover:text-amber-glow"
                title="编辑说明"
                onClick={() => {
                  setDraft(item.explain);
                  setEditing("explain");
                }}
              >
                <Pencil size={14} />
              </button>
            )}
          </div>
        </div>
      </div>

      <section className="mt-5">
        <div className="mb-3 flex items-end justify-between">
          <div>
            <h2 className="serif text-[20px] text-paper-100">同族词</h2>
            <p className="mt-0.5 text-[11.5px] text-paper-600">
              拆解里 {item.root} 是这个词根，其余是前缀/后缀或另一个词根。
            </p>
          </div>
          <span className="text-[11px] text-paper-600">{(item.words ?? []).length} 条</span>
        </div>

        {(item.words ?? []).length === 0 ? (
          <div className="panel px-6 py-10 text-center text-[13px] text-paper-600">这个词根下还没有例词。</div>
        ) : (
          <div className="grid gap-2.5 sm:grid-cols-2">
            {(item.words ?? []).map((w) => (
              <div key={w.id} className="panel group px-4 py-3">
                <div className="flex items-baseline gap-2">
                  <Link to={`/words?q=${encodeURIComponent(w.word)}`} className="serif text-[17px] text-paper-50 hover:text-amber-glow">
                    {w.word}
                  </Link>
                  {w.phonetic && <span className="text-[11px] text-paper-500">/{w.phonetic.replace(/^\/|\/$/g, "")}/</span>}
                  {w.pos && <span className="chip py-0 text-[10px]">{w.pos}</span>}
                  <span className="ml-auto flex items-center gap-1">
                    <PlayButton text={w.word} size="sm" />
                    <button
                      className="text-paper-600 transition hover:text-amber-glow"
                      title="加入单词本"
                      onClick={() => void toWordbook(w.word)}
                    >
                      <BookPlus size={13} />
                    </button>
                    <button
                      className="text-paper-600 transition hover:text-rose-300"
                      title="从例词里移除"
                      onClick={() => void removeWord(w.id)}
                    >
                      <X size={13} />
                    </button>
                  </span>
                </div>
                {w.decomposition && (
                  <p className="mt-1 font-mono text-[11px] tracking-wide text-amber-glow/80">{w.decomposition}</p>
                )}
                <p className="mt-1 text-[12.5px] leading-relaxed text-paper-400">{w.meaning_zh || w.dict_meaning || "（暂无释义）"}</p>
              </div>
            ))}
          </div>
        )}

        <div className="panel mt-3 flex flex-wrap items-center gap-2 px-4 py-3">
          <Plus size={13} className="text-paper-600" />
          <input
            className="input w-40 py-1.5 text-[12px]"
            value={newWord}
            onChange={(e) => setNewWord(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && void addWord()}
            placeholder="加一个同族词"
          />
          <input
            className="input flex-1 py-1.5 text-[12px]"
            value={newMeaning}
            onChange={(e) => setNewMeaning(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && void addWord()}
            placeholder="中文释义（可选）"
          />
          <button className="btn py-1.5 text-[12px]" onClick={() => void addWord()} disabled={busy || !newWord.trim()}>
            添加
          </button>
        </div>
      </section>

      <Modal open={confirmDel} onClose={() => setConfirmDel(false)} title={`删除词根 ${item.root}`} width="max-w-sm">
        <p className="text-[13px] leading-relaxed text-paper-300">
          会连同这个词根下的 {item.word_count} 条例词一起删除（已加进单词本的词不受影响）。确定吗？
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <button className="btn" onClick={() => setConfirmDel(false)}>
            取消
          </button>
          <button
            className="btn btn-danger"
            onClick={async () => {
              await api.roots.remove(item.id).catch(() => {});
              push("已删除词根", "ok");
              navigate("/roots");
            }}
          >
            删除
          </button>
        </div>
      </Modal>
    </>
  );
}
