"""Reflection 翻译模块"""

import time
from typing import Optional
from .llm import LLMClient, get_llm_client
from .models import TranslationResult


# Prompt 模板
INITIAL_TRANSLATION_SYSTEM = """你是一位专业的英中翻译专家。你的任务是将英文文章翻译成中文。

翻译要求：
1. 忠实理解原文的核心思想，而非逐句直译
2. 保留原文的思想密度和深度
3. 使用自然、流畅的中文表达
4. 避免学术腔、翻译腔、AI 腔
5. 让读者感受不到"这是翻译文"
6. **必须翻译 Markdown 标题**（包括 H1、H2、H3 等所有级别的标题）

请直接输出翻译结果，不要添加任何解释或注释。"""

REFLECTION_SYSTEM = """你是一位资深的翻译审校专家。你的任务是审核英中翻译的质量，并提出具体的改进建议。

审核维度：
1. 思想忠实度：翻译是否准确传达了原文的核心思想？
2. 表达自然度：中文表达是否自然流畅，没有翻译腔？
3. 思想密度：是否保留了原文的深度，没有过度简化？
4. 术语一致性：专业术语是否翻译恰当且一致？
5. 文化适应性：是否适当处理了文化差异？

请列出具体的问题和改进建议。如果翻译已经很好，也请说明优点。"""

IMPROVEMENT_SYSTEM = """你是一位专业的英中翻译专家。请根据审校建议，改进现有翻译。

改进原则：
1. 采纳合理的审校建议
2. 保持翻译的整体风格一致
3. 确保改进后的译文更加自然流畅
4. 不要过度修改已经恰当的部分
5. **确保所有 Markdown 标题都已翻译成中文**

请直接输出改进后的完整译文，不要添加任何解释或注释。"""


class ReflectionTranslator:
    """基于 Reflection 模式的翻译器"""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        source_lang: str = "English",
        target_lang: str = "Chinese",
        max_chunk_size: int = 3000,
        progress_callback: Optional[callable] = None,
    ):
        self.llm = llm_client or get_llm_client()
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.max_chunk_size = max_chunk_size
        self.progress_callback = progress_callback

    def _report_progress(self, message: str):
        """报告进度"""
        if self.progress_callback:
            self.progress_callback(message)

    def translate(self, text: str) -> TranslationResult:
        """
        使用 Reflection 模式翻译文本

        流程：
        1. 初译：LLM 将英文翻译为中文
        2. 反思：LLM 评估翻译质量，提出改进建议
        3. 改进：基于建议优化翻译

        Args:
            text: 待翻译的英文文本

        Returns:
            TranslationResult 包含原文、译文和反思过程
        """
        # 如果文本过长，分块翻译
        if len(text) > self.max_chunk_size:
            return self._translate_long_text(text)

        # 第一步：初译
        initial_translation = self._initial_translate(text)

        # 第二步：反思
        reflection = self._reflect(text, initial_translation)

        # 第三步：改进
        final_translation = self._improve(text, initial_translation, reflection)

        return TranslationResult(
            original=text,
            translation=final_translation,
            initial_translation=initial_translation,
            reflections=[reflection],
            improvements=[final_translation],
        )

    def _initial_translate(self, text: str) -> str:
        """第一轮翻译"""
        user_prompt = f"请将以下英文翻译成中文：\n\n{text}"
        return self.llm.complete(
            INITIAL_TRANSLATION_SYSTEM,
            user_prompt,
            temperature=0.7,
        )

    def _reflect(self, source: str, translation: str) -> str:
        """反思并提出改进建议"""
        user_prompt = f"""请审核以下翻译的质量：

【原文】
{source}

【译文】
{translation}

请列出具体的问题和改进建议。"""

        return self.llm.complete(
            REFLECTION_SYSTEM,
            user_prompt,
            temperature=0.5,
        )

    def _improve(self, source: str, translation: str, suggestions: str) -> str:
        """基于建议改进翻译"""
        user_prompt = f"""请根据审校建议改进以下翻译：

【原文】
{source}

【当前译文】
{translation}

【审校建议】
{suggestions}

请输出改进后的完整译文。"""

        return self.llm.complete(
            IMPROVEMENT_SYSTEM,
            user_prompt,
            temperature=0.7,
        )

    def _translate_long_text(self, text: str) -> TranslationResult:
        """分块翻译长文本"""
        chunks = self._split_into_chunks(text)
        total_chunks = len(chunks)
        self._report_progress(f"文本较长，分为 {total_chunks} 个块翻译")

        # 翻译每个块（使用内部方法避免递归）
        all_translations = []
        all_initial = []
        all_reflections = []

        for i, chunk in enumerate(chunks, 1):
            if i > 1:
                # 避免触发频率限制
                time.sleep(6)
            self._report_progress(f"翻译块 {i}/{total_chunks}...")
            result = self._translate_chunk(chunk)
            all_translations.append(result.translation)
            all_initial.append(result.initial_translation)
            all_reflections.extend(result.reflections)

        return TranslationResult(
            original=text,
            translation="\n\n".join(all_translations),
            initial_translation="\n\n".join(all_initial),
            reflections=all_reflections,
            improvements=all_translations,
        )

    def _split_into_chunks(self, text: str) -> list[str]:
        """将长文本分割成合适大小的块"""
        # 先按段落分割
        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = []
        current_length = 0

        for para in paragraphs:
            para_len = len(para)

            # 如果单个段落就超过限制，需要进一步分割
            if para_len > self.max_chunk_size:
                # 先保存当前累积的块
                if current_chunk:
                    chunks.append("\n\n".join(current_chunk))
                    current_chunk = []
                    current_length = 0

                # 按句子分割超长段落
                sentences = self._split_into_sentences(para)
                sentence_chunk = []
                sentence_length = 0

                for sentence in sentences:
                    if (
                        sentence_length + len(sentence) > self.max_chunk_size
                        and sentence_chunk
                    ):
                        chunks.append(" ".join(sentence_chunk))
                        sentence_chunk = [sentence]
                        sentence_length = len(sentence)
                    else:
                        sentence_chunk.append(sentence)
                        sentence_length += len(sentence)

                if sentence_chunk:
                    chunks.append(" ".join(sentence_chunk))

            elif current_length + para_len > self.max_chunk_size and current_chunk:
                # 当前块已满，保存并开始新块
                chunks.append("\n\n".join(current_chunk))
                current_chunk = [para]
                current_length = para_len
            else:
                current_chunk.append(para)
                current_length += para_len

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        return chunks

    def _split_into_sentences(self, text: str) -> list[str]:
        """将文本分割成句子"""
        import re

        # 简单的句子分割（按句号、问号、感叹号）
        sentences = re.split(r"(?<=[.!?])\s+", text)
        return [s.strip() for s in sentences if s.strip()]

    def _translate_chunk(self, text: str) -> TranslationResult:
        """
        翻译单个块（内部方法，不检查长度）
        使用完整的 Reflection 流程
        """
        # 第一步：初译
        self._report_progress("  → 初译中...")
        initial_translation = self._initial_translate(text)

        # 第二步：反思
        self._report_progress("  → 反思中...")
        reflection = self._reflect(text, initial_translation)

        # 第三步：改进
        self._report_progress("  → 改进中...")
        final_translation = self._improve(text, initial_translation, reflection)

        return TranslationResult(
            original=text,
            translation=final_translation,
            initial_translation=initial_translation,
            reflections=[reflection],
            improvements=[final_translation],
        )

    def translate_simple(self, text: str) -> str:
        """简单翻译（不使用 Reflection，用于测试）"""
        return self._initial_translate(text)
