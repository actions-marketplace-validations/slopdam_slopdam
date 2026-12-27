---
license: mit
language:
  - en
  - ko
  - ja
  - zh
  - es
pretty_name: "log-slop: AI-style traces in log messages, with clean outputs"
size_categories:
  - 100K<n<1M
task_categories:
  - text-generation
  - token-classification
tags:
  - logging
  - text-cleaning
  - em-dash
  - emoji
  - korean
  - japanese
  - chinese
  - spanish
  - slopdam
  - synthetic
configs:
  - config_name: default
    default: true
    data_files:
      - split: train
        path: data/train.jsonl
      - split: validation
        path: data/validation.jsonl
      - split: test
        path: data/test.jsonl
  - config_name: conformance
    data_files:
      - split: test
        path: conformance/test.jsonl
  - config_name: real
    data_files:
      - split: test
        path: real/test.jsonl
---

# log-slop

Log and console messages in English, Korean, Japanese, Chinese and Spanish with the traces AI coding tools tend to leave in them (em dashes and the Hangul `ㅡ`, emoji, markdown bold, headings and code fences, curly quotes, separator lines, invisible characters, full-width punctuation, chatty openers), alone or inside JSON lines, logfmt and timestamped log lines, each paired with the cleaned text in two styles, a rewrite target, and the exact position of every trace.

```
input : ✅ **Saved** 3 rows — done! 🎉
reader: Saved 3 rows: done!
dev   : [OK] Saved 3 rows - done!

input : Great news! Successfully rolled back auth (2–7)
reader: Great news! Successfully rolled back auth (2~7)
target: Rolled back auth (2~7)

input : {"level":"info","msg":"✅ Synced 3 records from “cdn” — done"}
reader: {"level":"info","msg":"Synced 3 records from \"cdn\": done"}

input : 🎉 要するに、1591行をCSVに書き出しました
reader: 要するに、1591行をCSVに書き出しました
target: 1591行をCSVに書き出しました

input : level=info msg="¡Albricias! Réplica sincronizada" shard=2
reader: level=info msg="¡Albricias! Réplica sincronizada" shard=2
target: level=info msg="Réplica sincronizada" shard=2
```

