from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FleetFlowVehicle(models.Model):
    _name = 'fleetflow.vehicle'
    _description = 'Fleet Vehicle'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    name = fields.Char(string='Vehicle Name', required=True, tracking=True)
    model = fields.Char(string='Model')
    license_plate = fields.Char(string='License Plate', required=True, tracking=True)
    capacity = fields.Float(string='Cargo Capacity (tons)', required=True)
    odometer = fields.Float(string='Odometer (km)')
    acquisition_cost = fields.Float(string='Acquisition Cost')
    status = fields.Selection([
        ('available', 'Available'),
        ('on_trip', 'On Trip'),
        ('maintenance', 'Maintenance'),
        ('retired', 'Retired'),
    ], string='Status', default='available', required=True, tracking=True)

    trip_ids = fields.One2many('fleetflow.trip', 'vehicle_id', string='Trips')
    maintenance_ids = fields.One2many('fleetflow.maintenance', 'vehicle_id', string='Maintenance Records')
    expense_ids = fields.One2many('fleetflow.expense', 'vehicle_id', string='Expenses')

    # Computed Analytics Fields
    total_trips = fields.Integer(string='Total Trips', compute='_compute_analytics', store=True)
    total_revenue = fields.Float(string='Total Revenue', compute='_compute_analytics', store=True)
    total_expense = fields.Float(string='Total Expense', compute='_compute_analytics', store=True)
    fuel_efficiency = fields.Float(string='Fuel Efficiency (km/L)', compute='_compute_analytics', store=True)
    vehicle_roi = fields.Float(string='Vehicle ROI (%)', compute='_compute_analytics', store=True)

    _sql_constraints = [
        ('license_plate_unique', 'UNIQUE(license_plate)', 'License plate must be unique!'),
    ]

    @api.depends('trip_ids', 'trip_ids.status', 'trip_ids.revenue',
                 'expense_ids', 'expense_ids.total_cost',
                 'expense_ids.fuel_liters', 'expense_ids.fuel_cost',
                 'acquisition_cost')
    def _compute_analytics(self):
        for vehicle in self:
            completed_trips = vehicle.trip_ids.filtered(lambda t: t.status == 'completed')
            vehicle.total_trips = len(completed_trips)
            vehicle.total_revenue = sum(completed_trips.mapped('revenue'))
            vehicle.total_expense = sum(vehicle.expense_ids.mapped('total_cost'))

            # Fuel efficiency: total km / total fuel liters
            total_km = sum(completed_trips.mapped('distance_km'))
            total_fuel = sum(vehicle.expense_ids.mapped('fuel_liters'))
            vehicle.fuel_efficiency = total_km / total_fuel if total_fuel > 0 else 0.0

            # ROI = (revenue - expense) / acquisition_cost * 100
            if vehicle.acquisition_cost > 0:
                vehicle.vehicle_roi = ((vehicle.total_revenue - vehicle.total_expense) / vehicle.acquisition_cost) * 100
            else:
                vehicle.vehicle_roi = 0.0

    def action_set_available(self):
        self.status = 'available'

    def action_set_maintenance(self):
        self.status = 'maintenance'

    def action_retire(self):
        self.status = 'retired'
