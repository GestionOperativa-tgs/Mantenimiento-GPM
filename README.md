# Mantenimiento · tgs

App web instalable (PWA) para que el personal de mantenimiento complete los formularios desde el celular, con o sin señal, firme en pantalla y obtenga el PDF listo para adjuntar a la orden de mantenimiento en SAP.

**Uso:** abrir https://gestionoperativa-tgs.github.io/Mantenimiento-GPM/ en Chrome (Android) o Safari (iPhone) y elegir "Agregar a pantalla de inicio".

- Se elige la actividad (PM, TTCC, Válvulas, Oficial de Gasoducto, PAT, Planta, PSMA) y después el formulario: 41 en total.
- El PDF es el formulario original completado, más un anexo con fotos o firmas cuando hace falta.
- Las actas con cálculo usan las mismas fórmulas del Excel.
- Los datos quedan en el teléfono (IndexedDB) hasta que se comparte el PDF.

## Estructura
| Carpeta | Contenido |
|---|---|
| `js/catalog.js` | Catálogo generado: campos, posiciones y fórmulas |
| `js/app.js`, `calc.js`, `pdf.js`, `icons.js` | Pantallas, cálculo, PDF y dibujos |
| `pdf/` | Plantillas de los formularios, sin datos |
| `tools/` | Scripts que generan catálogo y plantillas desde los originales (no incluidos) |

## Actualizar un formulario
1. Ajustar `tools/spec.py` si cambiaron celdas o campos.
2. Con LibreOffice escuchando en el puerto 2002: `python3 tools/build.py <originales> . <ID>` y `python3 tools/pack.py <originales> .`
3. Subir la versión en `js/version.js` y correr `python3 tools/mksw.py`.
