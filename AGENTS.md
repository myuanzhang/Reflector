# Reflector Project Knowledge Base

**Generated:** 2026-01-26
**Python:** 3.11+
**Type:** CLI application

## OVERVIEW
Article curation system for discovering, translating, and curating English articles with AI.

## STRUCTURE
```
reflector/
├── cli.py           # Click-based CLI (extract, translate, curate, workflow)
├── config.py        # Multi-provider LLM config (OpenAI/Anthropic/Google/Qwen/DeepSeek/GLM)
├── extractor.py     # Article extraction with trafilatura + Jina Reader fallback
├── translator.py    # Reflection translation (draft → reflect → improve)
├── curator.py       # XiaoHongShu curation content generation
├── storage.py       # Article storage with progressive save & image download
├── models.py        # Data classes (Article, TranslationResult, CurationResult)
└── llm.py           # Unified LLM client interface
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| CLI entry point | `cli.py:main()` | `reflector workflow <url>` (recommended) |
| Extraction logic | `extractor.py:ArticleExtractor.extract_with_fallback()` | Trafilatura → Jina Reader |
| Translation flow | `translator.py:ReflectionTranslator.translate()` | 3-step: initial → reflect → improve |
| Curation prompts | `curator.py` | System prompts for titles, body, insights |
| Config validation | `config.py:Config.validate()` | Check API keys |
| Storage paths | `storage.py:ArticleStorage` | Default: `~/Documents/02-Project/Reflector/articles` |

## CONVENTIONS

### Imports
- Use absolute imports from package: `from .config import get_config`
- Standard lib first, then third-party, then local
- No `*` imports

### Naming
- Classes: `PascalCase` (e.g., `ArticleExtractor`, `ReflectionTranslator`)
- Functions: `snake_case` (e.g., `extract_with_fallback`, `_initial_translate`)
- Private methods: prefix with `_` (e.g., `_translate_chunk`)
- Files: `snake_case.py` (e.g., `article_extractor.py` → `extractor.py`)

### Data Models
- Use `@dataclass` for data models (`models.py`)
- Add `to_markdown()` methods for serialization
- Include `@property` for computed fields (e.g., `Article.slug`)

### Error Handling
- Use `try/except` for fallback logic (extractor.py)
- Use `raise ValueError()` for expected failures (invalid URL, extraction failure)
- Use `print()` for user feedback, not `logging` (CLI context)
- Empty `except Exception:` only in storage.py for optional image download failures

### LLM Integration
- Use `get_llm_client()` from `llm.py` (not direct OpenAI/Anthropic imports)
- Multi-provider support via `LLMProvider` literal (config.py)
- Pass `temperature` explicitly (default 0.7, reflection 0.5)

### CLI
- Use `click` for commands (`@main.command()`)
- Use `rich` for styled output (`console.print()`, `Panel`, `Progress`)
- Define helpers: `print_error()`, `print_success()`, `print_info()`

### Storage
- Progressive save: save after each step (extract → translate → curate)
- Use `Path` for file paths (not string manipulation)
- Download images with `httpx`, update Markdown links to local `images/` dir
- Encoding: always `utf-8`

### Type Hints
- Use `list[str]`, `dict[str, Path]` (Python 3.9+ syntax, not `List[str]`)
- Optional: `Optional[str]`
- Literal: `Literal["openai", "anthropic", ...]`

## ANTI-PATTERNS (THIS PROJECT)
- No `logging` module (use `print()` for CLI feedback)
- No async code (synchronous httpx client)
- No `pytest` fixtures (test_extraction.py uses simple function)
- No database (file-based storage in `articles/`)

## COMMANDS
```bash
# Install
pip install -e .

# Setup
cp .env.example .env
# Edit .env with LLM_PROVIDER and API keys

# Run commands
reflector workflow <url>        # Full workflow (extract → translate → curate)
reflector extract <url>         # Extract only
reflector translate <url|text>  # Translate (URL or direct text)
reflector curate <url>          # Generate curation content
reflector config                # Show current config
reflector list                  # List saved articles

# Test
python test_extraction.py <url>  # Simple extraction test
python -m pytest                # Run all tests (if tests/ exists)
python -m pytest test_name.py::test_func  # Single test
```

## NOTES
- **Progressive save:** Every step saves to disk (`original.md`, `translation.md`, `curation.md`, `xiaohongshu.txt`)
- **Jina Reader:** Fallback for dynamic/Cloudflare-protected sites. Set `JINA_API_KEY` for better reliability.
- **Long text handling:** Translator chunks text >3000 chars, sleeps 2s between chunks (rate limit protection)
- **CLI auto mode:** `reflector workflow <url> --auto` skips interactive confirmations
- **No CI/CD:** No GitHub Actions, no automated testing workflow
- **No linting config:** No .flake8, .pylintrc, or similar. Write clean Python by convention.
