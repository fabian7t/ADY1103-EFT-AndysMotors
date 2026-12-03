# Despliegue y decisiones de configuración

## Entorno del caso

Amazon Linux 2023, EC2 t3.medium (2 vCPU, 4 GiB), disco gp3 cifrado de 20 GB, región us-west-2 y perfil LabInstanceProfile. El grupo de seguridad permite 22, 80, 3000 y 9090 únicamente desde la IP del equipo de trabajo. No se publican los puertos de PostgreSQL ni los puertos de aplicación en el grupo de seguridad.

El caso docente ejecuta PostgreSQL en contenedor, no RDS administrado. Los seis servicios, HAProxy y PostgreSQL pertenecen al entorno observado. Se añaden Prometheus, Grafana y node_exporter. El repositorio docente se clona desde la fuente, sin copiar credenciales:

```bash
sudo dnf install -y docker git amazon-cloudwatch-agent
sudo systemctl enable --now docker
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -fsSL https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
sudo git clone --depth 1 https://github.com/asanchezo-duoc/ADY1103-Activities.git /opt/ADY1103-Activities
cd /opt/ADY1103-Activities/Casos/AndysMotors/demo
sudo cp .env.example .env
# Editar DB_PASSWORD y el token del laboratorio en .env; nunca subirlo a Git.
sudo docker build -t andys-motors:local ./app
sudo docker compose --profile todo up -d
```

## Stack de métricas

Copiar este repositorio a la instancia y, en config/, definir GRAFANA_ADMIN_PASSWORD en un archivo .env local, excluido por .gitignore. Ejecutar `sudo docker compose up -d`. Las imágenes están fijadas por versión. El modo de red host permite que localhost corresponda a la EC2. Los puertos se controlan desde el grupo de seguridad. Grafana requiere autenticación y no permite registro público.

Prometheus conserva siete días o hasta 3 GB de bloques. Sus volúmenes y los de Grafana persisten al recrear contenedores. El scrape se realiza cada 15 segundos. node_exporter monta el sistema de archivos raíz como /host, en solo lectura; sus métricas describen la instancia y no solamente su contenedor. Los archivos de provisioning configuran la fuente de datos Prometheus y cargan los tres dashboards JSON automáticamente.

Verificar `http://IP:9090/targets`: nueve jobs UP. Ejecutar `sudo docker exec config-prometheus-1 promtool check config /etc/prometheus/prometheus.yml`. El nombre del contenedor puede variar según la carpeta del proyecto Compose.

## CloudWatch Agent

JSON no admite comentarios; esta explicación acompaña a cloudwatch-agent.json sin invalidar su formato.

| Campo | Decisión |
| --- | --- |
| agent.run_as_user | root permite leer los archivos del host |
| logs.logs_collected.files.collect_list | Seis entradas, una por plataforma |
| file_path | Archivo JSON estructurado del servicio en /var/log/andysmotors |
| log_group_name | Grupo común /andysmotors/plataformas |
| log_stream_name | Nombre estable del servicio para aislar su origen |
| timezone | UTC; los logs usan timestamps ISO y la bitácora también conserva UTC |

El perfil de instancia aporta permisos a AWS; no se insertan claves en el agente. Crear el Log Group con retención de siete días antes de arrancarlo. Activación:

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config -m ec2 -s -c file:/ruta/config/cloudwatch-agent.json
```

## Filtros, alarma y dashboard

Desde un equipo con boto3 y credenciales temporales en el entorno o un perfil autorizado, ejecutar `python scripts/configurar_cloudwatch.py --email CORREO`. Es idempotente para grupo, filtros, tópico, alarma y dashboard. Confirma la suscripción por correo antes de simular. No se fuerzan estados con SetAlarmState: la evidencia debe provenir de los eventos reales del caso.

La alarma Sum >=1 en un periodo de 60 segundos detecta un descarte real de Agenda. No equivale a una alarma porcentual del SLO: es una condición semántica de pérdida silenciosa que requiere investigar incluso un caso. TreatMissingData=notBreaching evita alertar por inactividad, pero exige comprobar por separado que el agente y los targets continúen enviando datos.

El dashboard CloudWatch procesa logs con Logs Insights: descartes, oportunidades sin cliente, p95 por plataforma, HTTP >=400 y trazabilidad por request_id. Incluye el estado de alarma y las dos métricas derivadas de logs. Los eventos administrativos del simulador se excluyen de las señales de negocio.

## Validación y simulación

```bash
python scripts/validar_promql.py --url http://IP:9090
cd /opt/ADY1103-Activities/Casos/AndysMotors/eft
export ANDYS_ADMIN_TOKEN=andys-lab
TZ=America/Santiago python3 scripts/simular_incidente.py --velocidad 12 --salida /opt/eft/evidencias
```

El script docente no se modifica. Genera tráfico y activa las cinco fallas, y después las apaga. Conservar la bitácora CSV y capturar pantallas antes, durante y después. La prueba no demuestra recuperación automática: las mitigaciones siguen el reloj del simulador.

Las consultas de costo usan valores económicos del post-mortem; `increase` extrapola las muestras y puede producir fracciones. El rango elegido en Grafana determina la pérdida acumulada mostrada. Las etapas Agenda, CRM y Pagos no están deduplicadas por cliente: la suma se interpreta como exposición potencial por etapa, con riesgo de doble conteo.

## FinOps

Tags: Proyecto=AndysMotors-EFT, Entorno=laboratorio, Responsable=FabianTorres, CentroCosto=TI-Operaciones y Servicio=observabilidad. Se aplican también a la alarma y al dashboard CloudWatch. La activación de Proyecto para Cost Explorer fue denegada por ser cuenta vinculada; el error se conserva en evidencias/finops-validacion.json. El presupuesto de USD 45 controla la cuenta del laboratorio y avisa al 80%; puede incluir gastos de otros recursos.

La proyección de USD 40,40/mes es bruta, para 730 horas/mes, e incluye EC2, EBS, IPv4, logs, métricas, alarma, dashboard, consultas y una reserva SNS. No mide factura en vivo. La estimación supone poco tráfico saliente dentro de la franquicia gratuita, sin créditos extra T3, sin snapshots ni impuestos; excluye mano de obra. Retención limitada y métricas de baja cardinalidad controlan el crecimiento. Para producción se debe cotizar el aislamiento y la alta disponibilidad.

## Limpieza después de preservar evidencias

Apagar los escenarios con el script docente, detener los dos proyectos Compose y terminar la instancia cuando ya no se necesite. Eliminar alarma, dashboard, tópico, presupuesto y grupo de logs de este proyecto solamente después de conservar sus evidencias. No ejecutar limpieza sobre recursos de otras evaluaciones.
