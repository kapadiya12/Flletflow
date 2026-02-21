from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date


class FleetFlowDriver(models.Model):
    _name = 'fleetflow.driver'
    _description = 'Fleet Driver'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    name = fields.Char(string='Driver Name', required=True, tracking=True)
    license_number = fields.Char(string='License Number', required=True)
    license_expiry_date = fields.Date(string='License Expiry Date', required=True, tracking=True)
    phone = fields.Char(string='Phone')
    email = fields.Char(string='Email')
    safety_score = fields.Float(string='Safety Score', default=100.0)
    status = fields.Selection([
        ('available', 'Available'),
        ('on_trip', 'On Trip'),
        ('off_duty', 'Off Duty'),
        ('suspended', 'Suspended'),
    ], string='Status', default='available', required=True, tracking=True)

    trip_ids = fields.One2many('fleetflow.trip', 'driver_id', string='Trips')
    total_trips = fields.Integer(string='Total Trips', compute='_compute_trip_stats', store=True)
    total_distance = fields.Float(string='Total Distance (km)', compute='_compute_trip_stats', store=True)

    is_license_expired = fields.Boolean(string='License Expired', compute='_compute_license_status', store=True)

    @api.depends('license_expiry_date')
    def _compute_license_status(self):
        today = date.today()
        for driver in self:
            if driver.license_expiry_date:
                driver.is_license_expired = driver.license_expiry_date < today
            else:
                driver.is_license_expired = True

    @api.depends('trip_ids', 'trip_ids.status', 'trip_ids.distance_km')
    def _compute_trip_stats(self):
        for driver in self:
            completed = driver.trip_ids.filtered(lambda t: t.status == 'completed')
            driver.total_trips = len(completed)
            driver.total_distance = sum(completed.mapped('distance_km'))

    @api.constrains('license_expiry_date')
    def _check_license_not_past_on_duty(self):
        today = date.today()
        for driver in self:
            if driver.status in ('on_trip',) and driver.license_expiry_date and driver.license_expiry_date < today:
                raise ValidationError(
                    f"Driver '{driver.name}' has an expired license and cannot be set to On Trip status."
                )

    def action_set_available(self):
        self.status = 'available'

    def action_set_off_duty(self):
        self.status = 'off_duty'

    def action_suspend(self):
        self.status = 'suspended'
