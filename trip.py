from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date


class FleetFlowTrip(models.Model):
    _name = 'fleetflow.trip'
    _description = 'Fleet Trip'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    name = fields.Char(string='Trip Reference', required=True, copy=False,
                       readonly=True, default='New')
    vehicle_id = fields.Many2one('fleetflow.vehicle', string='Vehicle', required=True, tracking=True)
    driver_id = fields.Many2one('fleetflow.driver', string='Driver', required=True, tracking=True)
    cargo_weight = fields.Float(string='Cargo Weight (tons)')
    origin = fields.Char(string='Origin', required=True)
    destination = fields.Char(string='Destination', required=True)
    start_date = fields.Datetime(string='Start Date')
    end_date = fields.Datetime(string='End Date')
    distance_km = fields.Float(string='Distance (km)')
    revenue = fields.Float(string='Revenue')
    status = fields.Selection([
        ('draft', 'Draft'),
        ('dispatched', 'Dispatched'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, tracking=True)

    expense_ids = fields.One2many('fleetflow.expense', 'trip_id', string='Expenses')
    total_expense = fields.Float(string='Total Expense', compute='_compute_total_expense', store=True)
    profit = fields.Float(string='Profit', compute='_compute_profit', store=True)

    vehicle_capacity = fields.Float(related='vehicle_id.capacity', string='Vehicle Capacity', readonly=True)
    driver_license_expiry = fields.Date(related='driver_id.license_expiry_date', string='Driver License Expiry', readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('fleetflow.trip') or 'New'
        return super().create(vals_list)

    @api.depends('expense_ids', 'expense_ids.total_cost')
    def _compute_total_expense(self):
        for trip in self:
            trip.total_expense = sum(trip.expense_ids.mapped('total_cost'))

    @api.depends('revenue', 'total_expense')
    def _compute_profit(self):
        for trip in self:
            trip.profit = trip.revenue - trip.total_expense

    @api.constrains('cargo_weight', 'vehicle_id')
    def _check_cargo_weight(self):
        for trip in self:
            if trip.vehicle_id and trip.cargo_weight > trip.vehicle_id.capacity:
                raise ValidationError(
                    f"Cargo weight ({trip.cargo_weight} tons) exceeds vehicle capacity "
                    f"({trip.vehicle_id.capacity} tons) for vehicle '{trip.vehicle_id.name}'."
                )

    @api.constrains('driver_id')
    def _check_driver_license(self):
        today = date.today()
        for trip in self:
            if trip.driver_id and trip.driver_id.license_expiry_date:
                if trip.driver_id.license_expiry_date < today:
                    raise ValidationError(
                        f"Driver '{trip.driver_id.name}' has an expired license "
                        f"(expired on {trip.driver_id.license_expiry_date}). "
                        "Cannot assign this driver to a trip."
                    )

    def action_dispatch(self):
        for trip in self:
            today = date.today()
            # Validate before dispatching
            if trip.cargo_weight > trip.vehicle_id.capacity:
                raise ValidationError(
                    f"Cannot dispatch: Cargo weight exceeds vehicle capacity."
                )
            if trip.driver_id.license_expiry_date and trip.driver_id.license_expiry_date < today:
                raise ValidationError(
                    f"Cannot dispatch: Driver license is expired."
                )
            trip.status = 'dispatched'
            trip.vehicle_id.status = 'on_trip'
            trip.driver_id.status = 'on_trip'

    def action_complete(self):
        for trip in self:
            trip.status = 'completed'
            trip.vehicle_id.status = 'available'
            trip.driver_id.status = 'available'

    def action_cancel(self):
        for trip in self:
            if trip.status == 'dispatched':
                trip.vehicle_id.status = 'available'
                trip.driver_id.status = 'available'
            trip.status = 'cancelled'

    def action_reset_draft(self):
        self.status = 'draft'

    @api.onchange('vehicle_id')
    def _onchange_vehicle_id(self):
        if self.vehicle_id and self.vehicle_id.status not in ('available',):
            return {
                'warning': {
                    'title': 'Vehicle Not Available',
                    'message': f"Vehicle '{self.vehicle_id.name}' is currently '{self.vehicle_id.status}'. "
                               "Please select an available vehicle."
                }
            }

    @api.onchange('driver_id')
    def _onchange_driver_id(self):
        today = date.today()
        if self.driver_id:
            if self.driver_id.status not in ('available',):
                return {
                    'warning': {
                        'title': 'Driver Not Available',
                        'message': f"Driver '{self.driver_id.name}' is currently '{self.driver_id.status}'."
                    }
                }
            if self.driver_id.license_expiry_date and self.driver_id.license_expiry_date < today:
                return {
                    'warning': {
                        'title': 'Expired License',
                        'message': f"Driver '{self.driver_id.name}' has an expired license!"
                    }
                }
