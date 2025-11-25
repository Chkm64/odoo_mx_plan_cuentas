# -*- coding: utf-8 -*-
{
    'name': 'Exportación Plan de Cuentas SAT',
    'version': '17.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Exporta el plan de cuentas al formato requerido por el SAT',
    'description': """
        Módulo para exportar el plan de cuentas al formato XML requerido por el SAT
        (Servicio de Administración Tributaria de México).
        
        Características:
        - Exportación del catálogo de cuentas en formato XML SAT
        - Incluye información de la empresa y cuentas contables
        - Cumple con los requisitos del SAT para la presentación del plan de cuentas
    """,
    'author': 'Tu Empresa',
    'website': 'https://www.tuempresa.com',
    'license': 'LGPL-3',
    'depends': [
        'account',
        'base',
    ],
    'data': [
        'security/ir.model.access.csv',
        'wizard/account_chart_export_wizard_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
