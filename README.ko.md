<p align="center">
  <img src="https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/logo.png" alt="slopdam logo: tangled lines held back by a dam, straight lines flowing out" width="140">
</p>

<h1 align="center">slopdam</h1>

<p align="center"><i>로그로 흘러드는 AI slop을 막는 댐: 긴 대시, 이모지, 구분선, 마크다운이 로그에 남지 않게 합니다.</i></p>

<p align="center"><a href="https://github.com/slopdam/slopdam/blob/main/README.md">English</a> | <b>한국어</b></p>

<p align="center">
  <a href="https://github.com/slopdam/slopdam/actions/workflows/ci.yml"><img src="https://github.com/slopdam/slopdam/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://pypi.org/project/slopdam/"><img src="https://img.shields.io/pypi/v/slopdam.svg" alt="PyPI"></a>
  <a href="https://pypi.org/project/slopdam/"><img src="https://img.shields.io/pypi/pyversions/slopdam.svg" alt="Python 버전"></a>
  <a href="https://github.com/slopdam/slopdam/blob/main/spec/README.ko.md"><img src="https://img.shields.io/badge/spec-conformance%20tested-informational.svg" alt="명세: 적합성 테스트"></a>
  <a href="https://github.com/slopdam/slopdam/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue.svg" alt="라이선스: Apache-2.0"></a>
  <a href="https://doi.org/10.5281/zenodo.25688761"><img src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25688761-blue.svg" alt="DOI: 10.5281/zenodo.25688761"></a>
</p>

slopdam은 AI 코딩 도구가 로그 메시지와 콘솔 출력에 남기는 흔적을 걷어냅니다. 긴 대시와 그와 닮은 선(한글 `ㅡ` 포함), 장식 이모지, 구분선, 마크다운 굵은 글씨, 둥근 따옴표, 보이지 않는 문자가 대상입니다. 로그가 출력될 때 정리하고, 커밋하기 전에 소스 코드에서 찾아 고칩니다.

같은 흔적이라도 누가 읽느냐에 따라 다르게 바꿉니다.

```
입력  : ✅ **저장 완료** ㅡ 2024–2025년 데이터 3건 처리했습니다! 🎉
reader: 저장 완료: 2024~2025년 데이터 3건 처리했습니다.
dev   : [OK] 저장 완료 - 2024-2025년 데이터 3건 처리했습니다!
```

- `reader`(기본): 사람이 읽는 글. CLI 메시지, 알림, 보고서에 씁니다.
- `dev`: 검색하기 쉬운 글. 로그 파일과 수집기에 씁니다. 상태 이모지는 지우지 않고 `[OK]`, `[FAIL]`, `[WARN]`으로 바꿉니다.

![slopdam 데모: Python 앱이 화면에는 reader 문장을, 파일에는 dev 문장을 남기고, slopdam check가 Python과 JavaScript 로그 호출의 흔적을 찾고, slopdam fix가 diff를 보여 주고, 파이프로 slopdam clean을 쓰고, JSON 줄과 logfmt 줄과 표가 섞인 로그를 구조를 유지한 채 정리하는 화면](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/demo-ko.gif)

<sub>샘플 프로젝트에서 <code>scripts/demo/make_demo.py</code>로 실제 실행해 녹화했습니다. 화면의 출력은 모두 slopdam이 실제로 출력한 내용입니다.</sub>

## 주요 기능

