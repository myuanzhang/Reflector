"""命令行接口"""

import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.markdown import Markdown
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import get_config
from .extractor import ArticleExtractor
from .translator import ReflectionTranslator
from .curator import ContentCurator
from .storage import ArticleStorage

console = Console()


def print_error(message: str):
    """打印错误信息"""
    console.print(f"[red]✗ {message}[/red]")


def print_success(message: str):
    """打印成功信息"""
    console.print(f"[green]✓ {message}[/green]")


def print_info(message: str):
    """打印提示信息"""
    console.print(f"[blue]ℹ {message}[/blue]")


def check_config():
    """检查配置"""
    config = get_config()
    errors = config.validate()
    if errors:
        for error in errors:
            print_error(error)
        print_info("请在 .env 文件中配置必要的环境变量")
        raise click.Abort()
    return config


@click.group()
@click.version_option(version="0.1.0")
def main():
    """Reflector - 优质文章策展系统"""
    pass


@main.command()
@click.argument("url")
@click.option("--save/--no-save", default=True, help="是否保存提取的文章")
def extract(url: str, save: bool):
    """提取文章内容"""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        progress.add_task("正在提取文章...", total=None)
        
        with ArticleExtractor() as extractor:
            article = extractor.extract_with_fallback(url)
    
    print_success(f"成功提取文章: {article.title}")
    
    # 保存原文
    if save:
        storage = ArticleStorage()
        original_path = storage.save_original(article)
        print_success(f"原文已保存: {original_path}")
    
    console.print()
    console.print(Panel(
        article.content[:1000] + "..." if len(article.content) > 1000 else article.content,
        title=article.title,
        subtitle=f"作者: {article.author or '未知'} | 日期: {article.publish_date or '未知'}",
    ))


@main.command()
@click.argument("text_or_url")
@click.option("--save/--no-save", default=True, help="是否保存翻译结果")
def translate(text_or_url: str, save: bool):
    """翻译文章或文本"""
    check_config()
    
    # 检查输入是 URL、本地文件还是直接文本
    is_url = text_or_url.startswith("http://") or text_or_url.startswith("https://")
    import os
    is_file = os.path.isfile(text_or_url) and not is_url

    if is_url:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            # 提取文章
            task = progress.add_task("正在提取文章...", total=None)
            with ArticleExtractor() as extractor:
                article = extractor.extract_with_fallback(text_or_url)
            progress.update(task, description="[green]文章提取完成[/green]")
            text_to_translate = article.content
    elif is_file:
        # 读取本地文件
        print_info(f"检测到输入为本地文件: {text_or_url}")
        with open(text_or_url, "r", encoding="utf-8") as f:
            text_to_translate = f.read()
        
        from .models import Article
        import datetime
        from pathlib import Path
        file_path = Path(text_or_url)
        article = Article(
            title=file_path.stem.replace("_", " ").title(),
            content=text_to_translate,
            url=f"file://{file_path.absolute()}",
            author="Local File",
            publish_date=str(datetime.date.today()),
        )
    else:
        # 直接翻译文本
        print_info("检测到输入为直接文本，跳过提取步骤")
        from .models import Article
        import datetime
        text_to_translate = text_or_url
        # 创建一个虚拟 Article 对象以便兼容后续保存逻辑（如果需要）
        article = Article(
            title="Text Translation",
            content=text_to_translate,
            url="",
            author="User Input",
            publish_date=str(datetime.date.today()),
        )
    
    # 翻译（显示详细进度）
    console.print("[bold]开始翻译（Reflection 模式）...[/bold]")
    
    def update_progress(message: str):
        console.print(f"[dim]{message}[/dim]")
    
    translator = ReflectionTranslator(progress_callback=update_progress)
    result = translator.translate(text_to_translate)
    
    print_success("翻译完成！")
    
    # 保存
    if save and (is_url or is_file):
        storage = ArticleStorage()
        original_path = storage.save_original(article)
        translation_path = storage.save_translation(article, result)
        print_success(f"原文已保存: {original_path}")
        print_success(f"译文已保存: {translation_path}")
    elif save and not is_url and not is_file:
         print_info("直接文本翻译暂不自动保存到文件")
    
    # 显示译文预览
    console.print()
    preview = result.translation[:1500] + "..." if len(result.translation) > 1500 else result.translation
    console.print(Panel(preview, title="译文"))


