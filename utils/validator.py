import re

# 检测无意义输入
def is_invalid_input(text: str) -> bool:
    if not text:
        return True
    text = text.strip()
    if len(text) < 3:
        return True
    
    # 1. 重复字符检测：单个字符占比超过60%
    char_count = {}
    for c in text:
        char_count[c] = char_count.get(c, 0) + 1
    max_repeat = max(char_count.values()) if char_count else 0
    if max_repeat / len(text) > 0.6:
        return True
    
    # 2. 有效字符占比检测：有效中文/英文占比不足60%
    valid_char_count = 0
    for c in text:
        if '\u4e00' <= c <= '\u9fff' or ('a' <= c.lower() <= 'z'):
            valid_char_count += 1
    if valid_char_count / len(text) < 0.6:
        return True
    
    # 3. 重复词汇检测
    words = text.split()
    if len(words) > 3:
        word_count = {}
        for w in words:
            word_count[w] = word_count.get(w, 0) + 1
        max_word_repeat = max(word_count.values()) if word_count else 0
        if max_word_repeat >= 3 and (max_word_repeat * len(list(word_count.keys())[0])) / len(text) > 0.4:
            return True
    
    # 4. 常见乱输入模式
    invalid_patterns = [
        r'^(.)\1{4,}$',
        r'^(.{1,3})\1{3,}$',
        r'^[的了啊哦嗯是对好]+$',
    ]
    for p in invalid_patterns:
        if re.match(p, text):
            return True
    
    return False
