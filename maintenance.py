from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FleetFlowMaintenance(models.Model):
    _name = 'fleetflow.maintenance'
    _description = 'Vehicle Maintenance'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    name = fields.Char(string='Maintenance Reference', required=True, copy=False,
                       readonly=True, default='New')
    vehicle_id = fields.Many2one('fleetflow.vehicle', string='Vehicle', required=True, tracking=True)
    service_date = fields.Date(string='Service Date', required=True, default=fields.Date.today)
    description = fields.Text(string='Description')
    cost = fields.Float(string='Maintenance Cost')
    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='scheduled', required=True, tracking=True)
    technician = fields.Char(string='Technician')
    next_service_date = fields.Date(string='Next Service Date')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('fleetflow.maintenance') or 'New'
        records = super().create(vals_list)
        for record in records:
            if record.vehicle_id and record.status in ('scheduled', 'in_progress'):
                record.vehicle_id.status = 'maintenance'
        return records

    def action_start(self):
        for record in self:
            record.status = 'in_progress'
            if record.vehicle_id:
                record.vehicle_id.status = 'maintenance'

    def action_complete(self):
        for record in self:
            record.status = 'completed'
            if record.vehicle_id:
                record.vehicle_id.status = 'available'

    def action_cancel(self):
        for record in self:
            record.status = 'cancelled'
            if record.vehicle_id and record.vehicle_id.status == 'maintenance':
                record.vehicle_id.status = 'available'
