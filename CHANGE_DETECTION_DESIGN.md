# Change Detection Design - Text Diff Approach

**Status:** Design Phase (Not Implemented Yet)  
**Approach:** Text diff + Section-aware parsing + Smart merging

---

## 🎯 Core Concept

1. **Store extracted text** (txt file) from PDF
2. **Compare new vs old** using Python diff
3. **Identify changed sections** using NLP filter's section detection
4. **Parse only changed sections** + context
5. **Merge with stored extraction** + auto-calculate dependencies
6. **Validate entire extraction** after merge

---

## 📋 Complete Flow

```
┌─────────────────────────────────────────────────────────────┐
│ Step 1: Hash Check (Free)                                   │
│ If PDF hash matches stored → Use stored data (no cost)      │
└─────────────────────────────────────────────────────────────┘
                        ↓ (if hash differs)
┌─────────────────────────────────────────────────────────────┐
│ Step 2: Text Extraction & Normalization                     │
│ - Extract text from new PDF                                 │
│ - Load stored text from previous extraction                 │
│ - Normalize both (remove formatting, extra spaces)          │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Normalized Text Comparison                          │
│ - Compare normalized texts                                  │
│ - If identical → Formatting only, use stored data           │
│ - Else → Find differences                                   │
└─────────────────────────────────────────────────────────────┘
                        ↓ (if differences found)
┌─────────────────────────────────────────────────────────────┐
│ Step 4: Section Detection (Using NLP Filter)                 │
│ - Use NLP filter to identify sections in both texts         │
│ - Map changes to sections:                                  │
│   * "Contact: john@company.com" → parties section          │
│   * "$120,000" → term_and_pricing section                   │
│   * Table structure change → products_services section      │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 5: Table Structure Detection                            │
│ - Detect if table structure changed (columns, headers)      │
│ - If table structure changed → Flag for full parse          │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 6: Decision Logic                                       │
│ IF table_structure_changed:                                  │
│   → Full document parsing                                   │
│ ELIF changed_sections >= 3 OR changed_pages >= 10:          │
│   → Full document parsing                                   │
│ ELSE:                                                        │
│   → Partial parsing (changed sections + context)            │
└─────────────────────────────────────────────────────────────┘
                        ↓ (if partial parsing)
┌─────────────────────────────────────────────────────────────┐
│ Step 7: Partial Parsing                                     │
│ For each changed section:                                    │
│   1. Extract section + 1-2 pages context                    │
│   2. Send to LLM with prompt: "Extract only changed fields" │
│   3. Get partial extraction                                  │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 8: Smart Merging                                        │
│ 1. Load stored full extraction                               │
│ 2. Replace changed fields from partial extraction           │
│ 3. Auto-calculate dependencies:                             │
│    * If annual_commitment changed → Re-calculate TCV        │
│    * If initial_term_months changed → Re-calculate end_date │
│    * If payment_terms changed → Re-check payment_schedule   │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 9: Validation                                           │
│ - Validate entire merged extraction                          │
│ - Check schema compliance                                    │
│ - Verify field relationships                                 │
│ - Return validated result                                    │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔍 Detailed Component Design

### 1. Text Normalization

**Purpose:** Remove formatting differences to detect real content changes

**Normalization Steps:**
```
1. Remove extra whitespace (multiple spaces → single space)
2. Normalize line breaks (\r\n, \r, \n → \n)
3. Remove page markers ("--- Page 5 ---", "Page 5")
4. Remove headers/footers (if detected)
5. Normalize special characters (smart quotes → regular quotes)
6. Optional: Lowercase for comparison (or preserve case for context)
```

**Example:**
```
Before: "Customer   agrees  to  pay  $100,000  annually"
After:  "Customer agrees to pay $100,000 annually"
→ Identical after normalization
```

---

### 2. Section Detection (Using NLP Filter)

**Approach:** Leverage existing NLP filter's section detection

**How NLP Filter Works:**
- Already identifies sections: "TERM", "PRICING", "PAYMENT TERMS", etc.
- Uses keyword patterns and structure detection
- Returns section boundaries

**Integration:**
```
1. Run NLP filter on both old and new texts
2. Get section boundaries for both
3. Map changes to sections:
   - Find which section each change belongs to
   - Use context window (1-2 pages) to identify section
4. Count changed sections
```

**Example:**
```
Changed text: "$120,000"
Context (1 page before): "TERM AND PRICING
The subscription period..."
→ Identified as: term_and_pricing section
```

---

### 3. Table Structure Detection

**Purpose:** Detect if table structure changed (columns, headers, layout)

**Detection Method:**
```
1. Identify table regions in both texts
2. Extract table structure:
   - Column headers
   - Row structure
   - Number of columns
