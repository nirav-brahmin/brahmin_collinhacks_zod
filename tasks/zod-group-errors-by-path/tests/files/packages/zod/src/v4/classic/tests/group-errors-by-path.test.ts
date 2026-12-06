import { expect, test } from "vitest";
import * as z from "zod/v4";

function fail(schema: z.ZodType, data: unknown) {
  const r = schema.safeParse(data);
  if (r.success) throw new Error("expected parse failure");
  return r.error;
}

function ownValue(obj: object, key: string): unknown {
  return Object.getOwnPropertyDescriptor(obj, key)?.value;
}

test("groups messages by path with default message mapper", () => {
  const err = fail(z.object({ name: z.string(), age: z.number() }), { name: 1, age: "x" });
  const grouped = z.groupErrorsByPath(err);
  expect(grouped).toEqual({
    name: [err.issues[0]!.message],
    age: [err.issues[1]!.message],
  });
  expect(Object.getPrototypeOf(grouped)).toBe(Object.prototype);
});

test("root-level issues are grouped under the empty-string key", () => {
  const err = fail(z.string(), 1);
  const grouped = z.groupErrorsByPath(err);
  expect(Object.keys(grouped)).toEqual([""]);
  expect(grouped[""]).toEqual([err.issues[0]!.message]);
});

test("keys keep first-seen order and messages keep issue order", () => {
  const schema = z.object({ b: z.string(), a: z.string().min(5).regex(/x/) });
  const err = fail(schema, { b: 1, a: "abc" });
  expect(err.issues.length).toBe(3);
  const grouped = z.groupErrorsByPath(err);
  expect(Object.keys(grouped)).toEqual(["b", "a"]);
  expect(grouped.a).toEqual([err.issues[1]!.message, err.issues[2]!.message]);
  expect(grouped.b).toEqual([err.issues[0]!.message]);
});

test("paths are formatted as dot-paths", () => {
  const schema = z.object({
    items: z.array(z.object({ qty: z.number() })),
    "full name": z.string(),
    x: z.object({ "y z": z.string() }),
  });
  const err = fail(schema, { items: [{ qty: "x" }], "full name": 5, x: { "y z": 1 } });
  const grouped = z.groupErrorsByPath(err);
  expect(Object.keys(grouped)).toEqual(["items[0].qty", '["full name"]', 'x["y z"]']);
});

test("custom mapper is applied to each issue", () => {
  const err = fail(z.object({ name: z.string(), tags: z.array(z.string()) }), { name: 1, tags: [1, "ok", 2] });
  const grouped = z.groupErrorsByPath(err, (issue) => issue.code);
  expect(grouped).toEqual({
    name: ["invalid_type"],
    "tags[0]": ["invalid_type"],
    "tags[2]": ["invalid_type"],
  });
  const lengths = z.groupErrorsByPath(err, (issue) => issue.path.length);
  expect(lengths["tags[2]"]).toEqual([2]);
});

test("prototype-named path segments become own keys without touching prototypes", () => {
  const schema = z.object({ ok: z.string() }).superRefine((_val, ctx) => {
    ctx.addIssue({ code: "custom", message: "proto issue", path: ["__proto__"] });
    ctx.addIssue({ code: "custom", message: "constructor issue", path: ["constructor"] });
    ctx.addIssue({ code: "custom", message: "toString issue", path: ["toString"] });
  });
  const err = fail(schema, { ok: "yes" });
  expect(err.issues.length).toBe(3);
  const grouped = z.groupErrorsByPath(err);
  expect(Object.getPrototypeOf(grouped)).toBe(Object.prototype);
  expect(Object.prototype.hasOwnProperty.call(grouped, "__proto__")).toBe(true);
  expect(Object.prototype.hasOwnProperty.call(grouped, "constructor")).toBe(true);
  expect(Object.prototype.hasOwnProperty.call(grouped, "toString")).toBe(true);
  expect(ownValue(grouped, "__proto__")).toEqual(["proto issue"]);
  expect(ownValue(grouped, "constructor")).toEqual(["constructor issue"]);
  expect(ownValue(grouped, "toString")).toEqual(["toString issue"]);
  expect(Object.keys(grouped)).toEqual(expect.arrayContaining(["__proto__", "constructor", "toString"]));
});

test("invalid_union issues are not expanded", () => {
  const schema = z.object({ u: z.union([z.string(), z.number()]) });
  const err = fail(schema, { u: true });
  expect(err.issues.length).toBe(1);
  expect(err.issues[0]!.code).toBe("invalid_union");
  const grouped = z.groupErrorsByPath(err);
  expect(grouped).toEqual({ u: [err.issues[0]!.message] });
});

test("invalid_key and invalid_element issues are not expanded", () => {
  const rec = z.object({ r: z.record(z.string().min(3), z.number()) });
  const recErr = fail(rec, { r: { ab: 1 } });
  expect(recErr.issues[0]!.code).toBe("invalid_key");
  expect(z.groupErrorsByPath(recErr)).toEqual({ "r.ab": [recErr.issues[0]!.message] });

  const map = z.object({ m: z.map(z.string(), z.number()) });
  const mapErr = fail(map, { m: new Map<unknown, unknown>([[{}, "x"]]) });
  const codes = mapErr.issues.map((i) => i.code);
  expect(codes).toEqual(["invalid_key", "invalid_element"]);
  const grouped = z.groupErrorsByPath(mapErr);
  expect(Object.keys(grouped)).toEqual(["m"]);
  expect(grouped.m).toEqual([mapErr.issues[0]!.message, mapErr.issues[1]!.message]);
});
