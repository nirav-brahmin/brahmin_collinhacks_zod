# Add `clamp(min, max)` to Zod number schemas

## Background
Number inputs such as pagination limits, slider positions or percentages are often better normalised than rejected. If a client sends `limit=500` and the maximum is `100`, many APIs want to use `100` rather than fail. Today Zod users must write a custom `.transform()` or `.overwrite()` for this.

## Requirement
Add a new method to number schemas:

```ts
clamp(min: number, max: number): this
```

It is available on `z.number()` and on every schema built on it, including `z.int()` and `z.coerce.number()`. It returns a new schema of the same type, so it can be chained like `.min()`, `.max()` or `.int()`.

## Behaviour
- `.clamp(min, max)` adds an in-place rewrite step to the schema, like `.overwrite()` or `z.string().trim()`.
- The rewrite works as follows:
  - if the value is less than `min`, it becomes `min`;
  - if the value is greater than `max`, it becomes `max`;
  - otherwise the value is left exactly as it is.
- Clamping **never produces an issue**. Values outside the range are moved to the nearest bound, not rejected.
- `min === max` is allowed. Every valid number then becomes that value.
- If `min > max`, calling `.clamp(min, max)` **throws an `Error` immediately**, when the schema is defined and not when it is parsed.
- `-0` is preserved whenever no bound applies. For example, `z.number().clamp(0, 10).parse(-0)` returns `-0`, as checked with `Object.is`.
- Ordering matters:
  - Checks chained **after** `.clamp()` validate the clamped value.
  - Checks chained **before** `.clamp()` validate the raw input.
- Non-number input still fails with the usual `invalid_type` issue, and no clamping happens. With `z.coerce.number()`, the value is coerced first and then clamped.
- The input type and the output type both stay `number`.
- The clamp also runs when encoding and decoding, following normal overwrite semantics. For example, `.encode(15)` on `z.number().clamp(0, 10)` returns `10`.

## Examples
```ts
const s = z.number().clamp(0, 10);
s.parse(-5);   // 0
s.parse(15);   // 10
s.parse(7);    // 7
Object.is(s.parse(-0), -0); // true

z.number().clamp(5, 1);                               // throws Error
z.number().clamp(3, 3).parse(100);                    // 3

z.number().clamp(0, 10).max(10).parse(15);            // 10   (later check sees clamped value)
z.number().max(10).clamp(0, 10).safeParse(15).success; // false (earlier check sees raw value)
z.number().clamp(0, 10).min(5).safeParse(-5).success;  // false (clamped to 0, then fails min(5))

z.number().clamp(0, 10).safeParse("5");  // fails, issue code "invalid_type"
z.coerce.number().clamp(0, 10).parse("42"); // 10
z.int().clamp(0, 10).parse(20);            // 10

z.number().clamp(0, 10).encode(15);  // 10
z.number().clamp(0, 10).decode(-3);  // 0
```

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- `.clamp()` must be typed so that the examples above type-check under the repository's TypeScript configuration. The parsed value must have the type `number`.
