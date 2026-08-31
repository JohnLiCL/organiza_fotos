import os
import shutil
import logging
import sys
import re
import hashlib
from datetime import datetime
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS

# 1. DETERMINAR LA RUTA DONDE ESTÁ EL SCRIPT
# resolve() obtiene la ruta absoluta y parent la carpeta que lo contiene
RUTA_ACTUAL = Path(__file__).resolve().parent
NOMBRE_SCRIPT = Path(__file__).name
NOMBRE_LOG = "organizador_media.log"
RUTA_REPETIDAS = RUTA_ACTUAL / "Repetidas"

# 2. CONFIGURACIÓN DE LOGS (UTF-8)
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Handler para archivo
file_handler = logging.FileHandler(RUTA_ACTUAL / NOMBRE_LOG, encoding='utf-8')
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)

# Handler para consola
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(logging.Formatter('%(message)s'))
logger.addHandler(console_handler)

def obtener_fecha_media(ruta_archivo):
    fecha_en_nombre = re.match(r'^(\d{8})_(\d{6})', ruta_archivo.stem)
    if fecha_en_nombre:
        try:
            return datetime.strptime(
                f"{fecha_en_nombre.group(1)}_{fecha_en_nombre.group(2)}",
                '%Y%m%d_%H%M%S'
            )
        except ValueError:
            pass

    extension = ruta_archivo.suffix.lower()
    
    # Intentar EXIF para fotos
    if extension in ['.jpg', '.jpeg', '.png', '.heic']:
        try:
            with Image.open(ruta_archivo) as img:
                info_exif = img._getexif()
                if info_exif:
                    for tag, valor in info_exif.items():
                        nombre_tag = TAGS.get(tag, tag)
                        if nombre_tag == "DateTimeOriginal":
                            return datetime.strptime(valor, '%Y:%m:%d %H:%M:%S')
        except Exception:
            pass

    # Plan B: Fecha de creación/modificación (para videos y fotos sin metadatos)
    stats = ruta_archivo.stat()
    return datetime.fromtimestamp(min(stats.st_mtime, stats.st_ctime))

def es_carpeta_salida(ruta_archivo):
    partes = ruta_archivo.relative_to(RUTA_ACTUAL).parts
    if len(partes) < 2:
        return False

    es_directorio_salida = (
        re.fullmatch(r'\d{4}', partes[-2]) is not None
        and re.fullmatch(r'\d{2} - .+', partes[-1]) is not None
    )
    es_archivo_en_salida = (
        len(partes) >= 3
        and re.fullmatch(r'\d{4}', partes[-3]) is not None
        and re.fullmatch(r'\d{2} - .+', partes[-2]) is not None
    )
    return es_directorio_salida or es_archivo_en_salida

def calcular_hash(ruta_archivo):
    hash_archivo = hashlib.sha256()
    with ruta_archivo.open('rb') as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b''):
            hash_archivo.update(bloque)
    return hash_archivo.hexdigest()

def obtener_destino_repetida(nombre):
    destino = RUTA_REPETIDAS / nombre
    contador = 1
    while destino.exists():
        ruta_nombre = Path(nombre)
        destino = RUTA_REPETIDAS / f"{ruta_nombre.stem}_{contador}{ruta_nombre.suffix}"
        contador += 1
    return destino

def obtener_destino_unico(carpeta, nombre):
    destino = carpeta / nombre
    contador = 1
    while destino.exists():
        ruta_nombre = Path(nombre)
        destino = carpeta / f"{ruta_nombre.stem}_{contador}{ruta_nombre.suffix}"
        contador += 1
    return destino

def obtener_nombre_original(nombre):
    ruta_nombre = Path(nombre)
    nombre_base = re.sub(r'(_copia|_copy|\s*\(\d+\)|-\d+)$', '', ruta_nombre.stem, flags=re.IGNORECASE)
    return f"{nombre_base}{ruta_nombre.suffix}"

