# Fuentes y supuestos

Consulta del material: 3 de diciembre de 2026. Las cifras históricas corresponden a un caso ficticio docente; las evidencias de laboratorio corresponden al ensayo de este repositorio.

1. Andrés Sánchez, [Post-mortem INC-2026-1114](https://github.com/asanchezo-duoc/ADY1103-Activities/blob/main/Casos/AndysMotors/eft/POST-MORTEM.md), secciones 2.3, 3, 4.2, 4.3 y 9: niveles de servicio, cronología, parámetros económicos y acciones correctivas.
2. Docente, [guía del encargo](https://github.com/asanchezo-duoc/ADY1103-Activities/tree/main/Casos/AndysMotors/eft): métricas disponibles, simulación, dashboards y evidencias.
3. PDF oficial entregado en AVA, ADY1103 Monitoreo y Observabilidad, Evaluación Final Transversal, páginas impresas 3-6: requisitos del repositorio, declaración IA, dashboards y evidencias. Aunque el archivo recibido se llama CIY1103_ET126_Instrucciones y Pauta_Estudiante.pdf, su contenido identifica ADY1103.
4. AWS, [lista regional oficial de precios EC2 Oregon](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/us-west-2/index.csv): t3.medium Linux On Demand, USD 0,0416/h. Fila verificada guardada en evidencias/precio-ec2-oficial.json; fecha efectiva 2026-11-01.
5. AWS, [EBS gp3](https://aws.amazon.com/ebs/general-purpose/): referencia de USD 0,08/GB-mes para 20 GB, con rendimiento base incluido.
6. AWS, [precios VPC](https://aws.amazon.com/vpc/pricing/): IPv4 pública en uso, USD 0,005/h.
7. AWS, [precios CloudWatch](https://aws.amazon.com/cloudwatch/pricing/): supuestos de USD 0,50/GB de ingesta, USD 0,03/GB-mes retenido, USD 0,30/métrica personalizada, USD 0,10/alarma estándar, USD 3/dashboard y USD 0,005/GB consultado. Proyección bruta sin descontar las franquicias de métricas y dashboards.
8. AWS, [etiquetado de CloudWatch](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_TagResource.html): soporte de etiquetas para alarmas y dashboards. Ambos recursos fueron etiquetados.

## Modelo económico

Margen unitario: CLP 14.800.000 × 9% = CLP 1.332.000. Valores esperados: agenda ×21% = CLP 279.720; oportunidad CRM ×14% = CLP 186.480; reserva ×85% = CLP 1.132.200. Pagos fallidos incrementales: máximo entre fallidos menos 4% del total y cero, multiplicado por 22% de abandono y por el margen esperado por reserva. Tipo de cambio de referencia del caso: CLP 950/USD.

El dashboard estima exposición por etapas, sin identificar clientes únicos ni recontactos posteriores. No es una pérdida contable y puede duplicar exposición entre agenda, CRM y pagos. Para el análisis histórico se utiliza el total depurado del post-mortem, CLP 154.843.440; no se intenta reconstruirlo sumando la simulación.

Presupuesto mensual: 730 h de EC2 + 20 GB gp3 + 730 h IPv4 + 2 GB de logs + retención de 7 días + 2 métricas + 1 alarma + 1 dashboard + 10 GB de consultas + reserva de USD 0,02 para SNS = USD 40,402, redondeado a USD 40,40. Se presupone tráfico saliente reducido dentro de la franquicia aplicable, sin créditos T3 adicionales, sin snapshots, sin impuestos y sin mano de obra. El costo del host completo se atribuye conservadoramente al proyecto, aun cuando aloja también el negocio.

El escenario de retorno supone un incidente comparable al año y 10% del daño directo evitado. No se afirma que la detección automática reduzca en igual proporción el tiempo de reparación. Se incluye sensibilidad de 0%, 1% y 10% de daño evitado. La prueba mide detección; las recuperaciones siguen el guion docente.
