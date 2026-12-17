# Feature: good build plan

Kind: build

## Goal
A clean plan that passes lint.

## Constraints
- Task 2 writes `pkg/README.md`; it is the named exception to the shared-files rule.

## Tasks
- [x] 1. Base | files: src/a.py, tests/test_a.py | depends on: none | done when: `true`
- [ ] 2. Docs | files: pkg/README.md, docs/guide/ | depends on: 1 | done when: `true`
- [ ] 3. Feature | files: src/b.py, src/a.py | depends on: 1 | done when: `true`
- [ ] 4. More | files: src/c/* | depends on: 3 | done when: `true`
- [ ] 5. Integration: wire up | files: pyproject.toml, src/a.py | depends on: 2, 3, 4 | done when: `true`
