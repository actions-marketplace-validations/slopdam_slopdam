# VS Code용 slopdam

[English](README.md) | [한국어](README.ko.md)

AI 코딩 도구가 로그 메시지에 남기는 흔적을 찾아 고칩니다. 긴 대시와 한글 `ㅡ`, 이모지, 마크다운 굵게와 제목, 글머리 기호, 둥근 따옴표, 구분선, 그리고 `strong` 단계에서는 `Great news!` 같은 인사말까지 다룹니다.

```
logger.info("✅ **Saved** 3 rows — done! 🎉")
                바뀐 결과
logger.info("Saved 3 rows: done!")
```

[slopdam](https://github.com/slopdam/slopdam)의 규칙을 편집기 안에서 돌립니다. Python, 서버, 네트워크가 필요 없습니다. npm 패키지 `@slopdam/core`와 같은 엔진이고, Python, Go, Java의 slopdam과 결과가 같습니다.

## 하는 일

- 찾은 흔적을 문자열 위에 경고로 표시합니다. 규칙 ID와 고칠 내용이 함께 나옵니다(보고만 하는 규칙은 `Information`).
- 빠른 수정(`Ctrl+.` / `Cmd+.`): 하나만 고치거나, 파일 안의 문자열을 모두 고칩니다.
- 명령: **slopdam: Fix all in this file**, **slopdam: Clean selected text**.
- 로그나 출력 호출로 보이는 줄(`logger.info(`, `console.log(`, `print(`, `fmt.Println(`, `slog.Info(` 등)의 문자열을 하나씩 검사하므로, 문자열 밖의 코드는 바뀌지 않습니다. JavaScript, TypeScript, Go에서는 템플릿 리터럴도 포함합니다.
- 주석에 `slopdam: ignore`가 있는 줄은 건너뛰고, `slopdam: ignore[emoji]`는 규칙 묶음 하나만 건너뜁니다.

## 설정

| 설정 | 기본값 | |
|---|---|---|
| `slopdam.profile` | `reader` | `reader`는 사람용 평문, `dev`는 도구용(`[OK]`, `[FAIL]`, ` - `) |
| `slopdam.level` | `basic` | `strong`이면 한국어 군더더기 표현과 알려진 인사말 약 80개도 지움 |
| `slopdam.dashInline` | `colon` | `reader`에서 단어 사이 대시를 무엇으로 바꿀지(`colon`, `comma`, `hyphen`, `space`) |
| `slopdam.scope` | `logCalls` | `strings`면 한 줄짜리 문자열을 모두 검사 |
| `slopdam.languages` | Python, JavaScript, TypeScript, Go, Java, Kotlin, Rust, Ruby, PHP, Swift | 검사할 언어 ID |
| `slopdam.enable` | `true` | |

## 개발

```bash
cd vscode
npm ci
npm test                     # 문자열 검사기, VS Code 없이
npm run package              # slopdam-<버전>.vsix
node test/integration/launch.mjs "/Applications/Visual Studio Code.app/Contents/MacOS/Code"   # VS Code 안에서, 임시 프로필
```

통합 테스트는 빠른 수정 제공자를 직접 호출합니다. VS Code 1.137은 개발 중인 확장이 등록한 코드 액션을 `vscode.executeCodeActionProvider`로 돌려주지 않기 때문입니다.

Apache-2.0.
