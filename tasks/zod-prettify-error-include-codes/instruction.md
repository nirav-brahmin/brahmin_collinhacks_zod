# Add an `includeCodes` option to `z.prettifyError`

## Background
`z.prettifyError(error)` turns a validation failure into a readable multi-line string. Each issue gets one line, `✖ <message>`. If the issue has a non-empty path, a second line follows: `  → at <dot path>`.

Logs and CLI tools often need the machine-readable issue code (`too_small`, `invalid_type`, `custom`, …) next to the message, so the output can be grepped. Today the only way to get this is to rebuild the formatter by hand.

## Public API
`prettifyError` gains an optional second argument:

```ts
z.prettifyError(
  error: StandardSchemaV1.FailureResult,
  options?: { includeCodes?: boolean }
): string
```

- `options` may be omitted entirely, or passed as `{}`.
- `includeCodes` defaults to `false`.
- A `ZodError` is accepted as the first argument, exactly as before.
- So is any plain Standard Schema failure result of the form `{ issues: [...] }`.

## Behaviour rules
1. **Default output is unchanged.** If `includeCodes` is `false`, omitted, or `options` is omitted, the output is byte-for-byte identical to the current output.
2. **Codes are appended when enabled.** With `includeCodes: true`, each message line becomes:
   - `✖ <message> [<code>]`
   - There is exactly one space between the message and the opening `[`.
   - `<code>` is the issue's `code` property, for example `too_small`, `invalid_type`, `unrecognized_keys` or `custom`.
3. **Issues without a code get no suffix.** Some issues have no string `code` property, such as generic Standard Schema issues that only carry `message` and `path`. Their message line stays `✖ <message>` with no bracket suffix, even when `includeCodes` is `true`.
4. **Everything else is unchanged.** With `includeCodes: true`:
   - The `  → at <path>` lines keep their current format.
   - Issues are still sorted by path length, shortest first. Issues with equal path length keep their original relative order.
   - Lines are still joined with `\n`.

## Examples
```ts
const r1 = z.string().min(3, "Too short").safeParse("ab");
z.prettifyError(r1.error!);                          // "✖ Too short"
z.prettifyError(r1.error!, { includeCodes: false }); // "✖ Too short"
z.prettifyError(r1.error!, { includeCodes: true });  // "✖ Too short [too_small]"

const r2 = z.string().refine((v) => v.startsWith("x"), "Must start with x").safeParse("abc");
z.prettifyError(r2.error!, { includeCodes: true });  // "✖ Must start with x [custom]"

const schema = z.object({
  user: z.object({ name: z.string({ error: "Name required" }) }),
  age: z.number({ error: "Age must be a number" }),
});
const r3 = schema.safeParse({ user: { name: 1 }, age: "x" });
z.prettifyError(r3.error!, { includeCodes: true });
// "✖ Age must be a number [invalid_type]\n  → at age\n✖ Name required [invalid_type]\n  → at user.name"

const r4 = z.strictObject({ a: z.string().min(2, "a too short") }, { error: "Unknown keys" })
  .safeParse({ a: "x", b: 1 });
z.prettifyError(r4.error!, { includeCodes: true });
// "✖ Unknown keys [unrecognized_keys]\n✖ a too short [too_small]\n  → at a"

z.prettifyError({ issues: [{ message: "Generic failure", path: ["field"] }] }, { includeCodes: true });
// "✖ Generic failure\n  → at field"
```

## Edge cases
- `options` set to `{}` behaves exactly like omitting it, so no codes are shown.
- A single failure result can mix issues that have a code and issues that do not. Only the issues with a code get the suffix.
- A root-level issue, meaning its path is empty, still produces only the message line, with the suffix when applicable.

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The new parameter must be typed so that `z.prettifyError(err, { includeCodes: true })` type-checks under the repository's TypeScript configuration.
