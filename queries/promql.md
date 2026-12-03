# Consultas PromQL

## cpu
```promql
100 * (1 - avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[2m])))
```

## ram
```promql
100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)
```

## disk
```promql
100 * (1 - node_filesystem_avail_bytes{mountpoint="/",fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes{mountpoint="/",fstype!~"tmpfs|overlay"})
```

## network
```promql
sum by(device) (rate(node_network_receive_bytes_total{device!~"lo|veth.*|docker.*|br-.*"}[2m]))
```

## red
```promql
sum by(servicio) (rate(http_requests_total{route!~"/metrics|/health"}[2m])) * 60
```

## errors
```promql
100 * (sum by(servicio) (rate(http_requests_total{status_code=~"5..",route!~"/metrics|/health"}[2m])) or on(servicio) (0 * sum by(servicio) (rate(http_requests_total{route!~"/metrics|/health"}[2m])))) / clamp_min(sum by(servicio) (rate(http_requests_total{route!~"/metrics|/health"}[2m])), 0.000001)
```

## latency
```promql
histogram_quantile(0.95, sum by(servicio,le) (rate(http_request_duration_seconds_bucket{route!~"/metrics|/health"}[2m])))
```

## dependency
```promql
histogram_quantile(0.95, sum by(destino,le) (rate(dependencia_request_duration_seconds_bucket[2m])))
```

## requests
```promql
sum(rate(agendamientos_solicitados_total[2m])) * 60
```

## confirmed
```promql
sum(rate(agendamientos_confirmados_total[2m])) * 60
```

## success
```promql
100 * (sum(rate(agendamientos_confirmados_total[2m])) or vector(0)) / (sum(rate(agendamientos_solicitados_total[2m])) > 0)
```

## created
```promql
sum(rate(oportunidades_creadas_total[2m])) * 60
```

## linked
```promql
sum(rate(oportunidades_vinculadas_total[2m])) * 60
```

## payments
```promql
sum by(resultado) (rate(pagos_total[2m])) * 60
```

## money
```promql
sum(increase(monto_transado_clp_total[$__range]))
```

## rejections
```promql
100 * (sum(rate(pagos_total{resultado=~"rechazado|error"}[2m])) or vector(0)) / (sum(rate(pagos_total[2m])) > 0)
```

## loss_minute
```promql
(clamp_min((sum(rate(agendamientos_solicitados_total[2m])) or vector(0)) - (sum(rate(agendamientos_confirmados_total[2m])) or vector(0)), 0) * 279720 * 60) + (clamp_min((sum(rate(oportunidades_creadas_total[2m])) or vector(0)) - (sum(rate(oportunidades_vinculadas_total[2m])) or vector(0)), 0) * 186480 * 60) + (clamp_min((sum(rate(pagos_total{resultado=~"rechazado|error"}[2m])) or vector(0)) - 0.04 * (sum(rate(pagos_total[2m])) or vector(0)), 0) * 0.22 * 1132200 * 60)
```

## agenda_minute
```promql
clamp_min((sum(rate(agendamientos_solicitados_total[2m])) or vector(0)) - (sum(rate(agendamientos_confirmados_total[2m])) or vector(0)), 0) * 279720 * 60
```

## crm_minute
```promql
clamp_min((sum(rate(oportunidades_creadas_total[2m])) or vector(0)) - (sum(rate(oportunidades_vinculadas_total[2m])) or vector(0)), 0) * 186480 * 60
```

## payments_minute
```promql
clamp_min((sum(rate(pagos_total{resultado=~"rechazado|error"}[2m])) or vector(0)) - 0.04 * (sum(rate(pagos_total[2m])) or vector(0)), 0) * 0.22 * 1132200 * 60
```

## loss_range
```promql
(clamp_min((sum(increase(agendamientos_solicitados_total[$__range])) or vector(0)) - (sum(increase(agendamientos_confirmados_total[$__range])) or vector(0)), 0) * 279720) + (clamp_min((sum(increase(oportunidades_creadas_total[$__range])) or vector(0)) - (sum(increase(oportunidades_vinculadas_total[$__range])) or vector(0)), 0) * 186480) + (clamp_min((sum(increase(pagos_total{resultado=~"rechazado|error"}[$__range])) or vector(0)) - 0.04 * (sum(increase(pagos_total[$__range])) or vector(0)), 0) * 0.22 * 1132200)
```

## agenda_range
```promql
clamp_min((sum(increase(agendamientos_solicitados_total[$__range])) or vector(0)) - (sum(increase(agendamientos_confirmados_total[$__range])) or vector(0)), 0) * 279720
```

## crm_range
```promql
clamp_min((sum(increase(oportunidades_creadas_total[$__range])) or vector(0)) - (sum(increase(oportunidades_vinculadas_total[$__range])) or vector(0)), 0) * 186480
```

## payments_range
```promql
clamp_min((sum(increase(pagos_total{resultado=~"rechazado|error"}[$__range])) or vector(0)) - 0.04 * (sum(increase(pagos_total[$__range])) or vector(0)), 0) * 0.22 * 1132200
```

Q1 CPU agrega nucleos por instancia antes de calcular uso. Q2 memoria usa MemAvailable. Q3 disco excluye filesystem virtual; Q4 red excluye interfaces virtuales. Se usa rate antes de sum para conservar deteccion de reinicios. Las ventanas de 2 minutos contienen ocho scrapes. Los cocientes de negocio sin trafico se muestran sin datos; no se inventa exito al 100%. increase extrapola extremos y puede producir decimales: las perdidas son estimaciones, no asientos contables. No sumar las tres etapas como si representaran clientes unicos: existe riesgo de doble contabilizacion del embudo.
