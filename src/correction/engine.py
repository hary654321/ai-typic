"""
AI Voice Input - 智能纠错引擎
自动修正口语中的错误：口水词、重复、停顿等
"""

import re
from typing import List, Set


class CorrectionEngine:
    """智能纠错引擎"""

    # 编译后的正则表达式（避免重复编译）
    _FILLER_PATTERN = None
    _REPETITION_PATTERN = re.compile(r'(.+?)\1{1,}')
    _SINGLE_CHAR_REPETITION = re.compile(r'(.)(?=\1)')
    _MULTIPLE_SPACES = re.compile(r' +')
    _NEWLINES = re.compile(r'\n+')
    _LEADING_TRAILING = re.compile(r'^\s+|\s+$')

    def __init__(self):
        # 口水词列表（必须在_init_patterns之前定义）
        self.filler_words: Set[str] = {
            # 单字口水词
            "嗯", "啊", "哦", "呃", "呀", "嘛", "呢", "吧", "啦", "哈",
            "诶", "唉", "哎", "哼", "嘿", "哇", "哟", "哉",
            # 多字口水词
            "嗯嗯", "啊啊", "哦哦", "对对", "这个", "那个", "然后",
            "就是说", "然后就是", "其实就是", "怎么怎么说",
            "你知道的", "我跟你说", "说实话", "说真的", "其实吧",
            "可能大概", "基本上", "一般来说", "话说回来",
            # 英文口水词
            "um", "uh", "ah", "er", "like", "you know", "I mean",
        }

        # 标点修正映射
        self.punctuation_map = {
            " . ": ".",
            " , ": ",",
            " ? ": "?",
            " ! ": "!",
            " : ": ":",
        }

        # 初始化正则表达式（在filler_words定义之后）
        self._init_patterns()

    def _init_patterns(self) -> None:
        """初始化编译后的正则表达式"""
        if CorrectionEngine._FILLER_PATTERN is None:
            # 构建口水词正则
            escaped = [re.escape(w) for w in self.filler_words]
            CorrectionEngine._FILLER_PATTERN = re.compile(
                r'\s*(' + '|'.join(escaped) + r')\s*'
            )

    def correct(self, text: str) -> str:
        """
        纠错主函数

        Args:
            text: 原始识别文字

        Returns:
            纠错后的文字
        """
        # 边界情况处理
        if not text:
            return text

        if not isinstance(text, str):
            try:
                text = str(text)
            except Exception:
                return ""

        # 太长的文本分段处理（防止正则灾难性回溯）
        if len(text) > 10000:
            return self._correct_long_text(text)

        # 1. 移除口水词
        text = self._remove_filler_words(text)

        # 2. 处理重复词
        text = self._remove_repetitions(text)

        # 3. 处理句子之间的停顿
        text = self._handle_pauses(text)

        # 4. 标点修正
        text = self._fix_punctuation(text)

        # 5. 规范化空格
        text = self._normalize_spaces(text)

        return text.strip()

    def _correct_long_text(self, text: str, max_len: int = 5000) -> str:
        """处理超长文本"""
        sentences = re.split(r'([。！？])', text)
        result = []

        current = ""
        for part in sentences:
            current += part
            if len(current) > max_len:
                if current.strip():
                    result.append(self._correct_segment(current.strip()))
                current = ""

        if current.strip():
            result.append(self._correct_segment(current.strip()))

        return "".join(result)

    def _correct_segment(self, text: str) -> str:
        """纠正一个文本段"""
        text = self._remove_filler_words(text)
        text = self._remove_repetitions(text)
        text = self._handle_pauses(text)
        text = self._fix_punctuation(text)
        text = self._normalize_spaces(text)
        return text

    def _remove_filler_words(self, text: str) -> str:
        """移除口水词"""
        # 移除纯口水词
        text = self._FILLER_PATTERN.sub(' ', text)

        # 移除连续重复的口水词
        text = re.sub(r'(嗯|啊|哦|呃){2,}', '', text)

        return text

    def _remove_repetitions(self, text: str) -> str:
        """移除重复词"""
        # 移除连续重复的词（2次及以上）
        text = self._REPETITION_PATTERN.sub(r'\1', text)

        # 移除相邻相同的单字（超过2次重复）
        # 例如: "知知道" -> "知道"
        text = self._SINGLE_CHAR_REPETITION.sub('', text)

        return text

    def _handle_pauses(self, text: str) -> str:
        """处理句子之间的停顿词"""
        # 停顿标记前的口水词移除
        text = re.sub(r'[嗯啊哦呃](?=[，,。？!])', '', text)

        # "然后"后面如果是句号，可能是无意义的连接词
        text = re.sub(r'然后+([。！？])', r'\1', text)

        return text

    def _fix_punctuation(self, text: str) -> str:
        """修正标点符号"""
        # 引号前的冒号移除
        text = re.sub(r'["""]\s*:\s*', '', text)

        # 多余的冒号
        text = re.sub(r'：+', '：', text)

        # 句末标点前多余空格
        text = re.sub(r'\s+([。！？])', r'\1', text)

        # 连续标点
        text = re.sub(r'[。]{2,}', '。', text)
        text = re.sub(r'[？]{2,}', '？', text)
        text = re.sub(r'[！]{2,}', '！', text)

        return text

    def _normalize_spaces(self, text: str) -> str:
        """规范化空格"""
        # 多个空格变一个
        text = self._MULTIPLE_SPACES.sub(' ', text)

        # 换行符处理
        text = self._NEWLINES.sub(' ', text)

        # 全角空格
        text = text.replace('\u3000', ' ')

        # 首尾空白
        text = text.strip()

        return text

    def get_correction_report(self, original: str, corrected: str) -> dict:
        """获取纠错报告"""
        removed_count = len(original) - len(corrected)
        return {
            "original": original,
            "corrected": corrected,
            "removed_count": removed_count,
            "removed_ratio": f"{removed_count / max(len(original), 1) * 100:.1f}%",
            "changes": self._diff(original, corrected)
        }

    def _diff(self, original: str, corrected: str) -> List[str]:
        """简单diff算法"""
        changes = []
        orig_words = original.split()
        corr_words = corrected.split()

        for i, word in enumerate(corr_words):
            if i >= len(orig_words) or word != orig_words[i]:
                old = orig_words[i] if i < len(orig_words) else ''
                changes.append(f"'{old}' -> '{word}'")

        return changes


