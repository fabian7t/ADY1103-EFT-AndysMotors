# Plan de observabilidad de AndysMotors

Respuesta al incidente crítico Nivel 1 INC 2026 1114

| Asignatura | ADY1103 Monitoreo y Observabilidad |
| --- | --- |
| Evaluación | Evaluación Final Transversal, Parte I |
| Estudiante | Fabián Alexander Torres Guevara |
| Sección / Docente | 002D / Andrés Sánchez |
| Empresa del caso | AndysMotors |
| Fecha | 03/12/2026 |
| Repositorio GitHub | https://github.com/fabian7t/ADY1103-EFT-AndysMotors |
| Informe editable en Google Docs | https://docs.google.com/document/d/1DwcUnmKGIjtpb81vZUSeBqodqxqOrYkUgX6Zy-v27UA/edit |

## Declaración de uso de Inteligencia Artificial

Sí. Se utilizó OpenAI Codex para implementar, verificar y documentar la solución.

La asistencia incluyó análisis de los insumos, configuración de AWS, consultas PromQL, dashboards, capturas reales y redacción. Las credenciales se excluyen de los prompts publicados y de los entregables.

| Herramienta | Propósito específico | Prompt utilizado |
| --- | --- | --- |
| OpenAI Codex | Analizar el caso, implementar AWS y monitoreo, verificar consultas, generar capturas y completar informe. | Necesito que me ayudes a realizar este examen con todo lo que pide, te deje el informe listo solo falta completarlo, te pasare las credenciales de el lab y el acceso a mi pc para que realices las capturas y las coloques en el informe, el lab lo reinicio siempre asique no hay progreso de antes, hazlo con lo que te entregue, guarda el progreso en drive como siempre google docs. |
| OpenAI Codex | Delimitar la entrega y continuar con los accesos autorizados. | "Omite la presentacion, lo hare yo eso". Confirmaciones posteriores: correo fabian.torres@duocuc.cl, cuenta GitHub abierta en Chrome y autorización para operar el PC. Las credenciales se omiten por seguridad. |

## 1. Introducción

AndysMotors comercializa vehículos nuevos y usados en cinco sucursales. El sitio público permite consultar el catálogo, solicitar contacto y agendar visitas. Las ventas se concretan a través del CRM y la reserva o el pie se cobran mediante la plataforma de Pagos y su proveedor externo.

La continuidad comercial depende de que los agendamientos se guarden, las oportunidades tengan un cliente y los pagos se autoricen. Una respuesta HTTP satisfactoria por sí sola no acredita que estas operaciones hayan ocurrido.

Este plan implementa las acciones AC-1 a AC-7 del post-mortem: infraestructura y métricas RED, resultados de negocio, costos y pérdidas, logs centralizados, alarma con SNS, etiquetado y justificación financiera. Las acciones de proceso AC-8 a AC-10 se presentan como recomendaciones para sus responsables.

## 2. Planteamiento del problema

### 2.1 Resumen del incidente (Post-Mortem)

| Elemento | Detalle |
| --- | --- |
| Severidad | Nivel 1, crítico |
| Inicio / Fin de impacto | 14/11/2026, 10:12 / 14:50, Chile continental |
| Duración de impacto | 278 minutos |
| MTTD histórico | 188 minutos, detección a las 13:20 por sucursal Maipú |
| MTTR histórico | 278 minutos desde primera falla hasta recuperación |
| Causa raíz | Ausencia de observabilidad orientada al resultado del negocio |
| Impacto directo | CLP 154.843.440 |
| Costos operativos del incidente | CLP 13.425.000; pérdidas de ventas: CLP 141.418.440 |
| Ceguera técnica | Health checks 200, Agenda 201, CPU EC2 <= 46%, sin recolección de métricas de negocio ni centralización de logs. |

### 2.2 Comportamiento anómalo simulado

El script oficial simular_incidente.py reproduce cinco escenarios: agenda_silenciosa, db_lenta, gateway_lento, crm_huerfano y gateway_rechazos. Se utiliza --velocidad 12, equivalente a 30 min 50 s de jornada acelerada, más la preparación y cierre del proceso. El simulador se conserva sin modificar: las aplicaciones ya exponen contadores e histogramas; el cambio de observabilidad recolecta esas señales y procesa sus logs.

