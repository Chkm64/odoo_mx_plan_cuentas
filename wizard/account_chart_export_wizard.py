# -*- coding: utf-8 -*-

import base64
import xml.etree.ElementTree as ET

from odoo import models, fields, _
from odoo.exceptions import UserError


class AccountChartExportWizard(models.TransientModel):
    _name = 'account.chart.export.wizard'
    _description = 'Wizard para exportar plan de cuentas al formato SAT'

    company_id = fields.Many2one(
        'res.company',
        string='Compañía',
        required=True,
        default=lambda self: self.env.company,
    )
    period_month = fields.Selection([
        ('01', 'Enero'), ('02', 'Febrero'), ('03', 'Marzo'), ('04', 'Abril'),
        ('05', 'Mayo'), ('06', 'Junio'), ('07', 'Julio'), ('08', 'Agosto'),
        ('09', 'Septiembre'), ('10', 'Octubre'), ('11', 'Noviembre'), ('12', 'Diciembre')
    ], string='Mes', required=True, default=lambda self: str(fields.Date.today().month).zfill(2))
    period_year = fields.Integer(
        string='Año',
        required=True,
        default=lambda self: fields.Date.today().year,
    )

    def action_export_sat_format(self):
        """Genera el archivo XML en formato SAT"""
        self.ensure_one()
        
        # Validar que la compañía tenga información requerida
        if not self.company_id.vat:
            raise UserError(_('La compañía debe tener un RFC configurado.'))
        
        # Obtener todas las cuentas del plan de cuentas
        accounts = self.env['account.account'].search([
            ('company_id', '=', self.company_id.id),
            ('deprecated', '=', False),
        ], order='code')
        
        if not accounts:
            raise UserError(_('No se encontraron cuentas contables para exportar.'))
        
        # Generar el XML
        xml_content = self._generate_sat_xml(accounts)
        
        # Crear el archivo de descarga
        rfc_clean = self.company_id.vat.replace('-', '').replace(' ', '').upper()
        filename = f'PlanCuentas_{rfc_clean}_{self.period_year}{self.period_month}.xml'
        
        attachment = self._create_attachment(xml_content, filename)
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def _create_attachment(self, content, filename):
        """Crea un attachment con el contenido XML"""
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(content.encode('utf-8')),
            'mimetype': 'application/xml',
            'res_model': 'account.chart.export.wizard',
            'res_id': self.id,
        })
        return attachment

    def _generate_sat_xml(self, accounts):
        """Genera el XML en formato SAT 1.3"""
        # Namespaces
        ns = 'http://www.sat.gob.mx/esquemas/ContabilidadE/1_3/CatalogoCuentas'
        xsi = 'http://www.w3.org/2001/XMLSchema-instance'
        schemaLocation = 'http://www.sat.gob.mx/esquemas/ContabilidadE/1_3/CatalogoCuentas http://www.sat.gob.mx/esquemas/ContabilidadE/1_3/CatalogoCuentas/CatalogoCuentas_1_3.xsd'

        try:
            ET.register_namespace('catalogocuentas', ns)
            ET.register_namespace('xsi', xsi)
        except AttributeError:
            # En algunas versiones de python/ElementTree esto podría fallar o no ser necesario
            pass

        # Crear el elemento raíz
        root = ET.Element(f'{{{ns}}}Catalogo')
        root.set(f'{{{xsi}}}schemaLocation', schemaLocation)
        root.set('Version', '1.3')
        
        rfc_clean = self.company_id.vat.replace('-', '').replace(' ', '').upper()
        root.set('RFC', rfc_clean)
        root.set('Mes', self.period_month)
        root.set('Anio', str(self.period_year))
        
        # Procesar cada cuenta
        for account in accounts:
            # Preparar atributos
            cta_attribs = {}
            
            # CodAgrup (Requerido): Código agrupador del SAT
            # Obtenido del grupo de cuenta (code_prefix_start) según requerimiento
            if account.group_id and account.group_id.code_prefix_start:
                cta_attribs['CodAgrup'] = account.group_id.code_prefix_start
            else:
                cta_attribs['CodAgrup'] = account.code or ''
            
            # NumCta (Requerido): Número de cuenta en la contabilidad de la empresa
            cta_attribs['NumCta'] = account.code or ''
            
            # Desc (Requerido): Descripción de la cuenta
            cta_attribs['Desc'] = account.name or ''
            
            # SubCtaDe (Opcional): Cuenta padre
            if account.parent_id:
                cta_attribs['SubCtaDe'] = account.parent_id.code or ''
            
            # Nivel (Requerido)
            if account.code:
                if '.' in account.code:
                    nivel_value = len(account.code.split('.'))
                else:
                    nivel_value = 1
            else:
                nivel_value = 1
            cta_attribs['Nivel'] = str(nivel_value)
            
            # Natur (Requerido): Naturaleza de la cuenta (D/A)
            if account.account_type:
                if account.account_type in ['asset_receivable', 'asset_cash', 'asset_current', 
                                           'asset_non_current', 'asset_prepayments', 'asset_fixed',
                                           'expense']:
                    naturaleza_value = 'D'
                elif account.account_type in ['liability_payable', 'liability_credit_card',
                                             'liability_current', 'liability_non_current',
                                             'equity', 'equity_unaffected', 'income']:
                    naturaleza_value = 'A'
                else:
                    naturaleza_value = 'D'
            else:
                naturaleza_value = 'D'
            cta_attribs['Natur'] = naturaleza_value
            
            # Crear elemento Ctas (Nota: En SAT 1.3, Ctas es el elemento de la cuenta, hijo directo de Catalogo)
            ET.SubElement(root, f'{{{ns}}}Ctas', cta_attribs)
        
        # Convertir a string XML con formato
        xml_string = ET.tostring(root, encoding='utf-8', method='xml')
        
        # Formatear el XML con indentación
        from xml.dom import minidom
        dom = minidom.parseString(xml_string)
        formatted_xml = dom.toprettyxml(indent='  ', encoding='utf-8')
        
        # Decodificar bytes a string
        if isinstance(formatted_xml, bytes):
            formatted_xml = formatted_xml.decode('utf-8')
        
        # Limpiar líneas vacías adicionales
        lines = [line for line in formatted_xml.split('\n') if line.strip()]
        formatted_xml = '\n'.join(lines)
        
        return formatted_xml
