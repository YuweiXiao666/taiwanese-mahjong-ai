import re
import json

def json_pretty_inline_lists(obj, indent=4) -> str:
    """
    將 json.dumps 的輸出中 list 換行壓成一行，但保留其他 indent 格式
    """
    text = json.dumps(obj, ensure_ascii=False, indent=indent)

    # 把 [\n    1,\n    2,\n    3\n] 換成 [1, 2, 3]
    pattern = re.compile(r'\[\n\s+([^\[\]]+?)\n\s+\]')
    while True:
        new_text = pattern.sub(lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",\n")) + "]", text)
        if new_text == text:
            break
        text = new_text

    return text