3. Compare structures:
   - If headers changed → Structure changed
   - If column count changed → Structure changed
   - If row structure changed → Structure changed
4. If structure changed → Flag for full parse
```

**Example:**
```
Old table:
| Product | Capacity | Price |
| Credits | 2        | $100K |

New table:
| Service | Amount | Cost |
| Credits | 2      | $100K |

→ Headers changed: Product→Service, Capacity→Amount, Price→Cost
→ Structure changed → Full parse needed
```

**Implementation Notes:**
- Use regex to detect table patterns (|, tabs, alignment)
- Compare header rows
- Check column alignment
- If uncertain → Default to full parse (safer)

---

### 4. Decision Logic

**Thresholds:**
- **Changed sections ≥ 3** → Full parse
- **Changed pages ≥ 10** → Full parse
- **Table structure changed** → Full parse
- **Critical section changed** → Full parse (if single critical section)

**Critical Sections (always full parse if changed):**
- `term_and_pricing` (affects many calculations)
- `payment_terms` (affects payment schedule)
- `products_services` (complex structure)
- `special_terms` (affects risk calculations)

**Logic:**
```python
if table_structure_changed:
    return "full_parse"
elif changed_sections >= 3:
    return "full_parse"
elif changed_pages >= 10:
    return "full_parse"
elif any(critical_section in changed_sections):
    return "full_parse"  # Even if only 1 critical section
else:
    return "partial_parse"
```

---

### 5. Partial Parsing

**Context Size:** 1-2 pages before/after each changed section

**Process:**
```
For each changed section:
    1. Identify section boundaries
    2. Extract section + 1-2 pages context
    3. Create focused prompt:
       "Extract only the following fields from this section:
        [list of fields that changed]
        Context: [surrounding pages]"
    4. Send to LLM
    5. Get partial extraction
```

**Prompt Example:**
```
You are extracting information from a Master Service Agreement.

FOCUS: Extract ONLY the changed fields from the PARTIES section below.
Do NOT extract unchanged fields - they will be merged from stored data.

Changed section (with context):
[1 page before]
PARTIES
Customer: ABC Corp
Contact: john@company.com  ← THIS CHANGED
[1 page after]

Extract only:
- parties.contact_email
- parties.contact_name (if changed)

Return JSON with only changed fields.
```

---

### 6. Smart Merging

**Process:**
```
1. Load stored full extraction (JSON)
2. For each changed field from partial extraction:
   - Replace in stored extraction
3. Auto-calculate dependencies:
   - If annual_commitment changed:
     * Re-calculate total_contract_value
     * Formula: annual_commitment × (initial_term_months / 12)
   - If initial_term_months changed:
     * Re-calculate end_date
     * Formula: start_date + initial_term_months
   - If payment_terms_days changed:
     * Re-validate payment_schedule
4. Return merged extraction
```

**Dependency Rules:**
```python
DEPENDENCIES = {
    "term_and_pricing.annual_commitment": [
        "term_and_pricing.total_contract_value"  # Re-calculate
    ],
    "term_and_pricing.initial_term_months": [
        "term_and_pricing.end_date"  # Re-calculate
    ],
    "term_and_pricing.start_date": [
        "term_and_pricing.end_date"  # Re-calculate
    ],
    "payment_terms.payment_terms_days": [
        "payment_terms.payment_schedule"  # Re-validate
    ]
}
```

**Example:**
```python
# Stored data
{
    "term_and_pricing": {
        "annual_commitment": 100000,
        "total_contract_value": 300000,  # 100K × 3 years
        "initial_term_months": 36
    }
}

# Partial extraction (only changed field)
{
    "term_and_pricing": {
        "annual_commitment": 120000  # Changed
    }
}

# After merge + auto-calculation
{
    "term_and_pricing": {
        "annual_commitment": 120000,  # Updated
        "total_contract_value": 360000,  # Auto-calculated: 120K × 3
        "initial_term_months": 36  # Unchanged
    }
}
```

---

### 7. Validation

**Purpose:** Ensure merged extraction is correct and complete

**Validation Steps:**
```
1. Schema validation:
   - Check all required fields present
   - Validate data types
   - Check enum values

2. Field relationship validation:
   - TCV = annual_commitment × (initial_term_months / 12)
   - end_date = start_date + initial_term_months
   - payment_schedule matches payment_terms_days

