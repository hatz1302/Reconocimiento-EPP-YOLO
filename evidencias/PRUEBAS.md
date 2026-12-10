# Protocolo de pruebas

Pruebas a realizar desde una copia nueva del repositorio. No constituyen resultados de una ejecución nueva.

| Prueba | Resultado esperado |
|---|---|
| Instalación de requirements.txt | Sin errores |
| Inicio de sistema_epp.py | Interfaz y cámara activas |
| Persona con EPP requeridos | Detecciones y confianza por clase |
| Retirar lentes y volver a colocarlos | Cambios en detección; revisar manualmente |
| Registrar dos evaluaciones con nombres ficticios | Dos filas en el mismo CSV |
| Reiniciar | Registros anteriores conservados |
| Exportar reporte final CSV | Archivo con ambas filas |

El reporte de ejemplo es sintético. Las fotografías reales y el dataset no se publican. El cuaderno original se enlaza desde el README; comprobar sus permisos antes de entregar.
