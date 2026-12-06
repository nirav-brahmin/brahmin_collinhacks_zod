import { expect, test } from "vitest";
import * as z from "zod/v4";

test("between accepts values within inclusive bounds", () => {
  const schema = z.number().between(1, 5);
  expect(schema.parse(1)).toBe(1);
  expect(schema.parse(5)).toBe(5);
  expect(schema.parse(3.25)).toBe(3.25);
  expect(schema.safeParse(0.999).success).toBe(false);
  expect(schema.safeParse(5.001).success).toBe(false);
  expect(schema.safeParse("3").success).toBe(false);
});

test("between reports too_small and too_big issues", () => {
  const schema = z.number().between(1, 5);
  const low = schema.safeParse(0);
  expect(low.success).toBe(false);
  expect(low.error!.issues).toHaveLength(1);
  expect(low.error!.issues[0]).toMatchObject({
    code: "too_small",
    origin: "number",
    minimum: 1,
    inclusive: true,
    path: [],
  });

  const high = schema.safeParse(6);
  expect(high.success).toBe(false);
  expect(high.error!.issues).toHaveLength(1);
  expect(high.error!.issues[0]).toMatchObject({
    code: "too_big",
    origin: "number",
    maximum: 5,
    inclusive: true,
    path: [],
  });
});

test("between throws when min is greater than max", () => {
  expect(() => z.number().between(5, 1)).toThrow("between(): min must be <= max");
  const exact = z.number().between(3, 3);
  expect(exact.parse(3)).toBe(3);
  expect(exact.safeParse(3.1).success).toBe(false);
});

test("between params customise both issue messages", () => {
  const str = z.number().between(1, 5, "out of range");
  expect(str.safeParse(0).error!.issues[0].message).toBe("out of range");
  expect(str.safeParse(9).error!.issues[0].message).toBe("out of range");

  const obj = z.number().between(1, 5, { error: "bad" });
  expect(obj.safeParse(-1).error!.issues[0].message).toBe("bad");
  expect(obj.safeParse(10).error!.issues[0].message).toBe("bad");
});

test("between sets minValue, maxValue and JSON Schema bounds", () => {
  const schema = z.number().between(1, 5);
  expect(schema.minValue).toBe(1);
  expect(schema.maxValue).toBe(5);
  const json = z.toJSONSchema(schema);
  expect(json).toEqual(z.toJSONSchema(z.number().gte(1).lte(5)));
  expect(json).toMatchObject({ type: "number", minimum: 1, maximum: 5 });
});

test("between is chainable and returns a number schema", () => {
  const schema = z.number().between(0, 10).int();
  expect(schema.parse(4)).toBe(4);
  expect(schema.safeParse(4.5).success).toBe(false);
  expect(schema.safeParse(11).success).toBe(false);
});

test("between works on coerced numbers and number formats but not bigint", () => {
  const coerced = z.coerce.number().between(1, 5);
  expect(coerced.parse("3")).toBe(3);
  expect(coerced.safeParse("7").success).toBe(false);

  const int = z.int().between(0, 10);
  expect(int.parse(10)).toBe(10);
  expect(int.safeParse(2.5).success).toBe(false);
  expect(int.safeParse(-1).success).toBe(false);

  const big = z.bigint() as unknown as Record<string, unknown>;
  expect(big.between).toBeUndefined();
});
