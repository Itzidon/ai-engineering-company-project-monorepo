import { describe, expect, it, jest } from "@jest/globals";
import { confirmSupplierStatus } from "../app/suppliers/confirmation";

describe("Supplier human confirmation", () => {
  it("allows confirmed suspension", () => {
    const confirm = jest.fn<(message: string) => boolean>(() => true);
    expect(confirmSupplierStatus("Demo", true, confirm)).toBe(true);
    expect(confirm).toHaveBeenCalledWith(
      expect.stringContaining("suspender")
    );
  });

  it("rejects cancelled suspension", () => {
    expect(confirmSupplierStatus("Demo", true, () => false)).toBe(false);
  });

  it("allows confirmed activation", () => {
    const confirm = jest.fn<(message: string) => boolean>(() => true);
    expect(confirmSupplierStatus("Demo", false, confirm)).toBe(true);
    expect(confirm).toHaveBeenCalledWith(
      expect.stringContaining("activar")
    );
  });

  it("rejects cancelled activation", () => {
    expect(confirmSupplierStatus("Demo", false, () => false)).toBe(false);
  });

  it("identifies the affected supplier", () => {
    const confirm = jest.fn<(message: string) => boolean>(() => true);
    confirmSupplierStatus("Proveedor Demo", true, confirm);
    expect(confirm).toHaveBeenCalledWith(
      expect.stringContaining("Proveedor Demo")
    );
  });
});
