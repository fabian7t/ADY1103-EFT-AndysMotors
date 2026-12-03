# Validación del incidente

La alarma de Agenda pasó a ALARM 46.4 segundos después del encendido de agenda_silenciosa (00:52:24 a 00:53:10, Chile). El correo de SNS confirmó el aviso. Frente a los 188 minutos históricos, la detección automática fue inferior a un minuto en este ensayo.

Los siguientes tiempos indican la primera señal consultable en Prometheus con paso de 15 s y ventana móvil de 2 minutos. Son estimaciones de señal, no tiempos de lectura humana del dashboard ni alarmas adicionales.

| Escenario | Inicio UTC | Primera señal UTC | Segundos | Criterio |
|---|---|---|---:|---|
| agenda_silenciosa | 2026-12-03T03:52:24Z | 2026-12-03T03:52:54+00:00 | 30.0 | Éxito de Agenda <99% |
| db_lenta | 2026-12-03T03:56:49Z | 2026-12-03T03:57:09+00:00 | 20.0 | p95 de Stock >0,3 s; señal diagnóstica, no SLO contractual |
| gateway_lento | 2026-12-03T03:59:44Z | 2026-12-03T04:00:09+00:00 | 25.0 | p95 de dependencia gateway >3 s |
| crm_huerfano | 2026-12-03T04:02:14Z | 2026-12-03T04:02:24+00:00 | 10.0 | Vinculación de oportunidades <99%; criterio operativo propuesto |
| gateway_rechazos | 2026-12-03T04:03:54Z | 2026-12-03T04:04:39+00:00 | 45.0 | Rechazos del proveedor >10%; excluye errores por lentitud |

Las recuperaciones siguen el guion del simulador; no son remediación automática. Las ventanas móviles tardan en limpiarse tras apagar una falla. Los GIF son secuencias de capturas reales tomadas durante la ejecución; sus tiempos de reproducción son acelerados.
