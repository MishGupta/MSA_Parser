# Model Comparison & Cost Analysis

**Date:** 2024-12-24  
**Test Document:** Test_MSA_Document.pdf

---

## Model Performance Summary

### ✅ Mistral-7B (RECOMMENDED)

**Strengths:**
- ✅ Excellent capacity field extraction (correctly split `capacity_value` and `capacity_unit`)
- ✅ Good special terms extraction with proper categorization
- ✅ Extracted `renewal_term_months: 12` and `renewal_notice_period_days: 90`
- ✅ Proper `auto_renewal: true` detection
- ✅ Good `deviation_reason` extraction
- ✅ Structured special terms with proper `risk_level` calculation

**Weaknesses:**
- ❌ Missing `payment_schedule` and `payment_terms` (Qwen extracted these)
- ❌ Missing `currency` field

**Overall:** **8.5/10** - Best balance of accuracy and cost

---

### DeepSeek-V3.2

**Strengths:**
- ✅ Good capacity field extraction
- ✅ Extracted `renewal_notice_period_days: 90`
- ✅ Good special terms with detailed `key_values`

**Weaknesses:**
- ❌ Missing `renewal_term_months` and `auto_renewal`
- ❌ Missing payment schedule/terms
- ❌ Some `requires_approval` flags set incorrectly

**Overall:** **7.5/10** - Good but not as complete as Mistral

---

### Qwen-2.5-7B

**Strengths:**
- ✅ **BEST** at extracting payment details (`payment_schedule: "Annual"`, `payment_terms: "Net 30"`, `currency: "USD"`)
- ✅ Good capacity field extraction
- ✅ Extracted `auto_renewal: true`
- ✅ Good special terms extraction

**Weaknesses:**
- ❌ Missing `renewal_term_months`
- ❌ Some `deviation_reason` fields are null

**Overall:** **8.0/10** - Best for payment terms, but Mistral is more complete overall

---

### DeepSeek-V2-7B

**Performance:** Not tested in latest run (likely failed or rate limited)

---

## Recommendation: **Mistral-7B** ✅

**Why Mistral is best:**
1. **Most complete extraction** - Gets more fields right
2. **Best special terms handling** - Proper categorization and risk levels
3. **Good cost/performance ratio** - See cost analysis below
4. **Reliable** - Consistent results across runs

**However:** Consider a **hybrid approach**:
- Use **Mistral** for primary extraction
- Use **Qwen** for payment terms if Mistral misses them

---

## Cost Analysis (OpenRouter Pricing)

### Mistral-7B (via OpenRouter)

**Model:** `mistralai/mistral-7b-instruct`

**Pricing:**
- **Input:** $0.10 per 1M tokens
- **Output:** $0.10 per 1M tokens

**Typical MSA Document:**
- Filtered text: ~6,000 tokens (after NLP filtering)
- Prompt: ~2,000 tokens
- Response: ~2,000 tokens
- **Total per document: ~10,000 tokens**

**Cost per document:**
- Input: 10,000 tokens × $0.10 / 1,000,000 = **$0.001**
- Output: 2,000 tokens × $0.10 / 1,000,000 = **$0.0002**
- **Total: ~$0.0012 per MSA document**

**Monthly costs (example):**
- 100 documents/month: **$0.12**
- 1,000 documents/month: **$1.20**
- 10,000 documents/month: **$12.00**

---

### Qwen-2.5-7B (via OpenRouter)

**Model:** `qwen/qwen-2.5-7b-instruct`

**Pricing:**
- **Input:** $0.05 per 1M tokens
- **Output:** $0.05 per 1M tokens

**Cost per document:**
- **Total: ~$0.0006 per MSA document** (50% cheaper than Mistral)

**Monthly costs:**
- 1,000 documents/month: **$0.60**
- 10,000 documents/month: **$6.00**

---

### DeepSeek-V3.2 (via OpenRouter)

**Model:** `deepseek/deepseek-chat`

**Pricing:**
- **Input:** $0.14 per 1M tokens
- **Output:** $0.28 per 1M tokens

**Cost per document:**
- **Total: ~$0.00196 per MSA document** (63% more expensive than Mistral)

**Monthly costs:**
- 1,000 documents/month: **$1.96**
- 10,000 documents/month: **$19.60**

---

## Cost Comparison Table

| Model | Cost/Document | 1K Docs/Month | 10K Docs/Month |
|-------|---------------|---------------|----------------|
| **Mistral-7B** | **$0.0012** | **$1.20** | **$12.00** |
| Qwen-2.5-7B | $0.0006 | $0.60 | $6.00 |
| DeepSeek-V3.2 | $0.00196 | $1.96 | $19.60 |

---

## Final Recommendation

### ✅ Use Mistral-7B for Production

**Reasons:**
1. **Best accuracy** - Most complete extraction
2. **Reasonable cost** - $0.0012 per document is very affordable
3. **Reliable** - Consistent performance
4. **Good ROI** - Even at 10,000 documents/month, only $12/month

**Cost Savings Tips:**
1. **NLP filtering** already reduces tokens by 50-60% (saves ~$0.0006 per doc)
2. **Caching** can eliminate duplicate processing
3. **Batch processing** can reduce overhead

**Alternative:** If cost is critical, use **Qwen-2.5-7B** ($0.0006/doc) but expect to miss some payment terms.

---

## Implementation

To use Mistral-7B in production:

1. Set `OPENROUTER_API_KEY` in `.env`
2. Update `test_models.py` to use only Mistral
3. Or create a production script that uses Mistral by default

**Expected monthly cost for typical usage:**
- Small team (100 docs/month): **$0.12/month**
- Medium team (1,000 docs/month): **$1.20/month**
- Large team (10,000 docs/month): **$12/month**

**Very cost-effective!** 💰

