# Workflow Spec: Interactive Prompt Refinement & Token Optimization

## Why Prompt Refinement Matters in Legal AI
Vague prompts (e.g., *"Draft a bail application"*) force LLMs to guess jurisdiction, statutory codes (IPC vs. BNS), and relief—wasting thousands of tokens across back-and-forth retries while increasing hallucination risk.

## 4-Step Token & Credit Reduction Pipeline

1. **Pre-LLM Procedural Intake (`src/prompting/refiner.py`)**
   - Deterministic Python rules ask 3–4 court-specific questions *locally* (0 LLM tokens used) before calling any model.
2. **Structured Key-Value Compression**
   - User answers are compiled into dense `KEY: VALUE` blocks instead of verbose paragraphs, cutting input tokens by **35–50%**.
3. **Deduplicated Context Slicing**
   - Only relevant OCR pages or bookmarked paragraphs from `MatterBookmarkStore` are injected—never full 200-page PDFs.
4. **Constrained Output Directives**
   - Explicit output caps (`court-ready skeleton`, `verified citations only`, `no introductory/closing fluff`) cut output generation tokens in half.
