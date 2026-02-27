"""文档存储模块"""

from pathlib import Path
from datetime import datetime
from typing import Optional
import re
import hashlib
import httpx

from .models import Article, TranslationResult, CurationResult
from .config import get_config, StorageConfig


class ArticleStorage:
    """文章存储管理器"""
    
    def __init__(self, config: Optional[StorageConfig] = None):
        self.config = config or get_config().storage
        self._ensure_base_path()
    
    def _ensure_base_path(self):
        """确保基础存储目录存在"""
        self.config.base_path.mkdir(parents=True, exist_ok=True)
    
    def _get_article_dir(self, article: Article) -> Path:
        """获取文章存储目录"""
        date_str = datetime.now().strftime("%Y-%m-%d")
        dir_name = f"{date_str}-{article.slug}"
        article_dir = self.config.base_path / dir_name
        article_dir.mkdir(parents=True, exist_ok=True)
        return article_dir
    
    def _download_images(self, content: str, article_dir: Path) -> str:
        """下载内容中的图片并替换链接"""
        images_dir = article_dir / "images"
        images_dir.mkdir(exist_ok=True)
        
        # 匹配 Markdown 图片: ![alt](url)
        pattern = re.compile(r'!\[(.*?)\]\((http.*?)\)')
        
        def replace_match(match):
            alt = match.group(1)
            url = match.group(2).split(" ")[0] # 处理可能存在的 title
            
            # 生成文件名
            ext = Path(url).suffix.split('?')[0] or '.jpg'
            if len(ext) > 5 or not ext.startswith('.'): ext = '.jpg'
            filename = hashlib.md5(url.encode()).hexdigest() + ext
            local_path = images_dir / filename
            
            # 下载图片 (如果不存在)
            if not local_path.exists():
                try:
                    headers = {
                        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
                    }
                    with httpx.Client(headers=headers, verify=False, timeout=10.0) as client:
                        resp = client.get(url)
                        if resp.status_code == 200:
                            local_path.write_bytes(resp.content)
                except Exception:
                    # 下载失败，保留原链接
                    return match.group(0)
            
            # 返回相对路径的链接
            return f'![{alt}](images/{filename})'
            
        return pattern.sub(replace_match, content)
    
    def save_original(self, article: Article) -> Path:
        """
        保存原文 Markdown
        
        Args:
            article: 文章对象
            
        Returns:
            保存的文件路径
        """
        article_dir = self._get_article_dir(article)
        file_path = article_dir / "original.md"
        
        content = article.to_markdown()
        
        # 下载图片并替换链接
        content = self._download_images(content, article_dir)
        
        file_path.write_text(content, encoding="utf-8")
        
        return file_path
    
    def save_translation(
        self,
        article: Article,
        translation: TranslationResult,
    ) -> Path:
        """
        保存译文 Markdown
        
        Args:
            article: 原始文章
            translation: 翻译结果
            
        Returns:
            保存的文件路径
        """
        article_dir = self._get_article_dir(article)
        file_path = article_dir / "translation.md"
        
        content = translation.to_markdown(article)
        file_path.write_text(content, encoding="utf-8")
        
        return file_path
    
    def save_curation(
        self,
        article: Article,
        curation: CurationResult,
    ) -> Path:
        """
        保存策展内容
        
        Args:
            article: 原始文章
            curation: 策展结果
            
        Returns:
            保存的文件路径
        """
        article_dir = self._get_article_dir(article)
        file_path = article_dir / "curation.md"
        
        content = curation.to_markdown()
        file_path.write_text(content, encoding="utf-8")
        
        return file_path
    
    def save_xiaohongshu(
        self,
        article: Article,
        curation: CurationResult,
    ) -> Path:
        """
        保存小红书发布格式
        
        Args:
            article: 原始文章
            curation: 策展结果
            
        Returns:
            保存的文件路径
        """
        article_dir = self._get_article_dir(article)
        file_path = article_dir / "xiaohongshu.txt"
        
        content = curation.to_xiaohongshu_format()
        file_path.write_text(content, encoding="utf-8")
        
        return file_path
    
    def save_all(
        self,
        article: Article,
        translation: TranslationResult,
        curation: CurationResult,
    ) -> dict[str, Path]:
        """
        保存所有内容
        
        Returns:
            各文件的路径字典
        """
        return {
            "original": self.save_original(article),
            "translation": self.save_translation(article, translation),
            "curation": self.save_curation(article, curation),
            "xiaohongshu": self.save_xiaohongshu(article, curation),
        }
    
    def list_articles(self) -> list[Path]:
        """列出所有已保存的文章目录"""
        if not self.config.base_path.exists():
            return []
        return sorted(
            [d for d in self.config.base_path.iterdir() if d.is_dir()],
            reverse=True,
        )
    
    def get_article_dir_by_date(self, date_str: str) -> list[Path]:
        """按日期查找文章目录"""
        return [
            d for d in self.list_articles()
            if d.name.startswith(date_str)
        ]
