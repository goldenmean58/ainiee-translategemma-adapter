# AiNiee TranslateGemma Adapter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python FastAPI adapter that accepts AiNiee OpenAI-compatible chat requests, rewrites them for TranslateGemma, and forwards them to an existing vLLM server.

**Architecture:** Keep parsing, language mapping, prompt construction, settings, and HTTP forwarding in separate modules. The FastAPI app only validates request shape, calls the adapter logic, and proxies the upstream response.

**Tech Stack:** Python 3.11+, FastAPI, httpx, pydantic-settings, pytest, respx.

---

### Task 1: Project Metadata And Documentation

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `README.md`
- Create: `LICENSE`
- Create: `.gitignore`

- [ ] Add package metadata, dependencies, pytest config, environment examples, and usage docs.

### Task 2: Language Mapping

**Files:**
- Create: `tests/test_language_mapping.py`
- Create: `src/ainiee_translategemma_adapter/languages.py`

- [ ] Write tests for built-in Chinese and English aliases, pass-through codes, custom overrides, and unknown language errors.
- [ ] Run `pytest tests/test_language_mapping.py -v` and confirm the tests fail before implementation.
- [ ] Implement `normalize_language(value, extra_map=None)`.
- [ ] Re-run the test file and confirm it passes.

### Task 3: AiNiee Request Parsing

**Files:**
- Create: `tests/test_prompt_builder.py`
- Create: `src/ainiee_translategemma_adapter/prompts.py`

- [ ] Write tests for extracting language lines, extracting the last textarea block, fallback text extraction, and TranslateGemma prompt construction.
- [ ] Run `pytest tests/test_prompt_builder.py -v` and confirm the tests fail before implementation.
- [ ] Implement parsing and prompt building functions.
- [ ] Re-run the test file and confirm it passes.

### Task 4: API Forwarding

**Files:**
- Create: `tests/test_api.py`
- Create: `src/ainiee_translategemma_adapter/config.py`
- Create: `src/ainiee_translategemma_adapter/app.py`
- Create: `src/ainiee_translategemma_adapter/__init__.py`
- Create: `src/ainiee_translategemma_adapter/__main__.py`

- [ ] Write API tests for request rewrite, streaming rejection, bad language data, and upstream error handling.
- [ ] Run `pytest tests/test_api.py -v` and confirm the tests fail before implementation.
- [ ] Implement settings, FastAPI routes, and upstream httpx forwarding.
- [ ] Re-run the API tests and confirm they pass.

### Task 5: Full Verification

**Files:**
- All project files.

- [ ] Run `pytest -v`.
- [ ] Run `python -m compileall src tests`.
- [ ] Run `python -m ainiee_translategemma_adapter --help`.
- [ ] Fix any failures and re-run the failed verification command.
