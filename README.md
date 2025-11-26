# Módulo de Exportación Plan de Cuentas SAT para Odoo 17 Enterprise

Este módulo permite exportar el plan de cuentas contable al formato XML requerido por el SAT (Servicio de Administración Tributaria de México).

## Características

- Exportación del catálogo de cuentas en formato XML SAT versión 1.3
- Incluye información de la empresa (RFC)
- Genera archivo XML con todas las cuentas contables activas
- Cumple con los requisitos del SAT para la presentación del plan de cuentas
- Interfaz simple mediante wizard

## Requisitos

- Odoo 17 Enterprise
- Módulo `account` instalado
- La compañía debe tener configurado el RFC

## Instalación

1. Copia este módulo en la carpeta de addons de Odoo:
   ```bash
   cp -r export_chart_accounts_sat /ruta/a/odoo/addons/
   ```

2. Actualiza la lista de aplicaciones en Odoo:
   - Ve a Aplicaciones
   - Activa el modo desarrollador
   - Haz clic en "Actualizar lista de aplicaciones"

3. Busca "Exportación Plan de Cuentas SAT" e instálalo

## Uso

### Desde el menú de Contabilidad

1. Ve a **Contabilidad > Exportar Plan de Cuentas SAT**
2. Selecciona la compañía (si tienes múltiples)
3. Selecciona las fechas (Mes y Año para el reporte)
4. Haz clic en **Exportar**
5. Se descargará automáticamente el archivo XML

### Desde la vista de Cuentas Contables

1. Ve a **Contabilidad > Configuración > Plan de Cuentas**
2. En la vista de lista, verás la opción **Acción > Exportar Plan de Cuentas SAT**
3. Completa el wizard y exporta

## Formato del Archivo XML

El archivo generado cumple con el esquema XSD del SAT versión 1.3:
- **RFC**: RFC de la compañía
- **Mes**: Mes del reporte
- **Año**: Año del reporte
- **Ctas**: Lista de cuentas con:
  - `CodAgrup`: Código de agrupación
  - `NumCta`: Número de cuenta
  - `DesCta`: Descripción de la cuenta
  - `Nivel`: Nivel de la cuenta (basado en la profundidad del código)
  - `Natur`: Naturaleza (D=Deudora, A=Acreedora)
  - `SubCtaDe`: Subcuenta de (si aplica)

## Mapeo de Naturaleza de Cuentas

El módulo mapea automáticamente los tipos de cuenta de Odoo a la naturaleza SAT:

- **Deudoras (D)**: 
  - Cuentas por cobrar
  - Efectivo
  - Activos corrientes
  - Activos no corrientes
  - Anticipos
  - Activos fijos

- **Acreedoras (A)**:
  - Cuentas por pagar
  - Tarjetas de crédito
  - Pasivos corrientes
  - Pasivos no corrientes
  - Capital
  - Resultados no afectados

## Notas Importantes

- Solo se exportan cuentas activas (no deprecadas)
- El RFC debe estar configurado en la compañía
- El archivo se genera con el formato: `PlanCuentas_[RFC]_[YYYYMMDD].xml`
- El nivel de la cuenta se calcula automáticamente basado en la profundidad del código

## Soporte

Para reportar problemas o sugerencias, contacta al desarrollador del módulo.

## Licencia

LGPL-3
