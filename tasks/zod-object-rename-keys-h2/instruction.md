# Add `.rename()` to Zod object schemas

## Background
APIs often use one naming convention on the wire (for example `snake_case`) and another in application code (`camelCase`). Today Zod users handle this with a manual `.transform()`. That approach loses accurate output types and cannot be encoded back to the wire format.

## Requirement
Add a method **`.rename(mapping)`** to object schemas. This covers `z.object`, `z.strictObject`, `z.looseObject`, and objects modified with `.strict()`, `.loose()`, `.catchall()`, `.extend()` and similar methods. The method validates input under the **original** key names and emits output under the **new** names.

### Public API
```ts
interface ZodObject<Shape, Config> {
  rename<const M extends { [K in keyof Shape]?: string }>(
    mapping: M
  ): ZodCodec<this, ZodCustom<RenamedOutput, RenamedOutput>>;
}
```
- `RenamedOutput` is `z.output` of the object, with every key `K` in `M` whose value is a string replaced by `M[K]`.
  - The value types of each key stay the same.
  - The optionality (`?`) of each key stays the same.
- The returned value is a codec, not an object schema.
  - Apply object-specific modifiers such as `.strict()`, `.loose()` and `.extend()` **before** calling `.rename()`.

## Behaviour
1. **Output.** On a successful parse, the output equals what the un-renamed object schema would produce, with each renamed key replaced by its new name. The old key name does not appear in the output.

2. **Validation uses original names.** Input is validated against the original shape. For example, input that only supplies the new name fails, because the original key is missing.

3. **Issue paths use original names.** Every issue path uses input (original) key names. This includes the `keys` listed in an `unrecognized_keys` issue under `.strict()`.

4. **Optional and default keys.**
   - a. A renamed key that is optional and **absent** from the input is also absent from the output. It is not created with an `undefined` value.
   - b. A renamed key with `.default(x)` produces `x` under the new name.
   - c. A renamed optional key that is **present** in the input with the value `undefined` is present in the output under the new name, with the value `undefined`. This matches what the un-renamed object does.
   - Example: `z.object({ nick_name: z.string().optional() }).rename({ nick_name: "nickName" }).parse({ nick_name: undefined })` returns `{ nickName: undefined }`, and `Object.keys` of the result is `["nickName"]`.

5. **Key order.** Output key order follows the shape order. A renamed key takes the position of its original key.

6. **Types.**
   - `z.output<typeof schema>` reflects the renamed keys, with the same value types and the same optionality.
   - `z.input<typeof schema>` is unchanged; it is the original object's input type.

7. **Mapping validation (definition time).** `.rename()` throws synchronously in each of the following cases.
   - a. **Not a plain object.** The mapping must be a plain object. An object literal and an object created with `Object.create(null)` are both accepted.
     - For anything else (`null`, `undefined`, an array, a string, a number, a class instance), `.rename()` throws with the exact message `Invalid input to rename: expected a plain object`.
     - This check runs before all the others.
     - Example: `.rename(["a"] as any)` and `.rename(null as any)` both throw `Invalid input to rename: expected a plain object`.
     - All remaining checks consider only the mapping's own enumerable **string** keys.
   - b. **Unknown key.** A mapping key is not a key of the shape.
     - The error message is exactly `Unrecognized key: "<key>"`.
     - This check applies to every string key of the mapping, including keys whose value is `undefined`.
     - Example: `z.object({ a: z.string() }).rename({ nope: undefined } as any)` throws `Unrecognized key: "nope"`.
   - c. **`undefined` value.** A mapping entry whose value is `undefined` is ignored: that key is not renamed. This is consistent with the `?:` in the mapping type.
     - Example: `.rename({ first_name: "firstName", age: undefined })` behaves exactly like `.rename({ first_name: "firstName" })`.
   - d. **Invalid target.** An entry is invalid if its value is neither `undefined` nor a string, or if it is the string `"__proto__"`.
     - The error message starts with `Invalid rename target for key "<key>"`, where `<key>` is the original key.
     - Example: `.rename({ first_name: 5 } as any)`, `.rename({ first_name: null } as any)` and `.rename({ first_name: "__proto__" })` each throw a message starting with `Invalid rename target for key "first_name"`.
   - e. **Collision.** An error is thrown when either of the following is true. The message contains `rename collision`.
     - A new name equals a shape key that is not itself renamed. A shape key whose mapping value is `undefined` counts as not renamed. For example, `{ first_name: "age", age: undefined }` throws.
     - Two different original keys map to the same new name.
   - f. **Renaming onto each other is allowed**, because every target is itself renamed. For example, the swap `{ a: "b", b: "a" }` does not throw.
   - If one mapping has several of the problems b–e, it is unspecified which of those errors is thrown.