@main.command()
@click.argument("url")
@click.option("--save/--no-save", default=True, help="是否保存所有内容")
def curate(url: str, save: bool):
    """生成策展内容"""
    check_config()
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # 提取
        task = progress.add_task("正在提取文章...", total=None)
        with ArticleExtractor() as extractor:
            article = extractor.extract_with_fallback(url)
        progress.update(task, description="[green]文章提取完成[/green]")
    
    # 翻译（显示详细进度）
    console.print("[bold]开始翻译（Reflection 模式）...[/bold]")
    
    def update_progress(message: str):
        console.print(f"[dim]{message}[/dim]")
    
    translator = ReflectionTranslator(progress_callback=update_progress)
    translation = translator.translate(article.content)
    print_success("翻译完成！")
    
    # 策展
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        progress.add_task("正在生成策展内容...", total=None)
        curator = ContentCurator()
        curation = curator.generate(article, translation.translation)
    
    print_success("策展内容生成完成！")
    
    # 保存所有内容
    if save:
        storage = ArticleStorage()
        paths = storage.save_all(article, translation, curation)
        print_success("所有内容已保存：")
        for name, path in paths.items():
            console.print(f"  • {name}: {path}")
    
    # 显示结果
    console.print()
    console.print("[bold]候选标题：[/bold]")
    for i, title in enumerate(curation.titles, 1):
        console.print(f"  {i}. {title}")
    
    console.print()
    if curation.key_insights:
        console.print(Panel("\n".join(curation.key_insights), title="核心洞察"))
        console.print()
    
    console.print()
    console.print(Panel(curation.body, title="策展正文"))


@main.command()
@click.argument("input_path")
@click.option("--auto", is_flag=True, help="自动模式，减少交互确认")
def translate_curate(input_path: str, auto: bool):
    """翻译并策展（支持 URL 或本地文件）"""
    check_config()
    storage = ArticleStorage()
    
    # 1. 获取内容
    is_url = input_path.startswith("http://") or input_path.startswith("https://")
    import os
    is_file = os.path.isfile(input_path) and not is_url
    
    if is_url:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("正在提取文章...", total=None)
            with ArticleExtractor() as extractor:
                article = extractor.extract_with_fallback(input_path)
            progress.update(task, description="[green]文章提取完成[/green]")
    elif is_file:
        print_info(f"检测到输入为本地文件: {input_path}")
        with open(input_path, "r", encoding="utf-8") as f:
            content = f.read()
        from .models import Article
        import datetime
        from pathlib import Path
        file_path = Path(input_path)
        article = Article(
            title=file_path.stem.replace("_", " ").title(),
            content=content,
            url=f"file://{file_path.absolute()}",
            author="Local File",
            publish_date=str(datetime.date.today()),
        )
    else:
        print_error("不支持的输入格式。请输入有效的 URL 或本地文件路径。")
        return

    # 保存原文（如果需要的话，或者至少为了后续保存路径统一）
    original_path = storage.save_original(article)
    print_success(f"原文已就绪: {original_path}")
    console.print()

    # 2. 翻译
    console.rule("[bold blue]Step 1: Reflection 翻译[/bold blue]")
    def update_progress(message: str):
        console.print(f"[dim]{message}[/dim]")
    
    translator = ReflectionTranslator(progress_callback=update_progress)
    translation = translator.translate(article.content)
    print_success("翻译完成！")
    
    # 保存译文
    translation_path = storage.save_translation(article, translation)
    print_success(f"译文已保存: {translation_path}")
    console.print()

    # 3. 询问是否策展
    if not auto:
        if not Confirm.ask("是否继续生成策展内容？", default=True):
            print_info("工作流已结束（译文已保存）")
            return
    
    # 4. 策展
    console.rule("[bold blue]Step 2: 生成策展内容[/bold blue]")
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        progress.add_task("正在生成策展内容...", total=None)
        curator = ContentCurator()
        curation = curator.generate(article, translation.translation)
    
    print_success("策展内容生成完成！")
    console.print()

    # 选择标题
    if not auto:
        console.print("[bold]请选择标题：[/bold]")
        for i, title in enumerate(curation.titles, 1):
            console.print(f"  {i}. {title}")
        choice = Prompt.ask(
            "\n选择标题编号",
            choices=[str(i) for i in range(1, len(curation.titles) + 1)],
            default="1",
        )
        curation.selected_title = curation.titles[int(choice) - 1]
    else:
        curation.selected_title = curation.titles[0] if curation.titles else ""

    # 保存策展内容
    curation_path = storage.save_curation(article, curation)
    xiaohongshu_path = storage.save_xiaohongshu(article, curation)
    print_success(f"策展内容已保存: {curation_path}")
    print_success(f"小红书格式已保存: {xiaohongshu_path}")
    
    console.print()
    console.rule("[bold green]小红书发布预览[/bold green]")
    console.print(curation.to_xiaohongshu_format())
    print_success("翻译+策展工作流完成！")


