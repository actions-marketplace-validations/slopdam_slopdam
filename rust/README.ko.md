<p align="center">
  <img src="https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/logo.png" alt="slopdam 로고: 엉킨 선을 댐이 막고 곧은 선만 흘러나감" width="140">
</p>

<h1 align="center">Rust용 slopdam</h1>

<p align="center"><i><a href="https://github.com/slopdam/slopdam">slopdam</a>의 Rust 구현입니다. 긴 대시, 이모지, 구분선, 마크다운이 로그에 남지 않게 합니다.</i></p>

<p align="center"><a href="https://github.com/slopdam/slopdam/blob/main/rust/README.md">English</a> | <b>한국어</b></p>

`slopdam` 크레이트는 AI 코딩 도구가 로그 메시지와 콘솔 출력에 남기는 흔적을 지웁니다. 긴 대시와 비슷한 선(한글 `ㅡ` 포함), 장식용 이모지, 구분선, 마크다운 굵게, 둥근 따옴표, 보이지 않는 문자입니다. Python, JavaScript, Go, Java의 slopdam과 결과가 똑같습니다. 모두 같은 [conformance 케이스](https://github.com/slopdam/slopdam/blob/main/spec/README.ko.md)로 검증하기 때문입니다.

```text
input : ✅ **Saved** — 3 rows processed 🎉
reader: Saved: 3 rows processed
dev   : [OK] Saved - 3 rows processed
```

- `reader` (기본값): 사람이 읽는 평문. CLI 메시지, 알림, 보고서에 씁니다.
- `dev`: 로그 파일과 수집기를 위한 grep하기 쉬운 텍스트. 상태 이모지는 지우지 않고 `[OK]`, `[FAIL]`, `[WARN]`으로 바꿉니다.

## 설치

Rust 1.80 이상.

```bash
cargo add slopdam                      # 정리 엔진
cargo add slopdam --features tracing   # tracing-subscriber 필드 포매터까지
```

## 사용

```rust
use slopdam::{Options, Sanitizer, LEVEL_ERROR};

assert_eq!(slopdam::clean("✅ **Saved** — 3 rows 🎉"), "Saved: 3 rows");
assert_eq!(slopdam::clean("✅ **저장 완료** ㅡ 3건 처리했습니다! 🎉"), "저장 완료: 3건 처리했습니다.");

let dev = Sanitizer::new(&Options { profile: "dev".into(), ..Default::default() }).unwrap();
assert_eq!(dev.clean("✅ Upload done — 3 files"), "[OK] Upload done - 3 files");
assert_eq!(dev.clean_level("❌ Upload failed", Some(LEVEL_ERROR)), "Upload failed"); // 로그 레벨이 이미 말해 줌

let found = dev.findings(r#"log.info("🚀 Started — ok")"#);
let spans: Vec<_> = found.iter().map(|f| (f.rule_id.as_str(), f.start, f.end)).collect();
assert_eq!(spans, [("emoji.pictograph", 10, 15), ("dash.run", 22, 27)]); // 바이트 위치
```

| 옵션 | 값 | 기본값 |
|---|---|---|
| `profile` | `"reader"`, `"dev"` | `"reader"` |
| `level` | `"basic"`, `"strong"`(한국어 군더더기 표현과 알려진 인사말도 지움), `"strict"`(ASCII가 아닌 기호도 모두 보고) | `"basic"` |
| `disable` | 끌 규칙 ID나 묶음, 예: `vec!["emoji".into()]`, `vec!["dash.run".into()]` | 없음 |
| `dash_inline` | `reader`에서 단어 사이 대시를 무엇으로 바꿀지: `"colon"`, `"comma"`, `"hyphen"`, `"space"` | `"colon"` |

`Sanitizer`는 호출할 때마다 무언가를 컴파일하지 않습니다. 규칙은 프로세스마다 한 번 컴파일됩니다. `Send`이고 `Sync`입니다.

## tracing

`tracing` 기능을 켜면 `slopdam::tracing::CleanFields`를 `tracing_subscriber::fmt`의 필드 포매터로 쓸 수 있습니다. 각 이벤트의 메시지는 정리해서 쓰고, 다른 필드는 그대로 씁니다. 이벤트 자체는 바꾸지 않으므로 다른 레이어는 원본을 그대로 봅니다.

```rust,ignore
use slopdam::tracing::CleanFields;

tracing_subscriber::fmt().fmt_fields(CleanFields::default()).init();
tracing::info!(rows = 3, "✅ **Saved** — done 🎉");
// INFO app: Saved: done rows=3
```

`CleanFields::new(sanitizer)`에는 어떤 `Sanitizer`든 넣을 수 있습니다. 로그 파일용으로 dev 프로필을 넣는 식입니다.

## 다른 언어와 결과를 맞추는 방법

규칙은 Rust로 쓰지 않았습니다. slopdam의 언어 중립 spec(`src/spec.json`, 저장소 `spec/rules.json`의 사본)에서 읽고, 문맥에 따라 판단하는 동작만 코드로 썼습니다. 테스트는 conformance 케이스를 모두 돌리고, 무작위 입력 4만 개에서 출력과 findings가 Python 기준 구현과 정확히 같습니다.

Apache-2.0. 규칙, 다른 언어, 린터는 [메인 저장소](https://github.com/slopdam/slopdam/blob/main/README.ko.md)를 보세요.
