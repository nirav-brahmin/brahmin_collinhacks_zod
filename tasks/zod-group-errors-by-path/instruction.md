# Add `z.groupErrorsByPath()` error utility

## Background
Zod ships several helpers that turn a `ZodError` into other shapes: `z.flattenError()`, `z.formatError()`, `z.treeifyError()` and `z.prettifyError()`. Form libraries usually key field errors by a dotted field name such as `"address.street"` or `"items[0].qty"`.

None of the existing helpers produces that shape:
- `flattenError` only looks at the first path segment.
- `formatError` and `treeifyError` produce nested trees.

## Requirement
Add a new top-level utility, `z.groupErrorsByPath`. It maps each issue's full path, rendered as a dot-path string, to the list of messages for that path.

## Public API
```ts
z.groupErrorsByPath<T>(error: z.core.$ZodError<T>): Record<string, string[]>;
z.groupErrorsByPath<T, U>(
  error: z.core.$ZodError<T>,
  mapper: (issue: z.core.$ZodIssue) => U
): Record<string, U[]>;
```
- It accepts any Zod error, including the `error` returned by `safeParse` / `safeParseAsync`.
- It is exported from the main `zod/v4` entry point, next to `flattenError`, `formatError`, `treeifyError` and `prettifyError`.

## Behaviour rules
1. **Return value.** The function returns a plain object, whose prototype is `Object.prototype`.
   - Each key is the issue's `path` rendered as a dot-path string (see rule 4).
   - Each value is an array of `mapper(issue)` for every issue with that rendered path.
   - When no mapper is given, `mapper` defaults to `issue => issue.message`.
2. **Root-level issues.** An issue with an empty path is grouped under the empty-string key `""`.
3. **Ordering.**
   - Keys are created in the order their path first appears in `error.issues`. Standard JavaScript property ordering applies to the resulting object.
   - Within one key, values keep the order of the issues in `error.issues`.
4. **Path formatting.** Paths are rendered segment by segment:
   - **Number segment:** rendered as `[n]`.
   - **String segment containing only `[A-Za-z0-9_$]`:** rendered as-is. A `.` separator goes in front of it unless it is the first rendered segment.
   - **Any other string segment:** rendered as `[<JSON.stringify(segment)>]`, with no dot.
   - **Symbol segment:** rendered as `[<JSON.stringify(String(symbol))>]`.

   Examples: `["a", 0, "b"]` → `a[0].b`; `["a b"]` → `["a b"]`; `["x", "y z"]` → `x["y z"]`; `["user", "name"]` → `user.name`.
5. **Prototype safety.** Path keys that collide with inherited property names, such as `__proto__`, `constructor` or `toString`, become real own enumerable properties of the result. They hold message arrays and never read or modify any prototype. The result's prototype stays `Object.prototype`.
6. **No expansion of nested issues.** `invalid_union`, `invalid_key` and `invalid_element` issues are not expanded into their nested `errors` / `issues`. Each one contributes exactly one entry, `mapper(issue)`, under its own rendered path, just like any other issue.
7. **Input is unchanged.** The error and its issues are not mutated.

## Examples
```ts
const err = z.object({ name: z.string() }).safeParse({ name: 1 }).error!;
z.groupErrorsByPath(err);
// { name: ["Invalid input: expected string, received number"] }

z.groupErrorsByPath(z.string().safeParse(1).error!);
// { "": [<message of the single root issue>] }

const schema = z.object({
  items: z.array(z.object({ qty: z.number() })),
  "full name": z.string(),
});
Object.keys(z.groupErrorsByPath(schema.safeParse({ items: [{ qty: "x" }], "full name": 5 }).error!));
// ["items[0].qty", "[\"full name\"]"]

const s = z.object({ b: z.string(), a: z.string().min(5).regex(/x/) });
z.groupErrorsByPath(s.safeParse({ b: 1, a: "abc" }).error!);
// keys in order ["b", "a"]; "a" holds the min-length message, then the regex message

z.groupErrorsByPath(err, (issue) => issue.code);
// { name: ["invalid_type"] }

const u = z.object({ u: z.union([z.string(), z.number()]) });
z.groupErrorsByPath(u.safeParse({ u: true }).error!);
// { u: [<the invalid_union issue's message>] }  (exactly one entry, nested errors not expanded)
```

## Edge cases
- An issue path of `["__proto__"]` produces an own key `"__proto__"` whose value is an array.
- An issue path of `["constructor"]` produces an own key `"constructor"` holding an array.
- In both cases `Object.getPrototypeOf(result) === Object.prototype` still holds.
- A map with a non-property-key key can produce both an `invalid_key` and an `invalid_element` issue at the same path. That path's array then contains exactly those two messages, and no keys are created for their nested issues.

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The function and its overloads must type-check under the repository's TypeScript configuration. For example, the mapper overload infers `U`, so `(issue) => issue.code` yields `Record<string, string[]>`.