| Señal | Comportamiento normal | Falla reproducida |
| --- | --- | --- |
| Agenda | Solicitados y confirmados avanzan juntos | Se solicitan visitas; confirmados quedan planos aunque HTTP = 201 |
| Base central | Latencia baja de acceso a datos | db_lenta agrega 300-900 ms por consulta |
| Proveedor de pagos | Aproximadamente 250 ms por autorización | gateway_lento demora 3-8 s; gateway_rechazos aproxima 45% |
| CRM | Creadas y vinculadas avanzan juntas | crm_huerfano crea oportunidades sin cliente |

### 2.3 SLA, SLO y SLI afectados

| Tipo | Definición | Compromiso | Post-mortem observado | Incumplido |
| --- | --- | --- | --- | --- |
| SLI / SLO y SLA | Respuestas no-5xx / total | SLO >=99,5%; SLA >=99% | 98,6% global; Pagos 85,9% | Sí, ambos |
| SLI / SLO y SLA | Latencia p95 por plataforma | SLO <=2 s; SLA <=3 s | Pagos 7,4 s | Sí, ambos |
| SLI / SLO y SLA | Confirmados en BD / solicitados | SLO >=99%; SLA >=98% | Agenda 0% de 10:12 a 14:50 | Sí, ambos |
| SLI / SLO | Latencia p95 Sitio web | SLO <=2 s | 1,9 s | No; cercano al límite |

Los SLI son indicadores medidos; el SLO define la meta operativa interna y el SLA el compromiso de servicio. Se adoptan los niveles corporativos de referencia del post-mortem para horario comercial 09:00 a 19:00. Los valores históricos de la tabla corresponden a la ventana 10:00 a 15:00 del incidente, no a una medición mensual de este laboratorio.

La tolerancia a fallos es baja durante el horario comercial: una visita que no queda registrada afecta la atención presencial y una reserva impaga puede perder una venta. Se requiere detectar el resultado fallido aun cuando CPU y health checks se mantengan saludables.

## 3. Objetivos de la observabilidad

Objetivo general: detectar y diagnosticar las fallas de negocio en minutos, frente a los 188 minutos de detección histórica, y cuantificar su margen potencial en riesgo. Meta de diseño: aviso de descartes de Agenda en menos de 3 minutos; su cumplimiento se contrasta con la bitácora y el historial de alarma.

| N° | Objetivo | Problema que resuelve | Herramienta |
| --- | --- | --- | --- |
| O1 | Diagnosticar host, RED y dependencias | La CPU por sí sola no describe el incidente | Prometheus, node_exporter, Grafana |
| O2 | Contrastar operaciones solicitadas y persistidas | Reservas fantasma y oportunidades sin cliente | Contadores de negocio y logs |
| O3 | Alertar descartes de Agenda en minutos | MTTD histórico de 188 min | Filtro métrico, alarma CloudWatch, SNS |
| O4 | Valorizar riesgo y controlar gasto | Sin costos ni pérdida en tiempo real | Grafana, modelo económico, tags y Budget |

## 4. Desarrollo de la solución

### 4.1 Arquitectura propuesta y selección de herramientas

```text
EC2 t3.medium, us-west-2, LabInstanceProfile
HAProxy :80 → web, stock, agenda, crm, pagos, gateway + PostgreSQL
/metrics de las 6 plataformas + HAProxy + node_exporter → Prometheus :9090 → Grafana :3000
Logs JSON por plataforma → CloudWatch Agent → CloudWatch Logs
Filtro de descarte → AndysMotors/AgendamientosDescartados → Alarma → SNS → correo
CloudWatch Dashboard → logs, latencia, errores, métrica y estado de alarma
Tags + presupuesto mensual + proyección de costos y margen esperado
```

Se eligió una EC2 t3.medium con 2 vCPU y 4 GiB en us-west-2. Aloja los ocho contenedores docentes y tres de monitoreo. PostgreSQL en contenedor representa la base central del caso; no se creó una instancia RDS. Esta consolidación reduce costo y complejidad en el laboratorio, a cambio de compartir un punto único de falla.

| Monitoreo | Herramienta | Justificación | Alternativa |
| --- | --- | --- | --- |
| Infraestructura y aplicación | Prometheus, node_exporter, Grafana | Métricas locales con PromQL, sin licencia adicional; retención acotada | SaaS comercial: licencia y dependencia externa |
| Logs y avisos | CloudWatch Agent, Logs, Alarm y SNS | Integración administrada e independiente de Grafana para el aviso | ELK: otro servidor y más operación |
| Costos | Tags, AWS Budgets y proyección | Control de gasto y comparación económica con supuestos explícitos | Cost Explorer por tag: activación bloqueada en cuenta vinculada |

