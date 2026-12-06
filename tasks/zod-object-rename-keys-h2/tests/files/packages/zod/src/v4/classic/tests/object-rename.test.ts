import { expect, test } from "vitest";
import * as z from "zod/v4";

const makeUser = () => z.object({ first_name: z.string(), age: z.number() }).rename({ first_name: "firstName" });

test("rename emits output under new key names with matching types", () => {
  const schema = makeUser();
  const out = schema.parse({ first_name: "a", age: 1 });
  expect(out).toEqual({ firstName: "a", age: 1 });
  expect("first_name" in out).toBe(false);

  z.util.assertEqual<z.output<typeof schema>, { firstName: string; age: number }>(true);
  z.util.assertEqual<z.input<typeof schema>, { first_name: string; age: number }>(true);
});

test("rename validates input against original key names", () => {
  const schema = makeUser();
  const result = schema.safeParse({ firstName: "a", age: 1 });
  expect(result.success).toBe(false);
  const issue = result.error!.issues[0]!;
  expect(issue.code).toBe("invalid_type");
  expect(issue.path).toEqual(["first_name"]);
});

test("rename keeps original key names in strict-mode issues", () => {
  const schema = z
    .object({ first_name: z.string(), age: z.number() })
    .strict()
    .rename({ first_name: "firstName" });
  const result = schema.safeParse({ first_name: 5, age: 1, firstName: "a" });
  expect(result.success).toBe(false);
  const issues = result.error!.issues;
  const typeIssue = issues.find((i) => i.code === "invalid_type")!;
  expect(typeIssue.path).toEqual(["first_name"]);
  const unrec = issues.find((i) => i.code === "unrecognized_keys")!;
  expect(unrec.path).toEqual([]);
  expect((unrec as { keys: string[] }).keys).toEqual(["firstName"]);
});

test("rename handles optional absent keys and defaults", () => {
  const schema = z
    .object({ first_name: z.string().default("anon"), nick_name: z.string().optional() })
    .rename({ first_name: "firstName", nick_name: "nickName" });
  const out = schema.parse({});
  expect(out).toEqual({ firstName: "anon" });
  expect("nickName" in out).toBe(false);
  expect(Object.keys(out)).toEqual(["firstName"]);
  expect(schema.parse({ nick_name: "nn" })).toEqual({ firstName: "anon", nickName: "nn" });

  z.util.assertEqual<z.output<typeof schema>, { firstName: string; nickName?: string | undefined }>(true);
});

test("rename keeps an explicitly undefined optional key under its new name", () => {
  const schema = z.object({ nick_name: z.string().optional() }).rename({ nick_name: "nickName" });
  const out = schema.parse({ nick_name: undefined });
  expect(out).toEqual({ nickName: undefined });
  expect(Object.keys(out)).toEqual(["nickName"]);
  expect("nickName" in out).toBe(true);
  expect(Object.keys(schema.parse({}))).toEqual([]);
});

test("rename preserves shape key order", () => {
  const schema = z
    .object({ id: z.number(), first_name: z.string(), last: z.string() })
    .rename({ first_name: "firstName" });
  const out = schema.parse({ last: "x", first_name: "y", id: 1 });
  expect(Object.keys(out)).toEqual(["id", "firstName", "last"]);
});

test("rename requires a plain-object mapping", () => {
  const base = z.object({ a: z.string() });
  const msg = "Invalid input to rename: expected a plain object";
  expect(() => base.rename(null as any)).toThrow(msg);
  expect(() => base.rename(undefined as any)).toThrow(msg);
  expect(() => base.rename(["a"] as any)).toThrow(msg);
  expect(() => base.rename([] as any)).toThrow(msg);
  expect(() => base.rename("a" as any)).toThrow(msg);
  expect(() => base.rename(5 as any)).toThrow(msg);
  class M {
    a = "b";
  }
  expect(() => base.rename(new M() as any)).toThrow(msg);

  const nullProto = Object.create(null);
  nullProto.a = "b";
  expect(base.rename(nullProto).parse({ a: "x" })).toEqual({ b: "x" });
});

test("rename throws on unknown keys and collisions at definition time", () => {
  const base = z.object({ first_name: z.string(), age: z.number() });
  const bad: Record<string, string> = { nope: "x" };
  expect(() => base.rename(bad)).toThrow('Unrecognized key: "nope"');
  expect(() => base.rename({ first_name: "age" })).toThrow("rename collision");
  expect(() => base.rename({ first_name: "x", age: "x" })).toThrow("rename collision");

  const swapped = z.object({ a: z.string(), b: z.number() }).rename({ a: "b", b: "a" });
  expect(swapped.parse({ a: "s", b: 1 })).toEqual({ b: "s", a: 1 });
});

