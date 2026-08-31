# Organiza Fotos

Script en Python para organizar fotos y videos por fecha, detectar duplicados y ordenar una colección multimedia, incluyendo archivos ubicados en subcarpetas.

## Características

- Busca archivos multimedia dentro de subcarpetas.
- Organiza los archivos en la estructura `Año/Mes`.
- Lee fechas con esta prioridad:
  1. Fecha del nombre con formato `YYYYMMDD_HHMMSS`.
  2. Fecha `DateTimeOriginal` de los metadatos EXIF.
  3. Fecha de modificación o creación del archivo.
- Detecta archivos idénticos mediante hash SHA-256.
- Reconoce copias con sufijos como `_copia`, `_copy`, `(1)` y `-1`.
- Guarda los duplicados directamente en `Repetidas`.
- Agrega `_1`, `_2`, etc. cuando ya existe el mismo nombre.
- Ignora las carpetas ya organizadas y `Repetidas` para no volver a moverlas.
- Muestra el total de archivos pendientes y el porcentaje de avance durante el proceso.
- Registra el resultado en `organizador_media.log`.
- Funciona con rutas locales y unidades de red accesibles desde Windows.

## Requisitos

- Python 3.10 o superior.
- Pillow.

Instala la dependencia con:

```bash
python -m pip install Pillow
```

## Uso

1. Realiza una copia de seguridad de la colección.
2. Copia el archivo `organiza_fotos.py` en la carpeta que contiene las fotos o videos.
3. Coloca los archivos nuevos directamente en esa carpeta o en cualquiera de sus subcarpetas.
4. Ejecuta:

```bash
python organiza_fotos.py
```

El script usa como carpeta raíz la ubicación donde está guardado `organiza_fotos.py`.

## Estructura resultante

```text
Coleccion/
├── organiza_fotos.py
├── organizador_media.log
├── 2016/
│   └── 11 - Noviembre/
│       └── 20161129_204959.mp4
├── 2017/
│   └── 09 - Septiembre/
│       └── 20170915_135153.jpg
└── Repetidas/
    ├── 20170915_135153_copia.jpg
    └── 20170915_135153_copia_1.jpg
```

Las carpetas `Año/Mes` y `Repetidas` se consideran carpetas de salida. En ejecuciones posteriores no se vuelven a procesar ni mover.

## Detección de duplicados

El script calcula un hash SHA-256 del contenido. Por lo tanto, dos archivos con nombres diferentes se consideran duplicados cuando su contenido es exactamente igual.

Ejemplo:

```text
Entrada/20170915_135153_copia.jpg
2017/09 - Septiembre/20170915_135153.jpg
```

Si ambos archivos tienen el mismo contenido, la copia termina en:

```text
Repetidas/20170915_135153_copia.jpg
```

Si el nombre original no termina con un sufijo reconocido, el archivo se compara igualmente con los archivos procesados durante esa ejecución y con el mismo nombre en su destino.

## Fechas en los nombres

Un archivo llamado:

```text
20161129_204959.mp4
```

se organiza en:

```text
2016/11 - Noviembre/
```

La fecha del nombre tiene prioridad sobre la fecha del sistema del archivo. Esto es especialmente útil al copiar archivos desde una unidad de red.

## Registro

Cada ejecución escribe información en:

```text
organizador_media.log
```

El registro indica el destino real de cada archivo, por ejemplo:

```text
Movido: 20170915_135153_copia.jpg -> Repetidas/20170915_135153_copia.jpg
```

También muestra el avance durante la ejecución, por ejemplo:

```text
Procesando 12/50 (24.0%): 20170915_135153.jpg
```

Al finalizar informa por separado los archivos detectados, movidos, repetidos y los errores encontrados.

## Precauciones

- Prueba primero con una copia pequeña de la colección.
- Mantén un respaldo antes de ejecutar el script: el programa mueve archivos.
- No interrumpas el proceso mientras se están moviendo archivos de una unidad de red.
- Verifica el archivo de registro después de una ejecución grande.
- Los archivos con fechas incorrectas o sin metadatos pueden organizarse usando la fecha del sistema.

## Licencia

Este proyecto no declara una licencia todavía.
