{
    'name': 'FleetFlow - Fleet & Logistics Management',
    'version': '17.0.1.0.0',
    'category': 'Transportation',
    'summary': 'Complete Fleet & Logistics Management System',
    'description': """
        FleetFlow provides a comprehensive fleet management solution including:
        - Vehicle Registry Management
        - Driver Management & Compliance
        - Trip Dispatch & Lifecycle Management
        - Maintenance & Service Logs
        - Fuel & Expense Tracking
        - Analytics & Financial Reporting
        - Fleet Command Center Dashboard
    """,
    'author': 'FleetFlow',
    'website': 'https://fleetflow.io',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'views/vehicle_views.xml',
        'views/driver_views.xml',
        'views/trip_views.xml',
        'views/maintenance_views.xml',
        'views/expense_views.xml',
        'views/dashboard_views.xml',
        'views/menu.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
