export function confirmSupplierStatus(
  supplierName: string,
  isActive: boolean,
  confirmAction: (message: string) => boolean = (message) =>
    window.confirm(message)
): boolean {
  const action = isActive ? "suspender" : "activar";

  return confirmAction(
    `¿Confirmas que deseas ${action} al proveedor ${supplierName}?`
  );
}
