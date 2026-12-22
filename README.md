# Price Anon

Buscador de precios de una sucursal de supermercado, con datos abiertos de
[Precios Claros / SEPA](https://datos.produccion.gob.ar/dataset/sepa-precios).

- Buscá por nombre o marca: la lista se filtra mientras escribís.
- Tocá un producto para ver precio, promos, código de barras e historial.
- Tipeá un código EAN para buscarlo directo; si no está, igual te dibuja el código.
- Buscá `$1500` para ver todo lo que cuesta hasta ese monto.
- "% Promos" muestra solo productos en promoción. Cada tarjeta muestra el precio por
  kg / l / unidad (calculado de la presentación) y "Ordenar por kg / l" ordena por eso.
- Historial por producto: gráfico con el monto de cada precio nuevo, vista en grande,
  períodos (semana, mes, 6 meses, año, todo o fechas a elección) y mayor y menor precio histórico con su fecha.
- Lista de compras con cantidad, % de descuento y precio editable por producto, % general
  y presupuesto. Favoritos con ★. Se guardan en el navegador; "Pasar a otro dispositivo"
  genera un enlace que los copia a otro celular o PC.
- Enlace directo a un producto: `.../#7790000000000`

## Configuración

La cadena y la sucursal no están en el código: se configuran con dos secrets en
**Settings → Secrets and variables → Actions**:

| Secret      | Qué poner |
|-------------|-----------|
| `CADENA`    | Palabras que aparecen en la razón social o bandera, separadas por coma |
| `LOCALIDAD` | Texto que aparece en la localidad o el nombre de la sucursal |

El script no escribe nombres de cadena, sucursal ni dirección en los datos ni en el log.

## Cómo se actualiza

`.github/workflows/actualizar.yml` corre todos los días a las 19:47 y 22:47 (hora
Argentina) y a mano desde **Actions → Actualizar precios → Run workflow**. Ejecuta
`scripts/actualizar.py`, que:

1. Intenta descargar el paquete SEPA del portal oficial. Si no responde, usa el
   [espejo público](https://github.com/catdevnull/sepa-precios-metadata).
2. Busca la cadena y la sucursal configuradas.
3. Guarda sus productos con EAN válido en `docs/data/productos.json` y los cambios
   de precio en `docs/data/historial.json`.

El resultado de la última corrida queda en `docs/data/ultimo-log.txt`.

Prueba local con un paquete ya descargado (zip o carpeta):

```
CADENA="..." LOCALIDAD="..." SEPA_ZIP=ruta/al/paquete python scripts/actualizar.py
```

## Historial previo

El historial es diario desde el 15/10/2026. `scripts/historial_previo.py` lo completa hacia
atrás, hasta agosto de 2024, con un paquete por semana del espejo público. Corre dos veces
por día de a 5 semanas (`historial-previo.yml`) y se detiene solo al terminar.

## Imágenes

SEPA no trae fotos. `scripts/imagenes.py` las busca por EAN en catálogos argentinos
(Carrefour, Jumbo, Changomás y Precios Claros, en ese orden) y guarda los enlaces en
`docs/data/imagenes.json`. Cada foto se vuelve a buscar cada 15 días, repartido para
que cada día se renueve una parte, así los cambios de empaque se reflejan solos.
Si no hay foto en ninguna fuente, la página muestra un ícono.

## Aviso

Los precios son los que la cadena informa a SEPA, no una lectura de góndola.
