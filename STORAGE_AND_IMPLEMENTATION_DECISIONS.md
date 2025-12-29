# Storage & Implementation Decisions

**Status:** Final Decisions Before Implementation

---

## 📁 Storage Location Decision

### Your Question: "storage/text/ directory? Same location as PDFs? Database? On cloud?"

### Recommendation: **Local `storage/` directory structure**

**Why:**
- ✅ Simple (no database setup needed)
- ✅ Fast (local file access)
- ✅ Easy to debug (can view files directly)
- ✅ No cloud costs
- ✅ Works offline

**Structure:**
```
MSA Parser/
├── storage/
│   ├── text/              # Extracted text files
│   │   ├── {pdf_hash}.txt
│   │   └── ...
│   ├── extracted/         # Stored extracted JSON
│   │   ├── {pdf_hash}.json
│   │   └── ...
│   └── metadata/          # PDF metadata (hash, timestamp, etc.)
│       ├── {pdf_hash}.meta
│       └── ...
```

**Alternative Options:**

**Option A: Same location as PDFs**
- ❌ Clutters PDF directory
- ❌ Hard to manage
- ❌ Not recommended

**Option B: Database (SQLite)**
- ✅ Structured storage
- ✅ Easy queries
- ✅ Better for large scale
- ❌ More complex setup
- ❌ Need migration scripts

**Option C: Cloud Storage (S3, GCS)**
- ✅ Scalable
- ✅ Accessible from anywhere
- ❌ Additional costs
- ❌ Requires cloud setup
- ❌ Network latency

**Recommendation:** Start with **local `storage/` directory**. Can migrate to database/cloud later if needed.

---

## 📝 File Naming Decision

### Your Question: "{pdf_hash}.txt, Include timestamp?"

### Recommendation: **`{pdf_hash}.txt` (no timestamp)**

**Why:**
- ✅ Hash is unique identifier
- ✅ Same PDF = same hash = same file (overwrites old)
- ✅ Easy lookup (just hash the PDF)
- ✅ No timestamp clutter

**Format:**
```
{pdf_hash}.txt          # Extracted text
{pdf_hash}.json        # Extracted JSON
{pdf_hash}.meta        # Metadata (includes timestamp)
```

**Example:**
```
a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6.txt
a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6.json
a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6.meta
```

**Metadata file contains:**
```json
{
  "pdf_hash": "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6",
  "pdf_path": "/path/to/document.pdf",
  "pdf_name": "MSA_Contract_v1.pdf",
  "extracted_at": "2024-12-24T12:00:00Z",
  "text_length": 50000,
  "extraction_model": "Mistral-7B",
  "version": 1
}
```

**Why no timestamp in filename?**
- Same PDF = same hash = same file
- Timestamp is in metadata (for tracking)
- Avoids duplicate files for same PDF

---

## 🗑️ Cleanup Policy Decision

### Your Decision: **Keep old stored texts forever**

### Recommendation: **Keep forever, but add optional cleanup**

**Why keep forever:**
- ✅ Historical record (audit trail)
- ✅ Can compare any version
- ✅ Useful for debugging
- ✅ Storage is cheap (text files are small)

**Storage size estimate:**
- Average MSA: 50 pages = ~50KB text file
- 1,000 documents = ~50MB
- 10,000 documents = ~500MB
- **Very manageable!**

**Optional cleanup (future):**
- Add `--cleanup-old` flag (manual)
- Or: Configurable retention (e.g., keep 1 year)
- But default: Keep forever

**Implementation:**
```python
# Default: Keep forever
# Optional: Add cleanup function for manual use
def cleanup_old_files(days=365):
    """Optional: Remove files older than X days"""
    # Only if user explicitly requests
```

---

## ⚠️ Error Handling Decision

### Your Decision: **Return stored data with warnings if partial parsing fails**

### Recommendation: **Return stored data with warnings + fallback option**

**Strategy:**
```
If partial parsing fails:
    1. Log error with details
    2. Return stored data with warnings
    3. Flag for manual review
    4. Optional: User can force full parse
```

**Warning format:**
```json
{
  "data": { /* stored extraction */ },
  "warnings": [
    {
      "type": "partial_parse_failed",
      "section": "parties",
      "error": "LLM returned invalid JSON",
      "action": "Using stored data. Manual review recommended."
    }
  ],
  "from_cache": true,
  "needs_review": true
}
```