Prometheus y Grafana usan network_mode: host para alcanzar localhost:8081-8086, HAProxy:8404 y node_exporter:9100. El exporter monta / como /host en solo lectura. La instancia usa LabInstanceProfile y las reglas de entrada se limitan a la IP del equipo; las credenciales temporales no forman parte del código.

La correlación parte de la divergencia entre reservas solicitadas y guardadas. Los logs confirman el descarte; la métrica derivada activa la alarma y SNS; el dashboard financiero valoriza el evento. Las métricas técnicas permiten separar lentitud de base de datos o proveedor de la pérdida silenciosa. No se supone que la causa sea saturación de CPU.

### 4.2 Umbrales de alerta fundamentados

| Métrica | Verde | Amarillo | Rojo | Fundamento |
| --- | --- | --- | --- | --- |
| CPU / RAM / disco (%) | <70 / <75 / <75 | 70 / 75 / 75 | >=85 / >=90 / >=90 | Prevención propuesta de presión de recursos; no es SLO contractual |
| Latencia p95 (s) | <=2 | >2 hasta 3 | >3 | SLO <=2 s y SLA <=3 s |
| HTTP 5xx (%) | <=0,5 | >0,5 hasta 1 | >1 | Disponibilidad SLO 99,5% y SLA 99% |
| Éxito Agenda (%) | >=99 | 98 a <99 | <98 | SLO 99% y SLA 98%; sin tráfico: sin datos |
| Pagos no aprobados (%) | <=4 | >4 hasta 10 | >10 | 4% normal del caso; 10% es escalada operativa propuesta |
| Costo mensual (USD) | <40 | 40 a <45 | >=45 | Presupuesto preventivo 45; aviso real al 80% (=36) |

### 4.3 Métricas de infraestructura: Prometheus, exporters y PromQL

Se desplegaron Prometheus v3.5.0, node_exporter v1.9.1 y Grafana 12.1.0 en contenedores con volúmenes persistentes. Los nueve jobs incluyen seis plataformas, HAProxy, host y Prometheus. promtool confirmó la configuración y la API validó las 24 expresiones PromQL.

La configuración completa comentada se encuentra en config/prometheus.yml. Fragmento representativo:

```text
global:
  scrape_interval: 15s  # Ocho muestras por ventana de 2 minutos
  evaluation_interval: 15s
scrape_configs:
  - job_name: agenda    # Mide persistencia, además de HTTP
    static_configs:
      - targets: ["localhost:8083"]
# El archivo completo incluye los otros ocho jobs.
```

Retención de Prometheus: 7 días y límite adicional de 3 GB. Scrape y evaluación cada 15 s; las ventanas de 2 minutos contienen ocho muestras. Los logs centralizados también tienen retención de 7 días.

![Evidencia del laboratorio](evidencias/fig01-targets.png)

Consultas PromQL que identifican fallas de infraestructura:

| N° | Objetivo | Consulta PromQL | Optimización |
| --- | --- | --- | --- |
| Q1 | CPU por instancia (%) | 100 * (1 - avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[2m]))) | rate antes de avg; agrega núcleos por host |
| Q2 | Memoria utilizada (%) | 100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) | MemAvailable representa memoria recuperable |
| Q3 | Disco raíz utilizado (%) | 100 * (1 - node_filesystem_avail_bytes{mountpoint="/",fstype!~"tmpfs\|overlay"} / node_filesystem_size_bytes{mountpoint="/",fstype!~"tmpfs\|overlay"}) | Filtra montaje raíz y excluye filesystem virtual |
| Q4 | Red entrante (bytes/s) | sum by(device) (rate(node_network_receive_bytes_total{device!~"lo\|veth.*\|docker.*\|br-.*"}[2m])) | Agrega por interfaz; excluye loopback y puentes virtuales |

![Evidencia del laboratorio](evidencias/infraestructura-durante.png)

![Evidencia del laboratorio](evidencias/infraestructura-dependencias.png)

### 4.4 Instrumentación y logs

Instrumentación: se reutilizan http_requests_total, histogramas de duración y contadores de negocio de las aplicaciones docentes. Un script auxiliar verifica targets, consultas y flujo de logs; no añade fallas ni falsifica métricas.

El CloudWatch Agent envía los seis archivos /var/log/andysmotors/{web,stock,agenda,crm,pagos,gateway}.log al grupo /andysmotors/plataformas, un stream por servicio. Configuración en config/cloudwatch-agent.json; la explicación por campo está en config/README.md.

