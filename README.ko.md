# Quill

[English](README.md) · [확장 예제](extensions/outline.jhp) · [키 설정](src/commands.jhp)

Quill은 [jihoop](https://github.com/jihoop-lang/jihoop)으로 만든 터미널 편집기입니다.
입력과 화면 갱신, 언어 서버 통신, 문서 분석, 확장 실행을 각각 다른 스레드가 맡습니다.
실행 중에 jihoop 코드를 고쳐 명령과 단축키를 바꾸고, 입력창이나 검색 목록도 만들 수 있습니다.

## 첫 실행

x86-64 또는 AArch64 리눅스, UTF-8 터미널, Git, [최신 jihoop 설치본](https://jihoop-lang.github.io/jihoop/#install)이 필요합니다.
`@std/thread.jhp`와 `@std/terminal.jhp`가 들어간 커밋 `03ab3e6` 이후 빌드를 사용하세요.
초기 v0.8.0 태그에는 두 모듈이 없습니다.

```sh
git clone https://github.com/jihoop-lang/quill.git
cd quill
./dev run --init extensions/outline.jhp notes.org
```

처음에는 `jihoop.lock`에 고정한 [tui](https://github.com/jihoop-lang/tui)를 내려받습니다.
`./dev`는 빌드만 하고 `out/quill`을 만듭니다. 직접 빌드한 컴파일러는
`JIHOOP`에 절대 경로를 지정하세요. 지정하지 않으면 `../jihoop/out/jihoop`과
`PATH`의 `jihoop`을 순서대로 찾습니다. 편집기에서 확장이나 컴파일러 검사를 쓸 때도
이 환경 변수를 사용합니다.

### 첫 번째 할 일

`C-`는 Ctrl, `M-`는 Alt입니다. `C-c a`는 Ctrl을 누른 채 c를 누르고,
두 키에서 손을 뗀 다음 a를 누른다는 뜻입니다.

1. 화면 아래에 `C-c a  Add`가 뜨면 `C-c a`를 누르고 `발표 준비`를 입력한 뒤 Enter를 누르세요.
2. `C-c t` 또는 `F6`으로 `TODO → DOING → DONE → 표시 없음` 순서로 상태를 바꿉니다.
   `F6`은 `.org`에서만 동작합니다.
3. `C-c l`은 이 버퍼에서 끝내지 않은 일만 모읍니다. 제목 일부를 입력하고 Enter를 누르면 해당 줄로 이동합니다.
4. `C-c n`으로 다음 제목에 가고 `C-c d`로 현재 줄을 복제합니다.
5. `C-x C-s`로 저장하고 `C-q`로 종료합니다. 저장하지 않은 변경이 있으면 종료 키를 한 번 더 눌러야 버려집니다.

이 기능은 [outline 확장](extensions/outline.jhp)에 있습니다. `.org`와 Markdown의 제목과
간단한 작업 상태를 다룹니다. 일정 관리, 여러 파일을 모은 아젠다, 내보내기는 아직 지원하지 않습니다.

## 키 안내

| 하려는 일 | 키 |
| --- | --- |
| 명령 이름으로 검색하고 실행 | `M-x` 또는 `F2` |
| 키에 연결된 명령과 설명 확인 | `F3`을 누른 다음 키 입력 |
| 입력창, 선택, 대기 중인 응답 취소 | `C-g` 또는 Esc |
| 파일 열기 · 저장 · 새 경로로 저장 | `C-x C-f` · `C-x C-s` · `C-x C-w` |
| 버퍼 선택 · 새 버퍼 · 닫기 | `C-x b` · `C-x n` · `C-x k` |
| 위아래로 나누기 · 다른 창 · 현재 창만 | `C-x 2` · `C-x o` · `C-x 1` |
| 앞뒤 문자 · 위아래 줄 · 줄 처음과 끝 | `C-b` `C-f` · `C-p` `C-n` · `C-a` `C-e` |
| 단어 이동 · 문서 처음과 끝 | `M-b` `M-f` · `M-<` `M->` |
| 선택 시작 · 전체 선택 | `C-Space` · `C-x h` |
| 잘라내기 · 복사 · 붙여넣기 · 줄 끝까지 잘라내기 | `C-w` · `M-w` · `C-y` · `C-k` |
| 실행 취소 · 다시 실행 | `C-z` · `M-_` |
| 검색 · 다음 일치 항목 · 확정 | `C-s` · `C-s` · Enter |
| 줄 번호로 이동 · 제목과 선언 검색 | `M-g g` · `M-i` |
| 확장 다시 불러오기 · 저장한 파일에 `jihoop check` 실행 | `C-c r` · `C-c C-k` |
| 설명 보기 · 완성 후보 · 다음 진단 | `F1` · `M-/` · `F8` |
| 종료 | `C-q` 또는 `C-x C-c` |

터미널이 단축키를 먼저 처리하면 `F2`로 같은 명령을 검색하세요. 입력창에서는
`C-u`로 입력을 지우고, 목록은 방향키나 `C-n`, `C-p`로 선택합니다.
`M-w`와 `C-y`는 편집기 내부의 복사 버퍼를 씁니다.

## 확장 작성하기

`--init FILE`이 없으면 `$XDG_CONFIG_HOME/quill/init.jhp` 또는
`~/.config/quill/init.jhp`를 찾습니다. `--no-init`은 자동 로딩을 끕니다.
프로젝트 디렉터리에서 초기화 파일을 자동으로 찾지 않습니다.

예를 들어 아래 내용을 저장소 루트의 `init.jhp`로 저장하고
`./dev run --init init.jhp`로 실행하세요. `C-c h`로 이름을 받아 문장을 넣습니다.

```jihoop
import "extension.jhp" as q
import "@std/arena.jhp" { join }

fn main() {
    let e = q.editor()
    q.command(e, "hello", "C-c h", "Insert a greeting")
    q.bind_for(e, "markdown", "F5", "hello")
    if !q.ready(e) { return }
    while q.next(e) {
        if e.answer == null { q.ask(e, "Name") }
        else { q.insert(e, join(e.mem, "안녕하세요, ", e.answer)) }
    }
}
```

초기화 파일이 다른 디렉터리에 있으면 `extension.jhp`의 경로를 그 파일 기준으로 바꾸세요.
`C-c r`로 새 프로그램이 컴파일되고 명령 목록이 검증되면 교체합니다. 오류가 나면 이전 확장을 유지합니다.
[확장 API와 수명 규칙](docs/extensions.md)에서 키 설정, 훅, 편집 및 대화형 명령 예제를 볼 수 있습니다.

**신뢰하는 프로그램만 실행하세요.** 확장은 `jihoop run --offline`으로 실행하는 별도 네이티브 프로세스입니다.
사용자 권한으로 파일과 네트워크에 접근할 수 있고 호출할 때 현재 문서의 내용을 받습니다.
언어 서버도 별도 프로세스로 실행하며 활성 파일의 내용을 받습니다.

## 언어 서버 사용하기

```sh
./dev run --lsp lean --lsp-arg --server Hello.lean
./dev run --lsp clangd main.c
```

설치된 서버 실행 파일을 지정합니다. 인수마다 `--lsp-arg`를 붙이세요.
현재 작업 디렉터리가 프로젝트 루트이고, 필요하면 `--language ID`로 서버에 보낼 언어를 지정합니다.
`F1`으로 연 긴 도움말은 PageUp과 PageDown으로 읽고 `C-g`로 닫습니다.
서버가 응답하지 않을 때는 `M-x restart-lsp`로 재시작하세요.

현재 한 세션에서 표준 입출력을 사용하는 서버 한 개가 활성 파일을 처리합니다.
UTF-16 위치, 전체 동기화와 증분 동기화, 진단, 도움말, 기본 완성을 지원합니다.
스니펫과 여러 위치 동시 수정이 필요한 완성은 적용하지 않습니다.
jihoop 파일은 별도 언어 서버 없이도 저장 후 `C-c C-k`로 검사할 수 있습니다.

## 파일과 테스트

NUL이 없는 16 MiB 이하 UTF-8 일반 파일을 엽니다. LF와 CRLF를 인식하고 저장 전에
디스크의 변경 여부를 확인합니다. 새 경로에 저장할 때는 기존 파일을 덮어쓰지 않습니다.
심볼릭 링크는 대상 경로를 직접 열고, 하드 링크가 여러 개인 파일은 새 경로에 저장하세요.
저장할 때 같은 디렉터리의 임시 파일을 교체하므로 일반 권한 비트 이외의 소유권, ACL, 확장 속성은 유지되지 않을 수 있습니다.
강제 종료 시 자동 복구 기능은 없습니다.

`./dev test`는 Python 3.9 이상과 jihoop으로 `-O0`과 `-O3`에서 테스트합니다.
가상 터미널에서 한글 입력, 확장 재로딩, 저장 충돌과 응답이 멈춘 언어 서버를 검사합니다.
실제 Lean 4 서버는 `python3 -B tests/lean.py out/quill /path/to/lean`으로 별도로 검사할 수 있습니다.

[Apache-2.0](LICENSE)
