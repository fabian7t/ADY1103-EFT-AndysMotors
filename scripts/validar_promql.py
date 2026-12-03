"""Valida targets y expresiones reales sin generar ni alterar datos de negocio."""
import argparse, json, pathlib, urllib.parse, urllib.request

parser = argparse.ArgumentParser()
parser.add_argument('--url', required=True, help='URL base de Prometheus accesible al operador')
args = parser.parse_args()
root = pathlib.Path(__file__).resolve().parents[1]

def read(path):
    # La API devuelve estado de ejecución y series; no se inventan valores faltantes.
    with urllib.request.urlopen(args.url.rstrip('/') + path, timeout=15) as response:
        return json.load(response)

targets = read('/api/v1/targets')['data']['activeTargets']
if len(targets) != 9 or any(t['health'] != 'up' for t in targets):
    raise RuntimeError('Se requieren nueve targets UP antes de simular')

for name, expression in json.loads((root / 'queries/promql.json').read_text(encoding='utf-8')).items():
    # $__range es una variable Grafana: la API directa necesita una duración literal.
    expression = expression.replace('$__range', '30m')
    result = read('/api/v1/query?' + urllib.parse.urlencode({'query': expression}))
    if result['status'] != 'success':
        raise RuntimeError((name, result))
    print(name, 'OK', len(result['data']['result']), 'series')
