from odoo import http
from odoo.http import request


class ChaosController(http.Controller):
    @http.route("/chaos/partner-score", type="http", auth="public", methods=["GET"], csrf=False)
    def partner_score(self):
        partner = request.env["res.partner"].sudo().search([], limit=1)
        return request.make_json_response({"score": partner.chaos_score})
