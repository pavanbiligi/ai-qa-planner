# Data Integrity Skill
- Check calculations, rounding, currency precision, and boundary totals match backend vs UI
- Check partial failures roll back cleanly (no half-updated DB or orphaned records)
- Check refresh, browser back/forward, and re-login preserve consistent saved state
- Check idempotency: retrying the same action does not duplicate side effects