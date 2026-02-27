"""策展内容生成模块"""

from typing import Optional
from .llm import LLMClient, get_llm_client
from .models import Article, CurationResult


# Prompt 模板
TITLE_GENERATION_SYSTEM = """你是一位小红书内容策展专家。你的任务是为一篇文章生成具有高共鸣的标题。

标题要求：
1. 面向当代上班族/普通人
2. 指向现实处境，而非抽象概念
3. 有揭示性、反转感或被忽略的真相
4. 可作为小红书封面标题
5. 不超过 20 字
6. 不使用夸张符号（如 ！！！）或营销词

标题目标：
让人看到就想点开，并产生「这句话在说我」的感觉。

请生成 3 个不同风格的标题，每行一个，不要添加序号或其他内容。"""

CURATION_BODY_SYSTEM = """你是一位小红书内容策展人。你的任务是根据文章内容，写一篇策展正文。

策展正文不是文章摘要，而是策展视角的"再叙述"。

写作结构建议（非显式标题）：
1. 从现实感受切入（工作、疲惫、消费、时间、焦虑）
2. 抛出一个被忽视的问题或错觉
3. 引入文章的核心洞察作为"解释框架"
4. 把结构性问题翻译成个人体验
5. 结尾留下开放问题，引导讨论

写作约束：
- 使用普通人语言
- 不引用作者背景
- 不学术分析
- 不下结论、不提供解决方案
- 不要说"这篇文章认为……"

写作底层原则：
- 不讨好读者，但理解读者
- 不替系统辩护
- 不指责个体
- 把"结构性问题"翻译成"日常感受"
- 留给读者思考空间，而不是结论

正文目标：
让读者觉得：这不是一篇"讲道理"的文章，而是把他们没说出口的感受说清楚了。

请直接输出策展正文，不要添加任何前言或解释。正文长度控制在 300-500 字。"""

UNDERSTANDING_SYSTEM = """你是一位文章分析专家。请分析这篇文章的：
1. 核心论点（用一句话概括）
2. 关键隐喻或概念
3. 与现实生活的连接点
4. 可能引发共鸣的情感触点

请简洁输出分析结果。"""
KEY_INSIGHTS_SYSTEM = """你是一位洞察力深刻的内容策展人。你的任务是从文章中提取 3-5 条"核心洞察/高亮点"。

要求：
1. 每一条必须以 ◉ 开头
2. 共 3-5 条
3. 每条 15-30 字
4. 必须是"判断 / 洞察 / 结论"，绝不能是事实复述或摘要
5. 绝不出现“作者认为”、“文章提到”等引用表述，直接陈述观点
6. 优先提取能引发"停下来读"的认知冲突点

示例（正确）：
◉ 所谓的高效率，往往是掩盖战略懒惰的遮羞布。
◉ 焦虑不是因为由于缺乏时间，而是缺乏对时间的控制感。

示例（错误）：
◉ 作者在文中提到了时间管理的重要性。（事实复述）
◉ 我们应该更好地管理时间。（平庸建议）

请直接输出这些洞察点，每行一条。"""


class ContentCurator:
    """策展内容生成器"""
    
    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or get_llm_client()
    
    def generate(
        self,
        article: Article,
        translation: str,
        title_count: int = 3,
    ) -> CurationResult:
        """
        生成策展内容
        
        Args:
            article: 原始文章
            translation: 中文译文
            title_count: 生成标题数量
            
        Returns:
            CurationResult 包含标题列表和策展正文
        """
        # 理解文章
        understanding = self._understand_article(translation)
        
        # 生成标题
        titles = self.generate_titles(translation, understanding, title_count)
        
        # 生成策展正文
        body = self.generate_body(translation, understanding)
        
        # 生成核心洞察
        key_insights = self.generate_key_insights(translation, understanding)
        
        return CurationResult(
            titles=titles,
            body=body,
            key_insights=key_insights,
            article_url=article.url,
            article_title=article.title,
        )
    
    def _understand_article(self, content: str) -> str:
        """理解文章核心内容"""
        # 如果内容太长，截取前面部分
        text = content[:4000] if len(content) > 4000 else content
        
        return self.llm.complete(
            UNDERSTANDING_SYSTEM,
            f"请分析以下文章：\n\n{text}",
            temperature=0.5,
        )
    
    def generate_titles(
        self,
        content: str,
        understanding: str = "",
        count: int = 3,
    ) -> list[str]:
        """生成多个高共鸣标题"""
        # 准备文章信息
        text = content[:3000] if len(content) > 3000 else content
        
        user_prompt = f"""请为以下文章生成 {count} 个小红书标题：

【文章内容摘要】
{text[:2000]}

"""
        if understanding:
            user_prompt += f"""【文章分析】
{understanding}
"""
        
        response = self.llm.complete(
            TITLE_GENERATION_SYSTEM,
            user_prompt,
            temperature=0.8,
        )
        
        # 解析标题
        titles = [
            line.strip().lstrip('0123456789.、').strip()
            for line in response.strip().split('\n')
            if line.strip() and len(line.strip()) > 2
        ]
        
        return titles[:count] if titles else ["无法生成标题"]
    
    def generate_body(
        self,
        content: str,
        understanding: str = "",
        selected_title: str = "",
    ) -> str:
        """生成小红书策展正文"""
        text = content[:4000] if len(content) > 4000 else content
        
        user_prompt = f"""请根据以下内容生成小红书策展正文：

【文章内容】
{text}

"""
        if understanding:
            user_prompt += f"""【文章分析】
{understanding}

"""
        if selected_title:
            user_prompt += f"""【选定标题】
{selected_title}

请围绕这个标题的主题来写策展正文。
"""
        
        return self.llm.complete(
            CURATION_BODY_SYSTEM,
            user_prompt,
            temperature=0.7,
        )

    def generate_key_insights(
        self,
        content: str,
        understanding: str = "",
    ) -> list[str]:
        """生成核心洞察"""
        text = content[:4000] if len(content) > 4000 else content
        
        user_prompt = f"""请从以下文章中提取核心洞察：

【文章内容】
{text}
"""
        if understanding:
            user_prompt += f"""
【文章分析】
{understanding}
"""
        
        response = self.llm.complete(
            KEY_INSIGHTS_SYSTEM,
            user_prompt,
            temperature=0.7,
        )
        
        # 解析结果
        insights = []
        for line in response.strip().split('\n'):
            line = line.strip()
            if line.startswith("◉"):
                insights.append(line)
        
        # 如果没有找到带 ◉ 的行（虽然很少见），尝试使用所有非空行
        if not insights:
            for line in response.strip().split('\n'):
                line = line.strip()
                if line:
                    if not line.startswith("◉"):
                        line = "◉ " + line
                    insights.append(line)
                    
        return insights[:5] # 最多 5 条
