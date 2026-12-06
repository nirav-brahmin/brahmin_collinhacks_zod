# Add `.rename()` to Zod object schemas

## Background
APIs often use one naming convention on the wire (for example `snake_case`) and another in application code (`camelCase`). Today Zod users handle this with a manual `.transform()`. That approach loses accurate output types and cannot be encoded back to the wire format.

## Requirement
Add a method **`.rename(mapping)`** to object schemas (`z.object`, `z.strictObject`, `z.looseObject`, and objects modified with `.strict()`, `.loose()`, `.catchall()`, `.extend()` and similar). The method validates input under the **original** key names and emits output under the **new** names.

### Public API
```ts
interface ZodObject<Shape, Config> {
  rename<const M extends { [K in keyof Shape]?: string }>(
    mapping: M
  ): ZodCodec<this, ZodCustom<RenamedOutput, RenamedOutput>>;
}
```
- `RenamedOutput` is `z.output` of the object, with every key `K` that appears in `M` replaced by `M[K]`. The value types and optionality (`?`) of each key stay the same.
- The returned value is a codec, not an object schema. Apply object-specific modifiers such as `.strict()`, `.loose()` and `.extend()` **before** calling `.rename()`.

## Behaviour
1. **Output.** On a successful parse, the output equals what the un-renamed object schema would produce, with each renamed key replaced by its new name. The old key name does not appear in the output.
2. **Validation uses original names.** Input is validated against the original shape. For example, input that only supplies the new name fails, because the original key is missing.
3. **Issue paths use original names.** Every issue path uses input (original) key names. This includes the `keys` listed in an `unrecognized_keys` issue under `.strict()`.
4. **Optional and default keys.**
   - A renamed key that is optional and absent from the input is also absent from the output. It is not created with an `undefined` value.
   - A renamed key with `.default(x)` produces `x` under the new name.
5. **Key order.** Output key order follows the shape order. A renamed key takes the position of its original key.
6. **Types.**
   - `z.output<typeof schema>` reflects the renamed keys, with the same value types and the same optionality.
   - `z.input<typeof schema>` is unchanged; it is the original object's input type.
7. **Definition-time errors.** `.rename()` throws synchronously when it is called in these cases:
   - A mapping key is not a key of the shape. The error message is exactly `Unrecognized key: "<key>"`.
   - A new name equals a shape key that is not itself renamed. The error message contains `rename collision`.
   - Two different original keys map to the same new name. The error message contains `rename collision`.
   - Renaming keys onto each other is allowed, because every target is itself renamed. For example, the swap `{ a: "b", b: "a" }` does not throw.
8. **Loose and catchall objects.**
   - Unknown keys that pass through are copied to the output unchanged.
   - If a passthrough key has the same name as a rename target, that passthrough key is dropped. The renamed value wins.
9. **Encoding.** The result supports `z.encode` and the related encode functions. Encoding maps new names back to original names and then encodes through the original object schema. For example, `z.encode(schema, { firstName: "a", age: 1 })` returns `{ first_name: "a", age: 1 }`.
10. **Async.** Async refinements on fields work under `parseAsync` and `safeParseAsync`. They produce the renamed output, and issue paths use the original key names.

## Examples
```ts
const User = z.object({ first_name: z.string(), age: z.number() }).rename({ first_name: "firstName" });

User.parse({ first_name: "a", age: 1 });            // { firstName: "a", age: 1 }
User.safeParse({ firstName: "a", age: 1 }).success; // false — issue: invalid_type at ["first_name"]
z.encode(User, { firstName: "a", age: 1 });         // { first_name: "a", age: 1 }

z.object({ first_name: z.string().default("anon"), nick_name: z.string().optional() })
  .rename({ first_name: "firstName", nick_name: "nickName" })
  .parse({});                                       // { firstName: "anon" }   (no nickName key)

Object.keys(
  z.object({ id: z.number(), first_name: z.string(), last: z.string() })
    .rename({ first_name: "firstName" })
    .parse({ last: "x", first_name: "y", id: 1 })
);                                                  // ["id", "firstName", "last"]

z.looseObject({ first_name: z.string() }).rename({ first_name: "firstName" })
  .parse({ first_name: "a", extra: 1, firstName: "zzz" }); // { firstName: "a", extra: 1 }

z.object({ a: z.string() }).rename({ b: "c" } as Record<string, string>); // throws: Unrecognized key: "b"
z.object({ a: z.string(), b: z.string() }).rename({ a: "b" });           // throws (message contains "rename collision")
```

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The method must type-check under the repository's TypeScript configuration with the signature above.
- The output type must be a single flattened object type (no intersection types), exactly as `z.object` itself produces, because the hidden tests compare types with exact type equality.
