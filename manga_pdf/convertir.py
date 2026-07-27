# convierte las imagenes descargadas (webp, png, etc) a jpg para poder armar el pdf despues

import os
from PIL import Image

EXTENSIONES_VALIDAS = (".webp", ".png", ".jpeg", ".jpg", ".bmp", ".gif")


def convertir_a_jpg(carpeta_entrada="imagenes_webtoon", carpeta_salida="imagenes_jpg"):
    os.makedirs(carpeta_salida, exist_ok=True)

    archivos = sorted(
        f for f in os.listdir(carpeta_entrada)
        if f.lower().endswith(EXTENSIONES_VALIDAS)
    )

    rutas = []
    for file in archivos:
        ruta_entrada = os.path.join(carpeta_entrada, file)
        nombre_jpg = os.path.splitext(file)[0] + ".jpg"
        ruta_salida = os.path.join(carpeta_salida, nombre_jpg)

        img = Image.open(ruta_entrada)
        img.convert("RGB").save(ruta_salida, "JPEG")
        rutas.append(ruta_salida)

    print(f"Conversion completa ({len(rutas)} imagenes).")
    return rutas