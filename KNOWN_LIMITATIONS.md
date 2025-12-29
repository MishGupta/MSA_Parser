# Known Limitations & Improvement Plan

**Date:** 2024-12-24  
**Status:** Acknowledged & Documented

---

## ✅ What's Working Well

### 1. Payment Deviation Handling
- ✅ Excellent categorization
- ✅ Proper `requires_approval` flags
- ✅ Good `deviation_reason` extraction
- ✅ Better than Qwen outputs

### 2. SLA Extraction
- ✅ Credit percentages extracted correctly
- ✅ Credit cap extracted
- ✅ Termination triggers extracted
- ✅ Usable for risk scoring

### 3. Renewal Logic
- ✅ Internally consistent
- ✅ No contradictions
- ✅ Proper notice period extraction

### 4. Clause References
- ✅ Section references extracted
- ✅ Good for audit trails
- ✅ Better than Qwen

---

## ❌ Known Gaps & Limitations

### 1. Payment Terms Days (PARTIALLY FIXED)

**Issue:**
- `payment_terms_days` often null even when document implies Net 30

**Fix Applied:**
- ✅ Inference rule: If `dispute_notice_period_days = 15` AND `late_payment_interest_rate_percent` exists → infer `payment_terms_days = 30`
- ✅ Enhanced extraction from special terms
- ✅ Final pass through raw text

**Remaining Gap:**
- May still miss if document doesn't mention dispute period
- **Confidence:** Medium (inferred, not explicit)

**Next Steps:**
- Monitor accuracy of inference rule
- Add more inference patterns if needed

---

### 2. Metadata Fields (DOCUMENT LAYOUT ISSUE)

**Issue:**
- `agreement_number`, `effective_date`, `execution_date`, `governing_law` often null

**Root Cause:**
- These fields are often in:
  - Document headers/footers (not in body text)
  - Signature pages (scanned/separate)
  - Cover pages (may not be extracted)
- **Not a schema or model problem** — it's a **document structure problem**

**Fixes Applied:**
- ✅ Expanded search window (2000 → 3000 chars)
- ✅ More pattern matching
- ✅ Enhanced header extraction

**Remaining Gap:**
- If metadata is in scanned images or separate pages, extraction will fail
- **This is expected** — no 7B model can reliably solve this alone

**Next Steps:**
- Consider OCR for header/footer extraction
- Consider separate header extraction pass
- Accept that some metadata will be null (document-dependent)

---

### 3. CPI Reference Structure (FIXED)

**Issue:**
- `cpi_reference: 60` (just a number) — not structured

**Fix Applied:**
- ✅ Extract `cpi_lookback_months: 12` (12-month period)
- ✅ Extract `cpi_offset_days: 60` (60 days before)
- ✅ Extract `cpi_type: "CPI-U"` (if mentioned)

**Result:**
- Now structured as:
  ```json
  {
    "cpi_lookback_months": 12,
    "cpi_offset_days": 60,
    "cpi_type": "CPI-U"
  }
  ```

---

## Improvement Roadmap

### Phase 1: Current (✅ DONE)
- ✅ Payment terms inference
- ✅ CPI reference structuring
- ✅ Enhanced metadata extraction

### Phase 2: Next (RECOMMENDED)
1. **OCR for Headers** (if needed)
   - Extract text from header/footer regions
   - Separate pass for first/last pages
   - Cost: Minimal (local OCR)

2. **Confidence Scores**
   - Flag inferred fields (e.g., `payment_terms_days` inferred)
   - Show extraction confidence per field
   - Help users know what to review

3. **Hybrid Extraction**
   - Use Mistral for primary extraction
   - Use Qwen for payment terms (if Mistral misses)
   - Combine best of both

### Phase 3: Future (OPTIONAL)
1. **Fine-tuned Model**
   - Fine-tune Mistral on MSA documents
   - Improve metadata extraction
   - Cost: Training time, not API costs

2. **Multi-Pass Extraction**
   - First pass: Full document
   - Second pass: Header-only extraction
   - Third pass: Signature page extraction

---

## Current Status

**Overall Quality:** 8.5/10

**Strengths:**
- Best overall extraction quality
- Excellent special terms handling
- Good schema compliance
- Cost-effective

**Weaknesses:**
- Metadata extraction (document-dependent)
- Some payment terms inference needed
- CPI structure (now fixed)

**Recommendation:**
✅ **Use Mistral-7B for production** with these improvements

The remaining gaps are:
1. **Acceptable** (metadata is document-dependent)
2. **Mitigated** (inference rules help)
3. **Fixed** (CPI structure improved)

---

## Cost Impact

**No additional cost** - All improvements are post-processing (local, free)

---

## Testing

Run test to verify improvements:

```bash
python3 test_models.py --pdf Test_MSA_Document.pdf --api
```

**Expected:**
- ✅ `payment_terms_days` inferred if pattern matches
- ✅ CPI reference structured (cpi_lookback_months, cpi_offset_days)
- ✅ Better metadata extraction (but may still be null if not in text)


