# Reconocimiento de EPP con YOLOv8

Proyecto grupal académico de SENATI — Machine Learning.

Reconoce casco, protección auditiva, lentes, guantes, mameluco y botas de seguridad mediante una cámara. Permite registrar evaluaciones y exportar un CSV acumulativo compatible con Excel.

## Requisitos (Windows)

- [Python 3.11 de 64 bits](https://www.python.org/downloads/) (versión recomendada; marcar Add Python to PATH).
- [Git](https://git-scm.com/download/win) o descargar Code > Download ZIP.
- [Visual Studio Code](https://code.visualstudio.com/) (opcional).
- Cámara integrada o USB. No requiere GPU dedicada ni base de datos.

## Instalación

Abrir PowerShell:

```powershell
git clone https://github.com/hatz1302/Reconocimiento-EPP-YOLO.git
cd Reconocimiento-EPP-YOLO
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

El archivo entrenado original `best.pt` ya está incluido en el repositorio, junto a `sistema_epp.py`. No es necesario descargar el dataset ni entrenar nuevamente.

## Ejecutar

```powershell
.\.venv\Scripts\python.exe sistema_epp.py
```

1. Ingresar apellidos y nombres y seleccionar los EPP requeridos.
2. Encuadrar una sola persona de cuerpo completo con su autorización.
3. Capturar y registrar la evaluación.
4. Pulsar Nueva evaluación para registrar otra persona.
5. Abrir registro general o Exportar reporte final CSV.

Los resultados se guardan localmente en reportes/registro_epp.csv y reportes/capturas/. No publicar esos datos personales.

| Confianza | Estado |
|---|---|
| 60 % o más | Aceptable |
| 40 % a menos de 60 % | Por revisar |
| Menos de 40 % o sin detección | No confirmado |

## Entrenamiento

Utilizamos Roboflow para preparar las seis clases y Google Colab para entrenar YOLOv8n durante 50 épocas con tamaño de entrada de 640 píxeles.

[Cuaderno de entrenamiento y evaluación](https://colab.research.google.com/drive/1Ubwph4X6HzKMFTB9F8K2IPsNcatnCEgB?usp=sharing). Su acceso depende de los permisos de Google Drive. El dataset no se publica; puede solicitarse al grupo. No es necesario para ejecutar el modelo entrenado.

## Solución de errores

- Cámara ocupada: cerrar otras aplicaciones; para cámara USB probar CAMARA = 1 en sistema_epp.py.
- Dependencias faltantes: repetir la instalación con el mismo intérprete.
- CSV bloqueado: cerrar Excel antes de registrar otra evaluación.
- Modelo no encontrado: comprobar que best.pt esté junto al programa.
- Tkinter: comprobar con `.\.venv\Scripts\python.exe -m tkinter`; instalar Python oficial con Tcl/Tk si falta.

## Limitaciones

La confianza de una detección no equivale a la precisión general del modelo. El programa utiliza la detección de mayor confianza por clase en la imagen y no comprueba a qué persona pertenece cada objeto ni su correcta colocación. Es una herramienta académica de apoyo; la autorización de ingreso corresponde al instructor.

## Verificación de la entrega

Consultar [protocolo de pruebas](evidencias/PRUEBAS.md) y [reporte ilustrativo](evidencias/reporte_ejemplo.csv). El reporte contiene datos ficticios, no resultados de personas reales.

Para probar únicamente el detector, cerrar primero la interfaz y ejecutar:

```powershell
.\.venv\Scripts\yolo.exe detect predict model=best.pt source=0 show=True
```

[Documentación oficial de inferencia](https://docs.ultralytics.com/modes/predict/).
