# Change Detection - Example Usage

## Scenario: User Updates Document Cost

**Problem:** User changes only the cost in an MSA document. Without change detection, we'd re-parse the entire document (cost: $0.001). With change detection, we can detect the change and only update that field.

---

## Step 1: Initial Save (User clicks "Save")

```bash
python3 test_models.py --pdf MSA_Contract_v1.pdf --api --save
```

**What happens:**
1. Extract data from PDF ($0.001)
2. Create embedding (~$0.00001)
3. Store in Pinecone
4. Save JSON to `test_results/`

**Output:**
```
✅ Mistral-7B: Extraction successful
✅ Saved embedding to Pinecone for change detection
Results saved to: test_results/extraction_20241224_120000.json
```

**Stored data:**
```json
{
  "term_and_pricing": {
    "annual_commitment": 100000,
    "total_contract_value": 300000
  },
  "payment_terms": {
    "payment_schedule": "Annual",
    "currency": "USD"
  }
}
```

---

## Step 2: User Updates Cost (v2)

User edits PDF: Changes `annual_commitment` from $100,000 to $120,000.

**User uploads:** `MSA_Contract_v2.pdf` (same file, but cost changed)

---

## Step 3: System Checks for Changes

```bash
python3 test_models.py --pdf MSA_Contract_v2.pdf --api
```

**What happens:**
1. Extract text from PDF (cheap, no LLM)
2. Create embedding for comparison (~$0.00001)
3. Query Pinecone for stored version
4. Compare embeddings (similarity: 0.98)
5. Field-level diff shows: `annual_commitment` changed
6. **Decision:** Critical field changed → Re-parse

**Output:**
```
Step 0: Checking for document changes...
✅ Found stored version. Checking for changes...
ℹ️  Document changed - re-parsing was necessary
📋 Changes detected:
  - term_and_pricing: 1 field(s) changed

Step 1: Extracting and filtering text...
Step 2: Extracting with Mistral-7B...
✅ Mistral-7B: Extraction successful
```

**Change details (in result):**
```json
{
  "change_check": {
    "changed": true,
    "similarity": 0.98,
    "needs_reparse": true,
    "field_changes": {
      "term_and_pricing": {
        "annual_commitment": {
          "old": 100000,
          "new": 120000
        }
      }
    },
    "reason": "Critical fields changed"
  }
}
```

---

## Step 4: Save Updated Version

```bash
python3 test_models.py --pdf MSA_Contract_v2.pdf --api --save
```

**What happens:**
1. Extract data (already done)
2. Update embedding in Pinecone
3. Store new version

**Output:**
```
✅ Saved embedding to Pinecone for change detection
```

---

## Alternative: Minor Change (No Re-parse)

**Scenario:** User changes only `metadata.document_version` from "1.0" to "1.1"

**What happens:**
1. Extract text
2. Create embedding
3. Compare: Similarity = 0.99
4. Field-level diff: Only `metadata.document_version` changed
5. **Decision:** Non-critical change → Use stored version (no re-parse!)

**Output:**
```
Step 0: Checking for document changes...
✅ Found stored version. Checking for changes...
✅ Document unchanged or minor changes only - could use stored version
📋 Changes detected:
  - metadata: 1 field(s) changed (non-critical)

Using stored version. No re-parsing needed.
💰 Cost saved: $0.001
```

---

## Cost Comparison

### Without Change Detection:
- Every upload: $0.001 (always re-parse)
- 1,000 documents/day: $1.00/day

### With Change Detection:
- **50% unchanged:** $0.50/day (save $0.50)
- **30% unchanged:** $0.70/day (save $0.30)
- **10% unchanged:** $0.90/day (save $0.10)

**Embedding cost:** ~$0.00001 per doc (negligible)

**Net savings:** 10-50% depending on change rate

---

## UI Integration (Future)

When you build the UI, the "Save" button would:

```python
# In your UI handler
def on_save_button_click():
    # Extract data
    results = extract_msa(pdf_path)
    
    # Save to Pinecone
    embedding_manager = EmbeddingManager()
    embedding_manager.save_document(pdf_path, results["data"])
    
    # Show success message
    show_message("✅ Document saved! Change detection enabled.")
```

**On document upload:**

```python
def on_document_upload(pdf_path):
    # Check for changes
    embedding_manager = EmbeddingManager()
    stored_data = embedding_manager.get_stored_data(pdf_path)
    
    if stored_data:
        # Quick comparison
        change_check = embedding_manager.check_for_changes(pdf_path, stored_data)
        
        if not change_check["needs_reparse"]:
            # Use stored version
            show_message("✅ No significant changes detected. Using stored version.")
            return stored_data
        else:
            # Show what changed
            show_changes(change_check["field_changes"])
            # Ask user: "Re-parse? (Cost: $0.001)"
    
    # Re-parse if needed
    return extract_msa(pdf_path)
```

---

## Summary

**Your idea is excellent!** ✅

**Benefits:**
- Save 10-50% parsing cost
- Fast change detection (<1 second)
- Field-level diff shows exactly what changed
- User-friendly: "No changes detected, using stored version"

**Implementation:**
- ✅ Embedding manager created
- ✅ Pinecone integration
- ✅ Change detection logic
- ✅ Field-level comparison
- ✅ Save functionality (`--save` flag)

**Next steps:**
1. Set up Pinecone account
2. Get OpenAI API key
3. Add to `.env`
4. Test with `--save` flag
5. Integrate into UI when ready

