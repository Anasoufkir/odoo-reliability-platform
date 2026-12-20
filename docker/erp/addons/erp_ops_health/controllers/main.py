"""Readiness endpoint used by Kubernetes probes and release smoke tests.

/web/health (core) only proves the HTTP worker answers. /ops/ready also
opens a cursor on the ERP database, so it fails when PostgreSQL is
unreachable or when the registry cannot be loaded (for example after a
broken module update).
"""

import json
import time

from odoo import http
from odoo.http import request
from odoo.modules.registry import Registry


class OpsHealth(http.Controller):
    @http.route("/ops/ready", type="http", auth="none", methods=["GET"], save_session=False)
    def ready(self):
        started = time.monotonic()
        status, code = "pass", 200
        try:
            if not request.db:
                raise LookupError("no database selected")
            with Registry(request.db).cursor() as cr:
                cr.execute("SELECT 1")
        except Exception as exc:  # noqa: BLE001 - any failure means not ready
            status, code = f"fail: {type(exc).__name__}", 503
        body = json.dumps({"status": status, "duration_ms": round((time.monotonic() - started) * 1000, 1)})
        return request.make_response(body, headers=[("Content-Type", "application/json")], status=code)
