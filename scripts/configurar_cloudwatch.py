"""Configura logs, filtros de negocio, SNS, alarma y dashboard sin claves en código."""
import argparse, json, pathlib
import boto3
from botocore.exceptions import ClientError

parser = argparse.ArgumentParser()
parser.add_argument('--email', required=True, help='Correo de soporte que confirmará SNS')
parser.add_argument('--region', default='us-west-2')
args = parser.parse_args()
root = pathlib.Path(__file__).resolve().parents[1]
logs = boto3.client('logs', region_name=args.region)
cw = boto3.client('cloudwatch', region_name=args.region)
sns = boto3.client('sns', region_name=args.region)
account = boto3.client('sts', region_name=args.region).get_caller_identity()['Account']
tags = dict(Proyecto='AndysMotors-EFT', Entorno='laboratorio', Responsable='FabianTorres',
            CentroCosto='TI-Operaciones', Servicio='observabilidad')
tag_list = [dict(Key=k, Value=v) for k, v in tags.items()]
group = '/andysmotors/plataformas'
try:
    logs.create_log_group(logGroupName=group, tags=tags)
except ClientError as error:
    if error.response['Error']['Code'] != 'ResourceAlreadyExistsException':
        raise
logs.put_retention_policy(logGroupName=group, retentionInDays=7)
logs.tag_log_group(logGroupName=group, tags=tags)

for name, message in [('AgendamientosDescartados', 'agendamiento descartado sin persistir'),
                      ('OportunidadesHuerfanas', 'oportunidad creada sin cliente asociado')]:
    # Coincidencia semántica: los cambios administrativos de escenario no disparan alarmas.
    logs.put_metric_filter(logGroupName=group, filterName=name,
        filterPattern='{ $.mensaje = "' + message + '" }',
        metricTransformations=[dict(metricName=name, metricNamespace='AndysMotors',
                                    metricValue='1', defaultValue=0, unit='Count')])

topic = sns.create_topic(Name='andys-eft-soporte', Tags=tag_list)['TopicArn']
subscriptions = []
for page in sns.get_paginator('list_subscriptions_by_topic').paginate(TopicArn=topic):
    subscriptions.extend(page['Subscriptions'])
if not any(s['Protocol'] == 'email' and s['Endpoint'] == args.email for s in subscriptions):
    sns.subscribe(TopicArn=topic, Protocol='email', Endpoint=args.email)

alarm = 'AndysMotors-AgendaSinPersistencia'
cw.put_metric_alarm(AlarmName=alarm, AlarmDescription='Descarte real de Agenda: investigar pérdida silenciosa; SLO negocio 99%.',
    Namespace='AndysMotors', MetricName='AgendamientosDescartados', Statistic='Sum',
    Period=60, EvaluationPeriods=1, DatapointsToAlarm=1, Threshold=1,
    ComparisonOperator='GreaterThanOrEqualToThreshold', TreatMissingData='notBreaching',
    AlarmActions=[topic], OKActions=[topic], ActionsEnabled=True, Tags=tag_list)
cw.tag_resource(ResourceARN=f'arn:aws:cloudwatch:{args.region}:{account}:alarm:{alarm}', Tags=tag_list)

body = json.loads((root / 'dashboards/cloudwatch-unificado.json').read_text(encoding='utf-8'))
for widget in body['widgets']:
    props = widget['properties']
    if 'region' in props:
        props['region'] = args.region
    if 'alarms' in props:
        props['alarms'] = [f'arn:aws:cloudwatch:{args.region}:{account}:alarm:{alarm}']
name = 'AndysMotors-EFT-Unificado'
result = cw.put_dashboard(DashboardName=name, DashboardBody=json.dumps(body))
if result.get('DashboardValidationMessages'):
    raise RuntimeError(result['DashboardValidationMessages'])
cw.tag_resource(ResourceARN=f'arn:aws:cloudwatch::{account}:dashboard/{name}', Tags=tag_list)
print('Configuración lista. Confirme la suscripción SNS antes de simular.')
