"""数据模型定义"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Article:
    """文章数据模型"""

    url: str
    title: str
    content: str
    author: Optional[str] = None
    publish_date: Optional[str] = None
    url_source: Optional[str] = None
    published_time: Optional[str] = None
    extracted_at: datetime = field(default_factory=datetime.now)

    @property
    def slug(self) -> str:
        """生成文章 slug，用于文件命名"""
        import re

        # 清理标题，生成 slug
        slug = self.title.lower()
        slug = re.sub(r"[^\w\s-]", "", slug)
        slug = re.sub(r"[\s_]+", "-", slug)
        slug = slug.strip("-")[:50]
        return slug or "untitled"

    def to_markdown(self) -> str:
        """转换为 Markdown 格式"""
        lines = [f"# {self.title}", ""]

        # 优先使用 Jina Reader 的元信息，否则使用原始 URL
        if self.url_source:
            lines.append(f"> 来源：{self.url_source}")
        else:
            lines.append(f"> 来源：{self.url}")

        if self.author:
            lines.append(f"> 作者：{self.author}")

        # 优先使用 Jina Reader 的时间，否则使用 publish_date
        if self.published_time:
            lines.append(f"> 发布日期：{self.published_time}")
        elif self.publish_date:
            lines.append(f"> 发布日期：{self.publish_date}")

        lines.append(f"> 提取时间：{self.extracted_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(self.content)
        return "\n".join(lines)


@dataclass
class TranslationResult:
    """翻译结果"""

    original: str
    translation: str
    initial_translation: str = ""
    reflections: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)

    def to_markdown(self, article: Optional["Article"] = None) -> str:
        """转换为 Markdown 格式"""
        lines = []

        # 从译文中提取翻译后的标题（第一个 # 开头的行）
        translated_title = None
        for line in self.translation.split("\n"):
            if line.strip().startswith("#"):
                translated_title = (
                    line.strip()
                    .lstrip("#")
                    .strip()
                    .replace("（译文）", "")
                    .replace("(译文)", "")
                )
                break

        if article:
            display_title = translated_title or article.title
            lines.extend(
                [
                    f"# {display_title}（译文）",
                    "",
                    f"> 原文：{article.url}",
                    "",
                    f"> 原标题：{article.title}",
                    "",
                    f"> 翻译时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                    "",
                    "---",
                    "",
                ]
            )

        # 处理译文正文：每一行之后增加一个换行
        # 先按行分割，过滤掉多余的空行以保持整洁，然后用双换行连接
        translation_lines = [line.strip() for line in self.translation.split("\n")]
        # 保持 Markdown 的基本结构，但增加行间距
        formatted_translation = "\n\n".join([line for line in translation_lines if line])
        
        lines.append(formatted_translation)
        return "\n".join(lines)


@dataclass
class CurationResult:
    """策展结果"""

    titles: list[str] = field(default_factory=list)
    selected_title: Optional[str] = None
    body: str = ""
    key_insights: list[str] = field(default_factory=list)
    article_url: str = ""
    article_title: str = ""

    def to_markdown(self) -> str:
        """转换为 Markdown 格式"""
        title = self.selected_title or (self.titles[0] if self.titles else "未命名")
        lines = [
            f"# 策展内容",
            "",
            f"> 原文：{self.article_url}",
            f"> 原标题：{self.article_title}",
            "",
            "---",
            "",
            "## 候选标题",
            "",
        ]
        for i, t in enumerate(self.titles, 1):
            marker = "✓" if t == self.selected_title else " "
            lines.append(f"{i}. [{marker}] {t}")
        lines.extend(
            [
                "",
                "---",
                "",
                "---",
                "",
                "## 核心洞察",
                "",
            ]
        )
        for insight in self.key_insights:
            lines.append(f"{insight}")

        lines.extend(
            [
                "",
                "## 策展正文",
                "",
                self.body,
            ]
        )
        return "\n".join(lines)

    def to_xiaohongshu_format(self) -> str:
        """输出小红书发布格式"""
        title = self.selected_title or (self.titles[0] if self.titles else "")
        insights = "\n".join(self.key_insights)
        return f"【标题】\n{title}\n\n【核心洞察】\n{insights}\n\n【策展正文】\n{self.body}"