# 默认纠错实例（延迟初始化）
_default_engine: CorrectionEngine = None


def get_engine() -> CorrectionEngine:
    """获取纠错引擎单例"""
    global _default_engine
    if _default_engine is None:
        _default_engine = CorrectionEngine()
    return _default_engine


def correct_text(text: str) -> str:
    """快捷纠错函数"""
    return get_engine().correct(text)


# 单元测试
if __name__ == "__main__":
    engine = CorrectionEngine()

    test_cases = [
        # 正常情况
        ("你好世界", "你好世界"),
        # 口水词
        ("嗯，我我我想想跟你说说话话", "我想你说话"),
        ("这个这个，然后，然后就是，其实就是说，啊", "其实"),
        # 重复词
        ("对对对，是是是，没错没错", "是"),
        # 标点
        ("你好 ， 世界", "你好，世界"),
        # 空格
        ("你好   世界", "你好世界"),
        # 空字符串
        ("", ""),
        # None（模拟）
        # 纯符号
        ("...。！？", "。！？"),
        # 边界
        ("   你好   ", "你好"),
    ]

    print("🧪 纠错引擎测试")
    print("=" * 50)

    all_passed = True
    for i, (input_text, expected) in enumerate(test_cases):
        result = engine.correct(input_text)
        status = "✅" if result == expected else "❌"
        if result != expected:
            all_passed = False
        print(f"{status} #{i+1}: '{input_text}' -> '{result}' (期望: '{expected}')")

    print("=" * 50)
    print(f"测试结果: {'全部通过 ✅' if all_passed else '存在失败 ❌'}")