test("rename ignores undefined mapping values but still checks their keys", () => {
  const base = z.object({ first_name: z.string(), age: z.number() });

  const partial = base.rename({ first_name: "firstName", age: undefined } as any);
  expect(partial.parse({ first_name: "a", age: 1 })).toEqual({ firstName: "a", age: 1 });

  // `age` is not renamed, so renaming onto it collides
  expect(() => base.rename({ first_name: "age", age: undefined } as any)).toThrow("rename collision");

  // unknown keys are rejected even when their value is undefined
  expect(() => base.rename({ nope: undefined } as any)).toThrow('Unrecognized key: "nope"');
});

test("rename rejects non-string and __proto__ targets", () => {
  const base = z.object({ first_name: z.string(), age: z.number() });
  expect(() => base.rename({ first_name: 5 } as any)).toThrow('Invalid rename target for key "first_name"');
  expect(() => base.rename({ first_name: null } as any)).toThrow('Invalid rename target for key "first_name"');
  expect(() => base.rename({ age: { x: 1 } } as any)).toThrow('Invalid rename target for key "age"');
  expect(() => base.rename({ first_name: "__proto__" })).toThrow('Invalid rename target for key "first_name"');
});

test("rename on loose objects passes unknown keys through and the renamed value wins", () => {
  const schema = z.looseObject({ first_name: z.string() }).rename({ first_name: "firstName" });
  const out = schema.parse({ first_name: "a", extra: 1, firstName: "zzz" });
  expect(out).toEqual({ firstName: "a", extra: 1 });
});

test("rename supports encoding back to original key names", () => {
  const schema = makeUser();
  expect(z.encode(schema, { firstName: "a", age: 1 })).toEqual({ first_name: "a", age: 1 });
  expect(z.decode(schema, { first_name: "b", age: 2 })).toEqual({ firstName: "b", age: 2 });
});

test("rename encoding ignores original names of renamed keys", () => {
  const schema = makeUser();
  const result = z.safeEncode(schema, { first_name: "a", age: 1 } as any);
  expect(result.success).toBe(false);
  expect(result.error!.issues).toHaveLength(1);
  expect(result.error!.issues[0]!.code).toBe("invalid_type");
  expect(result.error!.issues[0]!.path).toEqual(["first_name"]);

  const loose = z.looseObject({ first_name: z.string() }).rename({ first_name: "firstName" });
  expect(z.encode(loose, { firstName: "a", first_name: "zzz", extra: 1 } as any)).toEqual({
    first_name: "a",
    extra: 1,
  });
  const looseOnlyOld = z.safeEncode(loose, { first_name: "zzz", extra: 1 } as any);
  expect(looseOnlyOld.success).toBe(false);
  expect(looseOnlyOld.error!.issues[0]!.path).toEqual(["first_name"]);
});

test("rename encoding reports non-object input instead of throwing", () => {
  const schema = makeUser();
  for (const bad of [null, undefined, "x", 5, [], [{ firstName: "a", age: 1 }]]) {
    const result = z.safeEncode(schema, bad as any);
    expect(result.success).toBe(false);
    expect(result.error!.issues).toHaveLength(1);
    expect(result.error!.issues[0]).toMatchObject({ code: "invalid_type", expected: "object", path: [] });
  }
});

test("rename carries symbol-keyed shape entries through in both directions", () => {
  const sym = Symbol("meta");
  const schema = z.object({ first_name: z.string(), [sym]: z.number() }).rename({ first_name: "firstName" });

  const out = schema.parse({ first_name: "a", [sym]: 1 } as any) as any;
  expect(out.firstName).toBe("a");
  expect(out[sym]).toBe(1);
  expect("first_name" in out).toBe(false);

  const encoded = z.encode(schema, { firstName: "a", [sym]: 2 } as any) as any;
  expect(encoded.first_name).toBe("a");
  expect(encoded[sym]).toBe(2);
  expect("firstName" in encoded).toBe(false);
});

test("rename works with async field refinements", async () => {
  const schema = z
    .object({
      first_name: z.string().refine(async (v) => v.length > 2, "too short"),
      age: z.number(),
    })
    .rename({ first_name: "firstName" });
  await expect(schema.parseAsync({ first_name: "abc", age: 1 })).resolves.toEqual({ firstName: "abc", age: 1 });
  const result = await schema.safeParseAsync({ first_name: "a", age: 1 });
  expect(result.success).toBe(false);
  expect(result.error!.issues[0]!.path).toEqual(["first_name"]);
});