@main.command()
@click.argument("urls", nargs=-1, required=True)
@click.option("--auto", is_flag=True, help="自动模式，减少交互确认")
def workflow(urls: list[str], auto: bool):
    """完整策展工作流（支持单个或多个 URL）"""
    check_config()
    storage = ArticleStorage()
    
    total = len(urls)
    success_count = 0
    fail_count = 0
    results = []

    for i, url in enumerate(urls, 1):
        console.print()
        console.print(Panel(
            f"[bold]Reflector 策展工作流 ({i}/{total})[/bold]\n\n目标文章: {url}",
            style="blue",
        ))
        
        try:
            # Step 1: 提取文章
            console.rule("[bold blue]Step 1: 提取文章[/bold blue]")
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("正在获取文章内容...", total=None)
                with ArticleExtractor() as extractor:
                    article = extractor.extract_with_fallback(url)
            
            print_success(f"成功提取: {article.title}")
            console.print(f"  作者: {article.author or '未知'}")
            console.print(f"  字数: {len(article.content)} 字符")
            
            original_path = storage.save_original(article)
            print_success(f"原文已保存: {original_path}")
            
            if not auto:
                if not Confirm.ask("\n是否继续翻译？", default=True):
                    print_info("已跳过翻译")
                    results.append((url, "Skipped", article.title))
                    continue

            # Step 2: 翻译
            console.print()
            console.rule("[bold blue]Step 2: Reflection 翻译[/bold blue]")
            def update_progress(message: str):
                console.print(f"[dim]{message}[/dim]")
            
            translator = ReflectionTranslator(progress_callback=update_progress)
            translation = translator.translate(article.content)
            print_success("翻译完成！")
            
            translation_path = storage.save_translation(article, translation)
            print_success(f"译文已保存: {translation_path}")
            
            preview = translation.translation[:800] + "..." if len(translation.translation) > 800 else translation.translation
            console.print(Panel(preview, title="译文预览", subtitle="（显示前 800 字符）"))

            if not auto:
                if not Confirm.ask("\n是否继续生成策展内容？", default=True):
                    print_info("已跳过策展")
                    results.append((url, "Translated", article.title))
                    success_count += 1
                    continue

            # Step 3: 生成策展内容
            console.print()
            console.rule("[bold blue]Step 3: 生成策展内容[/bold blue]")
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                progress.add_task("正在生成策展内容...", total=None)
                curator = ContentCurator()
                curation = curator.generate(article, translation.translation)
            
            print_success("策展内容生成完成！")
            
            if curation.key_insights:
                console.print(Panel("\n".join(curation.key_insights), title="核心洞察"))
            
            # 选择标题
            if not auto:
                console.print("[bold]请选择标题：[/bold]")
                for idx, title in enumerate(curation.titles, 1):
                    console.print(f"  {idx}. {title}")
                choice = Prompt.ask(
                    "\n选择标题编号",
                    choices=[str(idx) for idx in range(1, len(curation.titles) + 1)],
                    default="1",
                )
                curation.selected_title = curation.titles[int(choice) - 1]
            else:
                curation.selected_title = curation.titles[0] if curation.titles else ""
            
            console.print(f"\n[green]已选择: {curation.selected_title}[/green]")
            console.print(Panel(curation.body, title="策展正文"))
            
            # Step 4: 保存
            console.print()
            console.rule("[bold blue]Step 4: 保存策展内容[/bold blue]")
            curation_path = storage.save_curation(article, curation)
            xiaohongshu_path = storage.save_xiaohongshu(article, curation)
            print_success(f"策展内容已保存: {curation_path}")
            print_success(f"小红书格式已保存: {xiaohongshu_path}")
            
            results.append((url, "Completed", article.title))
            success_count += 1

        except Exception as e:
            print_error(f"处理文章失败: {url}")
            console.print(f"[dim]{str(e)}[/dim]")
            results.append((url, "Failed", str(e)))
            fail_count += 1
            if not auto and i < total:
                if not Confirm.ask("是否继续处理下一个 URL？", default=True):
                    break

    # 最终汇总
    console.print()
    console.rule("[bold green]工作流任务汇总[/bold green]")
    table_content = ""
    for url, status, detail in results:
        status_color = "green" if status == "Completed" else "yellow" if status != "Failed" else "red"
        table_content += f" • [{status_color}]{status:10}[/{status_color}] | {detail[:40]}... | {url}\n"
    
    console.print(Panel(
        table_content + f"\n[bold]总计: {total} | 成功: {success_count} | 失败: {fail_count}[/bold]",
        title="Batch Processing Summary",
        border_style="green",
    ))


@main.command()
def config():
    """显示当前配置"""
    cfg = get_config()
    console.print("[bold]当前配置：[/bold]")
    console.print(f"  LLM 模型: {cfg.llm.model}")
    console.print(f"  API Key: {'已配置' if cfg.llm.api_key else '[red]未配置[/red]'}")
    console.print(f"  存储路径: {cfg.storage.base_path}")
    
    errors = cfg.validate()
    if errors:
        console.print()
        console.print("[yellow]配置问题：[/yellow]")
        for error in errors:
            console.print(f"  [red]• {error}[/red]")


@main.command()
def list():
    """列出已保存的文章"""
    storage = ArticleStorage()
    articles = storage.list_articles()
    
    if not articles:
        print_info("暂无已保存的文章")
        return
    
    console.print("[bold]已保存的文章：[/bold]")
    for article_dir in articles[:20]:  # 只显示最近 20 篇
        console.print(f"  • {article_dir.name}")
    
    if len(articles) > 20:
        console.print(f"  ... 还有 {len(articles) - 20} 篇")


if __name__ == "__main__":
    main()
