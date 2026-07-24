# claude-code-memory-recall

**A two-layer memory index + an auto-recall hook for Claude Code's persistent memory —
so a 550-file memory stays fully recallable and whispers the right 3 memories at the
right moment.**

## Editions

This public repository is the **Lite edition**: complete, functional, MIT-licensed — and
frozen (bug fixes only). New capabilities land in the privately maintained **Pro edition**:
the full two-layer index template kit (router / category indexes / decision-criteria ledger),
a one-command nightly automation installer (launchd), a migration script that splits an
overgrown flat MEMORY.md into the two-layer layout idempotently, and recall metrics guidance.

Pro access is included for OZ AI school members while enrolled. Standalone licensing:
announcement to follow (watch this repo / the author's Zenn).

（日本語: この公開版はLite版＝完全動作・MIT・機能凍結。索引テンプレ一式・夜間自動化
インストーラ・二層化移行スクリプトを含むPro版は、オズAIスクール受講生は在籍期間中利用可。
単体販売は準備中。）

## The problem

Claude Code's file-based memory grows one fact per file. The index (`MEMORY.md`) is loaded
into context every session — and it has a size limit. Past a few hundred memories, a flat
index silently truncates: **memories still exist but can no longer be recalled.** Trimming
descriptions is a stopgap; growth brings the problem back.

## The architecture

```
┌─ MEMORY.md ─────────────── router layer (always loaded, size-invariant)
│   • safety rules, decision criteria, owner basics
│   • pointers to category indexes — nothing else
│
├─ index_<category>.md ───── category layer (loaded on demand, unbounded)
│   • feedback / projects / infra / api-tools / correspondence / knowledge
│   • hand-curated, rich one-line descriptions
│
├─ index_all_auto.md ─────── coverage safety net (regenerated nightly)
│   • machine-generated from every file's frontmatter
│   • catches whatever hand curation missed (measured gap: 20%)
│
└─ auto-recall hook ──────── the whisper (UserPromptSubmit, ~45 ms)
    • matches each user prompt against all index lines (IDF-weighted)
    • injects at most 3 memory POINTERS (never bodies) into context
```

Rules that make it work:

- **The router layer never grows.** New memories get their one-line pointer in a category
  index, not in `MEMORY.md`. Router size is independent of memory count.
- **Frontmatter is the single source of truth.** Every memory file carries
  `name` / `description` / `metadata.type`; the nightly generator builds the full
  coverage index from it mechanically.
- **Recall injects pointers, not bodies.** A few hundred tokens, no context pollution;
  the model Reads the file only when relevant.
- **A rare-token gate keeps recall quiet.** A prompt only recalls memories sharing at
  least one token that appears in ≤3% of index lines — generic words alone never trigger.
- **Private memories are excluded twice — by convention, not magic.** Files marked
  `private: true` in frontmatter are excluded from the auto-generated index entirely, and
  the hook refuses to inject pointers whose filename starts with a private prefix
  (case-insensitive). This is a metadata/naming convention you must actually follow: a
  private file named outside the convention is indexed like any other. And never put a
  secret in a filename or description — index lines are exactly what gets recalled.
- **Fail silent.** The hook exits 0 on any error; recall must never break prompt handling.

## Files

| File | What it is |
|---|---|
| [`hooks/userprompt-memory-inject.py`](hooks/userprompt-memory-inject.py) | The auto-recall hook (stdlib only) |
| [`scripts/generate_memory_index.py`](scripts/generate_memory_index.py) | Nightly full-coverage index generator |

## Install

```bash
mkdir -p ~/.claude/hooks && cp hooks/userprompt-memory-inject.py ~/.claude/hooks/
mkdir -p ~/.claude/scripts && cp scripts/generate_memory_index.py ~/.claude/scripts/
```

Register the hook in `~/.claude/settings.json`:

```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "hooks": [ { "type": "command",
        "command": "python3 ~/.claude/hooks/userprompt-memory-inject.py" } ] }
    ]
  }
}
```

Schedule the generator nightly (launchd / cron), and set `CLAUDE_MEMORY_DIR` if your
memory directory differs from the default `~/.claude/projects/<project>/memory` layout.
Disable recall anytime with the env var `MEMORY_INJECT=off`.

## Security notes (read before adopting)

- **Threat model: self-authored memories.** The hook injects memory titles and
  descriptions into model context verbatim. If untrusted parties can write into your
  memory directory, a hostile description becomes an indirect prompt injection. The
  injected block is explicitly labeled as data-not-instructions, but that is a
  mitigation, not a security boundary — keep the memory directory yours.
- **Descriptions are recalled; secrets don't belong in them.** Treat every index line as
  text that may enter model context on any future prompt.
- **The generator refuses symlinks** — both as input files and as its output target —
  and replaces its output atomically, so a symlinked memory directory cannot be used to
  read or clobber files outside it.
- **Fail-silent by design.** The hook exits 0 on any error so it can never break prompt
  handling — which also means you should verify it after install by sending a prompt that
  should recall something, rather than assuming it runs.

## Category index line format

Each index line is what recall matches against — write the description as a *retrieval
hook*, not a title:

```markdown
- [Short title](memory_file.md) — one line packed with the terms future-you will search by
```

## 日本語での説明

Claude Codeの永続メモリは件数が増えると索引が読込上限に当たり「存在するのに思い出せない」
状態になります。本リポはその構造的解決です: ①常時ロードされる薄いルーター索引（件数に
依存しないサイズ）②必要時だけ読む分野別索引（サイズ無制限）③frontmatterから毎晩自動生成
する全件カバレッジ索引（手動索引の漏れ検出網）④ユーザー発言のたびにIDF加重照合で関連
メモリのポインタを最大3件だけ注入する自動想起フック（約45ms・希少語ゲートでノイズ防止・
私的メモリは注入除外・失敗時は沈黙）。

## Related

- [fable-mode](https://github.com/okazaky/fable-mode) — behavior signature extracted from archived frontier-model sessions
- [claude-code-model-router](https://github.com/okazaky/claude-code-model-router) — multi-model dispatch with independent verification

## License

MIT © 2026 Yoshiaki Okazaki ([@okazaky](https://github.com/okazaky))
