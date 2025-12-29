# Cost Calculation for MSA Parser

**Model:** Mistral-7B (via OpenRouter)  
**Date:** 2024-12-24

---

## Pricing (OpenRouter)

**Model:** `mistralai/mistral-7b-instruct`

- **Input:** $0.10 per 1M tokens
- **Output:** $0.10 per 1M tokens

---

## Token Usage Per Document

### Typical MSA Document Processing:

1. **NLP Filtered Text:** ~6,000 tokens (after 50-60% reduction)
2. **Prompt:** ~2,000 tokens (extraction instructions)
3. **Response:** ~2,000 tokens (JSON output)

**Total per document:** ~10,000 tokens

---

## Cost Per Document

**Input tokens:** 8,000 tokens
- Cost: 8,000 / 1,000,000 × $0.10 = **$0.0008**

**Output tokens:** 2,000 tokens
- Cost: 2,000 / 1,000,000 × $0.10 = **$0.0002**

**Total per document:** **$0.001** (~0.1 cents)

---

## Daily Cost (1,000 MSAs)

**Per document:** $0.001  
**1,000 documents:** 1,000 × $0.001 = **$1.00/day**

---

## Monthly Cost (1,000 MSAs/day)

**Daily:** $1.00  
**Monthly (30 days):** 30 × $1.00 = **$30.00/month**

**Monthly (31 days):** 31 × $1.00 = **$31.00/month**

---

## Annual Cost (1,000 MSAs/day)

**Monthly:** $30.00  
**Annual (365 days):** 365 × $1.00 = **$365.00/year**

---

## Cost Breakdown Table

| Volume | Daily Cost | Monthly Cost | Annual Cost |
|--------|------------|--------------|-------------|
| 100 MSAs/day | $0.10 | $3.00 | $36.50 |
| 500 MSAs/day | $0.50 | $15.00 | $182.50 |
| **1,000 MSAs/day** | **$1.00** | **$30.00** | **$365.00** |
| 5,000 MSAs/day | $5.00 | $150.00 | $1,825.00 |
| 10,000 MSAs/day | $10.00 | $300.00 | $3,650.00 |

---

## Cost Optimization

### Current Savings:
- ✅ **NLP Filtering:** Reduces tokens by 50-60% (saves ~$0.0006 per doc)
- ✅ **Efficient prompt:** Optimized for token usage

### Potential Additional Savings:
- **Caching:** If same PDF processed twice → $0 (cache hit)
- **Batch processing:** Slight reduction in overhead
- **Model switching:** Qwen-2.5-7B is 50% cheaper ($0.0006/doc) but lower quality

---

## Cost Comparison

| Model | Cost/Doc | 1K Docs/Day | Monthly | Annual |
|-------|----------|-------------|---------|--------|
| **Mistral-7B** | **$0.001** | **$1.00** | **$30.00** | **$365.00** |
| Qwen-2.5-7B | $0.0006 | $0.60 | $18.00 | $219.00 |
| DeepSeek-V3.2 | $0.00196 | $1.96 | $58.80 | $715.40 |

---

## ROI Analysis

**Cost:** $30/month for 1,000 MSAs/day  
**Value:** 
- Time saved: ~2-4 hours/day of manual extraction
- Accuracy: 9.0/10 extraction quality
- Consistency: Standardized output

**Break-even:** If manual extraction costs > $30/month in time → **Positive ROI**

---

## Summary

**For 1,000 MSAs/day:**
- **Daily:** $1.00
- **Monthly:** $30.00
- **Annual:** $365.00

**Very affordable!** 💰

