---
license: apache-2.0
language:
  - en
  - ko
  - ja
  - zh
  - es
base_model: distilbert/distilbert-base-multilingual-cased
datasets:
  - slopdam/log-slop
pipeline_tag: token-classification
library_name: transformers
tags:
  - logging
  - text-cleaning
  - korean
  - japanese
  - chinese
  - spanish
  - slopdam
metrics:
  - exact_match
---

# slopdam chatter tagger

Removes the chatty openers AI assistants put at the start of log and console messages, in English, Korean, Japanese, Chinese and Spanish, after [slopdam](https://github.com/slopdam/slopdam)'s rules have done the rest.

```
input  : ✅ Great news! **Deployed** api — 3 pods 🎉
slopdam: Great news! Deployed api: 3 pods
tagger : Deployed api: 3 pods

input  : 좋은 소식입니다! 배포 완료
slopdam: 좋은 소식입니다. 배포 완료
tagger : 배포 완료

input  : 🚀 さて、バックアップが完了しました
slopdam: さて、バックアップが完了しました
tagger : バックアップが完了しました

input  : 好的，已将42条记录保存到orders
tagger : 已将42条记录保存到orders

input  : ¡Genial! Migración aplicada en orders
tagger : Migración aplicada en orders
```

slopdam's rules are deterministic and fix dashes, emoji, markdown and the like. Openers are different: there are too many ways to say "Great news!" or "살펴보겠습니다." for a word list, and slopdam's `tone.chatty` rule only reports the few it knows. This model handles that one job.

## How it works

- It never writes text. It tags each word piece KEEP, DELETE or UPPER (keep it with a capital letter), so it can delete words and capitalize the next one, nothing else. Numbers, IDs, URLs and paths cannot be changed, only kept or deleted.
- Every deletion then has to pass a fixed guard (`chatter.py`), or the line is left exactly as it was. A deletion is applied only if it is one run of whole words at the start of a line (after a list or heading marker), ends in punctuation or a Korean connective ending (`-면`, `-로`, `-히`, ...), leaves something behind, and contains no digits, paths, file names, `key=value`, a mix of Latin with Hangul, kana or CJK ideographs, or a log level or label at its start (`panic:`, `ERROR:`, `Caused by:`, `ValueError:`, `경고:`, `エラー：`, `错误：`, `Advertencia:`).
- Japanese and Chinese have no spaces between words, so full-width punctuation (`、，！？。`) also ends a word there. A Japanese or Chinese span ending in a full-width colon is never deleted: there `状態：` or `来源：` is a label far more often than `お知らせです：` is an opener, and the model cannot tell unseen ones apart.
- For the same reason a span that is one Latin word and an ASCII colon (`Source:`, `Nivel:`, `Update:`) is never deleted; `Quick update:` can be.
- Filler adverbs (`Successfully`, `성공적으로`) are out of scope. An unseen one cannot be told from content (Java's `finally` block), so slopdam handles them with a word list.

## Use

```bash
pip install "slopdam[chatter]"
tail -f app.log | slopdam clean --chatter
```

```python
from slopdam.chatter import strip

strip(["Heads up: cache warmed for orders", "Finally block ran in auth", "🚀 さて、バックアップが完了しました"])
# ['Cache warmed for orders', 'Finally block ran in auth', 'バックアップが完了しました']
```

`strip` and `--chatter` run slopdam's rules (reader profile) first, since the model was trained on their output, then the model with its guard. They load this repository at a pinned revision. Calling the model without the guard is not supported. On a JSON line (`msg` or `message`), a logfmt line (`msg`, `message`, `error`, `errmsg`) or a line with a timestamp and level in front, the model sees only the message, and the rest of the line comes back as it was. `chatter.py` here is the same module as `slopdam.chatter`, for use without installing slopdam: `ChatterTagger()(lines)` runs the model and guard on lines you have already cleaned.

### In the browser

`onnx/model_int8.onnx` (129 MB) is an int8 export for [onnxruntime-web](https://www.npmjs.com/package/onnxruntime-web). The [slopdam Space](https://huggingface.co/spaces/slopdam/slopdam) runs it in the page, with `chatter.js` there as the tokenizer, guard and rebuild; nothing is sent to a server. On log-slop `test` it gives the same output as the PyTorch model on 4,484 of 4,487 lines and the same set 10 scores; see the table below. `hf/model/export_onnx.py` makes it, and `hf/model/js_parity.py` checks that `chatter.js` turns the same labels into the same text as `chatter.py` (5,469 lines, all equal).

## Evaluation

Scored on log-slop v8, which adds Spanish (20% of rows), openers inside JSON, logfmt and timestamped lines, and English and Korean label lines (`Severity: high`) to v6. v8 is generated from slopdam 1.1.0. Its `test` split uses message templates, openers, labels, look-alike lines and log shapes that never appear in training, all new in v8: the held-out lists of v6 and v7 were scored on more than once, so they moved to training. Rows with filler adverbs are excluded, since fillers are not this model's job. The handwritten sets are 44 lines each (24 openers, 20 content lines), written by hand with words that are in none of the generator's lists; sets 3 and 4 are English and Korean, 5 to 7 Japanese and Chinese, 8 Spanish, 9 structured lines and 10 all five languages. Set 10 was written before this model was trained and is the gate for this release.

| | v3 | v2 | Release bar |
|---|---:|---:|---:|
| `test`: unseen openers removed (exact match), out-of-scope openers left out | 93.3% (446 of 478) | 81.6% | 90% |
| `test`: same, English / Korean / Japanese / Chinese / Spanish | 80.6% / 92.9% / 97.1% / 97.2% / 100% | 66.7% / 85.8% / 94.1% / 97.2% / 70.2% | |
| `test`: unseen openers removed, all | 91.2% (446 of 489) | 79.8% | |
| `test`: other rows left unchanged | 100% (3,998) | 94.6% | 99.5% |
| `test`: hard negatives left unchanged | 100% (1,158) | | 100% |
| Handwritten set 10: content lines left unchanged | 20 of 20 | 18 of 20 | 20 of 20 |
| Handwritten set 10: openers removed | 23 of 24 | 23 of 24 | 18 of 24 |
| Handwritten sets 3 / 4 (en, ko): openers removed | 20 / 16 of 24 | 23 / 20 of 24 | |
| Handwritten sets 5 / 6 / 7 (ja, zh): openers removed | 18 / 22 / 20 of 24 | 18 / 22 / 21 of 24 | |
| Handwritten sets 8 (es) / 9 (structured): openers removed | 19 / 23 of 24 | 17 / 20 of 24 | |
| int8 ONNX: `test` unseen openers, out of scope left out / all | 93.9% (449 of 478) / 91.8% | | 90% |
| int8 ONNX: other rows / set 10 | 100% / 20 of 20, 23 of 24 | | |
| int8 ONNX: per line on CPU (onnxruntime), median / p99 | 4.3 ms / 14.8 ms | | |

Out of scope are openers the guard keeps by design: Japanese and Chinese ones ending in `：` (`朗報があります：`) and one Latin word with a colon. v2 was scored with the same guard. Sets 3 to 9 leave every content line alone with both models, except two lines of set 4 (`{"level":"info","msg":"Great news! Synced 3 records"}`, `level=info msg="Nice, cache warmed" shard=2`): they were written when openers inside structured lines were kept, and both models now remove those openers, as slopdam has done since 1.1.0. The opener set 10 misses is `一切顺利！` inside a logfmt line.

v3 removes fewer English and Korean openers than v2 on sets 3 and 4 (`Huge win!`, `Okey-dokey:`, `기분 좋은 소식.`). On v8 `test`, v2 changes 5.4% of the lines it should leave alone, almost all of them held-out labels in English, Korean and Spanish (`Target host:`, `담당자:`, `Servidor destino:`); v3 changes none.

How the bar was met, in full. This is the third round on Spanish and structured lines and the first on v8. The first two (on v7) were not released: the first deleted held-out Spanish labels (`Remitente:`, `Nivel:`) and left 98.3% of the other test rows unchanged; the second, with 44 Spanish labels in train instead of 16, still deleted `Nivel:` (99.25%) and removed fewer Korean openers. For this round the guard gained the rule for one Latin word and a colon, the same reasoning as the full-width colon rule; the generator gained English and Korean label lines, more Korean openers and a larger Korean share; a new `test` split was drawn with new held-out openers, labels and look-alike lines and a new seed; and set 10 was written before training. Set 10 and the new `test` split were each used once, on this model. Earlier: v2 was the second training round on v6, gated by set 7, after the full-width colon rule was added; v1 was the fourth round on v4, gated by set 3, with guard rules for `-서` endings, mixed Latin and Hangul and log levels added after seeing test failures; a model retrained on v5 and a character model trained from scratch were not released.

## Limits

- Trained only on synthetic log messages from [log-slop](https://huggingface.co/datasets/slopdam/log-slop). Long prose, chat transcripts and languages other than English, Korean, Japanese, Chinese and Spanish are out of scope.
- It misses openers that look like content or have no punctuation (`Plot twist:` was kept, `Right, so ...` was kept), and English openers that look like labels (`Gentle reminder:`, `Spoiler alert:`). When unsure it keeps the line, by design. English is the weakest language (80.6% of unseen openers).
- Japanese and Chinese openers that end in `：`, and Latin openers that are one word and a colon (`Update:`), are never removed.
- It is not an AI-text detector and says nothing about who wrote a line.

## Training

- Base: [distilbert-base-multilingual-cased](https://huggingface.co/distilbert/distilbert-base-multilingual-cased) (Apache-2.0, pretrained on Wikipedia in 104 languages).
- Data: 88,899 rows of log-slop v8 `train` without filler rows, labels derived from `reader` and `target`; 3 epochs, AdamW, learning rate 5e-5 with a one-cycle schedule, batch 32, on an Apple M-series GPU (66 minutes).
- Code: `hf/model/finetune.py` and `hf/model/chatter.py` in the slopdam repository.
- int8 ONNX: dynamic quantization with one scale per output channel. For v2, one scale per tensor was tried first and scored 89.9% of unseen openers on v6 `test`, under the bar; per channel was picked after seeing that and is used since.

## License

Apache-2.0, the license of the base model. The slopdam code is Apache-2.0 too; the training data is MIT.

## 한국어 요약

AI 도구가 로그 맨 앞에 붙이는 인사말(`좋은 소식입니다!`, `Heads up:`, `さて、`, `好的，`, `¡Genial!`)을 영어, 한국어, 일본어, 중국어, 스페인어에서 지우는 모델입니다(v3). slopdam 규칙으로 먼저 정리한 텍스트에 씁니다. 글자를 새로 쓰지 않고 단어를 지우거나 첫 글자를 대문자로 바꾸기만 하며, 줄 맨 앞의 한 덩어리이고 문장 부호나 연결 어미로 끝나고 숫자, 경로, 파일 이름이 없을 때만 지웁니다. 조건이 맞지 않으면 그 줄은 원문 그대로 둡니다. `panic:`, `경고:`, `エラー：` 같은 로그 레벨과 라벨은 지우지 않고, 일본어와 중국어에서 `：`로 끝나는 구간과 라틴 문자 한 단어에 콜론이 붙은 구간(`Source:`)은 라벨일 때가 많아 지우지 않습니다. JSON, logfmt, 시각이 붙은 로그 줄에서는 메시지만 봅니다. log-slop v8 test에서 학습에 없던 인사말의 93.3%를 지웠고(위 두 경우 제외, 전부 세면 91.2%), 그대로 둬야 할 줄은 하나도 바꾸지 않았습니다(v2는 5.4%를 바꿈). 영어가 가장 약하고(80.6%), 영어와 한국어 손글씨 세트에서는 v2보다 인사말을 덜 지웁니다. 브라우저용 int8 ONNX(`onnx/model_int8.onnx`, 129 MB)도 있으며, test 4,487줄 중 4,484줄에서 PyTorch 모델과 같은 결과를 냅니다. [데모](https://huggingface.co/spaces/slopdam/slopdam)에서 써 볼 수 있습니다. 기준을 맞추기까지의 과정(평가 세트를 새로 쓴 이유, 가드 규칙을 더한 시점)은 위 Evaluation에 모두 적었습니다.
