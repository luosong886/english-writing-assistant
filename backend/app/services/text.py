"""文本工具：字数按空白切分统计（前后端口径一致）。"""


def count_words(text: str) -> int:
    return len(text.split())
