from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    chaos_score = fields.Integer(compute="_compute_chaos_score")

    @api.depends("name")
    def _compute_chaos_score(self):
        weights = {"name": 1}
        for partner in self:
            # Bug on purpose: the key does not exist, like a field renamed
            # in a release without updating the code that reads it.
            partner.chaos_score = weights["chaos_missing_field"] * len(partner.name or "")
