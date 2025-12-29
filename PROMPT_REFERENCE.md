# Extraction Prompt Reference

**Location:** `test_models.py::create_extraction_prompt()`

---

## Prompt Overview

The extraction prompt is designed to:
1. **Enforce locked schema** - No deviations allowed
2. **Extract structured data** - Not just text
3. **Normalize values** - Dates, amounts, durations
4. **Extract decision signals** - Booleans, risk levels, approval flags

---

## Key Sections

### 1. Schema Enforcement
```
**CRITICAL: YOU MUST CONFORM TO THE LOCKED SCHEMA. NO DEVIATIONS ALLOWED.**
```

### 2. Field Instructions
- Detailed instructions for each field
- Normalization rules
- Extraction patterns
- Critical fields marked

### 3. Extraction Rules
- Header extraction (first)
- Numeric value extraction (mandatory)
- Normalization (required)
- Decision signals (not just text)
- Calculations

---

## Current Prompt Location

**File:** `test_models.py`  
**Method:** `create_extraction_prompt(filtered_text, msa_type)`  
**Lines:** 78-230

---

## Prompt Updates

The prompt is continuously refined based on:
- Model outputs
- Missing fields
- Extraction quality
- User feedback

**Last Updated:** 2024-12-24

---

## Key Features

1. **Schema Locked** - Enforces exact field names
2. **Normalization Instructions** - Dates, amounts, durations
3. **Critical Fields** - Payment terms, metadata emphasized
4. **Decision Signals** - Boolean flags, risk levels
5. **Numeric Extraction** - All numbers from special terms

---

## Token Usage

- **Prompt:** ~2,000 tokens
- **Input text:** ~6,000 tokens (after NLP filtering)
- **Total input:** ~8,000 tokens
- **Output:** ~2,000 tokens

**Total:** ~10,000 tokens per document

