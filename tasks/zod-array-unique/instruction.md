# Add `.unique()` to Zod array schemas

## Background
JSON Schema has a standard `uniqueItems` keyword, but Zod has no built-in way to reject arrays that contain duplicate items. Users currently write their own `.superRefine()` for this, and the JSON Schema output does not show the constraint.

## Requirement
Add a new method, **`unique(params?)`**, to array schemas created with `z.array(...)`:

```ts
z.array(element).unique(params?: string | {
  error?: string | ((issue) => string | { message: string } | undefined | null);
  message?: string; // deprecated alias of `error`, as elsewhere in Zod
  abort?: boolean;
}): this
```

- It returns a new array schema of the same type, so it can be chained with other array methods such as `.min()`, `.max()` and `.optional()`.
- Without the call, existing array schemas behave exactly as before.

## Behaviour
1. `.unique()` adds a check that runs on the **parsed output** array, after every element has gone through the element schema. Transforms applied to elements count. For example, `z.array(z.string().toLowerCase()).unique()` rejects `["A", "a"]`.
2. Elements are compared with **SameValueZero**, the semantics a JavaScript `Set` uses:
   - `NaN` equals `NaN`.
   - `+0` equals `-0`.
   - `undefined` equals `undefined`, and is compared like any other value. An array containing a single `undefined` element (for example `[undefined, 1]`) has no duplicates and passes.
   - Objects and arrays are equal only when they are the **same reference**. Structurally equal but distinct objects are not duplicates.
3. For every element that equals an **earlier** element, exactly one issue is reported:
   - `code`: `"custom"`
   - `path`: `[indexOfTheLaterOccurrence]`
   - `params`: `{ duplicateOf: indexOfTheFirstOccurrence }`
   - `message`: `"Array items must be unique"` by default
   - Issues appear in ascending index order.
   - Only indices that exist in the array are ever reported (never a path equal to the array's length).
4. `duplicateOf` always refers to the **first** occurrence. If equal items sit at indices 0, 2 and 5, there are two issues, at paths `[2]` and `[5]`, and both have `duplicateOf: 0`.
5. A string argument, or an `error` param that is a string or a function, overrides the message. For example, `.unique("no dupes")` and `.unique({ error: "no dupes" })` both produce the message `"no dupes"`.
6. Empty arrays and single-element arrays always pass.
7. The check does **not** run when parsing the elements already produced aborting issues, such as an element of the wrong type. In that case only those element issues are reported.
8. JSON Schema conversion with `z.toJSONSchema(schema)` or `schema.toJSONSchema()` emits `uniqueItems: true` for an array schema that carries this check, together with the usual `type: "array"` and `items`. Array schemas without the check do not emit `uniqueItems`.
9. **Abort behaviour**, consistent with Zod's other checks:
   - By default (no `abort`, or `abort: false`) the duplicate issues are **non-aborting**: checks and refinements chained **after** `.unique()` on the same array still run. For example, `z.array(z.string()).unique().refine(() => false, "later")` on `["a", "a"]` reports both the unique issue and the `"later"` issue.
   - With `abort: true`, the duplicate issues are **aborting**: later checks/refinements without their own `when` are skipped. For example, `z.array(z.string()).unique({ abort: true }).refine(() => false, "later")` on `["a", "a"]` reports only the unique issue. All duplicates within the array are still reported.

## Examples
```ts
z.array(z.string()).unique().parse(["a", "b", "c"]);        // ["a", "b", "c"]
z.array(z.string()).unique().parse([]);                     // []

z.array(z.string()).unique().safeParse(["a", "b", "a"]).error!.issues;
// [{ code: "custom", path: [2], params: { duplicateOf: 0 }, message: "Array items must be unique" }]

z.array(z.string()).unique().safeParse(["x", "y", "x", "z", "y", "x"]).error!.issues;
// paths [2], [4], [5] with duplicateOf 0, 1, 0 respectively

z.array(z.any()).unique().safeParse([NaN, NaN]).success;    // false
z.array(z.number()).unique().safeParse([0, -0]).success;    // false
z.array(z.any()).unique().safeParse([{ a: 1 }, { a: 1 }]).success; // true (different references)
z.array(z.any()).unique().safeParse([undefined, 1]).success;       // true
z.array(z.any()).unique().safeParse([undefined, undefined]).error!.issues;
// exactly one issue: path [1], duplicateOf 0

z.array(z.string()).unique("no dupes").safeParse(["a", "a"]).error!.issues[0].message; // "no dupes"

z.array(z.number()).unique().safeParse(["x", "x"]).error!.issues;
// only the two "invalid_type" element issues; no "custom" issue

z.array(z.string()).unique().refine(() => false, "later").safeParse(["a", "a"]).error!.issues.map((i) => i.message);
// ["Array items must be unique", "later"]
z.array(z.string()).unique({ abort: true }).refine(() => false, "later").safeParse(["a", "a"]).error!.issues.map((i) => i.message);
// ["Array items must be unique"]

z.array(z.string()).unique().toJSONSchema();
// { $schema: ..., type: "array", items: { type: "string" }, uniqueItems: true }
```

## Edge cases
- Within one array, an element that appears several times produces one issue per repeat. The first occurrence itself is never reported.
- `.unique()` combines with other array checks. For example, `z.array(z.string()).min(2).unique()` enforces both.

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The method must be typed so that `z.array(...).unique()` and its params type-check under the repository's TypeScript configuration.
