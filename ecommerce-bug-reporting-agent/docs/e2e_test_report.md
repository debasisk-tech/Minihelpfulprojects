# End-to-End Test Execution Report

**Project:** `ecommerce-bug-reporting-agent` (Myntra Demo)  
**Test Suite:** `tests/test_e2e_scenarios.py` + full `pytest` regression suite  
**Execution Result:** **47 passed, 0 failed** (`15.80s`)  
**Production Jira Safety:** Zero production Jira tickets were modified; all ticket creation tests used `unittest.mock` against `TESTPROJ`.

---

## 1. End-to-End Test Cases & Execution Results

| Scenario | Test Function | Expected Behavior | Result |
| :--- | :--- | :--- | :---: |
| **1. Previously resolved bug** | `test_e2e_scenario_1_previously_resolved_payment_bug` | Matches `MYNTRASYN-150`, returns Jira key, confirmed RCA, resolution, and workaround; `offer_new_bug_report=False`. | **PASS** |
| **2. Previously reported unresolved bug** | `test_e2e_scenario_2_previously_reported_unresolved_bug` | Matches `MYNTRASYN-236` (`Open`), states it is under investigation, returns `root_cause_analysis=None` and `resolution_details=None`, `offer_new_bug_report=False`. | **PASS** |
| **3. New bug** | `test_e2e_scenario_3_new_bug_workflow_with_confirmation` | Triggers `Category C`, validates 12-field form via `/api/bugs/preview` (`RCA Status: Pending Analysis`), blocks `confirmed=False` (`400`), creates `TESTPROJ-301` when `confirmed=True`. | **PASS** |
| **4. Intermittent issue** | `test_e2e_scenario_4_intermittent_issue_preserves_metadata` | Matches intermittent bug `MYNTRASYN-85` and preserves `frequency="Intermittent"` and `reproducibility="Sometimes"`. | **PASS** |
| **5. Multiple matching bugs** | `test_e2e_scenario_5_multiple_matching_bugs_and_weak_match_guard` | Returns ranked candidates distinguishing `is_resolved=True` vs `False`; excludes weak match (`0.19 < 0.40`) from `referenced_tickets`. | **PASS** |
| **6. Jira API unavailable** | `test_e2e_scenario_6_jira_api_unavailable` | Returns `502` with clear `Jira API error` detail; does not claim a ticket was created. | **PASS** |
| **7. Empty / incomplete description** | `test_e2e_scenario_7_empty_or_incomplete_description` | Rejects empty/short descriptions and incomplete form payloads with `422` validation errors; no ticket created. | **PASS** |

---

## 2. Identified Defects & Resolutions

1. **Defect #1 (Fixed): `frequency` and `reproducibility` missing from `BugSearchMatch` output**
   - *Cause:* `SemanticBugSearch` stored `frequency` and `reproducibility` in ChromaDB metadata but did not surface them on `BugSearchMatch`.
   - *Fix:* Added `frequency` and `reproducibility` fields to `BugSearchMatch` in `src/rag/semantic_search.py`.
2. **Defect #2 (Fixed earlier): `Resolution Details` fallback to `Workaround` on unresolved bugs**
   - *Cause:* `COLUMN_ALIASES["resolution_details"]` included `"workaround"`, populating `Resolution Details` on unresolved CSV rows.
   - *Fix:* Removed `"workaround"` from `resolution_details` aliases in `src/tools/dataset_loader.py` and cleared `customfield_10245` on the 100 unresolved `MYNTRASYN` tickets.
3. **Defect #3 (Fixed earlier): Groq `openai/gpt-oss-120b` `400 Bad Request` on `response_format={"type": "json_object"}`**
   - *Fix:* Removed `response_format` in `BugTriageAgent.extract_problem_details()` and extracted the JSON object via regex.
4. **Observation (Data/Dataset Design):**
   - In the 300-bug synthetic dataset, several bug templates appear in **both** `Done` (resolved) and `To Do` / `Open` (unresolved) states (e.g. wishlist refresh). Because `issue_classifier.py` prioritizes `resolved_hits` when both resolved and unresolved matches exceed threshold, a user querying that symptom is routed to the confirmed fix (`Category A`) while still seeing the related unresolved tickets in `matches`.

---

## 3. Recommendations for Improving Retrieval Accuracy

1. **Hybrid Search (Dense + BM25 / Keyword):** Combine `all-MiniLM-L6-v2` cosine similarity with BM25 keyword scoring on exact error codes (`Metal error 4096`, `HTTP 502`, SKU/module names) to boost precision on technical strings.
2. **Metadata Pre-Filtering from LLM Extraction:** Use `extracted_problem.functional_area` (e.g. `Payments`, `Checkout`, `Wishlist`) as an optional soft boost or ChromaDB `where` filter when confidence is high.
3. **Cross-Encoder Reranking:** Rerank the top `15` ChromaDB candidates down to `top_k=5` using a lightweight cross-encoder (or ONNX reranker) before classification.
4. **Auto-Reindex After New Ticket Creation:** Trigger `RagIngestionPipeline().run()` asynchronously (or upsert the single newly created `JiraBugTicket` into `BugVectorStore`) immediately after `POST /api/bugs/create` succeeds so new user-reported bugs are immediately searchable.
5. **Calibrate Similarity Thresholds:** Log user click-through / confirmation rates per similarity band (`0.35–0.75`) to tune `TRIAGE_RESOLVED_THRESHOLD` and `TRIAGE_UNRESOLVED_THRESHOLD` in `.env`.
