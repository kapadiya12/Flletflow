from odoo import models, fields, api


class FleetFlowExpense(models.Model):
    _name = 'fleetflow.expense'
    _description = 'Fleet Expense'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    name = fields.Char(string='Expense Reference', required=True, copy=False,
                       readonly=True, default='New')
    vehicle_id = fields.Many2one('fleetflow.vehicle', string='Vehicle', required=True, tracking=True)
    trip_id = fields.Many2one('fleetflow.trip', string='Trip',
                              domain="[('vehicle_id', '=', vehicle_id)]")
    date = fields.Date(string='Date', required=True, default=fields.Date.today)
    fuel_liters = fields.Float(string='Fuel (Liters)')
    fuel_cost = fields.Float(string='Fuel Cost')
    maintenance_cost = fields.Float(string='Maintenance Cost')
    other_cost = fields.Float(string='Other Cost')
    notes = fields.Text(string='Notes')

    total_cost = fields.Float(string='Total Cost', compute='_compute_total_cost', store=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('fleetflow.expense') or 'New'
        return super().create(vals_list)

    @api.depends('fuel_cost', 'maintenance_cost', 'other_cost')
    def _compute_total_cost(self):
        for expense in self:
            expense.total_cost = expense.fuel_cost + expense.maintenance_cost + expense.other_cost

    @api.onchange('vehicle_id')
    def _onchange_vehicle_id(self):
        if self.vehicle_id:
            self.trip_id = False