- 엔진 하나, 프로필 둘. 탐지는 같고, `reader`는 사람이 읽기 좋은 문장을, `dev`는 도구가 쓰기 좋은 정보를 남깁니다. 로거 하나로 화면에는 `reader`, 파일에는 `dev`를 동시에 보낼 수 있습니다.
- 출력되는 순간 정리합니다. `logging` 포맷터와 필터, structlog 프로세서, loguru 패처를 제공합니다. 핸들러마다 따로 처리하고, 트레이스백은 건드리지 않으며, 구분선뿐인 로그는 버립니다.
- 구조를 지킵니다. JSON lines와 logfmt에서는 메시지만 정리하고 줄은 유효하게 남깁니다(문자열 안의 둥근 따옴표는 `\"`가 됩니다). 표, 정렬된 열, 스택 트레이스, diff는 들어온 그대로 나갑니다.
- 커밋 전에 찾아냅니다. `slopdam check`는 Python은 문법 트리로, JavaScript, TypeScript, Java, Kotlin, Go, Rust, Ruby, PHP, Swift는 줄 단위로 읽고, 로그와 print 호출만 봅니다.
- Python은 안전하게 고칩니다. `slopdam fix`는 문자열 리터럴 안의 글자만 바꿉니다. 따옴표, 접두어, 이스케이프, f-string 표현식, `%s` 서식 자리는 그대로 두고, 고친 파일이 컴파일되지 않으면 쓰지 않습니다.
- 한국어를 압니다. 한글 `ㅡ`의 세 가지 코드 포인트, 한글 뒤의 `!`를 처리하고, `reader`에서는 숫자 범위를 한국어 표기대로 `~`로 쓰며, 한글, 한자, 가나 본문은 건드리지 않습니다.
- 보수적으로 동작합니다. URL, 인라인 코드, `key=value`의 값(logfmt 줄의 메시지는 제외), 파일 경로는 보호하고, 날짜, 명령줄 옵션, `__name__`을 흔적으로 착각하지 않습니다. 규칙은 결정적이고, 두 번 정리해도 바뀌지 않는지 속성 기반 테스트로 확인합니다.
- CI에 바로 붙습니다. pre-commit 훅, PR에 주석을 다는 GitHub Action, 코드 스캐닝용 SARIF, JSON 출력, 편집기용 표준 입력 검사를 지원합니다. 모든 결과에는 규칙 ID가 있어 끄거나 줄 단위로 무시할 수 있습니다.
- 다른 언어로 넓힐 준비가 되어 있습니다. 동작은 언어 중립 [명세](https://github.com/slopdam/slopdam/blob/main/spec/README.ko.md)와 적합성 사례로 적혀 있습니다. JavaScript, TypeScript 패키지 [@slopdam/core](https://github.com/slopdam/slopdam/blob/main/js/README.ko.md)와 [Go 모듈](https://github.com/slopdam/slopdam/blob/main/go/README.ko.md), [Java 라이브러리](https://github.com/slopdam/slopdam/blob/main/java/README.ko.md), [Rust 크레이트](https://github.com/slopdam/slopdam/blob/main/rust/README.ko.md)는 이미 모든 사례를 통과합니다.
- 실행 의존성이 없습니다. Python 3.9~3.13, 타입 정보 포함.

## 화면

| 로그 출력 정리 (화면은 reader, 파일은 dev) | Python과 JavaScript에서 흔적 찾기 |
|---|---|
| ![python app.py는 reader 문장을 출력하고, app.log에는 [OK] 태그가 붙은 dev 문장이 남으며, 구분선은 버려진 화면](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/logging-ko.png) | ![slopdam check가 흔적마다 파일, 줄, 열, 규칙 ID, 수정안을 보여 주는 화면](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/check-ko.png) |
| **Python 문자열 리터럴 수정 미리 보기** | **파이프로 어떤 프로그램의 출력이든 정리** |
| ![slopdam fix --diff가 %d 서식 자리를 그대로 둔 채 로그 호출을 고친 diff를 보여 주는 화면](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/fix-ko.png) | ![echo 출력을 slopdam clean과 slopdam --profile dev clean에 넘긴 화면](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/pipe-ko.png) |
| **JSON lines, logfmt, 표는 그대로 유지** | **브라우저에서 써 보기** |
| ![JSON 줄, logfmt 줄, kubectl 표가 섞인 로그에서 slopdam clean이 메시지만 정리하고, JSON 문자열 안의 따옴표는 이스케이프하며, 표의 열은 그대로 둔 화면](https://raw.githubusercontent.com/slopdam/slopdam/main/docs/assets/structured-ko.png) | [huggingface.co/spaces/slopdam/slopdam](https://huggingface.co/spaces/slopdam/slopdam): 로그 메시지를 붙여 넣으면 `reader`와 `dev` 결과와 흔적 목록을 보여 줍니다. 입력은 서버로 보내지 않습니다. |

## 설치

Python 3.9 이상에서 동작하고, 실행에 필요한 의존성은 없습니다. 선택 사항인 인사말 모델은 따로 설치합니다([인사말](#인사말) 참고).

```bash
pip install slopdam
```

## 로그 출력 정리

```python
import logging
from slopdam import PlainFilter, PlainFormatter

console = logging.StreamHandler()                    # 사람이 읽는 화면
console.setFormatter(PlainFormatter("%(message)s"))  # reader 프로필
console.addFilter(PlainFilter())                     # 구분선만 찍는 로그는 버림

file = logging.FileHandler("app.log")                # 도구가 읽는 파일
file.setFormatter(PlainFormatter("%(asctime)s %(levelname)s %(message)s", profile="dev"))
file.addFilter(PlainFilter(profile="dev"))

logging.basicConfig(level=logging.INFO, handlers=[console, file])
logging.info("✅ 처리 %s건 ㅡ 완료!", 3)
# 화면    : 처리 3건: 완료.
# app.log : 2026-11-23 ... INFO [OK] 처리 3건 - 완료!
```

- 원본 로그 레코드는 바꾸지 않으므로 핸들러마다 다른 프로필을 쓸 수 있습니다.
- 트레이스백, URL, 인라인 코드, `key=value`의 값, 파일 경로는 건드리지 않습니다.

structlog와 loguru도 같은 방식으로 씁니다. slopdam이 두 라이브러리를 필요로 하지는 않습니다.

```python
from slopdam.integrations.structlog import SlopdamProcessor
structlog.configure(processors=[structlog.processors.add_log_level,
                                SlopdamProcessor(profile="dev"),
                                structlog.processors.JSONRenderer()])

from slopdam.integrations.loguru import SlopdamPatcher
logger = logger.patch(SlopdamPatcher(profile="dev"))
```

structlog 프로세서는 이벤트 메시지만 정리합니다. 다른 필드도 정리하려면 `keys=["note"]`처럼 넘깁니다.

## 소스 코드 검사와 수정

```bash
slopdam check src/                # 로그와 print 호출의 흔적을 알림. 있으면 exit 1
slopdam --profile dev check src/  # 수정안을 dev 방식으로
slopdam fix --diff src/           # Python 문자열 리터럴 수정 미리 보기
slopdam fix src/                  # 실제로 고치기
slopdam fix --verify src/         # 고치되, 다른 것은 바뀌지 않았음을 확인
git diff | slopdam check -        # 표준 입력의 텍스트 검사
cat app.py | slopdam check --stdin-filename app.py -   # 표준 입력을 그 파일처럼 검사
```

```
src/sync.py:8:18: emoji.pictograph '✅' -> ''
src/sync.py:8:25: dash.run 'ㅡ' -> ': '
```

Python 파일은 문법 트리로 읽기 때문에 문자열이 정확히 어디서 시작하고 끝나는지 압니다. `slopdam fix`는 문자열 내용만 고칩니다. 따옴표, 접두어, 이스케이프, f-string 표현식, `%s` 같은 서식 자리는 그대로 두고, 결과가 컴파일되지 않으면 파일을 쓰지 않습니다. 메시지에 들어가는 안쪽 문자열도 검사합니다. `+`, `%`, `.format()`의 양쪽, `a if c else b`의 두 갈래, `tr(...)`이나 `_(...)` 같은 번역 함수의 인자입니다. 다른 언어는 줄 단위로 검사하며, 템플릿 리터럴(`` `...${x}...` ``)도 포함합니다.

`--verify`를 주면 고친 파일을 쓰기 전에 확인합니다. 문자열 값을 비운 문법 트리, 그리고 문자열 리터럴 밖의 모든 토큰(이름, 연산자, 주석, 들여쓰기와 그 사이의 공백)이 고치기 전과 같아야 합니다. 통과하지 못한 파일은 건드리지 않고 이유와 함께 알리며, 명령은 `3`으로 끝납니다. CI나 에이전트처럼 사람이 지켜보지 않는 곳에서 `fix`를 돌릴 때 쓰십시오.

디렉터리를 검사할 때는 git이 무시하는 파일, 빌드와 캐시 폴더(`node_modules`, `dist`, `.next`, `coverage` 등), 압축된 파일은 건너뜁니다.

특정 줄을 건너뛰려면 `# slopdam: ignore`를, 규칙 군 하나만 건너뛰려면 `# slopdam: ignore[emoji]`를 붙입니다.

## 리포트

`slopdam report`는 코드베이스의 흔적을 1,000줄당 개수로, 규칙별, 폴더별로 셉니다. 흔적이 어디에 있는지, 그 수가 줄어드는지를 볼 수 있습니다. `check`와 같은 파일, 범위, 설정을 쓰고, 언제나 `0`으로 끝납니다.

```bash
slopdam report src/                      # 텍스트
slopdam report --format json src/        # 스크립트와 대시보드용
slopdam report --format markdown src/ >> "$GITHUB_STEP_SUMMARY"
slopdam report --depth 1 src/            # 폴더를 더 얕게 묶기(기본 2, 0: 전체 경로)
```

```
slopdam report: 42 file(s), 6,310 lines, 18 finding(s), 2.85 per 1,000 lines
profile=reader level=basic scope=log-calls

By rule
  rule              findings  per 1,000
  emoji.pictograph        11       1.74
  dash.run                 7       1.11
```

발견 수를 셀 뿐, 점수나 등급은 매기지 않습니다. 코드나 글이 맞는지, 좋은지는 테스트와 리뷰, 다른 린터가 판단할 일입니다.

## 설정

`slopdam.toml` 또는 `pyproject.toml`의 `[tool.slopdam]` 표를 읽습니다. 명령줄 옵션이 우선합니다.

```toml
profile = "dev"
level = "basic"
disable = ["emoji.status"]

[lint]
scope = "log-calls"   # log-calls | strings | all
exclude = ["tests/**"]
```

## pre-commit과 CI

```yaml
repos:
  - repo: https://github.com/slopdam/slopdam
    rev: v1.3.0
    hooks:
      - id: slopdam
```

GitHub Actions에서는 발견한 흔적을 PR에 주석(annotation)으로 표시합니다([GitHub Marketplace의 slopdam](https://github.com/marketplace/actions/slopdam)).

```yaml
- uses: actions/checkout@v7
- uses: slopdam/slopdam@v1.3.0
  with:
    paths: src/
    summary: "true"   # 선택: 작업 요약에 slopdam report 추가
```

`slopdam check --format`은 `json`, `github`(워크플로 주석), `sarif`(GitHub 코드 스캐닝 등 SARIF 뷰어)로도 출력합니다.

종료 코드: `0` 깨끗함, `1` 흔적 발견(`fix --diff`에서는 바뀔 내용 있음), `2` 옵션이나 설정 오류, `3` `fix --verify`가 파일을 고치지 않음.

## Claude Code

플러그인이 Claude가 쓰거나 고친 파일마다 로그 메시지를 검사하고, 고칠 내용을 Claude에게 알려 줍니다. 프로젝트의 slopdam 설정을 따릅니다. 평이한 로그 메시지를 쓰는 법을 담은 스킬도 함께 들어 있습니다. slopdam이 설치돼 있어야 합니다(`pip install slopdam`).

```
/plugin marketplace add slopdam/slopdam
/plugin install slopdam@slopdam
```

자세한 내용은 [claude-plugin/README.ko.md](claude-plugin/README.ko.md)에 있습니다.

## MCP 서버

`slopdam mcp`는 Model Context Protocol(stdio)로 에이전트와 편집기에 도구 두 개를 제공합니다. `clean`은 정리한 텍스트를 돌려주고, `check`는 텍스트나 소스 파일의 흔적을 규칙 ID, 위치, 고칠 내용과 함께 알려 주며 아무것도 바꾸지 않습니다. 프로젝트의 slopdam 설정을 따르고, 도구를 부를 때 `profile`, `level`, `dash_inline`, `disable`을 정할 수 있습니다. slopdam 말고는 필요한 것이 없습니다.

```bash
claude mcp add slopdam -- slopdam mcp
```

다른 클라이언트는 MCP 설정에 같은 명령을 넣으면 됩니다.

```json
{"mcpServers": {"slopdam": {"command": "slopdam", "args": ["mcp"]}}}
```

`mcp` 앞에 준 옵션은 기본값이 됩니다. 예: `slopdam --profile dev mcp`.

## VS Code

[vscode/](vscode/README.ko.md)의 확장은 로그 호출 안 문자열의 흔적을 경고로 보여 주고, 하나 또는 파일 전체를 고치는 빠른 수정을 제공합니다. 편집기 안에서 `@slopdam/core`를 돌리므로 Python이 필요 없습니다. [Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=slopdam.slopdam)에서 설치하거나, 확장 보기에서 slopdam을 검색하면 됩니다.

## 파이프

```bash
tail -f app.log | slopdam clean
```

## 모델 출력 스트리밍

모델 출력이 흘러나오는 동안, 사용자에게 닿기 전에 정리합니다. 줄이 끝나는 순간 그 줄을 정리해 내보내고, 조각을 모두 이으면 전체 텍스트에 `clean()`을 한 결과와 정확히 같습니다.

```python
from slopdam.stream import clean_stream, aclean_stream

for piece in clean_stream(chunk.text for chunk in response):   # 문자열을 내는 아무 이터러블
    print(piece, end="", flush=True)

async for piece in aclean_stream(deltas, profile="dev"):         # 문자열을 내는 아무 비동기 이터러블
    ...
```

첫 조각 다음부터는 앞 줄과의 줄바꿈으로 시작하므로, 줄은 끝나는 대로 보입니다. 둘 다 `StreamCleaner`로 동작합니다. `feed(chunk)`는 준비된 텍스트를, `close()`는 나머지를 돌려줍니다. JavaScript에는 `@slopdam/core/stream`에 같은 기능이 있습니다.

## 인사말

`strong` 단계에서는 규칙이 알려진 인사말 약 80개(`Great news!`, `Heads up:`, `살펴보겠습니다.`, `さて、`)를 지웁니다. 목록에 담을 수 없는 인사말은 선택 사항인 모델 [slopdam/chatter-tagger](https://huggingface.co/slopdam/chatter-tagger)가 맡습니다. 영어, 한국어, 일본어, 중국어, 스페인어를 지원합니다. 규칙 다음에 돌고, 줄 맨 앞의 인사말을 지우기만 하며(JSON lines, logfmt, 시각과 레벨이 앞에 붙은 줄에서는 메시지 맨 앞), 지울 때마다 정해진 가드를 통과해야 하므로 확실하지 않은 줄은 그대로 돌아옵니다. 요청할 때만 켜지고 따로 설치합니다(transformers와 torch, 처음 쓸 때 모델 약 540 MB).

```bash
pip install "slopdam[chatter]"
tail -f app.log | slopdam clean --chatter
```

```python
from slopdam.chatter import strip
strip(["좋은 소식이에요, 캐시가 다시 채워졌습니다", "Finally block ran in auth"])
# ['캐시가 다시 채워졌습니다', 'Finally block ran in auth']
```

평가 결과와 한계는 모델 카드에 있습니다. 브라우저에서도 써 볼 수 있습니다. [데모](https://huggingface.co/spaces/slopdam/slopdam)에서 모델을 켜면 int8 버전(129 MB)을 한 번 내려받아 돌립니다.

## 성능

[log-slop](https://huggingface.co/datasets/slopdam/log-slop) test 5,000줄을 한 줄씩 처리한 결과입니다. `reader` 프로필, `basic` 단계, Apple M5 기준입니다.

| | 중앙값 | p99 | 초당 줄 수 |
|---|---:|---:|---:|
| Python 3.11 | 16 µs | 67 µs | 53,000 |
| JavaScript (Node 24) | 5 µs | 22 µs | 169,000 |
| Go 1.27 | 24 µs | 122 µs | 32,000 |
| Rust 1.100 | 26 µs | 132 µs | 30,000 |
| 인사말 모델(선택), CPU | 6.2 ms | 15.8 ms | 144 |

`dev`도 같고, `strong`은 10% 정도 더 걸립니다. 직접 재려면 `python scripts/bench_lines.py`를, 모델까지 재려면 `--chatter`를 붙입니다.

## 다른 언어

slopdam은 어느 언어에서나 같은 방식으로 동작하도록 만들고 있습니다.

- **지금 가능한 것:** `slopdam check`는 JavaScript, TypeScript, Java, Kotlin, Go, Rust, Ruby, PHP, Swift의 로그와 print 호출을 줄 단위로 검사하고, pre-commit 훅과 GitHub Action도 같은 파일을 다룹니다. `slopdam clean`은 파이프로 어떤 프로그램의 출력이든 정리합니다: `node server.js 2>&1 | slopdam clean --profile dev`
- **언어별 패키지:** 동작은 Python과 별개로 [spec/](https://github.com/slopdam/slopdam/blob/main/spec/README.ko.md)에 정의되어 있습니다. 규칙 목록과, 모든 구현이 통과해야 하는 적합성 사례입니다. JavaScript, TypeScript 패키지 [@slopdam/core](https://github.com/slopdam/slopdam/blob/main/js/README.ko.md)는 `js/`에, Go 모듈 [github.com/slopdam/slopdam/go](https://github.com/slopdam/slopdam/blob/main/go/README.ko.md)는 `go/`에 있고 Java 라이브러리 [io.github.slopdam:slopdam](https://github.com/slopdam/slopdam/blob/main/java/README.ko.md)는 `java/`에, `tracing` 포매터를 갖춘 Rust 크레이트 [slopdam](https://github.com/slopdam/slopdam/blob/main/rust/README.ko.md)은 `rust/`에 있고 모두 모든 사례를 통과합니다.

## 규칙

모든 규칙에는 `dash.run`, `emoji.pictograph` 같은 ID가 있고, ID나 군 단위(`--disable emoji`)로 끌 수 있습니다. 프로필은 흔적을 무엇으로 바꿀지를, 레벨은 얼마나 적극적으로 바꿀지를 정합니다. 레벨은 `basic`(기본), `strong`(군더더기 표현도 삭제), `strict`(ASCII 이외의 모든 기호도 보고) 세 가지입니다. 전체 목록은 [docs/RULES.ko.md](docs/RULES.ko.md)에 있고, 규칙마다 패턴과 예시는 문서 사이트의 [규칙 레퍼런스](https://slopdam.github.io/slopdam/ko/rules/)에서 볼 수 있습니다.

## 기여

기여를 환영합니다. [CONTRIBUTING.ko.md](CONTRIBUTING.ko.md)를 읽어 주세요. 모든 커밋에는 DCO 서명(`git commit -s`)이 필요합니다. 보안 문제는 [SECURITY.ko.md](SECURITY.ko.md)의 방법으로 비공개 신고해 주세요. 운영 방식은 [GOVERNANCE.ko.md](GOVERNANCE.ko.md), 커뮤니티 규칙은 [행동 강령](CODE_OF_CONDUCT.ko.md)을 따릅니다.

## 인용

연구나 출판물에 slopdam을 쓰셨다면 인용해 주세요. 인용 정보는 [CITATION.cff](CITATION.cff)에 있고, GitHub의 "Cite this repository" 버튼으로 BibTeX나 APA 형식을 얻을 수 있습니다. DOI [10.5281/zenodo.25688761](https://doi.org/10.5281/zenodo.25688761)은 모든 버전을 대표하며 최신 버전으로 연결됩니다. 사용한 버전을 정확히 밝히려면 그 페이지에서 해당 버전의 DOI를 쓰면 됩니다. 인용은 부탁이며 라이선스 조건은 아닙니다.

```bibtex
@software{slopdam,
  title  = {slopdam: deterministic removal of AI-generated traces from log messages},
  author = {{The slopdam Authors}},
  year   = {2026},
  doi    = {10.5281/zenodo.25688761},
  url    = {https://github.com/slopdam/slopdam}
}
```

## 라이선스

[Apache-2.0](LICENSE). slopdam이나 slopdam으로 만든 것을 재배포할 때는 라이선스와 [NOTICE](NOTICE)의 저작자 표시를 함께 전달해야 합니다. MIT로 배포한 버전은 계속 MIT입니다. 외부 구성 요소는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있습니다.