El filtro métrico selecciona exactamente mensaje = "agendamiento descartado sin persistir" y publica AndysMotors/AgendamientosDescartados, valor 1, unidad Count. Un segundo filtro cuenta oportunidades huérfanas. No se usa el evento administrativo de encendido de fallas como señal de alarma.

```text
Filtro JSON (no acepta comentarios):
{ $.mensaje = "agendamiento descartado sin persistir" }
Namespace: AndysMotors
MetricName: AgendamientosDescartados
MetricValue: 1; DefaultValue: 0; Unit: Count
Se crea antes del ensayo: los filtros no procesan eventos históricos.
```

Trazabilidad de la métrica (flujo completo):

| Paso | Componente | Trazabilidad |
| --- | --- | --- |
| 1 | Agenda | Solicitud de visita → descarta persistencia → log warn con request_id y sucursal; responde HTTP 201 |
| 2 | CloudWatch Agent | Lee agenda.log y despacha evento al stream agenda |
| 3 | Filtro métrico | Coincide con mensaje exacto; suma 1 a AgendamientosDescartados |
| 4 | Alarma | Sum >=1 en 1 periodo de 60 s; cambia a ALARM |
| 5 | SNS | Suscripción de correo confirmada antes de simular; entrega aviso a soporte |

![Evidencia del laboratorio](evidencias/fig04-cloudwatch.png)

### 4.5 Alarmas y notificaciones

| Parámetro | Valor |
| --- | --- |
| Nombre | AndysMotors-AgendaSinPersistencia |
| Métrica | AndysMotors / AgendamientosDescartados |
| Estadístico / periodo | Sum / 60 segundos |
| Condición | >=1; un periodo de uno |
| Datos faltantes | notBreaching; no confundir ausencia de logs con salud |
| Acción | Tópico andys-eft-soporte, correo confirmado |
| Justificación | Un descarte real ya prueba pérdida silenciosa; no se requiere esperar una CPU alta. Debe complementarse con vigilancia de frescura de logs y targets. |

La alarma de Agenda pasó a ALARM 46.4 segundos después del encendido de agenda_silenciosa (00:52:24 a 00:53:10, Chile). El correo de SNS confirmó el aviso. Frente a los 188 minutos históricos, la detección automática fue inferior a un minuto en este ensayo. El aviso habilita investigación y rollback; no repara por sí mismo el servicio ni garantiza evitar un incumplimiento del SLA.

![Evidencia del laboratorio](evidencias/fig05-alarma.png)

### 4.6 Estrategia FinOps: etiquetado y análisis de costos

La taxonomía se aplicó a instancia, volumen, grupo de seguridad, grupo de logs, tópico SNS, alarma y dashboard CloudWatch.

| Clave | Valor | Propósito |
| --- | --- | --- |
| Proyecto | AndysMotors-EFT | Agrupar recursos del encargo |
| Entorno | laboratorio | Separar pruebas de producción |
| Responsable | FabianTorres | Identificar responsable |
| CentroCosto | TI-Operaciones | Imputación contable propuesta |
| Servicio | observabilidad | Asignación por función |

Se creó un presupuesto mensual de USD 45 con notificación al 80%. La cuenta vinculada del Learner Lab denegó activar Proyecto como etiqueta de asignación de costos; por ello no se declara una atribución operativa por tag en Cost Explorer. El presupuesto de control se configura a nivel de cuenta y puede incluir otros recursos del laboratorio.

![Evidencia del laboratorio](evidencias/fig06-tags.png)

### 4.7 Proyección financiera y costo-beneficio

Proyección bruta del entorno completo para 730 horas/mes en Oregon, sin descontar créditos del Learner Lab ni beneficios gratuitos de métricas/dashboards. Es un presupuesto, no la factura medida. El host comparte aplicación y monitoreo; imputar todo el host a observabilidad es conservador.

