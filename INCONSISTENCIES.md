# Inconsistencies Between Plan and Implementation

This document lists all inconsistencies found between the original project plan and the actual implementation.

## 1. Database Field Naming

### NoteAllergenRule Table
| Plan | Implementation | Status |
|------|----------------|--------|
| `note_descriptor` | `note_name` | **MISMATCH** - Changed during implementation |

**Note:** The current implementation uses `note_name`.

---

## 2. Directory Structure Differences

### Plan vs Implementation

| Planned Path | Actual Path | Notes |
|--------------|-------------|-------|
| `src/rules/` | `src/prediction/` | Rule engine placed in prediction module |
| `src/rules/note_mapping/` | `src/prediction/note_normalizer.py` | Flat structure instead of nested |
| `src/rules/inference/` | `src/prediction/rule_engine.py` | Combined into prediction module |
| `src/rules/temporal/` | (inside rule_engine.py) | Temporal logic embedded in rule engine |
| `src/ml/` | Empty placeholder dirs | ML module not yet implemented (Phase 4) |
| `src/chemistry/` | Empty placeholder dirs | Chemistry module not yet implemented (Phase 5) |
| `frontend/` | Not created | Frontend not yet implemented (Phase 10) |
| `docker/` | Not created | Docker setup not yet implemented |

**Note:** The prediction module consolidation is a reasonable architectural decision.

---

## 3. Missing Implementations (Expected for Phase 1-3)

### Phase 1 - Foundation COMPLETE
- [x] PostgreSQL/SQLite schema
- [x] All 12 database models
- [x] Allergen seed data (26 allergens)
- [x] Note-allergen rules seed data (42 rules)

### Phase 2 - Data Collection COMPLETE
- [x] Base scraper with rate limiting
- [x] Fragrantica scraper
- [x] PubChem API client
- [x] EU retailer scrapers (Sephora, Douglas)
- [x] Allergen parser
- [x] Data import service
- [ ] Basenotes scraper (placeholder only)

### Phase 3 - Rule-Based Prediction COMPLETE
- [x] Three-layer inference system
- [x] Note normalizer
- [x] Scent family patterns
- [x] Temporal adjustments (IFRA restrictions)
- [x] Validation framework
- [x] API endpoints

---

## 4. API Model Inconsistencies VERIFIED

### API Model Fields

The API Pydantic models in `src/api/models/` have been verified against database models:

| Database Model | API Model | Status |
|----------------|-----------|--------|
| `Allergen` | `AllergenResponse` | Complete - all fields mapped |
| `Product` | `ProductResponse` | Complete - `source_urls` intentionally excluded (internal metadata) |

**Verification Date:** 2026-02-02

---

## 5. Seed Data Issues FIXED

### Rules Seed Data
- All 42 rules now have `rule_type` properly set:
  - `"direct"` for standard note-to-allergen mappings (36 rules)
  - `"temporal"` for rules with valid_from_year/valid_until_year constraints (6 rules)

**Location:** `src/database/seeds/rules.py`

**Fix Applied:** 2026-02-02 - Added `rule_type` to all rules

---

## 6. Configuration Differences

### Database URL
| Plan | Implementation |
|------|----------------|
| `postgresql://user:password@localhost:5432/scentallergy` | `sqlite:///./data/scentallergy.db` |

**Reason:** SQLite used as default for easier development. PostgreSQL is still supported.

### Environment Variables
| Plan | Implementation |
|------|----------------|
| `NODE_ENV` | Not used (Python backend) |
| `APP_URL` | Not implemented |
| `AUTH_SECRET` | `secret_key` |
| `JWT_EXPIRY` | `access_token_expire_minutes` |

---

## 7. Missing Components for Future Phases

### Phase 4: ML Pipeline (Not Started)
- `src/ml/features/` - Empty
- `src/ml/models/` - Empty
- `src/ml/training/` - Empty
- `src/ml/evaluation/` - Empty
- `src/ml/inference/` - Empty

### Phase 5: Chemistry (Not Started)
- `src/chemistry/descriptors/` - Empty
- `src/chemistry/fingerprints/` - Empty
- `src/chemistry/similarity/` - Empty

### Phase 9-10: Frontend (Not Started)
- `frontend/web/` - Not created
- `frontend/mobile/` - Not created

---

## 8. Test Structure

| Plan | Implementation |
|------|----------------|
| `tests/unit/` | Empty |
| `tests/integration/` | Empty |
| `tests/e2e/` | Empty |
| `tests/test_prediction.py` | Exists (should be in unit/) |

**Recommendation:** Move `test_prediction.py` to `tests/unit/test_prediction.py`

---

## 9. Documentation Files

| Plan | Implementation | Status |
|------|----------------|--------|
| `README.md` | Exists | Updated with correct structure |
| `docs/api/` | Empty | Future: auto-generate from OpenAPI |
| `docs/research/` | Empty | Future |
| `docs/architecture/` | Empty | Future |
| `.env.example` | Exists | Updated with SQLite default |

---

## Priority Fixes

### High Priority (Functional Issues) COMPLETE
1. ~~Add `rule_type` to seed data~~ Fixed 2026-02-02
2. ~~Verify API model field mappings~~ Verified 2026-02-02

### Medium Priority (Consistency)
3. ~~Create `.env.example` file~~ Exists (updated with SQLite default)
4. ~~Create basic `README.md`~~ Exists (updated with correct structure)

### Low Priority (Organization)
5. Move tests to proper subdirectories
6. Add documentation to `docs/` directories

---

## Summary

The implementation is **functionally correct** and follows the spirit of the plan. The main differences are:

1. **Architectural consolidation** - The `src/rules/` module was merged into `src/prediction/` which is a reasonable design choice
2. **Field naming** - `note_descriptor` was renamed to `note_name`
3. **Database default** - SQLite for development instead of PostgreSQL

**All high-priority issues have been resolved.** The remaining items are documentation and organizational improvements that don't affect functionality.

---

## Change Log

| Date | Change |
|------|--------|
| 2026-02-02 | Added `rule_type` to all 42 rules in seed data |
| 2026-02-02 | Verified API model field mappings are complete |
| 2026-02-02 | Updated `.env.example` with SQLite as default |
| 2026-02-02 | Updated `README.md` with correct project structure |
