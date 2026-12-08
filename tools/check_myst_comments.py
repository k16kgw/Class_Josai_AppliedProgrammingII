"""MyST本文に表示されるHTMLコメントをビルド前に検出する．"""

from pathlib import Path
import re
import sys


FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
LITERAL_DIRECTIVES = {"code-block", "code-cell", "sourcecode", "mermaid", "math", "raw"}


def comment_lines(source):
    """コード例の内容を除き，HTMLコメントを含む行番号を返す．"""
    literal = None
    directives = []
    for number, line in enumerate(source.splitlines(), 1):
        match = FENCE.match(line)
        if literal:
            if match:
                marker, tail = match.groups()
                if marker[0] == literal[0] and len(marker) >= literal[1] and not tail.strip():
                    literal = None
            continue
        if match:
            marker, tail = match.groups()
            tail = tail.strip()
            fence = (marker[0], len(marker))
            if not tail and directives and fence[0] == directives[-1][0] and fence[1] >= directives[-1][1]:
                directives.pop()
            else:
                directive = re.match(r"\{([^}]+)\}", tail)
                if directive and directive[1] not in LITERAL_DIRECTIVES:
                    directives.append(fence)
                else:
                    literal = fence
            continue
        text = re.sub(r"(`+).*?\1", "", line)
        if re.search(r"(?<!\\)<!--", text) or re.fullmatch(r"\s*-->\s*", text):
            yield number


def main():
    root = Path(__file__).resolve().parents[1]
    paths = [root / "intro.md", *sorted((root / "contents").rglob("*.md")), root / "data/README.md"]
    errors = []
    for path in paths:
        for number in comment_lines(path.read_text(encoding="utf-8")):
            errors.append(f"{path.relative_to(root)}:{number}: HTMLコメントを行頭 % のコメントに変更してください．")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"MySTコメント確認: {len(paths)}ファイルに問題はありません．")
    return 0


if __name__ == "__main__":
    sys.exit(main())