| Componente | Cantidad / supuesto | Tarifa USD | USD/mes |
| --- | --- | --- | --- |
| EC2 t3.medium Linux | 730 h | 0,0416 / h | 30,368 |
| EBS gp3 | 20 GB | 0,08 / GB-mes | 1,600 |
| IPv4 pública | 730 h | 0,005 / h | 3,650 |
| Logs ingesta y retención | 2 GB/mes; 7 días retenidos | 0,50/GB + 0,03/GB-mes | 1,014 |
| Métricas y alarma | 2 métricas; 1 alarma estándar | 0,30 / métrica; 0,10 / alarma | 0,700 |
| Dashboard CloudWatch | 1 | 3,00 / mes | 3,000 |
| Consultas y SNS | 10 GB consultados; reserva SNS | 0,005 / GB; reserva 0,02 | 0,070 |
| Total mensual | Sin impuestos ni mano de obra | Suma sin redondear | 40,402 ≈ 40,40 |
| Total anual | 12 meses | USD 484,824 | ≈ 484,80 |

Escenario financiero: un incidente comparable al año y recuperación de 10% del impacto directo histórico. Son supuestos de sensibilidad, no una predicción probada por la simulación.

| Variable | Valor | Fuente |
| --- | --- | --- |
| Impacto directo histórico | CLP 154.843.440 | Post-mortem sección 4.3 |
| Margen por venta | CLP 1.332.000 = 14.800.000 × 9% | Sección 4.2 |
| Valor esperado por evento | Agenda 279.720; CRM 186.480; reserva 1.132.200 CLP | Margen × 21%, 14% y 85% |
| Pagos incrementales | max(fallidos - 0,04 × pagos, 0) × 0,22 | 4% normal; 22% abandono del caso |
| Beneficio anual supuesto | CLP 15.484.344; un incidente/año, evita 10% | Sensibilidad explícita; no promesa |
| Tipo de cambio de referencia | CLP 950 / USD | Post-mortem; no cotización de mercado |

```text
Costo anual = 40,40 × 12 × 950 = CLP 460,560
Beneficio supuesto = 154.843.440 × 10% × 1 = CLP 15,484,344
ROI = (beneficio - costo) / costo × 100 = 3,262.1%
Sensibilidad: 0% evitado → ROI -100%; 1% → ROI 236.2%; 10% → 3,262.1%.
No se usa impacto/MTTD como pérdida por minuto: 188 min es detección, no duración de daño.
```

Con estos supuestos, el costo anual es USD 484.80 (CLP 460,560) y el beneficio potencial es CLP 15,484,344. El ROI sería 3,262.1%. El punto de equilibrio requiere evitar aproximadamente 0.297% del impacto de un incidente; sin incidentes evitados, el beneficio financiero es cero.

### 4.8 Dashboards

Los tres dashboards Grafana se provisionan desde archivos JSON y separan las audiencias. Cada uno combina al menos tres tipos de visualización. Los umbrales del negocio y la latencia se derivan de los SLO; CPU, memoria, disco y gasto son políticas preventivas propuestas, no compromisos contractuales.

Dashboard 1: Infraestructura (Grafana, lenguaje técnico)

| Panel | Visualización | Consulta | Umbrales |
| --- | --- | --- | --- |
| CPU, RAM y disco (%) | Time series, Gauge, Bargauge | Q1, Q2, Q3 | 70/85; 75/90; 75/90 |
| Errores HTTP 5xx (%) | Time series | errors en queries/promql.json | 0,5 / 1 |
| Latencia HTTP y dependencias (s) | Time series | histogram_quantile por servicio/destino | 2 / 3 |
| Targets y tráfico | Stat y Time series | up; tasa RED; Q4 | UP 1 verde, DOWN 0 rojo |

Dashboard 2: Negocio en Grafana para gerencia comercial

| Panel | Visualización | Fuente | Umbrales |
| --- | --- | --- | --- |
| Solicitados vs guardados (visitas/min) | Time series | Contadores Agenda; rate 2m | Divergencia identifica la falla |
| Visitas realmente guardadas (%) | Gauge | Confirmados / solicitados | 98 / 99 |
| Oportunidades y pagos por resultado | Time series | Contadores CRM y Pagos | Comparar vinculadas vs creadas |
| Monto cobrado y pagos no aprobados | Stat y Bargauge | Monto CLP; fallidos / total | 4 / 10% en fallidos |

Dashboard 3: Costos y Pérdidas (lenguaje ejecutivo)

| Panel | Visualización | Fuente | Umbrales |
| --- | --- | --- | --- |
| Margen potencial en riesgo (CLP/min) | Time series | Diferencias de tasas × valores esperados | >0 avisa; >=279.720 escala |
| Riesgo del periodo (CLP) | Stat | increase en rango seleccionado | Modelo, no pérdida realizada |
| Riesgo por etapa (CLP) | Bargauge | Agenda, CRM y Pagos por separado | Mismos valores económicos |
| Costo mensual y anual | Stat | Presupuesto 40,40 USD/mes; cambio 950 | 40 / 45 USD por mes |

