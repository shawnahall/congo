"""Make a Keycloak partial export safe to commit and import."""

import json
import sys
from pathlib import Path

MASK = "**********"

source, target = Path(sys.argv[1]), Path(sys.argv[2])
realm = json.loads(source.read_text(encoding="utf-8"))

# Masked signing keys are unusable. Without them, Keycloak generates new ones.
realm.get("components", {}).pop("org.keycloak.keys.KeyProvider", None)

for client in realm["clients"]:
    if client["clientId"] == "congo-web":
        client["secret"] = "${CONGO_WEB_SECRET}"
    elif client.get("secret") == MASK:
        del client["secret"]

output = json.dumps(realm, indent=2) + "\n"
target.parent.mkdir(exist_ok=True)
target.write_text(output, encoding="utf-8")
print(f"Masked values left: {output.count(MASK)}")