**User options:**
1. Accept stored data (with warnings)
2. Force full parse (override)
3. Manual review flag

**Why this approach:**
- ✅ Doesn't break workflow
- ✅ User aware of issues
- ✅ Can take action if needed
- ✅ Better than silent failure

---

## 📋 Final Implementation Decisions

| Decision | Choice | Reasoning |
|----------|--------|-----------|
| **Storage Location** | `storage/` directory (local) | Simple, fast, no cloud costs |
| **File Naming** | `{pdf_hash}.txt` (no timestamp) | Hash is unique, timestamp in metadata |
| **Cleanup Policy** | Keep forever (optional cleanup) | Historical record, storage cheap |
| **Error Handling** | Return stored data + warnings | Doesn't break workflow, user aware |

---

## 🏗️ Directory Structure

```
MSA Parser/
├── storage/
│   ├── text/                    # Extracted text files
│   │   ├── a1b2c3...txt
│   │   └── ...
│   ├── extracted/               # Stored extracted JSON
│   │   ├── a1b2c3...json
│   │   └── ...
│   └── metadata/                # PDF metadata
│       ├── a1b2c3...meta
│       └── ...
├── test_results/                # Existing test results
├── cache/                       # Existing cache (if any)
└── ... (other project files)
```

---

## 🔧 Implementation Details

### 1. Storage Manager Class

```python
class StorageManager:
    """Manages storage of extracted text and JSON"""
    
    def __init__(self, base_dir="storage"):
        self.base_dir = base_dir
        self.text_dir = os.path.join(base_dir, "text")
        self.extracted_dir = os.path.join(base_dir, "extracted")
        self.metadata_dir = os.path.join(base_dir, "metadata")
        
        # Create directories
        os.makedirs(self.text_dir, exist_ok=True)
        os.makedirs(self.extracted_dir, exist_ok=True)
        os.makedirs(self.metadata_dir, exist_ok=True)
    
    def get_pdf_hash(self, pdf_path: str) -> str:
        """Calculate SHA256 hash of PDF"""
        # Implementation
    
    def save_text(self, pdf_hash: str, text: str) -> str:
        """Save extracted text to {pdf_hash}.txt"""
        # Implementation
    
    def load_text(self, pdf_hash: str) -> Optional[str]:
        """Load stored text from {pdf_hash}.txt"""
        # Implementation
    
    def save_extraction(self, pdf_hash: str, extraction: dict) -> str:
        """Save extracted JSON to {pdf_hash}.json"""
        # Implementation
    
    def load_extraction(self, pdf_hash: str) -> Optional[dict]:
        """Load stored extraction from {pdf_hash}.json"""
        # Implementation
    
    def save_metadata(self, pdf_hash: str, metadata: dict) -> str:
        """Save metadata to {pdf_hash}.meta"""
        # Implementation
```

### 2. File Naming

```python
def get_storage_paths(pdf_hash: str) -> dict:
    """Get all storage paths for a PDF hash"""
    return {
        "text": f"storage/text/{pdf_hash}.txt",
        "extracted": f"storage/extracted/{pdf_hash}.json",
        "metadata": f"storage/metadata/{pdf_hash}.meta"
    }
```

### 3. Error Handling

```python
def handle_partial_parse_error(section: str, error: Exception, stored_data: dict) -> dict:
    """Handle partial parsing failure"""
    return {
        "data": stored_data,
        "warnings": [{
            "type": "partial_parse_failed",
            "section": section,
            "error": str(error),
            "action": "Using stored data. Manual review recommended."
        }],
        "from_cache": True,
        "needs_review": True
    }
```

---

## ✅ Summary

**Final Decisions:**
1. ✅ **Storage:** Local `storage/` directory (text/, extracted/, metadata/)
2. ✅ **Naming:** `{pdf_hash}.txt` (no timestamp, hash is unique)
3. ✅ **Cleanup:** Keep forever (optional cleanup function for future)
4. ✅ **Error Handling:** Return stored data + warnings (user can force full parse)

**Ready for Implementation!** 🚀

---

## 📝 Next Steps

1. Create `StorageManager` class
2. Implement text storage/loading
3. Implement extraction storage/loading
4. Implement metadata storage
5. Integrate with change detection flow

**All decisions finalized - ready to code!** ✅

