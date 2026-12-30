"""Write an operator-only env file outside Git. Uses existing active accounts."""

import os
from pathlib import Path

from dotenv import load_dotenv

from data.pipelines.rfp_approval.flow import NAMES
from services.api.auth.storage import list_users

load_dotenv()
users = {str(u["id"]): u["email"] for u in list_users() if u.get("is_active")}
if len(users) < 5:
    raise SystemExit(
        "Necesitas cinco cuentas activas distintas para probar los cuatro departamentos y la CEO. El test automatizado ya crea cuentas temporales."
    )
for i, email in users.items():
    print(i, email)
chosen = set()
lines = []
for d, name in NAMES.items():
    user = input(f"ID de {name} ({d}): ").strip()
    if user not in users or user in chosen:
        raise SystemExit(
            "ID inexistente o repetido. No se ha guardado la configuración."
        )
    chosen.add(user)
    lines.append(f"export RFP_ID_{d.upper()}={int(user)}")
target = Path.home() / ".brasaland" / "firmas.env"
target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
target.write_text("\n".join(lines) + "\n")
os.chmod(target, 0o600)
print("Configuración guardada en", target)
