"""Approved read-only MCP tools and argument validation."""

import unicodedata


def validate_tool_call(name, arguments):
    if not isinstance(arguments, dict):
        raise ValueError("Invalid tool arguments")

    if name == "get_incident":
        if set(arguments) != {"ticket_id"}:
            raise ValueError("Invalid incident arguments")

        ticket_id = arguments["ticket_id"]

        if type(ticket_id) is not int or ticket_id <= 0:
            raise ValueError("Invalid ticket identifier")

        return {"ticket_id": ticket_id}

    if name == "get_inventory":
        if set(arguments) != {"product"}:
            raise ValueError("Invalid inventory arguments")

        product = arguments["product"]

        if not isinstance(product, str):
            raise ValueError("Invalid product")

        product = unicodedata.normalize("NFC", product).strip()

        if not product or len(product) > 120:
            raise ValueError("Invalid product length")

        if any(unicodedata.category(c) == "Cc" for c in product):
            raise ValueError("Invalid product characters")

        return {"product": product}

    raise PermissionError("Tool not authorized for support agent")
