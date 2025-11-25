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
        """Genera el XML en formato SAT"""
        # Crear el elemento raíz
        root = ET.Element('Catalogo')
        root.set('xmlns:xsi', 'http://www.w3.org/2001/XMLSchema-instance')
        root.set('xsi:noNamespaceSchemaLocation', 'http://www.sat.gob.mx/esquemas/ContabilidadE/1_3/CatalogoCuentas/CatalogoCuentas_1_3.xsd')
        root.set('Version', '1.3')
        rfc_clean = self.company_id.vat.replace('-', '').replace(' ', '').upper()
        root.set('RFC', rfc_clean)
        root.set('Mes', self.period_month)
        root.set('Anio', str(self.period_year))
        
        # Agregar información de la empresa
        empresa = ET.SubElement(root, 'Ctas')
        
        # Procesar cada cuenta
        for account in accounts:
            cuenta = ET.SubElement(empresa, 'Cta')
            
            # Código de la cuenta (requerido)
            cod_agrup = ET.SubElement(cuenta, 'CodAgrup')
            cod_agrup.text = account.code or ''
            
            # Número de cuenta (requerido)
            num_cta = ET.SubElement(cuenta, 'NumCta')
            num_cta.text = account.code or ''
            
            # Descripción de la cuenta (requerido)
            des_cta = ET.SubElement(cuenta, 'DesCta')
            des_cta.text = account.name or ''
            
            # Nivel de la cuenta (requerido)
            nivel = ET.SubElement(cuenta, 'Nivel')
            # Calcular el nivel basado en la profundidad del código
            # El nivel se calcula contando los puntos o la longitud del código
            if account.code:
                # Si el código tiene puntos, contar los segmentos
                if '.' in account.code:
                    nivel_value = len(account.code.split('.'))
                else:
                    # Si no tiene puntos, el nivel es 1
                    nivel_value = 1
            else:
                nivel_value = 1
            nivel.text = str(nivel_value)
            
            # Naturaleza de la cuenta (requerido)
            # D = Deudora, A = Acreedora
            naturaleza = ET.SubElement(cuenta, 'Natur')
            if account.account_type:
                # Mapear tipos de cuenta de Odoo a naturaleza SAT
                # Deudoras: Activos, Gastos
                if account.account_type in ['asset_receivable', 'asset_cash', 'asset_current', 
                                           'asset_non_current', 'asset_prepayments', 'asset_fixed',
                                           'expense']:
                    naturaleza.text = 'D'  # Deudora
                # Acreedoras: Pasivos, Capital, Ingresos
                elif account.account_type in ['liability_payable', 'liability_credit_card',
                                             'liability_current', 'liability_non_current',
                                             'equity', 'equity_unaffected', 'income']:
                    naturaleza.text = 'A'  # Acreedora
                else:
                    # Por defecto Deudora para cuentas sin tipo definido
                    naturaleza.text = 'D'
            else:
                naturaleza.text = 'D'
            
            # Subcuenta de (opcional, solo si tiene cuenta padre)
            if account.parent_id:
                sub_cta_de = ET.SubElement(cuenta, 'SubCtaDe')
                sub_cta_de.text = account.parent_id.code or ''
        
        # Convertir a string XML con formato
        xml_string = ET.tostring(root, encoding='utf-8', method='xml')
        
        # Formatear el XML con indentación
        from xml.dom import minidom
        dom = minidom.parseString(xml_string)
        formatted_xml = dom.toprettyxml(indent='  ', encoding='utf-8')
        
        # Decodificar bytes a string
        if isinstance(formatted_xml, bytes):
            formatted_xml = formatted_xml.decode('utf-8')
        
        # Limpiar líneas vacías adicionales que minidom agrega
        lines = [line for line in formatted_xml.split('\n') if line.strip()]
        formatted_xml = '\n'.join(lines)
        
        # Asegurar que tenga la declaración XML
        if not formatted_xml.strip().startswith('<?xml'):
            formatted_xml = '<?xml version="1.0" encoding="UTF-8"?>\n' + formatted_xml
        
        return formatted_xml
