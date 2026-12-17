# Feature: bad build plan

## Constraints
- None.

## Tasks
- [ ] 1. No files | depends on: none | done when: `true`
- [ ] 2. No deps | files: src/b.py | done when: `true`
- [ ] 3. No done when | files: src/c.py | depends on: none
- [ ] 4. Missing dep | files: src/d.py | depends on: 9 | done when: `true`
- [ ] 5. Word dep | files: src/e.py | depends on: first | done when: `true`
- [ ] 6. Shared one | files: src/shared/*, uv.lock | depends on: none | done when: `true`
- [ ] 7. Shared two | files: src/shared/x.py, backend/README.md | depends on: none | done when: `true`
- [ ] 8. Self | files: src/f.py | depends on: 8 | done when: `true`
- [ ] 8.  | files: src/g.py | depends on: none | done when: `true`
- [ ] 9.  | files: src/h.py | depends on: none | done when: `true`