8. **Loose and catchall objects.**
   - Unknown keys that pass through are copied to the output unchanged.
   - If a passthrough key has the same name as a rename target, that passthrough key is dropped. The renamed value wins.

9. **Encoding.**
   - a. **Inverse mapping.** The result supports `z.encode` and the related encode functions. Encoding maps new names back to original names and then encodes through the original object schema.
     - Example: `z.encode(schema, { firstName: "a", age: 1 })` returns `{ first_name: "a", age: 1 }`.
   - b. **Original names are ignored when encoding.** In the value being encoded, a key equal to the **original** name of a renamed key is ignored. The value must be supplied under the new name. This mirrors rule 8 in the other direction.
     - Issues from the original object schema use original key names.
     - Example: with `User` from the examples below, `z.safeEncode(User, { first_name: "a", age: 1 } as any)` fails with exactly one issue: code `invalid_type`, path `["first_name"]`.
     - Example (loose): `z.encode(z.looseObject({ first_name: z.string() }).rename({ first_name: "firstName" }), { firstName: "a", first_name: "zzz", extra: 1 } as any)` returns `{ first_name: "a", extra: 1 }`.
   - c. **Non-object values are not an exception.** When the value being encoded is not a non-array object (for example `null`, `undefined`, a string, a number or an array), it is passed to the original object schema unchanged.
     - The encode functions report that schema's usual failure and do not throw.
     - Example: `z.safeEncode(User, null as any)` and `z.safeEncode(User, [] as any)` each return `success: false` with exactly one issue: code `invalid_type`, `expected: "object"`, path `[]`.

10. **Async.** Async refinements on fields work under `parseAsync` and `safeParseAsync`. They produce the renamed output, and issue paths use the original key names.

11. **Symbol keys.**
    - Symbol-keyed entries of the shape cannot be renamed. Symbol keys in the mapping are ignored.
    - They are always carried through unchanged, both in the parsed output and in the value produced by encoding.
    - Example:
      ```ts
      const sym = Symbol("meta");
      const S = z.object({ first_name: z.string(), [sym]: z.number() }).rename({ first_name: "firstName" });
      S.parse({ first_name: "a", [sym]: 1 });     // { firstName: "a", [sym]: 1 }
      z.encode(S, { firstName: "a", [sym]: 2 });  // { first_name: "a", [sym]: 2 }
      ```

## Examples
```ts
const User = z.object({ first_name: z.string(), age: z.number() }).rename({ first_name: "firstName" });

User.parse({ first_name: "a", age: 1 });            // { firstName: "a", age: 1 }
User.safeParse({ firstName: "a", age: 1 }).success; // false — issue: invalid_type at ["first_name"]
z.encode(User, { firstName: "a", age: 1 });         // { first_name: "a", age: 1 }
z.safeEncode(User, { first_name: "a", age: 1 } as any).success; // false — invalid_type at ["first_name"]
z.safeEncode(User, null as any).success;            // false — invalid_type (expected "object") at []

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

z.object({ a: z.string() }).rename(null as any);                          // throws: Invalid input to rename: expected a plain object
z.object({ a: z.string() }).rename({ b: "c" } as Record<string, string>); // throws: Unrecognized key: "b"
z.object({ a: z.string(), b: z.string() }).rename({ a: "b" });           // throws (message contains "rename collision")
z.object({ a: z.string() }).rename({ a: 1 } as any);                      // throws: Invalid rename target for key "a"...
```

## Constraints
- Do not change the behaviour of any existing API. All existing tests must keep passing.
- The method must type-check under the repository's TypeScript configuration with the signature above.
- The output type must be a single flattened object type (no intersection types), exactly as `z.object` itself produces, because the hidden tests compare types with exact type equality.
