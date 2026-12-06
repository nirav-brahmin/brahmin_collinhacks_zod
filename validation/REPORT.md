# Validation report

**Primary submission set (5 tasks, one per behaviour category):** `zod-number-between`, `zod-array-unique`, `zod-number-clamp`, `zod-group-errors-by-path`, `zod-prettify-error-include-codes`. **Hard-tier bonus:** `zod-object-rename-keys`, `zod-object-exclusive-keys`. **Hardened bonus** (generator-vs-solver loop): `zod-object-rename-keys-h1`, `zod-object-rename-keys-h2`. **Hand-built reference:** `_golden`.

Base: zod `v4.5.4` @ `e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653` · Harbor 0.25.0 · Docker

| Task | Category | F2P tests | P2P tests | nop | oracle | Valid | Mutants killed | Real agent (reward) |
|---|---|---|---|---|---|---|---|---|
| `_golden` | transform_or_coercion_option | 7 | 2649 | 0.0 | 1.0 | ✅ | 5/5 | haiku-5-5: 1.0, sonnet-5-5: 1.0 |
| `zod-array-unique` | new_validation_rule | 11 | 2649 | 0.0 | 1.0 | ✅ | 8/9 | haiku-5-5: 1.0, sonnet-5-5: 1.0 |
| `zod-group-errors-by-path` | error_message_or_format | 8 | 2649 | 0.0 | 1.0 | ✅ | 6/6 | haiku-5-5: 1.0, sonnet-5-5: 1.0 |
| `zod-number-between` | new_schema_method | 7 | 2649 | 0.0 | 1.0 | ✅ | 5/5 | haiku-5-5: 1.0, sonnet-5-5: 1.0 |
| `zod-number-clamp` | transform_or_coercion_option | 8 | 2649 | 0.0 | 1.0 | ✅ | 5/5 | haiku-5-5: 1.0, sonnet-5-5: 1.0 |
| `zod-object-exclusive-keys` | new_validation_rule | 8 | 2649 | 0.0 | 1.0 | ✅ | 8/9 | haiku-5-5: 1.0 (mean of 3, solve rate 1.0), sonnet-5-5: 0.667 (mean of 3, solve rate 0.667) |
| `zod-object-rename-keys` | new_schema_method | 9 | 2649 | 0.0 | 1.0 | ✅ | 8/8 | haiku-5-5: 1.0 (mean of 3, solve rate 1.0), sonnet-5-5: 1.0 (mean of 3, solve rate 1.0) |
| `zod-object-rename-keys-h1` | new_schema_method | 13 | 2649 | 0.0 | 1.0 | ✅ | 9/9 | haiku-5-5: 1.0 (mean of 3, solve rate 1.0), sonnet-5-5: 1.0 (mean of 3, solve rate 1.0) |
| `zod-object-rename-keys-h2` | new_schema_method | 16 | 2649 | 0.0 | 1.0 | ✅ | 9/9 | haiku-5-5: 1.0 (mean of 2, solve rate 1.0), sonnet-5-5: 1.0 (mean of 3, solve rate 1.0) |
| `zod-prettify-error-include-codes` | config_or_option_flag | 7 | 2649 | 0.0 | 1.0 | ✅ | 7/7 | haiku-5-5: 1.0, sonnet-5-5: 1.0 |

Valid = Harbor nop reward 0.0 AND oracle reward 1.0 (official validation matrix).
Mutation: deterministic operators applied to the reference patch; killed = feature-test reward < 1.0.
Real agent: headless Claude Code (file tools only, no shell) given ONLY instruction.md at the base commit; its diff is graded with the task's hidden tests + grader (`python -m factory solve`).

Regression baseline: 2649 stable test ids (1 solo + 3 concurrent clean runs; a test is a regression test only if it passed in all 4; bundle-size suites (packages/treeshake, packages/resolution) excluded as a whole because they rebuild bundles and time out under load); 17 quarantined as flaky:
- `packages/resolution/attw.test.ts::Are The Types Wrong (attw) tests should run attw --pack node_modules/zod and check output`
- `packages/treeshake/bundle-size.test.ts::a mini bundle carries nothing from features it never uses`
- `packages/treeshake/bundle-size.test.ts::zod-mini-boolean stays under 2974 gzipped bytes`
- `packages/treeshake/bundle-size.test.ts::zod-mini-object stays under 4561 gzipped bytes`
- `packages/treeshake/bundle-size.test.ts::zod-mini-string stays under 3448 gzipped bytes`
- `packages/treeshake/default-locale.test.ts::a tree-shaken bundle keeps the default English locale`
- `packages/treeshake/default-locale.test.ts::an explicitly configured locale still wins in a tree-shaken bundle`
- `packages/treeshake/locale-treeshake.test.ts::locale tree-shaking drops unused locales from a default import of zod`
- `packages/treeshake/locale-treeshake.test.ts::locale tree-shaking drops unused locales from a default import of zod/v4`
- `packages/treeshake/locale-treeshake.test.ts::locale tree-shaking drops unused locales from a named import of zod`
- `packages/treeshake/locale-treeshake.test.ts::locale tree-shaking drops unused locales from a named import of zod/v4`
- `packages/treeshake/locale-treeshake.test.ts::locale tree-shaking keeps the one locale used via zod, and only that one`
- `packages/treeshake/locale-treeshake.test.ts::locale tree-shaking keeps the one locale used via zod/v4, and only that one`
- `packages/zod/src/v4/classic/tests/redos.test.ts::no built-in pattern is ReDoS-vulnerable`
- `packages/zod/src/v4/classic/tests/to-json-schema.test.ts::a registry of records with numeric keys converts in linear time`
- `packages/zod/src/v4/classic/tests/to-json-schema.test.ts::large registry converts in linear time`
- `packages/zod/src/v4/core/tests/compile-differential.test.ts::assert mode agrees with the parser and the runtime across generated schemas`
