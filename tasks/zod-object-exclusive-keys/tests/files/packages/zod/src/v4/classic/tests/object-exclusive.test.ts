import { expect, test } from "vitest";
import * as z from "zod/v4";

test("exclusive rejects more than one present key and accepts zero or one", () => {
  const contact = z
    .object({ name: z.string(), email: z.string().optional(), phone: z.string().optional() })
    .exclusive(["phone", "email"]);

  const out: { name: string; email?: string | undefined; phone?: string | undefined } = contact.parse({
    name: "a",
    email: "e",
  });
  expect(out).toEqual({ name: "a", email: "e" });
  expect(contact.safeParse({ name: "a" }).success).toBe(true);
  expect(contact.safeParse({ name: "a", phone: "p" }).success).toBe(true);

  const r = contact.safeParse({ name: "a", email: "e", phone: "p" });
  expect(r.success).toBe(false);
  expect(r.error!.issues).toEqual([
    {
      code: "exclusive_keys",
      keys: ["phone", "email"],
      present: ["phone", "email"],
      path: [],
      message: "Expected at most one of: phone, email",
    },
  ]);
});

test("required: true reports an issue when none of the keys are present", () => {
  const schema = z
    .object({ a: z.number().optional(), b: z.number().optional(), c: z.number().optional() })
    .exclusive(["a", "b", "c"], { required: true });

  expect(schema.parse({ b: 1 })).toEqual({ b: 1 });

  const none = schema.safeParse({});
  expect(none.success).toBe(false);
  expect(none.error!.issues).toEqual([
    {
      code: "exclusive_keys",
      keys: ["a", "b", "c"],
      present: [],
      path: [],
      message: "Expected exactly one of: a, b, c",
    },
  ]);

  const many = schema.safeParse({ a: 1, c: 2 });
  expect(many.success).toBe(false);
  expect(many.error!.issues).toHaveLength(1);
  expect(many.error!.issues[0]!.message).toBe("Expected at most one of: a, b, c");
  const issue = many.error!.issues[0]!;
  if (issue.code !== "exclusive_keys") throw new Error("expected exclusive_keys");
  expect(issue.present).toEqual(["a", "c"]);
});

test("presence is evaluated on the parsed output (default, null, undefined)", () => {
  const withDefault = z
    .object({ email: z.string().optional(), phone: z.string().default("none") })
    .exclusive(["email", "phone"]);
  const r = withDefault.safeParse({ email: "x" });
  expect(r.success).toBe(false);
  const issue = r.error!.issues[0]!;
  if (issue.code !== "exclusive_keys") throw new Error("expected exclusive_keys");
  expect(issue.present).toEqual(["email", "phone"]);
  expect(withDefault.safeParse({}).success).toBe(true);

  const nullable = z
    .object({ a: z.string().nullable().optional(), b: z.string().optional() })
    .exclusive(["a", "b"]);
  expect(nullable.safeParse({ a: null, b: "x" }).success).toBe(false);
  expect(nullable.safeParse({ a: undefined, b: "x" }).success).toBe(true);
  expect(nullable.safeParse({ a: undefined, b: undefined }).success).toBe(true);
});

test("check is skipped when parsing already produced an aborting issue", () => {
  const schema = z
    .object({ email: z.string().optional(), phone: z.string().optional() })
    .exclusive(["email", "phone"], { required: true });

  const r = schema.safeParse({ email: 5, phone: "p" });
  expect(r.success).toBe(false);
  expect(r.error!.issues).toHaveLength(1);
  expect(r.error!.issues[0]!.code).toBe("invalid_type");
  expect(r.error!.issues[0]!.path).toEqual(["email"]);

  const notObject = schema.safeParse("nope");
  expect(notObject.error!.issues).toHaveLength(1);
  expect(notObject.error!.issues[0]!.code).toBe("invalid_type");
});

test("definition-time validation of keys", () => {
  const base = z.object({ a: z.string().optional(), b: z.string().optional() });
  expect(() => base.exclusive(["a"])).toThrow();
  expect(() => base.exclusive([])).toThrow();

  const loose: z.ZodObject = base;
  expect(() => loose.exclusive(["a", "nope"])).toThrow('Unrecognized key: "nope"');
  expect(() => loose.exclusive(["a", "b"])).not.toThrow();
});

test("multiple exclusive calls stack and report independently", () => {
  const schema = z
    .object({
      a: z.string().optional(),
      b: z.string().optional(),
      c: z.string().optional(),
      d: z.string().optional(),
    })
    .exclusive(["a", "b"])
    .exclusive(["c", "d"], { required: true });

  const r = schema.safeParse({ a: "1", b: "2" });
  expect(r.success).toBe(false);
  expect(r.error!.issues.map((i) => [i.code, i.message])).toEqual([
    ["exclusive_keys", "Expected at most one of: a, b"],
    ["exclusive_keys", "Expected exactly one of: c, d"],
  ]);
  expect(schema.safeParse({ a: "1", d: "2" }).success).toBe(true);
});

test("custom error overrides the message and flattenError puts it in formErrors", () => {
  const schema = z
    .object({ email: z.string().optional(), phone: z.string().optional() })
    .exclusive(["email", "phone"], "Pick one contact method");
  const r = schema.safeParse({ email: "e", phone: "p" });
  expect(r.success).toBe(false);
  const issue = r.error!.issues[0]!;
  expect(issue.message).toBe("Pick one contact method");
  if (issue.code === "exclusive_keys") {
    expect(issue.keys).toEqual(["email", "phone"]);
    expect(issue.present).toEqual(["email", "phone"]);
  } else {
    throw new Error("expected exclusive_keys");
  }
  expect(z.flattenError(r.error!)).toEqual({ formErrors: ["Pick one contact method"], fieldErrors: {} });

  const fnError = z
    .object({ x: z.number().optional(), y: z.number().optional() })
    .exclusive(["x", "y"], { error: (iss) => `got ${iss.present.length}` });
  expect(fnError.safeParse({ x: 1, y: 2 }).error!.issues[0]!.message).toBe("got 2");
});

test("issue path is prefixed when the object is nested", () => {
  const inner = z.object({ a: z.string().optional(), b: z.string().optional() }).exclusive(["a", "b"]);
  const outer = z.object({ contact: inner });
  const r = outer.safeParse({ contact: { a: "1", b: "2" } });
  expect(r.success).toBe(false);
  expect(r.error!.issues).toHaveLength(1);
  expect(r.error!.issues[0]!.code).toBe("exclusive_keys");
  expect(r.error!.issues[0]!.path).toEqual(["contact"]);
});