3. Consistency checks:
   - No conflicting values
   - Dates are logical (start < end)
   - Amounts are positive

4. Completeness checks:
   - Critical fields not null
   - Related fields present
```

**If validation fails:**
- Log errors
- Option 1: Return partial result with warnings
- Option 2: Fall back to full parse
- Option 3: Flag for manual review

---

## 💰 Cost Analysis

### Scenario 1: No Changes (Hash Match)
- **Cost:** $0
- **Time:** <1 second

### Scenario 2: Formatting Only (Normalized Text Identical)
- **Cost:** $0 (text normalization only)
- **Time:** <1 second

### Scenario 3: 1 Section Changed (e.g., Contact Info)
- **Text extraction:** Free
- **Diff calculation:** Free
- **Partial parsing:** ~$0.0002 (small section + context)
- **Merging:** Free
- **Validation:** Free
- **Total:** ~$0.0002 (vs $0.001 for full parse)
- **Savings:** 80%

### Scenario 4: 2 Sections Changed
- **Partial parsing:** ~$0.0004 (2 sections + context)
- **Total:** ~$0.0004
- **Savings:** 60%

### Scenario 5: 3+ Sections Changed (Full Parse)
- **Full parsing:** $0.001
- **Total:** $0.001
- **Savings:** 0% (but correct decision)

### Scenario 6: Table Structure Changed (Full Parse)
- **Full parsing:** $0.001
- **Total:** $0.001
- **Savings:** 0% (but necessary for accuracy)

---

## 📊 Expected Savings

**Assumptions:**
- 50% of re-uploads: No changes or formatting only → $0 cost
- 30% of re-uploads: 1-2 sections changed → $0.0003 average
- 20% of re-uploads: 3+ sections or table changes → $0.001

**Cost per 1,000 documents:**
- Without change detection: $1.00
- With change detection: $0.30 (50% × $0 + 30% × $0.0003 + 20% × $0.001)
- **Savings: 70%**

---

## ⚠️ Edge Cases & Handling

### Edge Case 1: Section Moved to Different Page
**Detection:** Normalize text (remove page markers) → Compare content
**Handling:** If content identical → No changes, use stored data

### Edge Case 2: Formatting Only Changed
**Detection:** Normalize text → Compare
**Handling:** If identical → No changes, use stored data

### Edge Case 3: Table Structure Changed
**Detection:** Compare table headers, column count, row structure
**Handling:** Full parse (tables are complex)

### Edge Case 4: Critical Section Changed
**Detection:** Check if changed section is in critical list
**Handling:** Full parse (even if only 1 section)

### Edge Case 5: Dependency Chain
**Example:** Pricing changed → TCV needs update → Payment schedule might need update
**Handling:** Auto-calculate direct dependencies, validate related fields

### Edge Case 6: Validation Fails After Merge
**Handling:** 
- Option 1: Log warnings, return partial result
- Option 2: Fall back to full parse
- Option 3: Flag for manual review

---

## 🎯 Implementation Priority

### Phase 1: Core Functionality
1. Text extraction & storage
2. Text normalization
3. Diff calculation
4. Section detection (using NLP filter)
5. Decision logic

### Phase 2: Partial Parsing
6. Context extraction (1-2 pages)
7. Partial parsing with focused prompts
8. Smart merging

### Phase 3: Dependencies & Validation
9. Auto-calculation of dependencies
10. Full validation after merge

### Phase 4: Edge Cases
11. Table structure detection
12. Formatting-only detection
13. Section movement detection

---

## ✅ Summary

**Your Decisions:**
- ✅ Auto-calculate dependencies (TCV, end_date, etc.)
- ✅ Use NLP filter's section detection
- ✅ Full parse if table structure changed
- ✅ Validate entire extraction after merge

**Design Complete:**
- Flow defined
- Components designed
- Edge cases handled
- Cost analysis done

**Next Step:** Ready for implementation when you approve!

---

## ❓ Questions Before Implementation

1. **Storage:** Where to store extracted text files?
   - `storage/text/` directory?
   - Database?
   - Same location as PDFs?

2. **Naming:** How to name stored text files?
   - `{pdf_hash}.txt`?
   - `{pdf_name}_extracted.txt`?
   - Include timestamp?

3. **Cleanup:** When to delete old stored texts?
   - After X days?
   - Manual cleanup?
   - Keep forever?

4. **Error Handling:** What if partial parsing fails?
   - Fall back to full parse?
   - Return stored data with warnings?
   - Flag for manual review?

Let me know your preferences and we can finalize the design! 🚀