### 4.9 Evidencias dinámicas

Los GIF reúnen capturas reales de los tableros tomadas en distintos momentos del ensayo. Son secuencias aceleradas de fotogramas, no una grabación continua. El CSV conserva las horas de activación y recuperación para correlacionar las señales.

![Evidencia del laboratorio](evidencias/infraestructura-durante.png)

![Evidencia del laboratorio](evidencias/negocio-durante.png)

![Evidencia del laboratorio](evidencias/costos-durante.png)

## 5. Conclusiones

La solución resuelve el punto ciego del caso: observar HTTP y CPU no era suficiente para saber si las reservas existían. La combinación de contadores de negocio, logs y alarma permite reconocer el descarte y mantener trazabilidad hasta el aviso a soporte.

La alarma de Agenda pasó a ALARM 46.4 segundos después del encendido de agenda_silenciosa (00:52:24 a 00:53:10, Chile). El correo de SNS confirmó el aviso. Frente a los 188 minutos históricos, la detección automática fue inferior a un minuto en este ensayo.

La inversión se evalúa con un costo anual presupuestado de USD 484.80, frente al impacto directo histórico de CLP 154.843.440. La comparación permite discutir sensibilidad y punto de equilibrio sin confundir el margen potencial de la simulación con pérdidas contables realizadas.

Limitaciones: punto único de falla de la EC2, ausencia de alta disponibilidad, aproximación de histogramas y extrapolación de increase, posible doble conteo entre etapas del embudo y permisos restringidos de Cost Explorer. En producción se recomienda separar observadores, deduplicar por transacción y sumar trazas distribuidas. AC-8 corresponde a Gerencia, AC-9 a Datos y AC-10 a Desarrollo.

## 6. Estructura del repositorio

```text
README.md                 Informe técnico ejecutivo y declaración IA
config/                   Prometheus, Compose, agente y explicación
dashboards/               Tres tableros Grafana y tablero CloudWatch
queries/                  PromQL documentado y expresiones JSON
scripts/                  Despliegue y validación sin credenciales
evidencias/               Capturas, GIF, bitácora y datos de validación
fuentes.md                Material docente y precios de referencia
```

## 7 Validación del ensayo

La alarma de Agenda pasó a ALARM 46.4 segundos después del encendido de agenda_silenciosa (00:52:24 a 00:53:10, Chile). El correo de SNS confirmó el aviso. Frente a los 188 minutos históricos, la detección automática fue inferior a un minuto en este ensayo.

Las primeras señales se consultaron en Prometheus con paso de 15 segundos y ventanas de 2 minutos. Estos valores describen visibilidad de las métricas; solo Agenda dispone de la alarma automática acreditada por SNS.

| Escenario | Inicio Chile | Primera señal Chile | Demora |
| --- | --- | --- | --- |
| agenda_silenciosa | 00:52:24 | 00:52:54 | 30.0 s |
| db_lenta | 00:56:49 | 00:57:09 | 20.0 s |
| gateway_lento | 00:59:44 | 01:00:09 | 25.0 s |
| crm_huerfano | 01:02:14 | 01:02:24 | 10.0 s |
| gateway_rechazos | 01:03:54 | 01:04:39 | 45.0 s |

Criterios: Agenda y CRM por debajo de 99%; Stock p95 sobre 0,3 s como señal diagnóstica; dependencia del gateway p95 sobre 3 s; rechazos del proveedor sobre 10%, separados de errores por lentitud. Los dos criterios operativos de 99% para CRM y 10% para pagos se proponen para el ensayo y no constituyen nuevos SLA.

El simulador completó la jornada y apagó las cinco fallas. La bitácora CSV y los registros de alarma se conservan en el repositorio.

Fuentes: post-mortem y guía del docente en Casos/AndysMotors/eft del repositorio ADY1103-Activities; PDF oficial de AVA; precios oficiales de AWS. Los enlaces y supuestos se detallan en fuentes.md del repositorio de entrega.

## Evidencias dinámicas

![Infraestructura](evidencias/dashboard-infraestructura.gif)

![Negocio](evidencias/dashboard-negocio.gif)

![Costos y pérdidas](evidencias/dashboard-costos.gif)

## Fuentes y reproducción

[Fuentes y supuestos](fuentes.md). [Despliegue y validación](config/README.md). La bitácora y mediciones se encuentran en evidencias/.
