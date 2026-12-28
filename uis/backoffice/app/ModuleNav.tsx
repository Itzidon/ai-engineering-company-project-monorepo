"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const sections = [
  ["/incidents", "Incidencias"],
  ["/suppliers", "Proveedores"],
  ["/backoffice/inventory/products", "Inventario"],
  ["/backoffice/inventory/orders", "Órdenes"],
  ["/reporting", "Rendimiento"],
  ["/rfps", "Propuestas"],
  ["/knowledge", "Conocimiento"],
  ["/chat", "Asistente IA"],
  ["/account/profile", "Mi perfil"],
];

export default function ModuleNav() {
  const pathname = usePathname();
  if (["/login", "/register", "/forgot-password", "/reset-password"].includes(pathname)) {
    return null;
  }
  return (
    <nav className="moduleNav" aria-label="Módulos de Brasaland">
      <Link className="brandLink" href="/">Brasaland</Link>
      {sections.map(([href, label]) => (
        <Link key={href} href={href} prefetch={false}
          aria-current={pathname === href ? "page" : undefined}>
          {label}
        </Link>
      ))}
    </nav>
  );
}
