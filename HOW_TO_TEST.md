# How to Test Change Detection

**Your Test Files:**
- `Test_MSA_Document.pdf` (original)
- `Test_MSA_Document_Modify.pdf` (modified)

---

## 🚀 Quick Test (2 Commands)

### Step 1: Save Original Document

```bash
python3 test_models.py --pdf Test_MSA_Document.pdf --api --save
```

**What this does:**
- Extracts and parses the original document
- Saves extraction to `storage/extracted/{hash}.json`
- Saves metadata (including PDF path) to `storage/metadata/{hash}.meta`

**Look for:**
```
✅ Saved extraction to storage
✅ Saved metadata to storage
✅ Extraction saved to storage for change detection
```

---

### Step 2: Test Modified Document

```bash
python3 test_models.py --pdf Test_MSA_Document_Modify.pdf --api
```

**What this does:**
1. Extracts text from modified PDF (in memory)
2. Loads stored extraction from original
3. Extracts old text from original PDF path (in memory)
4. Compares texts (normalized diff)
5. Detects which sections changed
6. Decides: full parse or partial parse
7. If partial: parses only changed sections + merges
8. If full: parses entire document

**Look for:**
```
Step 2: Checking for document changes (text diff comparison)...
Comparing texts to detect changes...
Changed sections: [...]
```

Then either:
- `Partial parsing (changed sections only)` - ✅ Cost savings!
- `Full extraction` - Major changes detected

---

## 📊 What You'll See

### If Documents Are Similar (Minor Changes)

```
Step 2: Checking for document changes...
Comparing texts to detect changes...
ℹ️  Document changed (minor) - partial parse possible
   Changed sections: ['parties']
Step 3: Partial parsing (changed sections only)
Parsing section: parties
Merging partial extractions with stored data...
Validating merged extraction...
✅ Partial parsing and merging successful
```

**Cost:** ~$0.0002 (only changed sections) vs $0.001 (full parse)
**Savings:** 80%!

---

### If Documents Are Very Different (Major Changes)

```
Step 2: Checking for document changes...
Comparing texts to detect changes...
ℹ️  Document changed significantly - full parse needed
Step 3: Full extraction with Mistral-7B
✅ Mistral-7B: Extraction successful
```

**Cost:** $0.001 (full parse necessary)

---

### If Documents Are Identical (Formatting Only)

```
Step 2: Checking for document changes...
Comparing texts to detect changes...
✅ No changes detected (formatting only)
💰 Using stored extracted data - no LLM parsing needed!
```

**Cost:** $0 (no parsing needed!)
**Savings:** 100%!

---

## 🔍 Understanding the Output

### Key Log Messages:

1. **"Comparing texts to detect changes..."**
   - ✅ Change detection is working
   - System is comparing old vs new text

2. **"Changed sections: [...]"**
   - Shows which sections changed
   - Examples: `['parties']`, `['term_and_pricing']`, `['payment_terms']`

3. **"Partial parsing"** or **"Full extraction"**
   - Decision made based on change analysis
   - Partial = cost savings!

4. **"Merging partial extractions..."**
   - Combining new data with stored data
   - Preserving unchanged sections

5. **"Validating merged extraction..."**
   - Checking schema compliance
   - Verifying field relationships

---

## 📁 Check Storage Files

After Step 1, check:

```bash
ls -lh storage/extracted/
ls -lh storage/metadata/
```

You should see:
- `{hash}.json` - Extracted data from original
- `{hash}.meta` - Metadata (includes PDF path)

**Important:** The metadata stores the PDF path so the system can extract old text later for comparison.

---

## 🎯 Expected Results

Based on your two files:

1. **First run (original):**
   - No stored version → Full parse
   - Saves to storage

2. **Second run (modified):**
   - Finds stored version
   - Compares texts
   - Detects changes
   - Decides: partial or full parse
   - Returns result

---

## 🐛 Troubleshooting

### "No stored version found"
- **Cause:** Step 1 didn't run or `--save` flag missing
- **Fix:** Run Step 1 again with `--save`

### "Old text not available"
- **Cause:** Original PDF moved or deleted
- **Fix:** Make sure `Test_MSA_Document.pdf` exists at the path stored in metadata

### "Full parse" when you expect "Partial parse"
- **Cause:** Too many sections changed (≥3) or critical section changed
- **This is correct behavior** - system is being conservative

---

## ✅ Success Checklist

After testing, you should see:

- [ ] Step 1: "Saved extraction to storage" ✅
- [ ] Step 2: "Comparing texts to detect changes..." ✅
- [ ] Step 2: "Changed sections: [...]" ✅
- [ ] Step 2: Either "Partial parsing" or "Full extraction" ✅
- [ ] Step 2: Final extraction result ✅

---

## 🚀 Quick Test Script

Or use the automated test script:

```bash
./test_change_detection.sh
```

This runs both steps automatically!

---

## 📝 Next Steps

After testing:
1. Check `test_results/` for extraction outputs
2. Compare the two extractions to see what changed
3. Verify cost savings (if partial parse was used)

**Ready to test!** Run the two commands above and watch the magic happen! ✨