def organizar_aqui():
    ext_fotos = {'.jpg', '.jpeg', '.png', '.heic', '.raw', '.tiff', '.webp','.gif'}
    ext_videos = {'.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.3gp'}
    extensiones_validas = ext_fotos.union(ext_videos)
    
    meses_espanol = {
        1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio",
        7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
    }

    logging.info(f"--- Iniciando organización en: {RUTA_ACTUAL} ---")
    logging.info("Buscando archivos multimedia. Espere...")

    archivos = []
    elementos_revisados = 0
    for raiz, nombres_directorios, nombres_archivos in os.walk(RUTA_ACTUAL):
        ruta_raiz = Path(raiz)
        nombres_directorios[:] = [
            nombre for nombre in nombres_directorios
            if nombre != RUTA_REPETIDAS.name
            and not es_carpeta_salida(ruta_raiz / nombre)
        ]

        for nombre in nombres_archivos:
            elementos_revisados += 1
            if elementos_revisados % 1000 == 0:
                logging.info(f"Buscando... elementos revisados: {elementos_revisados}")

            archivo = ruta_raiz / nombre
            if (archivo.name != NOMBRE_SCRIPT
                    and archivo.name != NOMBRE_LOG
                    and archivo.suffix.lower() in extensiones_validas):
                archivos.append(archivo)

    total_archivos = len(archivos)
    logging.info(
        f"Archivos encontrados para procesar: {total_archivos} "
        f"(elementos revisados: {elementos_revisados})"
    )
    hashes_conocidos = set()
    archivos_procesados = 0
    archivos_repetidos = 0
    errores = 0
    for indice, archivo in enumerate(archivos, start=1):
        porcentaje = indice / total_archivos * 100 if total_archivos else 100
        logging.info(f"Procesando {indice}/{total_archivos} ({porcentaje:.1f}%): {archivo.name}")
        try:
            hash_archivo = calcular_hash(archivo)
            fecha = obtener_fecha_media(archivo)
            anio = str(fecha.year)
            mes_nombre = f"{fecha.month:02d} - {meses_espanol[fecha.month]}"
            
            # Crear estructura: Año / Mes
            ruta_destino = RUTA_ACTUAL / anio / mes_nombre
            ruta_destino.mkdir(parents=True, exist_ok=True)
            
            archivo_destino = ruta_destino / archivo.name
            archivo_original = ruta_destino / obtener_nombre_original(archivo.name)
            es_copia_por_nombre = archivo_original != archivo_destino and archivo_original.exists()

            es_duplicado = hash_archivo in hashes_conocidos
            if archivo_destino.exists():
                es_duplicado = calcular_hash(archivo_destino) == hash_archivo

            if es_copia_por_nombre and calcular_hash(archivo_original) == hash_archivo:
                es_duplicado = True

            # Solo los archivos con contenido idéntico se conservan en Repetidas.
            if es_duplicado:
                RUTA_REPETIDAS.mkdir(parents=True, exist_ok=True)
                archivo_destino = obtener_destino_repetida(archivo.name)
                archivos_repetidos += 1
            else:
                hashes_conocidos.add(hash_archivo)
                if archivo_destino.exists():
                    archivo_destino = obtener_destino_unico(ruta_destino, archivo.name)

            shutil.move(str(archivo), str(archivo_destino))
            logging.info(f"Movido: {archivo.name} -> {archivo_destino.relative_to(RUTA_ACTUAL)}")
            archivos_procesados += 1

        except Exception as e:
            errores += 1
            logging.error(f"Error con {archivo.name}: {e}")

    logging.info(
        f"--- Proceso finalizado. Detectados: {total_archivos}; "
        f"movidos: {archivos_procesados}; repetidos: {archivos_repetidos}; "
        f"errores: {errores} ---"
    )

if __name__ == "__main__":
    organizar_aqui()