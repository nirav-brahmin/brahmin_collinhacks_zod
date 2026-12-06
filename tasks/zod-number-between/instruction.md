# Add `.between(min, max)` to Zod number schemas

## Background
Zod number schemas support `.gte()` / `.min()` and `.lte()` / `.max()`. Range checks are very common, and users often ask for one call that sets both bounds. Today they must chain `.gte(min).lte(max)`.

## Requirement
Add a chainable method **`between`** to number schemas:

```ts
between(
  min: number,
  max: number,
  params?: string | z.core.$ZodCheckGreaterThanParams | z.core.$ZodCheckLessThanParams
): this;
```

It returns the same polymorphic `this` type as the other number methods. So `z.number().between(1, 5).int()` type-checks, and the result is still a number schema.

## Behaviour
- `schema.between(min, max, params)` behaves like `schema.gte(min, params).lte(max, params)`.
- **Both bounds are inclusive.** `between(1, 5)` accepts `1`, `5` and anything in between. It rejects `0.999` and `5.001`.
- A value below `min` produces an issue with:
  - `code: "too_small"`
  - `origin: "number"`
  - `minimum: min`
  - `inclusive: true`
  - `path: []`
- A value above `max` produces an issue with:
  - `code: "too_big"`
  - `origin: "number"`
  - `maximum: max`
  - `inclusive: true`
  - `path: []`
- If `min > max`, calling `.between(...)` throws an `Error` immediately, at schema-definition time. The message is exactly `between(): min must be <= max`. `min === max` is allowed and accepts only that value.
- The optional `params` argument sets the error message for **both** issues. It can be:
  - a string, e.g. `"out of range"`, or
  - a params object, e.g. `{ error: "bad" }`.
- On the resulting schema:
  - `.minValue` equals `min`
  - `.maxValue` equals `max`
  - `z.toJSONSchema(...)` gives exactly the same output as for `.gte(min).lte(max)`, i.e. `minimum: min` and `maximum: max`.
- Non-number input is still rejected as usual.

## Availability
- `between` is available on:
  - `z.number()`
  - coerced numbers (`z.coerce.number()`)
  - number formats such as `z.int()`
- It is **not** added to `z.bigint()` schemas. At runtime, a bigint schema has no `between` property.

## Examples
```ts
z.number().between(1, 5).parse(1);                    // 1
z.number().between(1, 5).parse(5);                    // 5
z.number().between(1, 5).safeParse(0.999).success;    // false
z.number().between(1, 5).safeParse(5.001).success;    // false
z.number().between(1, 5).safeParse(0).error!.issues[0];
// { code: "too_small", origin: "number", minimum: 1, inclusive: true, path: [], ... }
z.number().between(1, 5, "out of range").safeParse(9).error!.issues[0].message; // "out of range"
z.number().between(5, 1);                             // throws Error("between(): min must be <= max")
z.coerce.number().between(1, 5).parse("3");           // 3
z.int().between(0, 10).safeParse(2.5).success;        // false
z.number().between(1, 5).minValue;                    // 1
z.number().between(1, 5).maxValue;                    // 5
```

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The method must be typed so that the examples above type-check under the repository's TypeScript configuration.
