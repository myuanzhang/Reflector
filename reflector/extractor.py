"""网页内容提取模块"""

import httpx
import trafilatura
from typing import Optional
from urllib.parse import urlparse

from .models import Article
from .config import get_config


class ArticleExtractor:
    """文章内容提取器"""

    def __init__(self, timeout: float = 30.0):
        self.timeout = timeout
        self._client: Optional[httpx.Client] = None

    @property
    def client(self) -> httpx.Client:
        """懒加载 HTTP 客户端"""
        if self._client is None:
            self._client = httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.5",
                    "Accept-Encoding": "gzip, deflate",
                    "Connection": "keep-alive",
                    "Upgrade-Insecure-Requests": "1",
                    "Sec-Fetch-Dest": "document",
                    "Sec-Fetch-Mode": "navigate",
                    "Sec-Fetch-Site": "none",
                    "Sec-Fetch-User": "?1",
                },
            )
        return self._client

    def extract(self, url: str) -> Article:
        """
        提取文章内容

        Args:
            url: 文章 URL

        Returns:
            Article 对象

        Raises:
            ValueError: 无法提取文章内容
        """
        # 获取网页内容
        response = self.client.get(url)
        response.raise_for_status()
        html = response.text

        # 使用 trafilatura 提取正文
        extracted = trafilatura.extract(
            html,
            include_comments=False,
            include_tables=True,
            include_images=True,
            include_links=True,
            output_format="markdown",
            favor_precision=True,
        )

        if not extracted:
            raise ValueError(f"无法从 {url} 提取文章内容")

        # 提取元数据
        metadata = trafilatura.extract_metadata(html)

        title = ""
        author = None
        publish_date = None

        if metadata:
            title = metadata.title or ""
            author = metadata.author
            publish_date = metadata.date

        # 如果没有标题，尝试从 URL 生成
        if not title:
            parsed = urlparse(url)
            title = (
                parsed.path.split("/")[-1].replace("-", " ").replace("_", " ").title()
            )

        return Article(
            url=url,
            title=title,
            content=extracted,
            author=author,
            publish_date=publish_date,
        )

    def _extract_with_jina(self, url: str) -> Article:
        """使用 Jina Reader 提取内容"""
        jina_url = f"https://r.jina.ai/{url}"

        headers = {}
        config = get_config()
        if config.jina_api_key:
            headers["Authorization"] = f"Bearer {config.jina_api_key}"

        response = self.client.get(jina_url, headers=headers)
        response.raise_for_status()

        content = response.text

        # 检查是否包含 Cloudflare 拦截信息
        if (
            "Just a moment..." in content
            or "Verify you are human" in content
            or "enable JavaScript and cookies" in content
        ):
            raise ValueError("Jina Reader 也遇到了 Cloudflare 拦截")

        # 解析 Jina Reader 返回的元信息
        lines = content.strip().split("\n")
        title = "Untitled"
        url_source = None
        published_time = None
        markdown_content = None

        for i, line in enumerate(lines):
            if line.startswith("Title: "):
                title = line.replace("Title: ", "").strip()
            elif line.startswith("URL Source: "):
                url_source = line.replace("URL Source: ", "").strip()
            elif line.startswith("Published Time: "):
                published_time = line.replace("Published Time: ", "").strip()
            elif line.startswith("Markdown Content:"):
                # 找到内容开始位置
                markdown_content = "\n".join(lines[i + 1 :]).strip()
                break

        # 如果没有找到 "Markdown Content:" 标记，使用整个内容
        if markdown_content is None:
            # 尝试从元信息行之后找内容
            metadata_end = 0
            for i, line in enumerate(lines):
                if line.startswith("Markdown Content:") or line == "":
                    metadata_end = i + 1
                    break
            markdown_content = "\n".join(lines[metadata_end:]).strip()

        return Article(
            url=url,
            title=title,
            url_source=url_source,
            published_time=published_time,
            content=markdown_content,
        )

    def extract_with_fallback(self, url: str) -> Article:
        """
        带备用方案的提取

        策略：
        1. 对于已知 Jina 处理不佳的简单站点（如 paulgraham.com），优先使用 trafilatura
        2. 默认优先使用 Jina Reader（对现代动态网站更可靠）
        3. 如果 Jina 返回内容质量不佳（换行符过少），尝试 trafilatura 作为回退
        """
        domain = urlparse(url).netloc
        simple_sites = ["paulgraham.com", "www.paulgraham.com", "dariusforoux.com"]

        # 1. 优先处理简单站点
        if any(site in domain for site in simple_sites):
            try:
                print(f"检测到简单站点 {domain}，优先使用 Trafilatura...")
                return self.extract(url)
            except Exception as e:
                print(f"Trafilatura 提取失败: {e}，尝试 Jina 作为备选...")

        # 2. 默认路径：先尝试 Jina
        try:
            article = self._extract_with_jina(url)
            
            # 质量检查：如果内容很长但没有段落（换行符密度极低），则认为提取有问题
            if len(article.content) > 1000:
                newline_count = article.content.count('\n')
                # 平均每段字符数（假设换行符代表段落）
                # 如果 1000 字符内换行符少于 3 个，通常意味着段落丢失了
                if newline_count < (len(article.content) / 400):
                    print(f"Jina 提取质量不佳（段落丢失），尝试 Trafilatura 回退...")
                    try:
                        return self.extract(url)
                    except Exception:
                        return article # 如果回退也失败，至少返回 Jina 的结果
            
            return article
        except Exception as jina_e:
            print(f"Jina Reader 提取失败 ({jina_e})，尝试 Trafilatura...")
            try:
                return self.extract(url)
            except Exception as tra_e:
                raise ValueError(f"所有提取方式均失败: {jina_e} -> {tra_e}")

    def close(self):
        """关闭 HTTP 客户端"""
        if self._client:
            self._client.close()
            self._client = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
