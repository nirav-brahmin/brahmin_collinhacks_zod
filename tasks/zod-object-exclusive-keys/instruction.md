# Add `.exclusive()` to Zod object schemas: "at most one of" / "exactly one of" key constraints

## Background
APIs often require that **at most one** of several fields is provided ("send either `email` or `phone`, not both"), or **exactly one** of them ("one of `id`, `slug`, `uuid` is required"). Today Zod users express this with a hand-written `.superRefine()` that pushes an untyped `custom` issue. Consumers then cannot reliably detect or render these errors.

This task adds a dedicated object method and a new, typed issue code for it.

## Public API

```ts
z.object(shape).exclusive(
  keys: readonly (keyof Shape & string)[],
  params?: string | {
    required?: boolean;   // default false
    error?: string | ((issue) => string | { message: string } | undefined | null);
    message?: string;     // deprecated alias of `error`, same as other checks
  }
): this
```

- `.exclusive()` returns a new schema of the same type (`this`), like other refinements. **`z.infer` / `z.input` / `z.output` of the schema are unchanged.**
- Listing a key that is not part of the object's shape is a **TypeScript error**. This applies when the schema's shape is statically known.

### New issue type
A new issue type, exported from the core namespace as `z.core.$ZodIssueExclusiveKeys`, becomes a member of the `z.core.$ZodIssue` union:

```ts
interface $ZodIssueExclusiveKeys {
  code: "exclusive_keys";
  keys: string[];     // the keys passed to .exclusive(), in argument order
  present: string[];  // the listed keys that are present, in the order of `keys`
  path: PropertyKey[];
  message: string;
  input?: Record<string, unknown>;
}
```

Because the new type is part of the `$ZodIssue` union, `if (issue.code === "exclusive_keys")` narrows `issue`, and `issue.keys` and `issue.present` become available with type `string[]`.

## Behaviour rules
1. **Presence.** A listed key is *present* when the **parsed output** object has it as an own property whose value is not `undefined`.
   - A key whose value was filled in by `.default()` counts as present.
   - An explicit `null` counts as present.
   - An explicit `undefined`, or an absent key, does not count as present.
2. **Too many.** If more than one listed key is present, the parse fails with one `exclusive_keys` issue.
3. **None.** If no listed key is present:
   - Without `required: true`, the check passes.
   - With `{ required: true }`, the parse fails with an `exclusive_keys` issue whose `present` is `[]`.
4. **Exactly one** present key always passes the check.
5. **Issue fields.**
   - The finalized issue contains exactly `code`, `keys`, `present`, `path` and `message`. `input` is added only when `reportInput` is enabled, as with other issues.
   - `path` is `[]` relative to the object. When the object is nested, the path is prefixed with the containing location, as for any other issue. For example, a property `contact` gives `["contact"]`.
6. **Default messages (English).** `<keys>` is the `keys` argument joined with `", "`.
   - If `present` is empty: `Expected exactly one of: <keys>`. Example: `Expected exactly one of: a, b, c`.
   - Otherwise: `Expected at most one of: <keys>`. Example: `Expected at most one of: email, phone`. This applies even when `required: true` is set.
7. **Custom message.** A string `params` (`.exclusive(keys, "msg")`), `{ error: "msg" }`, or an `error` function overrides the default message. An `error` function receives the raw issue, including `keys` and `present`. Its parameter is statically typed so that `issue.keys` and `issue.present` are `string[]` (accessing them type-checks without casts).
8. **Refinement semantics.** The check runs after the object has been parsed.
   - It is **skipped** if parsing already produced an aborting issue. Examples: a field with the wrong type, or input that is not an object. In that case only the original issues are reported.
   - The `exclusive_keys` issue itself does not abort later checks.
9. **Stacking.** Multiple `.exclusive()` calls on one schema are independent. Each violated call reports its own issue, in the order the calls were chained.
10. **Error utilities.** The issue has an empty path, so `z.flattenError(error)` places its message in `formErrors`.
11. **Definition-time validation.** Calling `.exclusive()` throws an `Error` immediately, before any parsing, in these cases:
    - **Fewer than 2 keys** were passed. The message is unspecified.
    - **A key is not in the object's shape.** The message is exactly `Unrecognized key: "<key>"`. Example: `Unrecognized key: "nope"`.

## Examples

```ts
const Contact = z
  .object({ name: z.string(), email: z.string().optional(), phone: z.string().optional() })
  .exclusive(["email", "phone"]);

Contact.parse({ name: "a", email: "e" });           // { name: "a", email: "e" }
Contact.parse({ name: "a" });                       // { name: "a" }
Contact.safeParse({ name: "a", email: "e", phone: "p" }).error!.issues;
// [{ code: "exclusive_keys", keys: ["email", "phone"], present: ["email", "phone"],
//    path: [], message: "Expected at most one of: email, phone" }]

const Id = z
  .object({ a: z.number().optional(), b: z.number().optional(), c: z.number().optional() })
  .exclusive(["a", "b", "c"], { required: true });
Id.safeParse({}).error!.issues[0];
// { code: "exclusive_keys", keys: ["a","b","c"], present: [], path: [],
//   message: "Expected exactly one of: a, b, c" }
Id.safeParse({ a: 1, c: 2 }).error!.issues[0].present;   // ["a", "c"]

const WithDefault = z
  .object({ email: z.string().optional(), phone: z.string().default("none") })
  .exclusive(["email", "phone"]);
WithDefault.safeParse({ email: "x" }).success;           // false (phone was defaulted)

z.object({ email: z.string().optional(), phone: z.string().optional() })
  .exclusive(["email", "phone"])
  .safeParse({ email: 5, phone: "p" }).error!.issues;
// only the invalid_type issue at path ["email"]; no exclusive_keys issue

z.object({ a: z.string(), b: z.string() }).exclusive(["a"]);   // throws
```

## Edge cases
- Order of `present` follows the `keys` argument, not the input's key order or the shape's key order.
- Explicit `undefined` values never count as present. `null` always does.
- Strict objects with unknown keys still run the check, because unrecognized-key issues do not abort it.

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The new method and issue type must type-check under the repository's TypeScript configuration.