The `reader`, `dev` and `findings` labels are produced by [slopdam](https://github.com/slopdam/slopdam) 1.1.0, a deterministic cleaner with the same output in Python, JavaScript, Go and Java. They are what slopdam does, not human judgments. `target` goes one step further: it also drops the chatty openers and filler adverbs the generator inserted, which slopdam's rules only report or do not see at all.

## Subsets

| Subset | Split | Rows | What it is |
|---|---|---|---|
| `default` | train | 100,000 | Generated messages, 22% English, 28% Korean, 15% Japanese, 15% Chinese, 20% Spanish, from 243 templates |
| `default` | validation | 5,000 | Same templates as train |
| `default` | test | 5,000 | 60 held-out templates, and chatty openers, filler words and labels, that never appear in train or validation |
| `conformance` | test | 198 | slopdam's language-neutral conformance cases, hand-written edge cases |
| `real` | test | 104 | Log messages from a real project written with AI coding tools, labeled by hand (see below) |

No input appears twice, within or across splits. Because the test templates, openers (`Spoiler alert:`, `깜짝 소식입니다!`, `ひとまず、`, `简而言之，`, `¡Albricias!`), fillers (`Finally`, `순조롭게`, `Sin problemas`) and labels (`Target host:`, `담당자:`, `宛先ホスト：`, `Servidor destino:`) are held out, a model scored on `test` has to generalize to phrases it has not seen, not recall them.

```python
from datasets import load_dataset

ds = load_dataset("slopdam/log-slop")                   # train, validation, test
edge = load_dataset("slopdam/log-slop", "conformance")  # the spec's cases
```

## Fields (`default`)

| Field | Type | Meaning |
|---|---|---|
| `id` | string | `train-000042`, `test-000007` |
| `lang` | string | `en`, `ko`, `ja`, `zh` or `es` |
| `template_id` | string | Which message template the row came from (`en-012`, `ko-044`, `ja-007`, `es-031`); multi-line rows use the first item's |
| `input` | string | The message as an AI assistant might write it |
| `reader` | string | Cleaned for people: dashes become `: ` or `~`, emoji and markdown go, `!` after Hangul becomes `.` |
| `dev` | string | Cleaned for tools: dashes become ` - `, status emoji become `[OK]`, `[FAIL]`, `[WARN]` |
| `reader_strong` | string | `reader` at the `strong` level, which also drops Korean filler words such as `성공적으로` and about 80 known openers at the start of a line (`Great news!`, `Heads up:`, `살펴보겠습니다.`) |
| `target` | string | `reader`, minus the chatty openers (`Great news!`, `Heads up:`, `살펴보겠습니다.`) and filler adverbs (`Successfully`, `성공적으로`) that were inserted; equal to `reader` on the 79% of rows without them. Always `reader` with some characters deleted and at most one letter upper-cased |
| `changed` | bool | Whether `reader` differs from `input` |
| `injected` | list of strings | Which kinds of trace the generator inserted (`inline_dash`, `pictograph`, `bold`, `chatty`, `block`, ...); empty for clean messages and hard negatives |
| `rule_ids` | list of strings | slopdam rule IDs found in `input` (`dash.run`, `emoji.pictograph`, ...) |
| `findings` | list of objects | One per trace, with `rule_id`, `start`, `end` (code point offsets into `input`), `text` and `fix` (`null` when the rule only reports) |

20% of the rows have no trace at all. Most of those are hard negatives: text that looks risky but must stay as it is, such as `--dry-run`, `-> name`, `user_id=42`, `--since=2024-01-01`, URLs and file paths, and lines that start with a word that only looks like an opener (`Finally block ran in auth`, `결론 필드가 비어 있습니다`, `最後のハートビートは120ms前です`). A cleaner that touches them is wrong.

English openers that end in a comma or colon are sometimes followed by a lowercase word (`Great, saved 3 rows`); `target` capitalizes it again.

Japanese and Chinese keep their full-width punctuation (`、，：！（）`), which is correct there; slopdam only turns it into ASCII on lines without kana or CJK ideographs. Their openers usually run straight into the message (`さて、バックアップが完了しました`). In every language 15% of the messages start with a label (`状態：`, `耗时：`, `Source: `, `원인: `, `Nivel: `), sometimes after an opener, and many hard negatives are a bare label and value (`状態：OK`, `Severity: high`): the label ends in a colon like many openers, but it is content.

4% of the rows are output that must come out byte for byte: Python tracebacks, ASCII and markdown tables, diff hunks and JSON data in `train` and `validation`; Java stack traces, Go panics, box-drawing tables and `kubectl` columns only in `test`. Their `template_id` starts with `shape-`.

About 10% are a traced message inside a log format, marked `json_line`, `logfmt` or `log_prefix` in `injected`: only the message changes, the structure stays valid (a curly quote inside a JSON string becomes `\"`). About a quarter of them have an opener or a filler at the start of the message, which `target` drops.

About 8% of the rows are multi-line summaries of two to four items under an optional title (`## Summary`, `**상태**`), the way assistants write them.

The `conformance` subset has `id`, `group`, `input`, `options` (JSON text: `level`, `dash_inline`, `log_level`), `reader` and `dev`.

## Real messages (`real`)

104 string literals from the log and print calls of [ma-pmo-ext](https://github.com/ma-pmo/ma-pmo-ext), an open-source project written with AI coding tools, taken as they appear in the source (escape sequences such as `\n` are not expanded). 42 of them carry a trace (`✓`, `✗`, `—`, `–`, `→`, `…`, `🎉`); the others are there to catch changes that should not happen.

| Field | Meaning |
|---|---|
| `id`, `source` | `real-0000`; a link to the line on GitHub at a fixed commit |
| `source_lang` | `py`, `ts`, `tsx`, `js` or `mjs` |
| `input` | The literal's text |
| `expected` | What it should become, judged by hand by the slopdam maintainers |
| `note` | Why `expected` differs from slopdam's output, when it does |
| `reader`, `dev` | slopdam's engine on `input`, keeping whitespace at either end and leaving a literal alone when nothing but a symbol would remain, the way `slopdam fix` treats a Python string. f-string and template expressions are not masked here, unlike in `fix`. |

slopdam (`reader`) fixes all 42 traces and leaves 61 of the other 62 alone. One of the traces is an en dash used as an empty table cell (`{name:<15} –`), which should stay as an ASCII `-`; slopdam 0.9 removed it, 0.10 keeps it. The one it still gets wrong is check marks inside an f-string expression (`{'✓' if r.ok else '✗'}`), which `slopdam fix` does not touch but the engine on the whole text does.

The same review covered `slopdam check` on five such projects (614 log messages; only this public one is published). It led to the fixes in slopdam's next release: `check` had spent 85% of its findings on build output, and missed template literals in JavaScript and TypeScript and strings nested in Python calls (`print(tr("✓ ..."))`). After them it reports 124 of the 126 messages with a trace (the other two are rightly left alone), and 169 of 171 findings in developer logs are correct.

## How it was made

`hf/dataset/generate.py` in the slopdam repository writes every file from a fixed seed (`20261212`): it fills 80 English, 80 Korean, 40 Japanese, 40 Chinese and 63 Spanish message templates (deployments, databases, CI, model training, payments, queues, containers) with names, numbers, versions, branches, paths, URLs and `key=value` pairs, injects one to four of 20 kinds of trace at random, sometimes wraps the message in a log format, and labels the result with slopdam. It builds each message twice, with and without the chatty and filler insertions, and the second copy cleaned by slopdam is `target`. Running it again gives byte-identical files; `stats.json` records the SHA-256 of each one. No text was collected from people, websites or code repositories.

| Rule (in `train`) | Rows |
|---|---:|
| `dash.run` | 22,357 |
| `emoji.pictograph` | 20,965 |
| `dash.hyphen` | 11,392 |
| `punct.arrow` | 11,180 |
| `md.emphasis` | 11,054 |
| `dash.wave` | 10,773 |
| `punct.ellipsis` | 10,591 |
| `md.heading` | 10,513 |
| `space.invisible` | 9,942 |
| `punct.bullet` | 8,321 |
| `width.fullwidth` | 7,512 |
| `md.fence` | 6,730 |
| `quote.single`, `quote.double` | 11,320 |
| `tone.exclaim` | 2,054 |
| `md.hr`, `dash.cjk-run`, `dash.ascii-run` | 4,226 |
| `tone.chatty` (report only) | 222 |

Most openers are ones no rule knows, which is why `tone.chatty` is rare here while `target` differs from `reader` on 21% of rows.

## Uses

- Evaluate a cleaner, formatter or prompt that removes AI-style traces from short operational text: compare its output with `reader` or `dev`, and check that hard negatives stay unchanged.
- Train or test span detection with `findings`.
- Train or test a rewriter that goes past the rules: compare its output with `target` on the held-out `test` split, especially the rows where `target` and `reader` differ.
- Regression tests for slopdam ports and integrations.

## Limits

- Apart from `real`, the messages are synthetic and short. Real logs have more variety, longer lines and other languages. Japanese and Chinese have half as many templates as English and Korean.
- slopdam drops empty lines, so multi-line output with blank lines (a Go panic, a paragraph break) is not in the hard negatives.
- "Correct" means "what slopdam outputs". Where slopdam is conservative (it keeps an English `!`, it leaves `**` around a URL, path or `key=value` alone, and a character glued to the end of a URL counts as part of the URL), the labels are too.
- `target` only knows the chatty phrases and filler words in the generator's lists. It is a narrow, synthetic rewrite task, not general copy editing.
- This dataset is not for detecting whether text was written by AI. None of these traces proves that, and slopdam does not try to decide it.

## Baselines

slopdam's own rules at the `strong` level (`reader_strong`), and the released versions of [slopdam/chatter-tagger](https://huggingface.co/slopdam/chatter-tagger), trained on `train` to turn `reader` into `target` by deleting words (code in `hf/model/` of the slopdam repository). Rows with filler adverbs are left out of the opener rows:

| | slopdam 1.1.0 rules, `strong` | chatter-tagger v2 (trained on v6) | chatter-tagger v3 (trained on this version) |
|---|---:|---:|---:|
| Job | about 80 listed openers | openers only, with a guard | openers only, with a guard |
| `test`: unseen openers removed | 1.8% (9 of 489) | 81.6% | 93.3% (91.2% counting out-of-scope openers) |
| `test`: other rows left unchanged | 100% | 94.6% | 100% |
| `test`: hard negatives left unchanged | 100% | | 100% |

The rule list holds no opener of this version's `test` split; the 9 it removes are English. Both taggers are scored with the same guard, which never deletes a Japanese or Chinese span ending in `：` or a span that is one Latin word and a colon, since unseen labels and unseen openers cannot be told apart there (`朗報があります：` is kept); the first v3 figure leaves those openers out of the count. v2 deletes held-out labels (`Target host:`, `담당자:`, `Servidor destino:`), which is why it changes 5.4% of the other rows. English is v3's weakest language (80.6% of unseen openers). On earlier versions, a character tagger trained from scratch learned the phrase lists and cut words in half on anything new, and filler adverbs turned out not to be learnable from a few examples, and some are real content (Java's `finally` block), so slopdam handles them with a word list and the taggers only remove openers. The model card has the full evaluation.

## License and citation

MIT (the slopdam code is Apache-2.0). The text was written for this dataset, except `real`: those messages come from ma-pmo-ext (AGPL-3.0, or a commercial license), and its authors, who also maintain slopdam, include them here under MIT.

```bibtex
@misc{slopdam_log_slop_2026,
  title  = {log-slop: AI-style traces in log messages, with clean outputs},
  author = {The slopdam Authors},
  year   = {2026},
  url    = {https://huggingface.co/datasets/slopdam/log-slop}
}
```

## 한국어 요약

AI 코딩 도구가 로그 메시지에 남기는 흔적(긴 대시와 한글 `ㅡ`, 이모지, 마크다운, 둥근 따옴표, 구분선, 보이지 않는 문자, 전각 문장 부호, 군더더기 인사말)이 들어간 영어, 한국어, 일본어, 중국어, 스페인어 메시지 110,000개입니다(v8). 메시지마다 사람용(`reader`)과 도구용(`dev`)으로 정리한 결과, 흔적마다의 위치와 규칙 ID가 함께 있습니다. `target`은 규칙이 고치지 못하는 인사말(`좋은 소식입니다!`, `Heads up:`, `さて、`, `好的，`, `¡Genial!`)과 부사(`성공적으로`, `Successfully`)까지 뺀 결과이고, test 분할은 학습에 쓰지 않은 템플릿 60개와 처음 보는 인사말, 부사, 라벨로만 만들어 모델의 일반화를 잴 수 있습니다. 모든 언어에 `상태: OK`, `状態：OK`처럼 콜론으로 끝나는 라벨이 지우면 안 되는 내용으로 들어 있습니다. 이 데이터로 학습한 인사말 제거 모델 [slopdam/chatter-tagger](https://huggingface.co/slopdam/chatter-tagger) v3는 처음 보는 인사말의 93.3%를 지우고(가드가 일부러 두는 인사말 제외, 전부 세면 91.2%), 그대로 둬야 할 줄은 하나도 바꾸지 않았습니다. 자세한 결과는 Baselines와 모델 카드에 있습니다. JSON lines, logfmt, 시각이 붙은 로그 줄 안의 메시지도 있고 그 메시지 앞에 인사말이 붙은 경우도 있어, 구조는 그대로 두고 메시지만 정리하는지 볼 수 있습니다. 라벨은 slopdam 1.1.0이 만든 결정적 결과이고, 바뀌면 안 되는 문장(옵션, URL, 경로, `key=value`, 스택 트레이스, 표, diff)도 섞여 있어 잘못 고치는지도 확인할 수 있습니다. `real` 설정에는 AI 코딩 도구로 만든 실제 오픈소스 프로젝트의 로그 문구 104개와 사람이 판정한 정답이 있어, 실제 코드에서 놓치거나 잘못 고치는 것을 잴 수 있습니다. 그 외 문장은 모두 이 데이터셋을 위해 생성했으며, AI가 쓴 글인지 판별하는 용도는 아닙니다.
